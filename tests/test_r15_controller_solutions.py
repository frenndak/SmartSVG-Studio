import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from tools.smartsvg_controller_objectives import Profile
from tools.smartsvg_controller_solutions import Solution, SolutionMemory, ExhaustedAttempt

PROFILE = Profile("smartsvg","frenndak/SmartSVG-Studio","main","a"*40,"b"*40)
INCIDENT, COMPAT, RECEIPT = (c*64 for c in "cde")
SOLUTION = Solution(PROFILE, INCIDENT, "pr:195", "truncated-read", "transport-failure",
                    "RETRY_READ_ALTERNATE", COMPAT, "f"*40, RECEIPT,
                    ("alternate-read-supported",), ("write-result-unknown",))


class SolutionMemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"solutions.sqlite"
        self.m = SolutionMemory(self.path)
        self.addCleanup(self.m.close)

    def hints(self, **kwargs):
        args = dict(profile=PROFILE, incident=INCIDENT, resource="pr:195",
                    compatibility=COMPAT, known_present=("alternate-read-supported",),
                    known_absent=("write-result-unknown",), verify=lambda s: True)
        args.update(kwargs)
        return self.m.hints(**args)

    def test_validated_solution_reopens_as_advice_not_authority(self):
        digest=self.m.store(SOLUTION)
        self.assertEqual(self.m.store(SOLUTION),digest)
        other=SolutionMemory(self.path)
        try:
            hints=other.hints(PROFILE,INCIDENT,"pr:195",COMPAT,
                             known_present=("alternate-read-supported",),
                             known_absent=("write-result-unknown",),verify=lambda s: True)
            self.assertEqual(len(hints),1)
            self.assertEqual(hints[0].solution_digest,digest)
            self.assertEqual(hints[0].qualification,"REVALIDATE_ADVISORY_ONLY")
            self.assertFalse(hints[0].merge_authorized)
            self.assertFalse(hints[0].agent_work_executed)
        finally:
            other.close()

    def test_unknown_prerequisite_or_contraindication_is_not_compatible(self):
        self.m.store(SOLUTION)
        self.assertEqual(self.hints(known_present=()),())
        self.assertEqual(self.hints(known_absent=()),())
        self.assertEqual(self.hints(known_present=("alternate-read-supported","write-result-unknown"),
                                    known_absent=()),())
        with self.assertRaises(ValueError):
            self.hints(known_present=("alternate-read-supported","write-result-unknown"))

    def test_verifier_must_revalidate_and_return_literal_true(self):
        self.m.store(SOLUTION)
        for value in (False,None,1,"PASS"):
            self.assertEqual(self.hints(verify=lambda s: value),())
        def unavailable(s):
            raise OSError("private error")
        self.assertEqual(self.hints(verify=unavailable),())

    def test_incompatible_project_policy_roadmap_resource_or_revision_signature(self):
        self.m.store(SOLUTION)
        for profile in (replace(PROFILE,project="second"),
                        replace(PROFILE,repository="sample/second"),
                        replace(PROFILE,policy_blob="c"*40),
                        replace(PROFILE,roadmap_blob="c"*40),
                        replace(PROFILE,branch="other")):
            self.assertEqual(self.hints(profile=profile),())
        self.assertEqual(self.hints(incident="f"*64),())
        self.assertEqual(self.hints(resource="pr:196"),())
        self.assertEqual(self.hints(compatibility="f"*64),())

    def test_validation_receipt_cannot_be_relabeled(self):
        self.m.store(SOLUTION)
        with self.assertRaises(ValueError):
            self.m.store(replace(SOLUTION,strategy="RECONCILE_STATE"))
        self.assertEqual(len(self.hints()),1)

    def test_alternative_solutions_are_separately_revalidated(self):
        self.m.store(SOLUTION)
        other=replace(SOLUTION,strategy="INSPECT_INDEPENDENT",validation_digest="f"*64)
        self.m.store(other)
        self.assertEqual(len(self.hints()),2)
        result=self.hints(verify=lambda s: s.strategy=="INSPECT_INDEPENDENT")
        self.assertEqual([h.strategy for h in result],["INSPECT_INDEPENDENT"])

    def test_invalid_strategy_raw_data_and_conflicting_conditions_rejected(self):
        for s in (replace(SOLUTION,strategy="MERGE"),
                  replace(SOLUTION,strategy="RETRY_UNKNOWN_WRITE"),
                  replace(SOLUTION,diagnosis="raw HTTP response with secret"),
                  replace(SOLUTION,validation_digest="raw"),
                  replace(SOLUTION,prerequisites=("write-result-unknown",)),
                  replace(SOLUTION,prerequisites=("z","a"))):
            with self.subTest(s=s), self.assertRaises(ValueError):
                self.m.store(s)
        self.assertEqual(self.hints(),())

    def test_corrupted_blob_or_index_is_not_reused(self):
        digest=self.m.store(SOLUTION)
        self.m.db.execute("UPDATE solution_v1 SET validation=? WHERE digest=?",("f"*64,digest))
        with self.assertRaises(ValueError):
            self.hints()
        self.m.db.execute("UPDATE solution_v1 SET validation=?,raw=? WHERE digest=?",
                          (RECEIPT,b"corrupted",digest))
        with self.assertRaises(ValueError):
            self.hints()

    def test_bounded_history_rejects_without_overwriting_old_solution(self):
        with patch("tools.smartsvg_controller_solutions.MAX_HISTORY",1):
            digest=self.m.store(SOLUTION)
            with self.assertRaises(ValueError):
                self.m.store(replace(SOLUTION,validation_digest="f"*64))
            self.assertEqual(self.hints()[0].solution_digest,digest)

    def test_failed_optional_revalidation_does_not_hide_other_solution(self):
        from http.client import IncompleteRead
        self.m.store(SOLUTION)
        self.m.store(replace(SOLUTION,strategy="INSPECT_INDEPENDENT",
                             validation_digest="f"*64))
        def verify(s):
            if s.strategy=="RETRY_READ_ALTERNATE":
                raise IncompleteRead(b"private partial response")
            return True
        result=self.hints(verify=verify)
        self.assertEqual([h.strategy for h in result],["INSPECT_INDEPENDENT"])
        self.assertNotIn("private partial response",str(result))


    def alternatives(self, **kwargs):
        args = dict(profile=PROFILE, incident=INCIDENT, resource="pr:195",
                    compatibility=COMPAT, known_present=("alternate-read-supported",),
                    known_absent=("write-result-unknown",), verify=lambda s: True)
        args.update(kwargs)
        return self.m.alternatives(**args)

    def test_exhausted_strategy_is_not_repeated_even_with_other_receipt(self):
        self.m.store(SOLUTION)
        self.m.store(replace(SOLUTION, validation_digest="1"*64))
        other = replace(SOLUTION, strategy="INSPECT_INDEPENDENT", validation_digest="2"*64)
        self.m.store(other)
        checked = []
        result = self.alternatives(attempted=("RETRY_READ_ALTERNATE",),
                                   verify=lambda s: checked.append(s.strategy) or True)
        self.assertEqual([h.strategy for h in result.hints], ["INSPECT_INDEPENDENT"])
        self.assertEqual(checked, ["INSPECT_INDEPENDENT"])
        self.assertEqual(result.skipped_attempted, 2)
        self.assertEqual(result.rejected_records, 0)
        # A caller must re-observe exclusions for a new incident context.
        self.assertEqual(len(self.alternatives().hints), 3)

    def test_corrupt_record_does_not_hide_compatible_alternative(self):
        digest = self.m.store(SOLUTION)
        other = self.m.store(replace(SOLUTION, strategy="INSPECT_INDEPENDENT",
                                     validation_digest="1"*64))
        self.m.db.execute("UPDATE solution_v1 SET raw=? WHERE digest=?", (b"broken", digest))
        before = self.m.db.total_changes
        checked = []
        result = self.alternatives(verify=lambda s: checked.append(s.strategy) or True)
        self.assertEqual([h.solution_digest for h in result.hints], [other])
        self.assertEqual(checked, ["INSPECT_INDEPENDENT"])
        self.assertEqual(result.rejected_records, 1)
        self.assertEqual(self.m.db.total_changes, before)
        with self.assertRaises(ValueError):
            self.hints()

    def test_unavailable_memory_is_explicit_not_an_authorization(self):
        self.m.db.execute("DROP TABLE solution_v1")
        result = self.alternatives()
        self.assertEqual(result.status, "MEMORY_UNAVAILABLE")
        self.assertEqual(result.hints, ())
        self.assertEqual(result.qualification, "REVALIDATE_ADVISORY_ONLY")

    def test_overbound_inventory_refuses_partial_advice(self):
        self.m.store(SOLUTION)
        self.m.store(replace(SOLUTION, validation_digest="1"*64))
        with patch("tools.smartsvg_controller_solutions.MAX_HISTORY", 1):
            result = self.alternatives()
            self.assertEqual(result.status, "INVENTORY_INVALID")
            self.assertEqual(result.hints, ())

    def test_attempted_input_must_be_bounded_canonical_known_strategies(self):
        for invalid in (["RETRY_READ_ALTERNATE"], ("UNKNOWN",),
                        ("RETRY_READ_ALTERNATE", "RETRY_READ_ALTERNATE"),
                        ("RETRY_READ_ALTERNATE", "INSPECT_INDEPENDENT")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.alternatives(attempted=invalid)


    def exhaustion(self, **kwargs):
        record = ExhaustedAttempt(PROFILE, INCIDENT, "pr:195", COMPAT, "9"*64,
                                  "A", "RETRY_READ_ALTERNATE", "8"*64)
        return replace(record, **kwargs)

    def remembered(self, memory=None, **kwargs):
        args = dict(profile=PROFILE, incident=INCIDENT, resource="pr:195",
                    compatibility=COMPAT, context="9"*64, role="A",
                    known_present=("alternate-read-supported",),
                    known_absent=("write-result-unknown",), verify=lambda s: True)
        args.update(kwargs)
        return (memory or self.m).remembered_alternatives(**args)

    def test_exhaustion_survives_reopen_and_selects_untried_method(self):
        self.m.store(SOLUTION)
        self.m.store(replace(SOLUTION, strategy="INSPECT_INDEPENDENT",
                             validation_digest="1"*64))
        self.assertTrue(self.m.record_exhaustion(self.exhaustion()))
        other = SolutionMemory(self.path)
        try:
            result = self.remembered(other)
            self.assertEqual([h.strategy for h in result.hints], ["INSPECT_INDEPENDENT"])
            self.assertEqual(result.skipped_attempted, 1)
        finally:
            other.close()

    def test_exhaustion_is_exact_context_and_role_scoped(self):
        self.m.store(SOLUTION)
        self.m.record_exhaustion(self.exhaustion())
        self.assertEqual(self.remembered().hints, ())
        for kw in (dict(context="7"*64), dict(role="B")):
            self.assertEqual(len(self.remembered(**kw).hints), 1)

    def test_exhaustion_is_idempotent_and_receipt_cannot_be_relabelled(self):
        first = self.exhaustion()
        self.assertTrue(self.m.record_exhaustion(first))
        self.assertTrue(self.m.record_exhaustion(first))
        for changed in (replace(first, evidence="7"*64),
                        replace(first, strategy="INSPECT_INDEPENDENT"),
                        replace(first, role="B"), replace(first, context="7"*64)):
            self.assertFalse(self.m.record_exhaustion(changed))
        self.assertEqual(self.m.db.execute("SELECT COUNT(*) FROM exhausted_attempt_v1")
                         .fetchone()[0], 1)

    def test_corrupt_attempt_is_not_interpreted_as_fresh_strategy(self):
        self.m.store(SOLUTION)
        self.m.record_exhaustion(self.exhaustion())
        self.m.db.execute("UPDATE exhausted_attempt_v1 SET raw=?", (b"corrupt",))
        result = self.remembered()
        self.assertEqual(result.status, "ATTEMPT_HISTORY_INVALID")
        self.assertEqual(result.hints, ())

    def test_unavailable_attempt_memory_does_not_manufacture_advice(self):
        self.m.store(SOLUTION)
        self.m.db.execute("DROP TABLE exhausted_attempt_v1")
        result = self.remembered()
        self.assertEqual(result.status, "ATTEMPT_MEMORY_UNAVAILABLE")
        self.assertEqual(result.hints, ())

    def test_attempt_bound_and_invalid_input_preserve_history(self):
        with patch("tools.smartsvg_controller_solutions.MAX_ATTEMPTS", 1):
            self.assertTrue(self.m.record_exhaustion(self.exhaustion()))
            with self.assertRaises(ValueError):
                self.m.record_exhaustion(self.exhaustion(strategy="INSPECT_INDEPENDENT",
                                                        evidence="7"*64))
        for invalid in (self.exhaustion(evidence="raw"),
                        self.exhaustion(strategy="RETRY_UNKNOWN_WRITE"),
                        self.exhaustion(role="C")):
            with self.assertRaises(ValueError):
                self.m.record_exhaustion(invalid)
        self.assertEqual(self.m.db.execute("SELECT COUNT(*) FROM exhausted_attempt_v1")
                         .fetchone()[0], 1)
