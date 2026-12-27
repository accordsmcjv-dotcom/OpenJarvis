from agent_security import authorize_channel_sender, authorize_tool, normalize_tool_policy

def test_policy_denies_by_default_and_honors_approval():
    assert authorize_tool({}, "open_android_app")["status"] == "denied"
    p=normalize_tool_policy({"default":"deny","allowed_tools":["open_android_app"],"approval_required_tools":["open_android_app"]})
    assert authorize_tool(p,"open_android_app")["status"] == "pending_approval"
    assert authorize_tool(p,"open_android_app",True)["allowed"]

def test_policy_rejects_allow_default_and_wildcard():
    for p in ({"default":"allow","allowed_tools":["x"]},{"default":"deny","allowed_tools":["*"]}):
        try: normalize_tool_policy(p)
        except ValueError: pass
        else: raise AssertionError("unsafe policy accepted")

def test_telegram_sender_requires_exact_chat_and_allowlist():
    c={"enabled":True,"chat_id":"123","allowed_user_ids":["456"]}
    assert authorize_channel_sender(c,"123","456")
    assert not authorize_channel_sender(c,"123","789")
    assert not authorize_channel_sender(c,"999","456")
