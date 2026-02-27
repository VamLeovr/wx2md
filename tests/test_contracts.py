from wx2md.errors import E_WECHAT_AUTH_REQUIRED
from wx2md.models import ClipResult


def test_error_code_constant():
    assert E_WECHAT_AUTH_REQUIRED == "E_WECHAT_AUTH_REQUIRED"


def test_result_contract_to_dict():
    result = ClipResult(ok=True, source_url="https://example.com")
    payload = result.to_dict()
    assert payload["ok"] is True
    assert payload["source_url"] == "https://example.com"
