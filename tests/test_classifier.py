from wx2md.classifier import classify_url


def test_classify_wechat():
    assert classify_url("https://mp.weixin.qq.com/s/abc") == "wechat_mp"


def test_classify_generic():
    assert classify_url("https://example.com/post") == "generic_web"


def test_classify_unsupported():
    assert classify_url("not-a-url") == "unsupported"
