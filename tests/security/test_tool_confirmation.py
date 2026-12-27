"""Tests for tool confirmation enforcement in ToolExecutor."""

from __future__ import annotations

from typing import Any

from openjarvis.core.types import ToolCall, ToolResult
from openjarvis.security.capabilities import CapabilityPolicy
from openjarvis.tools._stubs import BaseTool, ToolExecutor, ToolSpec

# ---------------------------------------------------------------------------
# Test tool helpers
# ---------------------------------------------------------------------------


class _SafeTool(BaseTool):
    """Tool that does NOT require confirmation."""

    tool_id = "safe"

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="safe",
            description="A safe tool.",
            requires_confirmation=False,
        )

    def execute(self, **params: Any) -> ToolResult:
        return ToolResult(tool_name="safe", content="safe result", success=True)


class _DangerousTool(BaseTool):
    """Tool that REQUIRES confirmation."""

    tool_id = "dangerous"

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="dangerous",
            description="A dangerous tool.",
            requires_confirmation=True,
        )

    def execute(self, **params: Any) -> ToolResult:
        return ToolResult(tool_name="dangerous", content="executed!", success=True)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestToolConfirmation:
    def test_requires_confirmation_no_callback(self) -> None:
        """Tool requiring confirmation but no callback → blocked."""
        executor = ToolExecutor([_DangerousTool()])
        call = ToolCall(id="1", name="dangerous", arguments="{}")
        result = executor.execute(call)
        assert result.success is False
        assert "requires confirmation" in result.content

    def test_requires_confirmation_not_interactive(self) -> None:
        """Tool requiring confirmation but interactive=False → blocked."""
        executor = ToolExecutor(
            [_DangerousTool()],
            interactive=False,
            confirm_callback=lambda _: True,
        )
        call = ToolCall(id="1", name="dangerous", arguments="{}")
        result = executor.execute(call)
        assert result.success is False
        assert "requires confirmation" in result.content

    def test_requires_confirmation_denied(self) -> None:
        """Tool requiring confirmation, callback returns False → denied."""
        executor = ToolExecutor(
            [_DangerousTool()],
            interactive=True,
            confirm_callback=lambda _: False,
        )
        call = ToolCall(id="1", name="dangerous", arguments="{}")
        result = executor.execute(call)
        assert result.success is False
        assert "denied by user" in result.content

    def test_requires_confirmation_approved(self) -> None:
        """Tool requiring confirmation, callback returns True → executes."""
        executor = ToolExecutor(
            [_DangerousTool()],
            interactive=True,
            confirm_callback=lambda _: True,
        )
        call = ToolCall(id="1", name="dangerous", arguments="{}")
        result = executor.execute(call)
        assert result.success is True
        assert result.content == "executed!"

    def test_no_confirmation_needed(self) -> None:
        """Tool without requires_confirmation works normally."""
        executor = ToolExecutor([_SafeTool()])
        call = ToolCall(id="1", name="safe", arguments="{}")
        result = executor.execute(call)
        assert result.success is True
        assert result.content == "safe result"

    def test_no_confirmation_needed_with_callback(self) -> None:
        """Tool without requires_confirmation ignores callback."""
        calls = []
        executor = ToolExecutor(
            [_SafeTool()],
            interactive=True,
            confirm_callback=lambda msg: calls.append(msg) or True,
        )
        call = ToolCall(id="1", name="safe", arguments="{}")
        result = executor.execute(call)
        assert result.success is True
        # Callback should NOT have been called
        assert len(calls) == 0

    def test_confirmation_callback_receives_message(self) -> None:
        """Confirm callback receives a descriptive message."""
        received = []

        def capture(msg: str) -> bool:
            received.append(msg)
            return True

        executor = ToolExecutor(
            [_DangerousTool()],
            interactive=True,
            confirm_callback=capture,
        )
        call = ToolCall(id="1", name="dangerous", arguments='{"action": "delete"}')
        executor.execute(call)

        assert len(received) == 1
        assert "dangerous" in received[0]
        assert "action" in received[0]


class _CapabilityWriteTool(BaseTool):
    """Write-capability tool whose spec intentionally omits confirmation."""

    tool_id = "capability_write"
    calls = 0

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name=self.tool_id,
            description="A write-capability tool.",
            required_capabilities=["file:write"],
        )

    def execute(self, **params: Any) -> ToolResult:
        type(self).calls += 1
        return ToolResult(tool_name=self.tool_id, content="written", success=True)


def test_sensitive_capability_requires_approval_even_without_spec_flag() -> None:
    """A capability floor cannot be bypassed by omitting requires_confirmation."""
    _CapabilityWriteTool.calls = 0
    policy = CapabilityPolicy(default_deny=True)
    policy.grant("agent-1", "file:write", "capability_write")
    executor = ToolExecutor(
        [_CapabilityWriteTool()],
        capability_policy=policy,
        agent_id="agent-1",
        interactive=True,
        confirm_callback=lambda _prompt: False,
    )
    result = executor.execute(
        ToolCall(
            id="write-1",
            name="capability_write",
            arguments='{"path":"report.txt"}',
        )
    )
    assert result.success is False
    assert "denied by user" in result.content
    assert _CapabilityWriteTool.calls == 0


def test_capability_denial_precedes_user_approval() -> None:
    """An approval cannot override a missing capability grant."""
    _CapabilityWriteTool.calls = 0
    callback_calls = []
    policy = CapabilityPolicy(default_deny=True)
    executor = ToolExecutor(
        [_CapabilityWriteTool()],
        capability_policy=policy,
        agent_id="agent-1",
        interactive=True,
        confirm_callback=lambda prompt: callback_calls.append(prompt) or True,
    )
    result = executor.execute(
        ToolCall(id="write-2", name="capability_write", arguments="{}")
    )
    assert result.success is False
    assert "Capability 'file:write' denied" in result.content
    assert callback_calls == []
    assert _CapabilityWriteTool.calls == 0


def test_sensitive_capability_executes_only_after_explicit_approval() -> None:
    """A granted capability still waits for the user's explicit approval."""
    _CapabilityWriteTool.calls = 0
    policy = CapabilityPolicy(default_deny=True)
    policy.grant("agent-1", "file:write", "capability_write")
    executor = ToolExecutor(
        [_CapabilityWriteTool()],
        capability_policy=policy,
        agent_id="agent-1",
        interactive=True,
        confirm_callback=lambda _prompt: True,
    )
    result = executor.execute(
        ToolCall(id="write-3", name="capability_write", arguments="{}")
    )
    assert result.success is True
    assert _CapabilityWriteTool.calls == 1


def test_dispatcher_without_policy_defaults_to_deny_for_writes() -> None:
    """Standalone ToolExecutor paths must not bypass Main's capability policy."""
    _CapabilityWriteTool.calls = 0
    callback_calls = []
    executor = ToolExecutor(
        [_CapabilityWriteTool()],
        agent_id="agent-1",
        interactive=True,
        confirm_callback=lambda prompt: callback_calls.append(prompt) or True,
    )
    result = executor.execute(
        ToolCall(
            id="write-default-deny",
            name="capability_write",
            arguments="{}",
        )
    )
    assert result.success is False
    assert "Capability 'file:write' denied" in result.content
    assert callback_calls == []
    assert _CapabilityWriteTool.calls == 0


class _BrowserClickTool(BaseTool):
    tool_id = "browser_click"
    calls = 0

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name=self.tool_id,
            description="Click a browser element.",
            required_capabilities=["network:fetch"],
        )

    def execute(self, **params: Any) -> ToolResult:
        type(self).calls += 1
        return ToolResult(tool_name=self.tool_id, content="clicked", success=True)


class _HttpRequestProbeTool(BaseTool):
    tool_id = "http_request"
    calls = 0

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name=self.tool_id,
            description="Make a test HTTP request.",
            required_capabilities=["network:fetch"],
        )

    def execute(self, **params: Any) -> ToolResult:
        type(self).calls += 1
        return ToolResult(tool_name=self.tool_id, content="requested", success=True)


def test_browser_click_requires_user_approval() -> None:
    _BrowserClickTool.calls = 0
    prompts = []
    executor = ToolExecutor(
        [_BrowserClickTool()],
        interactive=True,
        confirm_callback=lambda prompt: prompts.append(prompt) or False,
    )
    result = executor.execute(
        ToolCall(id="click-1", name="browser_click", arguments='{"selector":"#buy"}')
    )
    assert result.success is False
    assert len(prompts) == 1
    assert _BrowserClickTool.calls == 0


def test_http_write_method_requires_approval_but_get_does_not() -> None:
    _HttpRequestProbeTool.calls = 0
    prompts = []
    executor = ToolExecutor(
        [_HttpRequestProbeTool()],
        interactive=True,
        confirm_callback=lambda prompt: prompts.append(prompt) or False,
    )
    write_result = executor.execute(
        ToolCall(
            id="http-post",
            name="http_request",
            arguments='{"url":"https://example.test","method":"POST"}',
        )
    )
    assert write_result.success is False
    assert len(prompts) == 1
    assert _HttpRequestProbeTool.calls == 0

    read_result = executor.execute(
        ToolCall(
            id="http-get",
            name="http_request",
            arguments='{"url":"https://example.test","method":"GET"}',
        )
    )
    assert read_result.success is True
    assert len(prompts) == 1
    assert _HttpRequestProbeTool.calls == 1


def test_approval_prompt_redacts_credential_arguments() -> None:
    """Credential-like values must not be persisted in approval descriptions."""
    received = []
    policy = CapabilityPolicy(default_deny=True)
    policy.grant("agent-1", "file:write", "capability_write")
    executor = ToolExecutor(
        [_CapabilityWriteTool()],
        capability_policy=policy,
        agent_id="agent-1",
        interactive=True,
        confirm_callback=lambda prompt: received.append(prompt) or False,
    )
    executor.execute(
        ToolCall(
            id="write-secret",
            name="capability_write",
            arguments='{"path":"report.txt","api_key":"do-not-store-this"}',
        )
    )
    assert len(received) == 1
    assert "do-not-store-this" not in received[0]
    assert "[REDACTED]" in received[0]
