"""Concrete private cycle archive store on a caller-provisioned local volume.

SQLite serializes independent processes on one host with a supported local
filesystem. This is NOT a network filesystem or cross-host lock. The caller
must provision a private directory (including appropriate Windows ACLs),
keep it outside public repositories, and independently verify provenance.
Opening a missing or corrupt database must never silently create empty history.
"""
from contextlib import closing, contextmanager
from hashlib import sha256
import os
from pathlib import Path
import sqlite3
import stat

from .smartsvg_controller_cycle_archive import _canonical, _decode_archive, _policy
from .smartsvg_controller_cycle_sync import CycleSnapshot, reconcile_cycle_archives


class PrivateCycleStore:
    def __init__(self, path, policy):
        _policy(policy)
        path = Path(path)
        parent = path.parent.resolve(strict=True)
        if not parent.is_dir():
            raise OSError("private store directory required")
        if os.name == "posix" and parent.stat().st_mode & 0o077:
            raise OSError("private store directory permissions required")
        self.path = parent / path.name
        self.policy = policy

    def _check_file(self):
        info = self.path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise OSError("regular private store file required")
        if os.name == "posix" and info.st_mode & 0o077:
            raise OSError("private store file permissions required")

    @contextmanager
    def _connect(self):
        self._check_file()
        try:
            with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw",
                                         uri=True, isolation_level=None,
                                         timeout=5)) as db:
                db.execute("PRAGMA busy_timeout=5000")
                db.execute("PRAGMA synchronous=FULL")
                yield db
        except sqlite3.Error:
            raise OSError("private cycle store unavailable or write unconfirmed") from None

    def initialize(self):
        """Explicit one-time creation; never reset an existing store.

        A failed initialization may leave an incomplete file requiring
        inspection. Do not retry by deleting or replacing that file.
        """
        fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        os.close(fd)
        payload = _canonical({"version": 1, "policy": self.policy, "cycles": []})
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("""CREATE TABLE cycle_archive_v1(
                    id INTEGER PRIMARY KEY CHECK(id=1),
                    policy TEXT NOT NULL, version INTEGER NOT NULL,
                    payload BLOB NOT NULL, digest TEXT NOT NULL)""")
                db.execute("INSERT INTO cycle_archive_v1 VALUES(1,?,?,?,?)",
                           (self.policy, 0, payload, sha256(payload).hexdigest()))
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise
        return self.read()

    def _read(self, db):
        rows = db.execute("SELECT id,policy,version,payload,digest FROM cycle_archive_v1 "
                          "LIMIT 2").fetchall()
        if len(rows) != 1:
            raise OSError("private cycle store missing or ambiguous")
        row_id, policy, version, payload, digest = rows[0]
        if (row_id != 1 or policy != self.policy
                or type(version) is not int or not 0 <= version <= 2**63-1
                or type(payload) is not bytes or sha256(payload).hexdigest() != digest):
            raise OSError("private cycle store integrity mismatch")
        try:
            _decode_archive(self.policy, payload)
        except ValueError:
            raise OSError("private cycle archive invalid") from None
        return CycleSnapshot(version, payload)

    def read(self):
        with self._connect() as db:
            return self._read(db)

    def replace(self, version, payload):
        """Atomic compare-and-swap with monotonic, non-destructive history.

        No provenance inference: sync_cycle_archives must verify every record
        before calling this method. A stale version is a definite False.
        Storage failure is an uncertain result, reconciled by readback.
        """
        if type(version) is not int or not 0 <= version < 2**63-1:
            raise ValueError("invalid expected store version")
        _decode_archive(self.policy, payload)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                current = self._read(db)
                if current.version != version:
                    db.execute("ROLLBACK")
                    return False
                merged, conflicts = reconcile_cycle_archives(
                    self.policy, payload, current.payload)
                if conflicts or merged != payload:
                    db.execute("ROLLBACK")
                    return False
                result = db.execute(
                    "UPDATE cycle_archive_v1 SET version=?,payload=?,digest=? "
                    "WHERE id=1 AND policy=? AND version=?",
                    (version+1, payload, sha256(payload).hexdigest(), self.policy, version))
                if result.rowcount != 1:
                    db.execute("ROLLBACK")
                    return False
                db.execute("COMMIT")
                return True
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise
