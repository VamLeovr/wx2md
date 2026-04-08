"""URL classification utilities."""

from __future__ import annotations

from urllib.parse import urlparse


WECHAT_HOSTS = {"mp.weixin.qq.com", "weixin.qq.com"}
X_HOSTS = {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}
YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
}
HN_HOSTS = {"news.ycombinator.com"}



def classify_url(url: str) -> str:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if host in WECHAT_HOSTS:
        return "wechat_mp"
    if host in X_HOSTS:
        return "x"
    if host in YOUTUBE_HOSTS:
        return "youtube"
    if host in HN_HOSTS:
        return "hn"
    if parsed.scheme in {"http", "https"} and host:
        return "generic_web"
    return "unsupported"
