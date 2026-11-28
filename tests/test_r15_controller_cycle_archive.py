import json
import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from tools.smartsvg_controller_orchestration import Plan, Proposal, reserve_next, routing_incident
from tools.smartsvg_controller_storage import OperationalJournal
from tools.smartsvg_controller_cycle_ingest import CycleObservation, ingest_cycle, read_imported_cycle
from tools.smartsvg_controller_cycle_archive import export_cycle_history, restore_cycle_history

NOW = datetime(2026, 11, 28, tzinfo=timezone.utc)
M, P, H, J = (c*40 for c in "abcd")


class CycleArchiveTests(unittest.TestCase):
    def setUp(self):
        self.source = OperationalJournal(":memory:", lambda: 100)
        self.target = OperationalJournal(":memory:", lambda: 200)
        self.addCleanup(self.source.close)
        self.addCleanup(self.target.close)
        self.p = Proposal(195, H, "B", "REVIEW", (), ())
        self.plan = Plan(M, P, NOW, (self.p,), 1, True, ())
        self.r = reserve_next(self.plan, "A", self.source, now=NOW)

    def add(self, n):
        o = CycleObservation(self.r.context_key, routing_incident(self.plan, self.p),
                             "A", str(n)*64, n, "NO_PROGRESS", str(n+4)*64)
        self.assertIsNotNone(ingest_cycle(self.source, self.plan, self.p, self.r, o))
        return o

    def archive(self):
        return export_cycle_history(self.source, P)

    def restore(self, archive=None, **kwargs):
        return restore_cycle_history(self.target, P,
            self.archive() if archive is None else archive,
            verify=kwargs.get("verify", lambda *args: True))

    def test_restore_preserves_stable_advice_across_head_change_without_lease(self):
        old = self.add(1)
        self.source.release("pr:195", self.r.context_key, "A", self.r.fence)
        self.p = replace(self.p, head=J)
        self.plan = replace(self.plan, proposals=(self.p,))
        self.r = reserve_next(self.plan, "A", self.source, now=NOW)
        fresh = self.add(2)
        archive = self.archive()
        self.assertEqual(self.restore(archive), "RESTORED_LOCAL_ADVISORY_ONLY")
        self.assertEqual(export_cycle_history(self.target, P), archive)
        self.assertEqual(self.target.db.execute("SELECT COUNT(*) FROM work").fetchone()[0], 0)
        self.assertEqual(read_imported_cycle(self.target, self.plan, self.p, fresh).status,
                         "MATCHED")
        resumed = reserve_next(self.plan, "A", self.target, now=NOW)
        self.assertEqual(resumed.recovery_advice, "CHANGE_STRATEGY")

    def test_unverified_archive_writes_nothing(self):
        self.add(1)
        self.add(2)
        calls = []
        def verify(plan, p, o, digest):
            calls.append(o.ordinal)
            return o.ordinal == 1
        self.assertEqual(self.restore(verify=verify), "PROVENANCE_UNVERIFIED")
        self.assertEqual(calls, [1, 2])
        self.assertEqual(self.target.db.total_changes, 0)

    def test_restore_refuses_nonempty_destination_and_active_reservation(self):
        self.add(1)
        archive = self.archive()
        self.assertEqual(self.restore(archive), "RESTORED_LOCAL_ADVISORY_ONLY")
        before = self.target.db.total_changes
        self.assertEqual(self.restore(archive), "DESTINATION_NOT_EMPTY")
        self.assertEqual(self.target.db.total_changes, before)
        fresh = OperationalJournal(":memory:", lambda: 200)
        self.addCleanup(fresh.close)
        self.assertIsNotNone(reserve_next(self.plan, "A", fresh, now=NOW))
        self.assertEqual(restore_cycle_history(fresh, P, archive, verify=lambda *a: True),
                         "DESTINATION_NOT_EMPTY")

    def test_tampering_duplicate_and_policy_drift_rejected(self):
        self.add(1)
        archive = self.archive()
        doc = json.loads(archive)
        def encode(value):
            return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        for invalid in (archive+b" ", encode(dict(doc, policy=J)),
                        encode(dict(doc, cycles=doc["cycles"]*2)),
                        encode(dict(doc, cycles=[["0"*64, doc["cycles"][0][1]]]))):
            with self.subTest(invalid=invalid[:60]), self.assertRaises(ValueError):
                self.restore(invalid)
        self.assertEqual(self.target.db.total_changes, 0)

    def test_export_refuses_partial_or_unlinked_history(self):
        self.add(1)
        self.source.db.execute("DELETE FROM cycle_import_v1")
        with self.assertRaises(ValueError):
            self.archive()

    def test_failed_restore_rolls_back_all_four_ledgers(self):
        self.add(1)
        self.add(2)
        self.target.db.execute("""CREATE TRIGGER fail_second BEFORE INSERT ON cycle
            WHEN NEW.ordinal=2 BEGIN SELECT RAISE(ABORT,'fixture'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.restore()
        for table in ("cycle", "incident_cycle_v1", "cycle_import_v1", "evidence", "work"):
            self.assertEqual(self.target.db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0], 0)

    def test_archive_contains_no_lease_or_scheduler_identifier(self):
        self.add(1)
        self.source.save("pr:195", self.r.context_key, "A", self.r.fence, "PRIVATE CHECKPOINT")
        archive = self.archive()
        self.assertNotIn(b"PRIVATE CHECKPOINT", archive)
        self.assertNotIn(b"fence", archive)
        self.assertNotIn(b"expires", archive)
