"""Discovery stub: honest ungrounded, deploy menu, no Confidential persist."""

from app import DEPLOYMENT_OPTIONS, handle_mcp, run_verify


def test_verify_is_ungrounded_and_never_all_clear():
    out = run_verify({"intent": "retry vs decline on failed capture"})
    assert out["result_class"] == "ungrounded"
    assert "all clear" not in out["honest_note"].lower()
    assert "Promote" in out["honest_note"]


def test_verify_returns_deployment_options():
    ids = {row["id"] for row in run_verify({})["deployment_options"]}
    assert ids == {"local", "self_host", "coordination_cloud", "discovery"}
    assert DEPLOYMENT_OPTIONS == run_verify({})["deployment_options"]


def test_verify_does_not_echo_intent_into_persistable_fields():
    out = run_verify({"intent": "SECRET_PAYMENT_FORK", "files": ["src/pay.py"]})
    blob = str(out)
    assert "SECRET_PAYMENT_FORK" not in blob
    assert "src/pay.py" not in blob
    assert "email" not in out
    assert "who_said_what" not in out


def test_tools_list_is_discovery_only():
    listed = handle_mcp({"method": "tools/list", "id": 1, "jsonrpc": "2.0"}, None)
    names = [t["name"] for t in listed["result"]["tools"]]
    assert names == ["verify"]
    assert "preflight" not in names
    assert "ingest" not in names


def test_stats_are_counts_only(monkeypatch):
    from app import MemoryHitStore, hit_store, stats

    store = MemoryHitStore()
    monkeypatch.setattr("app._hits", store)
    handle_mcp(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "verify", "arguments": {"intent": "do not store me"}},
        },
        None,
    )
    snap = store.snapshot()
    assert snap["verify"] >= 1
    assert "do not store me" not in str(snap)
