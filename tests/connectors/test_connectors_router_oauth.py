"""Regression tests for the connectors-router OAuth flow (issue #512).

def test_microsoft_todo_is_registered_with_its_own_oauth_provider():
    from openjarvis.connectors.oauth import get_provider_for_connector

    provider = get_provider_for_connector("microsoft_todo")
    assert provider is not None
    assert provider.name == "microsoft"
    assert "Tasks.Read" in provider.scopes
    assert "offline_access" in provider.scopes
