import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from tools.smartsvg_controller_objectives import Profile, Objective, Receipt
from tools.smartsvg_controller_missions import (MissionJournal, MissionError, plan_mission_resumption,
                                                  WakeObservation, wake_held_mission)

M, P, R, H, J = (c * 40 for c in "abcde")
PROFILE = Profile("smartsvg", "frenndak/SmartSVG-Studio", "main", P, R)
OBJECTIVE = Objective("mission-one", H, "A", ("proof",))
E = "a"*64


class MissionJournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "missions.sqlite"
        self.j = MissionJournal(self.path)
        self.addCleanup(self.j.close)
        self.first = self.j.create(PROFILE, OBJECTIVE, M)

    def advance(self, prev, **changes):
        kw = dict(expected_generation=prev.generation, expected_digest=prev.digest,
                  main=prev.main, revision=prev.objective.revision,
                  role=prev.objective.role, state="ACTIVE", next_action="IMPLEMENT",
                  evidence=E)
        kw.update(changes)
        return self.j.advance(PROFILE, OBJECTIVE.key, **kw)

    def test_create_and_resume_after_reopen(self):
        a = self.advance(self.first)
        b = self.advance(a, state="REVIEW", next_action="CROSS_REVIEW", evidence="b"*64)
        other = MissionJournal(self.path)
        try:
            self.assertEqual(other.latest(PROFILE, OBJECTIVE.key), b)
            self.assertEqual(other.history(PROFILE, OBJECTIVE.key), (self.first,a,b))
            self.assertEqual(b.predecessor, a.digest)
            self.assertEqual(b.qualification, "LOCAL_ADVISORY_ONLY")
        finally:
            other.close()

    def test_stale_cas_and_wrong_context_do_not_write(self):
        a = self.advance(self.first)
        self.assertIsNone(self.advance(self.first))
        for kw in (dict(main=J),dict(revision=J),dict(role="B"),
                   dict(expected_generation=True),dict(expected_digest="b"*64)):
            self.assertIsNone(self.advance(a, **kw))
        self.assertEqual(self.j.latest(PROFILE,OBJECTIVE.key),a)

    def test_context_change_invalidates_evidence_but_preserves_history(self):
        a = self.advance(self.first)
        changed = replace(OBJECTIVE, revision=J)
        b = self.j.recontextualize(PROFILE, changed, M,
             expected_generation=a.generation, expected_digest=a.digest)
        self.assertEqual(b.state,"PLANNED")
        self.assertEqual(b.evidence,"")
        self.assertEqual(self.j.history(PROFILE,OBJECTIVE.key),(self.first,a,b))
        self.assertIsNone(self.advance(a,state="REVIEW",evidence="b"*64))
        with self.assertRaises(MissionError):
            self.advance(b,evidence=E)
        self.assertIsNotNone(self.advance(b,evidence="b"*64))

    def test_main_drift_requires_new_checkpoint(self):
        a = self.advance(self.first)
        b = self.j.recontextualize(PROFILE,OBJECTIVE,J,
             expected_generation=a.generation,expected_digest=a.digest)
        self.assertEqual((b.main,b.state,b.evidence),(J,"PLANNED",""))

    def test_project_policy_and_roadmap_are_isolated(self):
        for p in (replace(PROFILE,project="other"),replace(PROFILE,repository="other/repo"),
                  replace(PROFILE,policy_blob=J),replace(PROFILE,roadmap_blob=J)):
            self.assertIsNone(self.j.latest(p,OBJECTIVE.key))
            c = self.j.create(p,OBJECTIVE,M)
            self.assertNotEqual(c.digest,self.first.digest)
        self.assertEqual(self.j.latest(PROFILE,OBJECTIVE.key),self.first)

    def test_writer_or_acceptance_contract_cannot_change_in_place(self):
        for o in (replace(OBJECTIVE,role="B"),replace(OBJECTIVE,criteria=("new",)),
                  replace(OBJECTIVE,dependencies=("dep",)),
                  replace(OBJECTIVE,preparation_allowed=True)):
            with self.assertRaises(MissionError):
                self.j.recontextualize(PROFILE,o,J,expected_generation=1,
                                       expected_digest=self.first.digest)
        self.assertEqual(self.j.latest(PROFILE,OBJECTIVE.key),self.first)

    def test_no_unqualified_done_or_integration(self):
        for state in ("VERIFIED","INTEGRATED","DONE","REVIEW"):
            with self.assertRaises(MissionError):
                self.advance(self.first,state=state)
        with self.assertRaises(MissionError):
            self.advance(self.first,evidence="raw error")
        self.assertEqual(self.j.latest(PROFILE,OBJECTIVE.key),self.first)

    def test_duplicate_evidence_cannot_create_new_progress(self):
        a = self.advance(self.first)
        with self.assertRaises(MissionError):
            self.advance(a)
        self.assertEqual(self.j.latest(PROFILE,OBJECTIVE.key),a)

    def test_wait_and_cancel_are_local_to_one_mission(self):
        a = self.advance(self.first,state="WAITING")
        b = self.advance(a,state="CANCELLED",evidence="b"*64)
        with self.assertRaises(MissionError):
            self.advance(b,evidence="c"*64)
        o = replace(OBJECTIVE,key="independent")
        c = self.j.create(PROFILE,o,M)
        self.assertEqual(c.state,"PLANNED")
        self.assertEqual(self.j.latest(PROFILE,OBJECTIVE.key),b)

    def test_tampered_history_is_not_reused(self):
        self.advance(self.first)
        self.j.db.execute("UPDATE mission_checkpoint_v1 SET raw=? WHERE generation=1",
                          (b"corrupt",))
        with self.assertRaises(MissionError):
            self.j.latest(PROFILE,OBJECTIVE.key)

    def test_competing_exact_cas_has_single_winner(self):
        barrier = Barrier(2)
        def worker(digest):
            other = MissionJournal(self.path)
            try:
                barrier.wait(timeout=5)
                return other.advance(PROFILE,OBJECTIVE.key,expected_generation=1,
                    expected_digest=self.first.digest,main=M,revision=H,role="A",
                    state="ACTIVE",next_action="IMPLEMENT",evidence=digest)
            finally:
                other.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(worker,("b"*64,"c"*64)))
        self.assertEqual(sum(x is not None for x in result),1)
        self.assertEqual(self.j.latest(PROFILE,OBJECTIVE.key).generation,2)

    def test_duplicate_mission_and_unchanged_context_rejected(self):
        with self.assertRaises(MissionError):
            self.j.create(PROFILE,OBJECTIVE,M)
        with self.assertRaises(MissionError):
            self.j.recontextualize(PROFILE,OBJECTIVE,M,expected_generation=1,
                                   expected_digest=self.first.digest)

    def test_readback_rejects_semantically_invalid_duplicate_evidence(self):
        from tools.smartsvg_controller_missions import _material, _record, _scope
        a = self.advance(self.first)
        material = _material(PROFILE, OBJECTIVE, M, 3, "ACTIVE",
                             "IMPLEMENT", E, a.digest)
        raw, digest = _record(material)
        self.j.db.execute("INSERT INTO mission_checkpoint_v1 VALUES(?,?,?,?,?)",
                          (_scope(PROFILE), OBJECTIVE.key, 3, digest, raw))
        with self.assertRaises(MissionError):
            self.j.latest(PROFILE, OBJECTIVE.key)

    def test_readback_rejects_changed_objective_without_context_change(self):
        from tools.smartsvg_controller_missions import _material, _record, _scope
        a = self.advance(self.first)
        changed = replace(OBJECTIVE, priority=10)
        raw, digest = _record(_material(PROFILE, changed, M, 3, "ACTIVE",
                                       "IMPLEMENT", "b"*64, a.digest))
        self.j.db.execute("INSERT INTO mission_checkpoint_v1 VALUES(?,?,?,?,?)",
                          (_scope(PROFILE), OBJECTIVE.key, 3, digest, raw))
        with self.assertRaises(MissionError):
            self.j.latest(PROFILE, OBJECTIVE.key)

    def test_bounded_history_and_inventory_do_not_prevent_other_scope(self):
        from unittest.mock import patch
        from tools import smartsvg_controller_missions as module
        with patch.object(module, "MAX_EVENTS", 2):
            a = self.advance(self.first)
            with self.assertRaises(MissionError):
                self.advance(a, evidence="b"*64)
            self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key), a)
        with patch.object(module, "MAX_MISSIONS", 1):
            with self.assertRaises(MissionError):
                self.j.create(PROFILE, replace(OBJECTIVE,key="second"), M)
            other = replace(PROFILE, project="other")
            self.assertEqual(self.j.create(other, OBJECTIVE, M).state,"PLANNED")

    def test_resume_after_reopen_uses_fresh_repair_advice(self):
        active = self.advance(self.first)
        failure = Receipt(PROFILE, M, OBJECTIVE.key, H, "proof",
                          "FAIL", True, "c"*64)
        other = MissionJournal(self.path)
        try:
            result = plan_mission_resumption(other, PROFILE, M, (OBJECTIVE,),
                                             role="A", receipts=(failure,))
        finally:
            other.close()
        self.assertEqual(result.selected.checkpoint, active)
        self.assertEqual(result.selected.objective.action, "REPAIR_CRITERION")
        self.assertEqual(result.qualification, "LOCAL_ADVISORY_ONLY")
        self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key), active)

    def test_waiting_and_corrupt_checkpoint_leave_other_work_available(self):
        independent = replace(OBJECTIVE, key="other", priority=100)
        waiting = self.advance(self.first, state="WAITING")
        for expected in ("WAITING", "UNREADABLE"):
            result = plan_mission_resumption(
                self.j, PROFILE, M, (OBJECTIVE, independent), role="A")
            self.assertEqual(result.missions[0].checkpoint_status, expected)
            self.assertEqual(result.selected.objective.objective, independent.key)
            if expected == "WAITING":
                self.assertEqual(result.missions[0].checkpoint, waiting)
                self.j.db.execute("UPDATE mission_checkpoint_v1 SET raw=? WHERE generation=2",
                                  (b"corrupt",))

    def test_stale_revision_or_acceptance_contract_does_not_resume(self):
        self.advance(self.first)
        for current in (replace(OBJECTIVE, revision=J),
                        replace(OBJECTIVE, criteria=("new-proof",)),
                        replace(OBJECTIVE, role="B")):
            result = plan_mission_resumption(self.j, PROFILE, M, (current,),
                                             role=current.role)
            self.assertEqual(result.missions[0].checkpoint_status, "STALE_CONTEXT")
            self.assertIsNone(result.missions[0].checkpoint)
            self.assertIsNone(result.selected)
        plan = plan_mission_resumption(self.j, PROFILE, J, (OBJECTIVE,), role="A")
        self.assertIsNone(plan.selected)

    def test_saved_action_cannot_override_current_dependency_or_role(self):
        dependency = replace(OBJECTIVE, key="dependency", role="B")
        # A new separately scoped mission has a declared dependency from genesis.
        dependent = replace(OBJECTIVE, key="dependent", dependencies=(dependency.key,))
        checkpoint = self.j.create(PROFILE, dependent, M)
        self.j.advance(PROFILE, dependent.key, expected_generation=checkpoint.generation,
                       expected_digest=checkpoint.digest, main=M, revision=H, role="A",
                       state="ACTIVE", next_action="IMPLEMENT", evidence="d"*64)
        inventory = (dependency, dependent)
        plan_a = plan_mission_resumption(self.j, PROFILE, M, inventory, role="A")
        self.assertEqual(plan_a.missions[0].objective.action, "WAIT_DEPENDENCY")
        self.assertIsNone(plan_a.selected)
        plan_b = plan_mission_resumption(self.j, PROFILE, M, inventory, role="B")
        self.assertEqual(plan_b.selected.objective.objective, dependency.key)
        self.assertEqual(plan_b.selected.checkpoint_status, "NEW")

    def test_current_acceptance_receipt_avoids_repeating_saved_work(self):
        self.advance(self.first)
        success = Receipt(PROFILE, M, OBJECTIVE.key, H, "proof", "PASS", True, "c"*64)
        reranked = replace(OBJECTIVE, age=1)
        result = plan_mission_resumption(self.j, PROFILE, M, (reranked,),
                                         role="A", receipts=(success,))
        self.assertEqual(result.missions[0].checkpoint_status, "ACTIVE")
        self.assertEqual(result.missions[0].objective.action, "CRITERIA_OBSERVED")
        self.assertIsNone(result.selected)


    def test_snapshot_restores_history_to_fresh_database_and_replay_is_no_op(self):
        active = self.advance(self.first)
        reader = MissionJournal(self.path, read_only=True)
        try:
            payload = reader.export_snapshot(PROFILE)
        finally:
            reader.close()
        target = MissionJournal(self.path.with_name("second.sqlite"))
        self.addCleanup(target.close)
        self.assertEqual(target.import_snapshot(PROFILE, payload), 2)
        self.assertEqual(target.latest(PROFILE, OBJECTIVE.key), active)
        self.assertEqual(target.export_snapshot(PROFILE), payload)
        self.assertEqual(target.import_snapshot(PROFILE, payload), 0)
        self.assertEqual(target.latest(PROFILE, OBJECTIVE.key), active)

    def test_snapshot_does_not_erase_newer_local_history(self):
        old_snapshot = self.j.export_snapshot(PROFILE)
        active = self.advance(self.first)
        self.assertEqual(self.j.import_snapshot(PROFILE, old_snapshot), 0)
        self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key), active)

    def test_snapshot_rejects_conflicts_atomically_across_missions(self):
        extra = replace(OBJECTIVE, key="before")
        self.j.create(PROFILE, extra, M)
        self.advance(self.first)
        target = MissionJournal(self.path.with_name("other.sqlite"))
        self.addCleanup(target.close)
        first = target.create(PROFILE, OBJECTIVE, M)
        active = target.advance(
            PROFILE, OBJECTIVE.key, expected_generation=first.generation,
            expected_digest=first.digest, main=M, revision=H, role="A",
            state="ACTIVE", next_action="VERIFY_CRITERION",
            evidence="b"*64)
        with self.assertRaisesRegex(MissionError, "conflicting"):
            target.import_snapshot(PROFILE, self.j.export_snapshot(PROFILE))
        self.assertIsNone(target.latest(PROFILE, extra.key))
        self.assertEqual(target.latest(PROFILE, OBJECTIVE.key), active)

    def test_snapshot_rejects_wrong_profile_and_forged_checkpoint(self):
        from tools.smartsvg_controller_missions import _canonical
        import json

        payload = self.j.export_snapshot(PROFILE)
        different = replace(PROFILE, policy_blob=J)
        with self.assertRaises(MissionError):
            self.j.import_snapshot(different, payload)
        snapshot = json.loads(payload)
        event = snapshot["missions"][0][1][0]
        event[1] = event[1].replace("PLANNED", "CANCELLED")
        with self.assertRaises(MissionError):
            self.j.import_snapshot(PROFILE, _canonical(snapshot))
        self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key), self.first)


    def test_quarantined_pass_does_not_unblock_cross_role_dependents(self):
        parent = replace(OBJECTIVE, role="B")
        child = replace(OBJECTIVE, key="child", dependencies=(parent.key,))
        grandchild = replace(OBJECTIVE, key="grandchild", dependencies=(child.key,))
        independent = replace(OBJECTIVE, key="independent", priority=100)
        proof = (
            Receipt(PROFILE, M, parent.key, H, "proof", "PASS", True, "b"*64),
            Receipt(PROFILE, M, child.key, H, "proof", "PASS", True, "c"*64),
        )
        result = plan_mission_resumption(
            self.j, PROFILE, M, (parent, child, grandchild, independent),
            role="A", receipts=proof, quarantined=(parent.key,))
        advice = {m.objective.objective: m.objective for m in result.missions}
        self.assertEqual(advice[child.key].action, "WAIT_DEPENDENCY")
        self.assertEqual(advice[grandchild.key].action, "WAIT_DEPENDENCY")
        self.assertEqual(result.selected.objective.objective, independent.key)
        other = plan_mission_resumption(
            self.j, PROFILE, M, (parent, child, grandchild, independent),
            role="B", receipts=proof, quarantined=(parent.key,))
        self.assertEqual(other.missions[0].checkpoint_status, "HISTORY_CONFLICT")
        self.assertEqual(other.missions[0].objective.action, "WAIT_EVIDENCE")
        self.assertIsNone(other.selected)

    def test_quarantine_preserves_independent_preparation_but_not_acceptance(self):
        child = replace(OBJECTIVE, key="child", dependencies=(OBJECTIVE.key,),
                        preparation_allowed=True)
        proof = Receipt(PROFILE, M, OBJECTIVE.key, H, "proof", "PASS", True, "b"*64)
        result = plan_mission_resumption(
            self.j, PROFILE, M, (OBJECTIVE, child), role="A",
            receipts=(proof,), quarantined=(OBJECTIVE.key,))
        self.assertEqual(result.selected.objective.objective, child.key)
        self.assertEqual(result.selected.objective.action, "PREPARE_INDEPENDENT")
        self.assertEqual(result.selected.objective.blockers, (OBJECTIVE.key,))

    def test_quarantine_does_not_launder_ambiguous_receipt_identity(self):
        independent = replace(OBJECTIVE, key="independent")
        proof = tuple(Receipt(PROFILE, M, o.key, H, "proof", "PASS", True, "b"*64)
                      for o in (OBJECTIVE, independent))
        result = plan_mission_resumption(
            self.j, PROFILE, M, (OBJECTIVE, independent), role="A",
            receipts=proof, quarantined=(OBJECTIVE.key,))
        self.assertEqual(result.selected.objective.objective, independent.key)
        self.assertEqual(result.selected.objective.action, "VERIFY_CRITERION")

    def test_unknown_quarantined_key_does_not_block_independent_inventory(self):
        result = plan_mission_resumption(
            self.j, PROFILE, M, (OBJECTIVE,), role="A",
            quarantined=("unmapped-mission",))
        self.assertEqual(result.selected.objective.objective, OBJECTIVE.key)

    def test_quarantine_never_masks_dependency_cycle(self):
        first = replace(OBJECTIVE, dependencies=("child",))
        child = replace(OBJECTIVE, key="child", dependencies=(first.key,))
        independent = replace(OBJECTIVE, key="independent")
        result = plan_mission_resumption(
            self.j, PROFILE, M, (first, child, independent), role="A",
            quarantined=(first.key,))
        advice = {m.objective.objective: m.objective for m in result.missions}
        self.assertEqual(advice[first.key].action, "BLOCKED_GRAPH")
        self.assertEqual(advice[child.key].action, "BLOCKED_GRAPH")
        self.assertEqual(result.selected.objective.objective, independent.key)


    def wake_observation(self, held, evidence="b"*64):
        return WakeObservation(PROFILE, held.objective.key, held.main,
                               held.objective.revision, held.objective.role,
                               held.generation, held.digest, held.next_action, evidence)

    def test_held_mission_wakes_only_after_explicit_observation(self):
        for state in ("WAITING", "BLOCKED_LOCAL"):
            with self.subTest(state=state):
                journal = MissionJournal(":memory:")
                try:
                    first = journal.create(PROFILE, OBJECTIVE, M)
                    held = journal.advance(PROFILE, OBJECTIVE.key,
                        expected_generation=first.generation, expected_digest=first.digest,
                        main=M, revision=H, role="A", state=state,
                        next_action="RECHECK_CONDITION", evidence=E)
                    self.assertIsNone(plan_mission_resumption(
                        journal, PROFILE, M, (OBJECTIVE,), role="A").selected)
                    observed = self.wake_observation(held)
                    active = wake_held_mission(journal, PROFILE, M, (OBJECTIVE,), observed)
                    self.assertEqual(active.state, "ACTIVE")
                    self.assertEqual(active.next_action, "VERIFY_CRITERION")
                    self.assertEqual(active.predecessor, held.digest)
                    self.assertEqual(plan_mission_resumption(
                        journal, PROFILE, M, (OBJECTIVE,), role="A").selected.checkpoint, active)
                    self.assertIsNone(wake_held_mission(
                        journal, PROFILE, M, (OBJECTIVE,), observed))
                finally:
                    journal.close()

    def test_wake_refuses_stale_scope_condition_and_replayed_evidence(self):
        held = self.advance(self.first, state="WAITING")
        observed = self.wake_observation(held)
        for changed in (replace(observed, profile=replace(PROFILE, project="other")),
                        replace(observed, main=J), replace(observed, revision=J),
                        replace(observed, role="B"), replace(observed, generation=1),
                        replace(observed, checkpoint_digest="c"*64),
                        replace(observed, condition="OTHER_CONDITION"),
                        replace(observed, evidence=E)):
            self.assertIsNone(wake_held_mission(
                self.j, PROFILE, M, (OBJECTIVE,), changed))
        self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key), held)

    def test_wake_does_not_override_dependency_or_quarantine(self):
        dep = replace(OBJECTIVE, key="dependency", role="B")
        child = replace(OBJECTIVE, key="child", dependencies=(dep.key,))
        first = self.j.create(PROFILE, child, M)
        held = self.j.advance(PROFILE, child.key, expected_generation=first.generation,
                              expected_digest=first.digest, main=M, revision=H, role="A",
                              state="WAITING", next_action="CHECK_DEPENDENCY", evidence=E)
        observed = self.wake_observation(held)
        proof = Receipt(PROFILE, M, dep.key, H, "proof", "PASS", True, "c"*64)
        self.assertIsNone(wake_held_mission(self.j, PROFILE, M, (dep, child), observed))
        for key in (dep.key, child.key):
            self.assertIsNone(wake_held_mission(self.j, PROFILE, M, (dep, child),
                observed, receipts=(proof,), quarantined=(key,)))
        self.assertEqual(self.j.latest(PROFILE, child.key), held)
        active = wake_held_mission(self.j, PROFILE, M, (dep, child),
                                   observed, receipts=(proof,))
        self.assertEqual(active.state, "ACTIVE")

    def test_wake_refuses_cancelled_or_already_observed_criteria(self):
        held = self.advance(self.first, state="WAITING")
        proof = Receipt(PROFILE, M, OBJECTIVE.key, H, "proof", "PASS", True, "c"*64)
        self.assertIsNone(wake_held_mission(self.j, PROFILE, M, (OBJECTIVE,),
                          self.wake_observation(held), receipts=(proof,)))
        cancelled = self.advance(held, state="CANCELLED", evidence="d"*64)
        self.assertIsNone(wake_held_mission(self.j, PROFILE, M, (OBJECTIVE,),
                                           self.wake_observation(cancelled)))
        self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key), cancelled)

    def test_wake_preserves_cas_after_concurrent_checkpoint_change(self):
        from unittest.mock import patch
        held = self.advance(self.first, state="WAITING")
        observed = self.wake_observation(held)
        original = self.j.advance
        def competing(*args, **kwargs):
            newer = original(PROFILE, OBJECTIVE.key, expected_generation=held.generation,
                             expected_digest=held.digest, main=M, revision=H, role="A",
                             state="BLOCKED_LOCAL", next_action="CHECK_NEW", evidence="c"*64)
            self.assertIsNotNone(newer)
            return original(*args, **kwargs)
        with patch.object(self.j, "advance", side_effect=competing) as attempt:
            self.assertIsNone(wake_held_mission(self.j, PROFILE, M, (OBJECTIVE,), observed))
            attempt.assert_called_once()
        self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key).next_action, "CHECK_NEW")

    def test_wake_rejects_changed_contract_without_mutation(self):
        held = self.advance(self.first, state="WAITING")
        changed = replace(OBJECTIVE, criteria=("new-proof",))
        self.assertIsNone(wake_held_mission(self.j, PROFILE, M, (changed,),
                                           self.wake_observation(held)))
        self.assertEqual(self.j.latest(PROFILE, OBJECTIVE.key), held)
