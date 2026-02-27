"""URL classification utilities."""

from __future__ import annotations

from urllib.parse import urlparse


WECHAT_HOSTS = {"mp.weixin.qq.com", "weixin.qq.com"}



def classify_url(url: str) -> str:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if host in WECHAT_HOSTS:
        return "wechat_mp"
    if parsed.scheme in {"http", "https"} and host:
        return "generic_web"
    return "unsupported"
