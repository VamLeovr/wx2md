from wx2md.planner import build_extraction_plan, normalize_capture


def test_normalize_capture_supports_legacy_mode():
    assert normalize_capture(mode="enhanced") == "interactive"
    assert normalize_capture(mode="auto") == "auto"


def test_plan_uses_baoyu_fetch_for_generic_pages():
    plan = build_extraction_plan("https://example.com/article")
    assert plan.primary_engine == "baoyu_fetch"
    assert "generic_local" in plan.fallback_engines


def test_plan_uses_wechat_basic_first_in_auto_mode():
    plan = build_extraction_plan("https://mp.weixin.qq.com/s/abc", mode="auto")
    assert plan.primary_engine == "wechat_basic"
    assert plan.fallback_engines[0] == "web_access"
