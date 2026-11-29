import unittest
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from tools.smartsvg_controller_review import TASKS
from tools.smartsvg_controller_orchestration import Plan, Proposal, reserve_next
from tools.smartsvg_controller_storage import OperationalJournal
from tools.smartsvg_controller_cycle_ingest import ingest_cycle, read_imported_cycle
from tools.smartsvg_controller_scheduler_cycle import (
    scheduler_cycle_subject, assessed_scheduler_cycle, VerifiedCycleAssessment,
)

NOW = datetime(2026, 11, 28, 16, 30, tzinfo=timezone.utc)
M, P, H, J = (c*40 for c in "abcd")


def snapshot(n=0, role="A"):
    # Synthetic private identifiers and prose, using actual peek schema.
    scheduled = NOW - timedelta(minutes=5) + timedelta(seconds=n)
    start = scheduled - timedelta(seconds=20)
    end = start + timedelta(seconds=10)
    run = {"id": "private-fixture-run-"+str(n), "recorded_status": "completed",
           "scheduled_for": scheduled.isoformat(), "started_at": start.isoformat(),
           "completed_at": end.isoformat()}
    result = {"run_id": run["id"], "created_at": end.isoformat(),
              "completed_at": end.isoformat(), "content_text": "private repeated prose",
              "content_truncated": False, "requires_user_action": False,
              "is_failure_message": False}
    return {"captured_at": NOW.isoformat(), "automations": [
        {"id": TASKS[role], "is_enabled": True, "prompt": "private prompt",
         "run_details": {"last_run": run, "latest_result": result}}]}


class SchedulerCycleTests(unittest.TestCase):
    def setUp(self):
        self.p = Proposal(195, H, "B", "REVIEW", (), ())
        self.plan = Plan(M, P, NOW, (self.p,), 1, True, ())
        self.j = OperationalJournal(":memory:", lambda: 100)
        self.addCleanup(self.j.close)
        self.r = reserve_next(self.plan, "A", self.j, now=NOW)

    def subject(self, data, plan=None, p=None, role="A"):
        return scheduler_cycle_subject(data, plan or self.plan, p or self.p,
                                       role=role, now=NOW)

    def assess(self, data, assessment, plan=None, p=None, role="A"):
        return assessed_scheduler_cycle(data, plan or self.plan, p or self.p,
                                        assessment, role=role, now=NOW)

    def test_completed_readback_requires_external_assessment(self):
        data = snapshot()
        subject = self.subject(data)
        self.assertIsNotNone(subject)
        self.assertNotIn("private", repr(subject))
        with self.assertRaises(ValueError):
            self.assess(data, None)
        self.assertEqual(self.j.db.execute("SELECT COUNT(*) FROM cycle").fetchone()[0], 0)
        assessment = VerifiedCycleAssessment(subject, "PROGRESS", "1"*64, "2"*64)
        observation = self.assess(data, assessment)
        digest = ingest_cycle(self.j, self.plan, self.p, self.r, observation)
        self.assertIsNotNone(digest)
        self.assertEqual(read_imported_cycle(self.j, self.plan, self.p, observation).status,
                         "MATCHED")

    def test_same_prose_two_actual_cycles_counts_two_failures(self):
        for n in (0, 1):
            data = snapshot(n)
            subject = self.subject(data)
            obs = self.assess(data, VerifiedCycleAssessment(subject, "NO_PROGRESS", "1"*64))
            self.assertIsNotNone(ingest_cycle(self.j, self.plan, self.p, self.r, obs))
        self.assertEqual(self.j.advise("pr:195", self.r.context_key, "A",
                                       incident=subject.incident_key), "CHANGE_STRATEGY")

    def test_repeated_material_does_not_manufacture_progress(self):
        for n in (0, 1, 2):
            data = snapshot(n)
            subject = self.subject(data)
            obs = self.assess(data, VerifiedCycleAssessment(subject, "PROGRESS", "1"*64, "2"*64))
            self.assertIsNotNone(ingest_cycle(self.j, self.plan, self.p, self.r, obs))
        self.assertEqual(self.j.advise("pr:195", self.r.context_key, "A",
                                       incident=subject.incident_key), "CHANGE_STRATEGY")

    def test_rejects_relabelled_context_or_changed_result(self):
        data = snapshot()
        assessment = VerifiedCycleAssessment(self.subject(data), "NO_PROGRESS", "1"*64)
        changed = replace(self.p, head=J)
        self.assertIsNone(self.assess(data, assessment,
                          plan=replace(self.plan, proposals=(changed,)), p=changed))
        modified = deepcopy(data)
        modified["automations"][0]["run_details"]["latest_result"]["content_text"] = "changed"
        self.assertIsNone(self.assess(modified, assessment))
        self.assertIsNone(self.assess(snapshot(1), assessment))
        self.assertIsNone(self.subject(snapshot(role="B"), role="B"))

    def test_incomplete_disabled_and_ambiguous_readback_never_forms_subject(self):
        for flag in ("content_truncated", "requires_user_action", "is_failure_message"):
            data = snapshot()
            data["automations"][0]["run_details"]["latest_result"][flag] = True
            self.assertIsNone(self.subject(data))
        data = snapshot()
        data["automations"][0]["is_enabled"] = False
        self.assertIsNone(self.subject(data))
        data = snapshot()
        data["automations"].append(deepcopy(data["automations"][0]))
        self.assertIsNone(self.subject(data))
        data = snapshot()
        data["automations"][0]["run_details"]["last_run"]["recorded_status"] = "in_progress"
        self.assertIsNone(self.subject(data))

    def test_fresh_capture_repeat_is_stable_and_no_raw_metadata_exposed(self):
        data = snapshot()
        original = self.subject(data)
        data["captured_at"] = (NOW-timedelta(seconds=1)).isoformat()
        self.assertEqual(self.subject(data), original)
        self.assertNotIn(TASKS["A"], repr(original))
        self.assertNotIn("private", repr(original))

    def test_malformed_outcome_or_progress_without_artifact_rejected(self):
        data = snapshot()
        subject = self.subject(data)
        for a in (VerifiedCycleAssessment(subject, "PROGRESS", "1"*64),
                  VerifiedCycleAssessment(subject, "NO_PROGRESS", "raw"),
                  VerifiedCycleAssessment(subject, "WAIT_CI", "1"*64, "2"*64)):
            with self.assertRaises(ValueError):
                self.assess(data, a)
