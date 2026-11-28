import unittest
from dataclasses import replace
from datetime import datetime, timezone
from tools.smartsvg_controller_orchestration import Plan, Proposal, reserve_next, routing_incident
from tools.smartsvg_controller_storage import OperationalJournal
from tools.smartsvg_controller_cycle_ingest import CycleObservation, ingest_cycle
from tools.smartsvg_controller_cycle_archive import export_cycle_history, restore_cycle_history
from tools.smartsvg_controller_cycle_sync import (
    CycleSnapshot, reconcile_cycle_archives, sync_cycle_archives,
)

NOW = datetime(2026, 11, 28, tzinfo=timezone.utc)
M, P, H = (c*40 for c in "abc")


class Store:
    def __init__(self, payload):
        self.current = CycleSnapshot(1, payload)
        self.writes = 0
        self.reads = 0

    def read(self):
        self.reads += 1
        return self.current

    def replace(self, version, payload):
        self.writes += 1
        if version != self.current.version:
            return False
        self.current = CycleSnapshot(version+1, payload)
        return True


class CycleSyncTests(unittest.TestCase):
    def archive(self, rows):
        j = OperationalJournal(":memory:", lambda: 100)
        try:
            for number, role, ordinal, run, source, outcome in rows:
                p = Proposal(number, H, "B" if role == "A" else "A", "REVIEW", (), ())
                plan = Plan(M, P, NOW, (p,), 1, True, ())
                r = reserve_next(plan, role, j, now=NOW)
                o = CycleObservation(r.context_key, routing_incident(plan, p),
                    role, run*64, ordinal, outcome, source*64)
                self.assertIsNotNone(ingest_cycle(j, plan, p, r, o))
                self.assertTrue(j.release("pr:"+str(number), r.context_key, role, r.fence))
            return export_cycle_history(j, P)
        finally:
            j.close()

    def sync(self, store, outgoing, **kwargs):
        return sync_cycle_archives(P, outgoing, read=kwargs.get("read", store.read),
             replace=kwargs.get("replace", store.replace),
             verify=kwargs.get("verify", lambda *args: True))

    def test_independent_roles_merge_without_replacing_history(self):
        a = self.archive([(195,"A",1,"1","a","NO_PROGRESS")])
        b = self.archive([(194,"B",1,"2","b","WAIT_CI")])
        store = Store(a)
        result = self.sync(store, b)
        self.assertEqual(result.status, "WRITE_VERIFIED")
        self.assertEqual(result.conflicts, ())
        self.assertEqual(store.writes, 1)
        j = OperationalJournal(":memory:", lambda: 100)
        self.addCleanup(j.close)
        self.assertEqual(restore_cycle_history(j, P, store.current.payload,
                         verify=lambda *args: True), "RESTORED_LOCAL_ADVISORY_ONLY")
        self.assertEqual(j.db.execute("SELECT COUNT(*) FROM cycle").fetchone()[0], 2)
        self.assertEqual(j.db.execute("SELECT COUNT(*) FROM work").fetchone()[0], 0)
        self.assertEqual(self.sync(store,b).status,"ALREADY_CURRENT")
        self.assertEqual(store.writes, 1)

    def test_conflicting_run_source_or_ordinal_isolates_only_incident_role(self):
        base = (195,"A",1,"1","a","NO_PROGRESS")
        a = self.archive([base])
        for changed in ((195,"A",2,"1","b","WAIT_CI"),
                        (195,"A",2,"2","a","WAIT_CI"),
                        (195,"A",1,"2","b","WAIT_CI")):
            with self.subTest(changed=changed):
                independent = (194,"B",1,"3","c","NO_PROGRESS")
                b = self.archive([changed, independent])
                merged, conflicts = reconcile_cycle_archives(P,b,a)
                self.assertEqual(len(conflicts),1)
                self.assertEqual((conflicts[0][0], conflicts[0][2]),(195,"A"))
                self.assertEqual(merged,self.archive([base,independent]))
                store = Store(a)
                result = self.sync(store,b)
                self.assertEqual(result.status,"WRITE_VERIFIED")
                self.assertEqual(result.conflicts,conflicts)
                self.assertEqual(store.current.payload,merged)

    def test_same_incident_compatible_union_and_deduplication(self):
        first = (195,"A",1,"1","a","NO_PROGRESS")
        second = (195,"A",2,"2","b","WAIT_CI")
        a = self.archive([first])
        b = self.archive([first,second])
        self.assertEqual(reconcile_cycle_archives(P,b,a),(b,()))
        self.assertEqual(reconcile_cycle_archives(P,a,b),(b,()))

    def test_version_conflict_never_retries(self):
        a = self.archive([])
        b = self.archive([(195,"A",1,"1","a","NO_PROGRESS")])
        store = Store(a)
        def verify(*args):
            store.current = CycleSnapshot(2,a)
            return True
        result = self.sync(store,b,verify=verify)
        self.assertEqual(result.status,"VERSION_CONFLICT")
        self.assertEqual(store.writes,1)
        self.assertEqual(store.current.payload,a)

    def test_uncertain_acknowledgment_is_reconciled_without_second_write(self):
        a = self.archive([])
        b = self.archive([(195,"A",1,"1","a","NO_PROGRESS")])
        store = Store(a)
        def uncertain(version,payload):
            store.replace(version,payload)
            raise OSError("private transport error")
        self.assertEqual(self.sync(store,b,replace=uncertain).status,"WRITE_VERIFIED")
        self.assertEqual(store.writes,1)
        store = Store(a)
        def unknown(version,payload):
            store.writes += 1
            raise OSError("private transport error")
        self.assertEqual(self.sync(store,b,replace=unknown).status,"WRITE_UNCONFIRMED")
        self.assertEqual(store.writes,1)

    def test_unverified_or_invalid_history_does_not_write(self):
        a = self.archive([])
        b = self.archive([(195,"A",1,"1","a","NO_PROGRESS")])
        store = Store(a)
        self.assertEqual(self.sync(store,b,verify=lambda *args: 1).status,"PROVENANCE_UNVERIFIED")
        self.assertEqual(self.sync(store,b+b" ").status,"SNAPSHOT_INVALID")
        store.current = CycleSnapshot(1,a+b" ")
        self.assertEqual(self.sync(store,b).status,"HISTORY_REJECTED")
        self.assertEqual(store.writes,0)

    def test_noop_detects_drift_during_verification(self):
        a = self.archive([(195,"A",1,"1","a","NO_PROGRESS")])
        store = Store(a)
        def verify(*args):
            store.current = CycleSnapshot(2,a)
            return True
        self.assertEqual(self.sync(store,a,verify=verify).status,"VERSION_CONFLICT")
        self.assertEqual(store.writes,0)
