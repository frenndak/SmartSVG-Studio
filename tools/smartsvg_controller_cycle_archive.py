"""Private, bounded R15.2 cycle history transfer, not a distributed lock.

Only complete imported cycles are transferable. Restore into a clean local
journal after independent provenance verification. No leases, raw scheduler
data, arbitrary evidence or live authority are exported or restored.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json

from .smartsvg_controller_cycle_ingest import (
    CycleObservation, _validate_observation, _cycle_evidence, read_imported_cycle,
)
from .smartsvg_controller_orchestration import Plan, Proposal, _context, routing_incident
from .smartsvg_controller_evidence import Work, dispatch
from .smartsvg_controller_storage import OperationalJournal, SHA, KEY

MAX_CYCLES = 512
MAX_ARCHIVE_BYTES = 1024 * 1024
TABLES = ("cycle", "incident_cycle_v1", "cycle_import_v1")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode()


def _policy(policy):
    if not isinstance(policy, str) or SHA.fullmatch(policy) is None:
        raise ValueError("invalid archive policy")


def _record(policy, digest, raw):
    if (not isinstance(digest, str) or KEY.fullmatch(digest) is None
            or type(raw) is not bytes or sha256(raw).hexdigest() != digest):
        raise ValueError("invalid archive evidence identity")
    try:
        number, head, main, pinned, kind, source, payload = json.loads(raw)
        if (type(number) is not int or not 1 <= number <= 2**63-1
                or any(not isinstance(v, str) or SHA.fullmatch(v) is None
                       for v in (head, main, pinned)) or pinned != policy
                or kind != "CYCLE_OUTCOME" or source != "external-cycle-observer"
                or type(payload) is not dict):
            raise ValueError("invalid archive evidence context")
        proposal = Proposal(number, head, payload["writer"], payload["action"], (), ())
        plan = Plan(main, pinned, datetime(1970, 1, 1, tzinfo=timezone.utc),
                    (proposal,), 1, False, ())
        o = _validate_observation(CycleObservation(
            payload["context_key"], payload["incident_key"], payload["role"],
            payload["run_digest"], payload["ordinal"], payload["outcome"],
            payload["source_digest"], payload["material_digest"]))
        context, incident = _context(plan, proposal), routing_incident(plan, proposal)
        chosen, action = dispatch(o.role, (Work(number, proposal.writer,
                                                 proposal.action),), plan.code_wip)
        if (chosen != number or not action or (context, incident) !=
                (o.context_key, o.incident_key)
                or _cycle_evidence(plan, proposal, o, context, incident,
                                   o.role, number) != (raw, digest)):
            raise ValueError("archive evidence does not match cycle contract")
        return plan, proposal, o, raw, digest
    except (KeyError, TypeError, AttributeError, RecursionError) as exc:
        raise ValueError("invalid archive evidence") from exc


def _sort_key(record):
    _, p, o, _, _ = record
    return p.number, o.incident_key, o.role, o.ordinal, o.run_digest


def _decode_archive(policy, archive):
    _policy(policy)
    if type(archive) is not bytes or len(archive) > MAX_ARCHIVE_BYTES:
        raise ValueError("invalid archive size")
    try:
        doc = json.loads(archive)
        if (type(doc) is not dict or set(doc) != {"version", "policy", "cycles"}
                or type(doc["version"]) is not int or doc["version"] != 1
                or doc["policy"] != policy or type(doc["cycles"]) is not list
                or len(doc["cycles"]) > MAX_CYCLES or _canonical(doc) != archive):
            raise ValueError("invalid archive envelope")
        records = []
        for row in doc["cycles"]:
            if (type(row) is not list or len(row) != 2 or type(row[1]) is not str):
                raise ValueError("invalid archive row")
            records.append(_record(policy, row[0], row[1].encode("ascii")))
        if records != sorted(records, key=_sort_key):
            raise ValueError("archive order mismatch")
        seen_run, seen_source, seen_ordinal, seen_exact = set(), set(), set(), set()
        for _, p, o, _, _ in records:
            stable = (p.number, o.incident_key, o.role)
            exact = (p.number, o.context_key, o.role)
            for seen, key in ((seen_run, (*stable, o.run_digest)),
                              (seen_source, (*stable, o.source_digest)),
                              (seen_ordinal, (*stable, o.ordinal)),
                              (seen_exact, (*exact, o.run_digest))):
                if key in seen:
                    raise ValueError("duplicate cycle archive identity")
                seen.add(key)
        return tuple(records)
    except (KeyError, TypeError, AttributeError, RecursionError, UnicodeError) as exc:
        raise ValueError("invalid cycle archive") from exc


def export_cycle_history(journal, policy):
    """Export a consistent, complete imported history for one exact policy.

    Mixed legacy/unlinked rows, other policies, or corrupt records are
    rejected rather than silently discarded. No live reservation is copied.
    """
    if not isinstance(journal, OperationalJournal):
        raise ValueError("invalid archive journal")
    _policy(policy)
    with journal.transaction():
        rows = journal.db.execute(
            "SELECT digest,raw FROM evidence WHERE kind='CYCLE_OUTCOME' "
            "ORDER BY digest LIMIT ?", (MAX_CYCLES+1,)).fetchall()
        if len(rows) > MAX_CYCLES or any(
                journal.db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
                != len(rows) for table in TABLES):
            raise ValueError("incomplete or overbound cycle history")
        records = [_record(policy, digest, raw) for digest, raw in rows]
        for plan, p, o, raw, digest in records:
            result = read_imported_cycle(journal, plan, p, o)
            if result.status != "MATCHED" or result.evidence_digest != digest:
                raise ValueError("inconsistent cycle history")
        archive = _canonical({"version": 1, "policy": policy, "cycles": [
            [digest, raw.decode("ascii")]
            for _, _, _, raw, digest in sorted(records, key=_sort_key)]})
        _decode_archive(policy, archive)
        return archive


def restore_cycle_history(journal, policy, archive, *, verify):
    """Restore historical advisory observations into an empty local journal.

    verify receives the reduced, exact observation and must independently
    establish its provenance; a digest or the archive itself is not proof.
    All verification precedes the atomic write. Never overwrite or restore
    active leases, and never adopt a partial existing history.
    """
    if not isinstance(journal, OperationalJournal) or not callable(verify):
        raise ValueError("invalid archive restoration")
    records = _decode_archive(policy, archive)
    for plan, p, o, _, digest in records:
        if verify(plan, p, o, digest) is not True:
            return "PROVENANCE_UNVERIFIED"
    with journal.transaction():
        if any(journal.db.execute("SELECT 1 FROM " + table + " LIMIT 1").fetchone()
               for table in (*TABLES, "work", "evidence")):
            return "DESTINATION_NOT_EMPTY"
        for plan, p, o, raw, digest in records:
            item = "pr:" + str(p.number)
            receipt = o.material_digest if o.outcome == "PROGRESS" else o.source_digest
            journal.db.execute("INSERT INTO cycle VALUES(?,?,?,?,?,?,?)",
                (item, o.context_key, o.role, o.run_digest, o.ordinal, o.outcome, receipt))
            journal.db.execute("INSERT INTO incident_cycle_v1 VALUES(?,?,?,?,?,?,?,?)",
                (item, o.incident_key, o.role, o.context_key, o.run_digest,
                 o.ordinal, o.outcome, receipt))
            journal.db.execute("INSERT INTO cycle_import_v1 VALUES(?,?,?,?,?,?,?)",
                (item, o.incident_key, o.role, o.run_digest, o.context_key,
                 o.source_digest, digest))
            journal.db.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?)",
                (digest, p.number, p.head, plan.main, policy, "CYCLE_OUTCOME", raw))
            if read_imported_cycle(journal, plan, p, o).status != "MATCHED":
                raise ValueError("archive restoration readback mismatch")
    return "RESTORED_LOCAL_ADVISORY_ONLY"
