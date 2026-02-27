# WeChat Enhanced Mode Operation

If a WeChat URL fails in `--mode auto`, use enhanced mode:

```bash
python -m wx2md clip-url "https://mp.weixin.qq.com/s/xxxx" --mode enhanced --bootstrap-session
```

1. The command opens a browser profile for one-time login/session bootstrap.
2. Complete required auth in browser.
3. Return to terminal and press Enter.
4. Re-run without `--bootstrap-session` for normal enhanced extraction.

Playwright setup (one-time):

```bash
pip install playwright
playwright install chromium
```
