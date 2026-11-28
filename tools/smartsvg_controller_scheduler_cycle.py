"""R15.2 bridge from independently captured scheduler metadata to cycle import.

No network, scheduler invocation, free-text outcome inference or authority.
A connector-native observer must establish the actual task's association
with the exact candidate and independently verify the outcome and artifacts.
Keep scheduler snapshots and raw identifiers private.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json

from .smartsvg_controller_scheduler import inspect_scheduler
from .smartsvg_controller_review import TASKS, _time
from .smartsvg_controller_evidence import Work, dispatch
from .smartsvg_controller_orchestration import Plan, Proposal, _context, routing_incident
from .smartsvg_controller_cycle_ingest import CycleObservation, _validate_observation, _digest

_VALID_READBACK = ("NARRATIVE_ONLY", "RECEIPT_PRESENT_NOT_CORRELATED")


def _hash(values):
    return sha256(json.dumps(values, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True, allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class SchedulerCycleSubject:
    role: str
    run_digest: str
    ordinal: int
    source_digest: str
    context_key: str
    incident_key: str


@dataclass(frozen=True)
class VerifiedCycleAssessment:
    """External verification of a subject, not an automatically inferred verdict."""
    subject: SchedulerCycleSubject
    outcome: str
    verification_digest: str
    material_digest: str = ""


def scheduler_cycle_subject(snapshot, plan, proposal, *, role, now):
    """Produce a private, reduced identity for an observable completed cycle.

    A subject alone proves neither work nor association with the candidate.
    Reject missing, stale, ambiguous or incomplete readback. Hash identities
    separately from result prose so repeated prose in distinct cycles cannot
    accidentally collapse those cycles into one receipt.
    """
    if type(plan) is not Plan or type(proposal) is not Proposal or role not in TASKS:
        raise ValueError("invalid cycle subject input")
    if proposal not in plan.proposals:
        return None
    number, action = dispatch(role, (Work(proposal.number, proposal.writer,
                                          proposal.action),), plan.code_wip)
    if number != proposal.number or not action:
        return None
    report = inspect_scheduler(snapshot, now=now)[role]
    if report["status"] != "COMPLETED" or report["reason"] not in _VALID_READBACK:
        return None
    task = next(a for a in snapshot["automations"] if isinstance(a, dict)
                and a.get("id") == TASKS[role])
    run = task["run_details"]["last_run"]
    result = task["run_details"]["latest_result"]
    scheduled, start, end, created = (_time(v).astimezone(timezone.utc) for v in
        (run["scheduled_for"], run["started_at"], run["completed_at"], result["created_at"]))
    # One ordinal per scheduled occurrence; same-slot retries need explicit
    # reconciliation, not a fabricated new productive cycle.
    delta = scheduled - datetime(1970, 1, 1, tzinfo=timezone.utc)
    ordinal = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
    if not 1 <= ordinal <= 2**63-1:
        return None
    run_digest = _hash([1, role, TASKS[role], run["id"]])
    source = _hash([1, run_digest, scheduled.isoformat(), start.isoformat(),
                    end.isoformat(), created.isoformat(), report["result_digest"]])
    return SchedulerCycleSubject(role, run_digest, ordinal, source,
                                 _context(plan, proposal), routing_incident(plan, proposal))


def assessed_scheduler_cycle(snapshot, plan, proposal, assessment, *, role, now):
    """Convert independently assessed exact readback to the existing import contract.

    An assessment must come from a trusted external verifier, not from
    scheduler prose. No claim, journal mutation or qualification is performed.
    The normal import CAS and evidence checks remain mandatory.
    """
    if (type(assessment) is not VerifiedCycleAssessment
            or type(assessment.subject) is not SchedulerCycleSubject
            or not _digest(assessment.verification_digest)):
        raise ValueError("invalid independent cycle assessment")
    subject = scheduler_cycle_subject(snapshot, plan, proposal, role=role, now=now)
    if subject is None or subject != assessment.subject:
        return None
    observation = CycleObservation(
        subject.context_key, subject.incident_key, subject.role, subject.run_digest,
        subject.ordinal, assessment.outcome,
        _hash([1, subject.source_digest, assessment.verification_digest]),
        assessment.material_digest)
    return _validate_observation(observation)
