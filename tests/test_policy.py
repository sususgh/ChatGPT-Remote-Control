from chatgpt_remote_control.policy import (
    ActionRequest,
    Capability,
    Decision,
    Risk,
    authorize_action,
)


def test_unapproved_session_is_denied() -> None:
    result = authorize_action(
        ActionRequest(Capability.OBSERVE, session_approved=False),
        frozenset({Capability.OBSERVE}),
    )
    assert result.decision is Decision.DENY


def test_missing_capability_is_denied() -> None:
    result = authorize_action(
        ActionRequest(Capability.INTERACT, session_approved=True),
        frozenset({Capability.OBSERVE}),
    )
    assert result.decision is Decision.DENY


def test_normal_action_is_allowed_when_granted() -> None:
    result = authorize_action(
        ActionRequest(Capability.INTERACT, session_approved=True),
        frozenset({Capability.INTERACT}),
    )
    assert result.decision is Decision.ALLOW


def test_elevated_action_requires_admin_consent() -> None:
    result = authorize_action(
        ActionRequest(
            Capability.ADMINISTRATOR,
            risk=Risk.ELEVATED,
            session_approved=True,
        ),
        frozenset({Capability.ADMINISTRATOR}),
    )
    assert result.decision is Decision.REQUIRE_CONFIRMATION


def test_destructive_action_requires_per_action_confirmation() -> None:
    result = authorize_action(
        ActionRequest(
            Capability.DEVELOPER,
            risk=Risk.DESTRUCTIVE,
            session_approved=True,
        ),
        frozenset({Capability.DEVELOPER}),
    )
    assert result.decision is Decision.REQUIRE_CONFIRMATION


def test_confirmed_destructive_action_is_allowed() -> None:
    result = authorize_action(
        ActionRequest(
            Capability.DEVELOPER,
            risk=Risk.DESTRUCTIVE,
            session_approved=True,
            confirmation_granted=True,
        ),
        frozenset({Capability.DEVELOPER}),
    )
    assert result.decision is Decision.ALLOW


def test_external_transfer_requires_per_action_confirmation() -> None:
    result = authorize_action(
        ActionRequest(
            Capability.DEVELOPER,
            risk=Risk.EXTERNAL_TRANSFER,
            session_approved=True,
        ),
        frozenset({Capability.DEVELOPER}),
    )
    assert result.decision is Decision.REQUIRE_CONFIRMATION
