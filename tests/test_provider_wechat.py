from wx2md.providers.wechat_basic import analyze_wechat_basic_result


def test_wechat_basic_raises_recoverable_error_on_empty_content():
    result = analyze_wechat_basic_result(url="https://mp.weixin.qq.com/s/abc", title="", markdown="")
    assert result["ok"] is False
    assert result["error_code"] in {"E_WECHAT_AUTH_REQUIRED", "E_EXTRACTION_EMPTY"}


def test_wechat_basic_rejects_script_heavy_noise_page():
    noisy_markdown = """
    try{document.getElementsByTagName('html').item(0).style.webkitTextSizeAdjust='100%'}catch(e){}
    window.logs = { pagetime: {} };
    var WX_BJ_REPORT = window.WX_BJ_REPORT || {};
    _.BadJs = { onError: function(e) { console.error(e); } };
    """.strip()

    result = analyze_wechat_basic_result(
        url="https://mp.weixin.qq.com/s/abc123",
        title="Untitled",
        markdown=noisy_markdown,
    )
    assert result["ok"] is False
    assert result["error_code"] == "E_WECHAT_AUTH_REQUIRED"
