"""R15.2 local incident solution memory, with live compatibility readback.

A solution is a bounded technical strategy record, not a permission, script,
successful current execution or review. Callers must independently establish
past validation and current compatibility. No network or GitHub writes.
"""
from dataclasses import asdict, dataclass
from hashlib import sha256
from http.client import HTTPException
import json
import sqlite3

from .smartsvg_controller_objectives import Profile, _validate_profile, _matches, TOKEN, SHA, DIGEST

MAX_SOLUTIONS = 128
MAX_HISTORY = 32
MAX_RECORD = 8192
MAX_ATTEMPTS = 512
STRATEGIES = ("RETRY_READ_ALTERNATE", "INSPECT_INDEPENDENT", "REPAIR_AND_RETEST",
              "RECONCILE_STATE", "PREPARE_FIXTURE", "REQUEST_REVIEW_HANDOFF",
              "WAIT_FOR_CONDITION")


@dataclass(frozen=True)
class Solution:
    profile: Profile
    incident: str
    resource: str
    symptom: str
    diagnosis: str
    strategy: str
    compatibility: str
    validated_revision: str
    validation_digest: str
    prerequisites: tuple = ()
    contraindications: tuple = ()


@dataclass(frozen=True)
class ExhaustedAttempt:
    """Externally verified exhaustion, not a transient wait or a mere trial.

    Context is an exact observed fingerprint, separate from compatibility.
    The observer must establish the actual attempt and its outcome.
    """
    profile: Profile
    incident: str
    resource: str
    compatibility: str
    context: str
    role: str
    strategy: str
    evidence: str


def _attempt_identity(attempt):
    if type(attempt) is not ExhaustedAttempt:
        raise ValueError("invalid exhausted attempt")
    scope = _scope(attempt.profile)
    if (not all(_matches(DIGEST, v) for v in
                (attempt.incident, attempt.compatibility, attempt.context, attempt.evidence))
            or not _matches(TOKEN, attempt.resource)
            or attempt.role not in ("A", "B") or attempt.strategy not in STRATEGIES):
        raise ValueError("invalid exhausted attempt fields")
    raw = _canonical({"version": 1, **asdict(attempt)})
    if len(raw) > MAX_RECORD:
        raise ValueError("attempt too large")
    return scope, sha256(raw).hexdigest(), raw


@dataclass(frozen=True)
class SolutionHint:
    strategy: str
    solution_digest: str
    validated_revision: str
    qualification: str = "REVALIDATE_ADVISORY_ONLY"
    merge_authorized: bool = False
    agent_work_executed: bool = False


@dataclass(frozen=True)
class SolutionAlternatives:
    hints: tuple
    skipped_attempted: int = 0
    rejected_records: int = 0
    status: str = "OBSERVED"
    qualification: str = "REVALIDATE_ADVISORY_ONLY"


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode()


def _scope(profile):
    _validate_profile(profile)
    return sha256(_canonical(asdict(profile))).hexdigest()


def _flags(values):
    return (type(values) is tuple and len(values) <= 32
            and all(_matches(TOKEN, value) for value in values)
            and len(values) == len(set(values)) and values == tuple(sorted(values)))


def _encode(solution):
    if type(solution) is not Solution:
        raise ValueError("invalid solution")
    _validate_profile(solution.profile)
    if (not _matches(DIGEST, solution.incident)
            or not all(_matches(TOKEN, v) for v in
                       (solution.resource, solution.symptom, solution.diagnosis))
            or solution.strategy not in STRATEGIES
            or not _matches(DIGEST, solution.compatibility)
            or not _matches(SHA, solution.validated_revision)
            or not _matches(DIGEST, solution.validation_digest)
            or not _flags(solution.prerequisites) or not _flags(solution.contraindications)
            or set(solution.prerequisites) & set(solution.contraindications)):
        raise ValueError("invalid solution fields")
    raw = _canonical({"version": 1, **asdict(solution)})
    if len(raw) > MAX_RECORD:
        raise ValueError("solution too large")
    return raw, sha256(raw).hexdigest()


def _decode(raw, digest):
    if (type(raw) is not bytes or len(raw) > MAX_RECORD
            or not _matches(DIGEST, digest) or sha256(raw).hexdigest() != digest):
        raise ValueError("solution integrity failure")
    try:
        v = json.loads(raw)
        if type(v) is not dict or type(v.get("version")) is not int or v.pop("version") != 1:
            raise ValueError("invalid solution version")
        v["profile"] = Profile(**v["profile"])
        v["prerequisites"] = tuple(v["prerequisites"])
        v["contraindications"] = tuple(v["contraindications"])
        solution = Solution(**v)
        if _encode(solution) != (raw, digest):
            raise ValueError("noncanonical solution")
        return solution
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("invalid solution bytes") from exc


class SolutionMemory:
    """Immutable, bounded local records; no overwrite or automatic promotion."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None, timeout=5)
        self.db.execute("PRAGMA busy_timeout=5000")
        self.db.execute("""CREATE TABLE IF NOT EXISTS solution_v1(
            scope TEXT NOT NULL, incident TEXT NOT NULL, resource TEXT NOT NULL,
            compatibility TEXT NOT NULL, digest TEXT PRIMARY KEY,
            validation TEXT NOT NULL, raw BLOB NOT NULL,
            UNIQUE(scope, validation))""")
        self.db.execute("""CREATE INDEX IF NOT EXISTS solution_scope_v1
            ON solution_v1(scope, incident, resource, compatibility)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS exhausted_attempt_v1(
            scope TEXT NOT NULL, incident TEXT NOT NULL, resource TEXT NOT NULL,
            compatibility TEXT NOT NULL, context TEXT NOT NULL, role TEXT NOT NULL,
            strategy TEXT NOT NULL, evidence TEXT NOT NULL, digest TEXT NOT NULL,
            raw BLOB NOT NULL,
            PRIMARY KEY(scope,incident,resource,compatibility,context,role,strategy),
            UNIQUE(scope,evidence))""")

    def close(self):
        self.db.close()

    def store(self, solution):
        """Store one independently validated historical solution idempotently.

        The digest's syntax is not evidence provenance. The observer must
        actually validate the method and result before calling this API.
        """
        raw, digest = _encode(solution)
        scope = _scope(solution.profile)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            existing = self.db.execute(
                "SELECT scope,incident,resource,compatibility,validation,raw FROM solution_v1 "
                "WHERE digest=?", (digest,)).fetchone()
            value = (scope, solution.incident, solution.resource, solution.compatibility,
                     solution.validation_digest, raw)
            if existing is not None:
                if existing != value:
                    raise ValueError("solution index mismatch")
            else:
                # A validation receipt cannot be relabeled as another method.
                if self.db.execute("SELECT 1 FROM solution_v1 WHERE scope=? AND validation=?",
                                   (scope, solution.validation_digest)).fetchone():
                    raise ValueError("validation already bound")
                total = self.db.execute("SELECT COUNT(*) FROM solution_v1 WHERE scope=?",
                                        (scope,)).fetchone()[0]
                history = self.db.execute(
                    "SELECT COUNT(*) FROM solution_v1 WHERE scope=? AND incident=? AND resource=?",
                    (scope, solution.incident, solution.resource)).fetchone()[0]
                if total >= MAX_SOLUTIONS or history >= MAX_HISTORY:
                    raise ValueError("solution inventory full; reviewed archival required")
                self.db.execute("INSERT INTO solution_v1 VALUES(?,?,?,?,?,?,?)",
                                (scope, solution.incident, solution.resource, solution.compatibility,
                                 digest, solution.validation_digest, raw))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        return digest

    def record_exhaustion(self, attempt):
        """Append independently established exhaustion once, never overwrite.

        False means a conflicting prior observation or a reused receipt.
        Transient failure/wait must not be submitted as exhaustion.
        """
        scope, digest, raw = _attempt_identity(attempt)
        key = (scope, attempt.incident, attempt.resource, attempt.compatibility,
               attempt.context, attempt.role, attempt.strategy)
        value = (attempt.evidence, digest, raw)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old = self.db.execute(
                "SELECT evidence,digest,raw FROM exhausted_attempt_v1 WHERE scope=? "
                "AND incident=? AND resource=? AND compatibility=? AND context=? "
                "AND role=? AND strategy=?", key).fetchone()
            if old is not None:
                result = old == value
            elif self.db.execute("SELECT 1 FROM exhausted_attempt_v1 WHERE scope=? AND evidence=?",
                                 (scope, attempt.evidence)).fetchone():
                result = False
            else:
                count = self.db.execute("SELECT COUNT(*) FROM exhausted_attempt_v1 WHERE scope=?",
                                        (scope,)).fetchone()[0]
                if count >= MAX_ATTEMPTS:
                    raise ValueError("attempt inventory full; reviewed archival required")
                self.db.execute("INSERT INTO exhausted_attempt_v1 VALUES(?,?,?,?,?,?,?,?,?,?)",
                                (*key, *value))
                result = True
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        return result

    def remembered_alternatives(self, profile, incident, resource, compatibility, *,
                                context, role, known_present=(), known_absent=(), verify):
        """Use durable exact-context exhaustion without sharing role authority.

        Invalid attempt history is not equivalent to no failed attempts.
        Return no memory advice in that case; callers may work independently.
        No writes, no retry, and no scheduler or permission proof.
        """
        scope = _scope(profile)
        if (not all(_matches(DIGEST, v) for v in (incident, compatibility, context))
                or not _matches(TOKEN, resource) or role not in ("A", "B")
                or not _flags(known_present) or not _flags(known_absent)
                or set(known_present) & set(known_absent) or not callable(verify)):
            raise ValueError("invalid attempt context")
        try:
            rows = self.db.execute(
                "SELECT strategy,evidence,digest,raw FROM exhausted_attempt_v1 WHERE scope=? "
                "AND incident=? AND resource=? AND compatibility=? AND context=? AND role=? "
                "ORDER BY strategy LIMIT ?",
                (scope, incident, resource, compatibility, context, role, len(STRATEGIES)+1)
            ).fetchall()
        except sqlite3.Error:
            return SolutionAlternatives((), status="ATTEMPT_MEMORY_UNAVAILABLE")
        if len(rows) > len(STRATEGIES):
            return SolutionAlternatives((), status="ATTEMPT_HISTORY_INVALID")
        attempted = []
        for strategy, evidence, digest, raw in rows:
            try:
                observed = ExhaustedAttempt(profile, incident, resource, compatibility,
                                           context, role, strategy, evidence)
                if _attempt_identity(observed) != (scope, digest, raw):
                    raise ValueError("attempt integrity mismatch")
            except (ValueError, TypeError):
                return SolutionAlternatives((), status="ATTEMPT_HISTORY_INVALID")
            attempted.append(strategy)
        return self.alternatives(profile, incident, resource, compatibility,
                                 known_present=known_present, known_absent=known_absent,
                                 attempted=tuple(attempted), verify=verify)

    def hints(self, profile, incident, resource, compatibility, *, known_present=(),
              known_absent=(), verify):
        """Offer only compatible solutions with freshly confirmed conditions.

        The verifier must re-read a trusted current context, validate the
        historical receipt's applicability and return literal True. Unknown
        conditions, unavailable verification and conflicting observations
        cannot promote a historical solution. Multiple hints are alternatives,
        not an instruction to execute any of them.
        """
        return self._alternatives(profile, incident, resource, compatibility,
                                  known_present=known_present, known_absent=known_absent,
                                  verify=verify, attempted=(), isolate=False).hints

    def alternatives(self, profile, incident, resource, compatibility, *,
                     known_present=(), known_absent=(), attempted=(), verify):
        """Offer untried compatible strategies; isolate individual bad records.

        attempted is a caller-observed list of strategies already exhausted
        in this exact incident/context, not a permanent blacklist. A new
        context requires new observations. A corrupt record is never reused;
        a corrupt or unavailable inventory produces no advice. No writes.
        """
        if (not _flags(attempted) or any(v not in STRATEGIES for v in attempted)):
            raise ValueError("invalid attempted strategies")
        return self._alternatives(profile, incident, resource, compatibility,
                                  known_present=known_present, known_absent=known_absent,
                                  verify=verify, attempted=attempted, isolate=True)

    def _alternatives(self, profile, incident, resource, compatibility, *,
                      known_present, known_absent, verify, attempted, isolate):
        scope = _scope(profile)
        if (not _matches(DIGEST, incident) or not _matches(TOKEN, resource)
                or not _matches(DIGEST, compatibility) or not _flags(known_present)
                or not _flags(known_absent) or set(known_present) & set(known_absent)
                or not callable(verify)):
            raise ValueError("invalid current incident context")
        try:
            rows = self.db.execute(
                "SELECT digest,validation,raw FROM solution_v1 WHERE scope=? AND incident=? "
                "AND resource=? AND compatibility=? ORDER BY digest LIMIT ?",
                (scope, incident, resource, compatibility, MAX_HISTORY+1)).fetchall()
        except sqlite3.Error:
            if not isolate:
                raise
            return SolutionAlternatives((), status="MEMORY_UNAVAILABLE")
        if len(rows) > MAX_HISTORY:
            if not isolate:
                raise ValueError("solution history exceeds bound")
            return SolutionAlternatives((), status="INVENTORY_INVALID")
        result = []
        rejected = skipped = 0
        for digest, validation, raw in rows:
            try:
                solution = _decode(raw, digest)
                if ((solution.profile, solution.incident, solution.resource,
                     solution.compatibility, solution.validation_digest) !=
                        (profile, incident, resource, compatibility, validation)):
                    raise ValueError("solution index context mismatch")
            except (ValueError, RecursionError):
                if not isolate:
                    raise
                rejected += 1
                continue
            if solution.strategy in attempted:
                skipped += 1
                continue
            if (not set(solution.prerequisites) <= set(known_present)
                    or not set(solution.contraindications) <= set(known_absent)):
                continue
            try:
                applicable = verify(solution)
            except (OSError, HTTPException, ValueError, RuntimeError, LookupError, TypeError):
                # Optional knowledge is not allowed to suppress independent work.
                continue
            if applicable is True:
                result.append(SolutionHint(solution.strategy, digest, solution.validated_revision))
        return SolutionAlternatives(tuple(result), skipped, rejected)
