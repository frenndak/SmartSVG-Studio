from contextlib import closing
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from tools.smartsvg_controller_cycle_archive import export_cycle_history, restore_cycle_history
from tools.smartsvg_controller_cycle_ingest import CycleObservation, ingest_cycle
from tools.smartsvg_controller_cycle_store import PrivateCycleStore
from tools.smartsvg_controller_cycle_sync import sync_cycle_archives
from tools.smartsvg_controller_orchestration import Plan, Proposal, reserve_next, routing_incident
from tools.smartsvg_controller_storage import OperationalJournal

NOW = datetime(2026, 11, 29, tzinfo=timezone.utc)
M, P, H, Q = (c*40 for c in "abcd")


class PrivateCycleStoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "cycles.sqlite"
        self.store = PrivateCycleStore(self.path, P)

    def archive(self, n, role="A"):
        j = OperationalJournal(":memory:", lambda: 100)
        try:
            p = Proposal(195+n, H, "B" if role == "A" else "A", "REVIEW", (), ())
            plan = Plan(M, P, NOW, (p,), 1, True, ())
            r = reserve_next(plan, role, j, now=NOW)
            o = CycleObservation(r.context_key, routing_incident(plan,p), role,
                                 str(n)*64, 1, "NO_PROGRESS", str(n+3)*64)
            self.assertIsNotNone(ingest_cycle(j,plan,p,r,o))
            return export_cycle_history(j,P)
        finally:
            j.close()

    def sync(self, payload, store=None):
        store = store or self.store
        return sync_cycle_archives(P,payload,read=store.read,replace=store.replace,
                                   verify=lambda *args: True)

    def test_explicit_initialization_reopen_and_real_sync(self):
        empty = self.store.initialize()
        self.assertEqual(empty.version,0)
        a, b = self.archive(1), self.archive(2,"B")
        self.assertEqual(self.sync(a).status,"WRITE_VERIFIED")
        peer = PrivateCycleStore(self.path,P)
        self.assertEqual(peer.read().payload,a)
        self.assertEqual(self.sync(b,peer).status,"WRITE_VERIFIED")
        merged = self.store.read()
        self.assertEqual(merged.version,2)
        self.assertEqual(self.sync(a).status,"ALREADY_CURRENT")
        j = OperationalJournal(":memory:",lambda:100)
        self.addCleanup(j.close)
        self.assertEqual(restore_cycle_history(j,P,merged.payload,verify=lambda *a:True),
                         "RESTORED_LOCAL_ADVISORY_ONLY")
        self.assertEqual(j.db.execute("SELECT COUNT(*) FROM cycle").fetchone()[0],2)
        self.assertEqual(j.db.execute("SELECT COUNT(*) FROM work").fetchone()[0],0)

    def test_missing_store_is_not_initialized_implicitly(self):
        with self.assertRaises(OSError):
            self.store.read()
        self.assertEqual(self.sync(self.archive(1)).status,"STORE_UNAVAILABLE")
        self.assertFalse(self.path.exists())
        first = self.store.initialize()
        with self.assertRaises(FileExistsError):
            self.store.initialize()
        self.assertEqual(self.store.read(),first)

    def test_two_connections_competing_at_same_version_have_one_winner(self):
        self.store.initialize()
        a, b = self.archive(1), self.archive(2,"B")
        barrier = threading.Barrier(2,timeout=10)
        def attempt(payload):
            peer = PrivateCycleStore(self.path,P)
            barrier.wait()
            return peer.replace(0,payload)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(attempt,payload) for payload in (a,b)]
            results = [f.result(timeout=15) for f in futures]
        self.assertEqual(sorted(results),[False,True])
        observed = self.store.read()
        self.assertEqual(observed.version,1)
        self.assertIn(observed.payload,(a,b))
        self.assertEqual(self.sync(b if observed.payload==a else a).status,"WRITE_VERIFIED")
        self.assertEqual(self.store.read().version,2)

    def test_separate_process_reads_persisted_version(self):
        self.store.initialize()
        a = self.archive(1)
        self.assertTrue(self.store.replace(0,a))
        result = subprocess.run([sys.executable,"-c",
            "import sys; from tools.smartsvg_controller_cycle_store import PrivateCycleStore; "
            "s=PrivateCycleStore(sys.argv[1],sys.argv[2]).read(); "
            "print(s.version); print(s.payload.hex())",str(self.path),P],
            capture_output=True,text=True,timeout=30,check=True)
        self.assertEqual(result.stdout.splitlines(),["1",a.hex()])

    def test_cannot_replace_existing_history_with_empty_or_disjoint_archive(self):
        empty = self.store.initialize().payload
        a,b = self.archive(1),self.archive(2)
        self.assertTrue(self.store.replace(0,a))
        self.assertFalse(self.store.replace(1,empty))
        self.assertFalse(self.store.replace(1,b))
        self.assertEqual(self.store.read().payload,a)

    def test_corruption_and_wrong_policy_fail_closed(self):
        self.store.initialize()
        with self.assertRaises(OSError):
            PrivateCycleStore(self.path,Q).read()
        # sqlite3.Connection.__exit__ commits or rolls back, but does not close.
        # Close explicitly before Windows temporary-directory cleanup.
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE cycle_archive_v1 SET digest='wrong'")
        with self.assertRaises(OSError):
            self.store.read()
        self.assertEqual(self.sync(self.archive(1)).status,"STORE_UNAVAILABLE")

    @unittest.skipUnless(os.name=="posix","POSIX permission check")
    def test_rejects_nonprivate_directory_or_file(self):
        os.chmod(self.directory.name,0o755)
        try:
            with self.assertRaises(OSError):
                PrivateCycleStore(self.path,P)
        finally:
            os.chmod(self.directory.name,0o700)
        self.store.initialize()
        os.chmod(self.path,0o644)
        try:
            with self.assertRaises(OSError):
                self.store.read()
        finally:
            os.chmod(self.path,0o600)
