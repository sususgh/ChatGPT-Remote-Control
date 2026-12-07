"""Fail-closed authorization primitives for local computer actions.

This module deliberately does not execute OS operations. It decides whether a
requested operation may proceed; the Windows agent must call it immediately
before every action.
"""

from dataclasses import dataclass
from enum import StrEnum


class Capability(StrEnum):
    OBSERVE = "observe"
    INTERACT = "interact"
    DEVELOPER = "developer"
    ADMINISTRATOR = "administrator"


class Risk(StrEnum):
    NORMAL = "normal"
    ELEVATED = "elevated"
    DESTRUCTIVE = "destructive"
    EXTERNAL_TRANSFER = "external_transfer"


class Decision(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_CONFIRMATION = "require_confirmation"


@dataclass(frozen=True)
class ActionRequest:
    """A typed request presented to the local policy engine."""

    capability: Capability
    risk: Risk = Risk.NORMAL
    session_approved: bool = False
    confirmation_granted: bool = False
    administrator_consent: bool = False


@dataclass(frozen=True)
class PolicyResult:
    decision: Decision
    reason: str


def authorize_action(
    request: ActionRequest,
    granted_capabilities: frozenset[Capability],
) -> PolicyResult:
    """Authorize one action; deny by default and require explicit consent.

    A session must be approved and the required capability must be granted.
    Elevated actions need administrator consent. Destructive and external
    transfer actions always need a separate per-action confirmation.
    """
    if not request.session_approved:
        return PolicyResult(Decision.DENY, "No approved control session.")

    if request.capability not in granted_capabilities:
        return PolicyResult(Decision.DENY, "Required capability was not granted.")

    if request.risk is Risk.ELEVATED and not request.administrator_consent:
        return PolicyResult(
            Decision.REQUIRE_CONFIRMATION,
            "This action requires explicit Windows administrator consent.",
        )

    if (
        request.risk in (Risk.DESTRUCTIVE, Risk.EXTERNAL_TRANSFER)
        and not request.confirmation_granted
    ):
        return PolicyResult(
            Decision.REQUIRE_CONFIRMATION,
            "This high-risk action requires separate per-action confirmation.",
        )

    return PolicyResult(Decision.ALLOW, "Approved by the local policy engine.")
