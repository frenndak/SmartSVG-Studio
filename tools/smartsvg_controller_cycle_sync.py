"""Private conditional synchronization of R15.2 cycle archives.

The caller supplies a private versioned store and independent verification
of historical observations. No actual shared-store connector, reservation,
writer transfer, or authority is implemented here.
"""
from dataclasses import dataclass
from http.client import HTTPException

from .smartsvg_controller_cycle_archive import (
    MAX_ARCHIVE_BYTES, _canonical, _decode_archive, _sort_key,
)


@dataclass(frozen=True)
class CycleSnapshot:
    version: int | str
    payload: bytes


@dataclass(frozen=True)
class CycleSync:
    status: str
    conflicts: tuple = ()
    qualification: str = "LOCAL_ADVISORY_ONLY"


def _valid(snapshot):
    return (type(snapshot) is CycleSnapshot and type(snapshot.payload) is bytes
            and len(snapshot.payload) <= MAX_ARCHIVE_BYTES
            and ((type(snapshot.version) is int and 0 <= snapshot.version <= 2**63-1)
                 or (type(snapshot.version) is str and 0 < len(snapshot.version) <= 128)))


def _groups(records):
    groups = {}
    for record in records:
        _, p, o, _, _ = record
        groups.setdefault((p.number, o.incident_key, o.role), []).append(record)
    return groups


def _archive(policy, records):
    raw = _canonical({"version": 1, "policy": policy, "cycles": [
        [digest, evidence.decode("ascii")]
        for _, _, _, evidence, digest in sorted(records, key=_sort_key)]})
    _decode_archive(policy, raw)
    return raw


def reconcile_cycle_archives(policy, outgoing, incoming):
    """Union disjoint observations, preserving incoming on conflicting groups.

    Conflicts include different observations of one run, source or ordinal.
    A caller must retain both sources and quarantine the returned incident/role
    groups; the retained incoming history is not adjudicated truth.
    """
    local = _groups(_decode_archive(policy, outgoing))
    remote = _groups(_decode_archive(policy, incoming))
    conflicts = []
    merged = []
    for key in sorted(set(local) | set(remote)):
        before = remote.get(key, [])
        additions = local.get(key, [])
        by_run, by_source, by_ordinal = {}, {}, {}
        unique = {}
        conflict = False
        for record in (*before, *additions):
            _, _, o, raw, digest = record
            for index, identity in ((by_run, o.run_digest),
                                    (by_source, o.source_digest),
                                    (by_ordinal, o.ordinal)):
                if identity in index and index[identity] != (digest, raw):
                    conflict = True
                index[identity] = (digest, raw)
            unique[digest] = record
        if conflict:
            conflicts.append(key)
            merged.extend(before)
        else:
            merged.extend(unique.values())
    return _archive(policy, merged), tuple(conflicts)


def sync_cycle_archives(policy, outgoing, *, read, replace, verify):
    """Attempt at most one version-conditional write; reconcile uncertain ACK.

    replace(version, bytes) must actually enforce an atomic precondition.
    A definite False is a conflict, not a reason to retry. The verifier is
    external and must establish provenance for every record in both sources.
    Missing/corrupt input is not empty history. No raw bytes are returned.
    """
    if not all(callable(fn) for fn in (read, replace, verify)):
        raise ValueError("invalid archive store interface")
    try:
        local = _decode_archive(policy, outgoing)
    except ValueError:
        return CycleSync("SNAPSHOT_INVALID")
    try:
        current = read()
    except (OSError, HTTPException):
        return CycleSync("STORE_UNAVAILABLE")
    if not _valid(current):
        return CycleSync("STORE_UNAVAILABLE")
    try:
        remote = _decode_archive(policy, current.payload)
        proposed, conflicts = reconcile_cycle_archives(policy, outgoing, current.payload)
    except ValueError:
        return CycleSync("HISTORY_REJECTED")
    # Verify distinct records once, including conflicting records which are
    # not being promoted. Never hold a store transaction across verification.
    checked = set()
    for plan, p, o, _, digest in (*local, *remote):
        if digest in checked:
            continue
        try:
            accepted = verify(plan, p, o, digest)
        except (OSError, HTTPException, ValueError, RuntimeError, LookupError, TypeError):
            accepted = False
        if accepted is not True:
            return CycleSync("PROVENANCE_UNVERIFIED", conflicts)
        checked.add(digest)
    if proposed == current.payload:
        # Even a no-op needs readback after external verification.
        try:
            observed = read()
        except (OSError, HTTPException):
            return CycleSync("READBACK_UNAVAILABLE", conflicts)
        return CycleSync("ALREADY_CURRENT" if _valid(observed) and observed == current
                         else "VERSION_CONFLICT", conflicts)
    try:
        acknowledged = replace(current.version, proposed)
    except (OSError, HTTPException):
        acknowledged = None
    if acknowledged is False:
        return CycleSync("VERSION_CONFLICT", conflicts)
    try:
        observed = read()
    except (OSError, HTTPException):
        return CycleSync("WRITE_UNCONFIRMED", conflicts)
    if (_valid(observed) and observed.version != current.version
            and observed.payload == proposed):
        return CycleSync("WRITE_VERIFIED", conflicts)
    return CycleSync("WRITE_UNCONFIRMED", conflicts)
