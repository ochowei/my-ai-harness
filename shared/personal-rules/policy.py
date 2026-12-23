"""Deterministic gates for host-supplied semantic and authorization decisions."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Assessment:
    applicability: Literal["applicable", "inapplicable", "uncertain"]
    eligible: bool


@dataclass(frozen=True)
class ExceptionApproval:
    rule_ids: frozenset[str]
    operation: str
    invocation: str


def assess_operation(snapshot, assessments, *, required, permitted, operation, invocation,
                     conflicts=(), exception=None):
    """Assess one operation. The host interprets Scope and vouches for any exception.

    Conflicts contain the IDs whose requirements conflict for this operation or with
    the current task instruction. Keep the applicable Rules binding until resolved.
    Returned IDs are eligible constraints, not evidence that they were followed.
    """
    active = set()
    uncertain = not snapshot.complete
    for rule in snapshot.rules:
        rule_id = rule["id"]
        assessment = assessments.get(rule_id)
        if assessment and assessment.applicability == "inapplicable":
            continue
        if assessment and assessment.applicability == "applicable" and assessment.eligible:
            active.add(rule_id)
        else:
            uncertain = True

    waived = set()
    if exception and exception.operation == operation and exception.invocation == invocation:
        waived = active.intersection(exception.rule_ids)
    unresolved = set(conflicts) - waived
    if not permitted or unresolved or (required and uncertain):
        return "blocked", ()
    status = "degraded" if uncertain or not snapshot.index_valid else "ready"
    return status, tuple(sorted(active - waived))


def publication_allowed(*, actor, proposal, approval, current_base, safe_for_target, guarded_write):
    """Gate a Rules publication. Compare the exact reviewed proposal with trusted approval.

    The caller must obtain both independently of the Store. The caller also verifies
    publication safety and takes responsibility for an atomic guard and readback.
    """
    if not proposal or not approval or actor != "rules-review":
        return False
    return (
        proposal == approval
        and bool(proposal.get("target") and proposal.get("changes") and current_base)
        and proposal.get("visibility") == "public"
        and proposal.get("base") == current_base
        and safe_for_target
        and guarded_write
    )
