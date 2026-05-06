"""Top-level clipping service that produces final vault output."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from wx2md.classifier import classify_url
from wx2md.config import AppConfig, resolve_config
from wx2md.errors import E_CONFIG_INVALID, E_EXTRACTION_EMPTY, E_OUTPUT_PATH_REQUIRED, E_OUTPUT_WRITE_FAILED
from wx2md.history import ClipHistoryEntry, append_history_entry, find_latest_history_entry, normalize_history_url
from wx2md.markdown_normalizer import normalize_markdown
from wx2md.models import ClipResult, ExtractedContent
from wx2md.planner import normalize_capture
from wx2md.router import route_extract
from wx2md.vault_writer import timestamped_slug, write_markdown


def _can_reuse_history(
    entry: ClipHistoryEntry,
    save: str,
    out_dir: str | None,
    capture: str,
    adapter: str,
    bootstrap_session: bool,
) -> bool:
    if bootstrap_session or capture == "interactive":
        return False
    if save == "path":
        return False
    if adapter != "auto" and entry.adapter not in {adapter, "auto"}:
        return False
    output_path = Path(entry.output_path).expanduser()
    if not output_path.exists():
        return False
    if save == "inbox" and out_dir:
        try:
            output_path.relative_to(Path(out_dir).expanduser())
        except ValueError:
            return False
    return True


def _payload_from_history(
    entry: ClipHistoryEntry,
    url: str,
    mode: str,
    capture: str,
    adapter: str,
    response_format: str,
    download_media: str,
) -> dict:
    result = ClipResult(
        ok=True,
        source_url=url,
        type=entry.type or classify_url(url),
        mode=mode,
        capture=capture,
        adapter=adapter,
        provider_used=entry.provider_used,
        engine_used=entry.engine_used,
        browser_backend=entry.browser_backend,
        output_path=entry.output_path,
        assets_path=entry.assets_path,
        dedup_hit=True,
        warnings=[f"Reused existing clip from history: {entry.output_path}"],
    )
    payload = result.to_dict()
    if response_format == "markdown":
        payload["markdown"] = Path(entry.output_path).expanduser().read_text(encoding="utf-8")
    if download_media != "never":
        payload.setdefault("warnings", []).append(
            "download_media is accepted by the orchestration layer but media localization is not implemented yet; remote URLs are kept as-is"
        )
    payload["download_media"] = download_media
    payload["response_format"] = response_format
    return payload


def _record_successful_clip(
    config: AppConfig,
    url: str,
    title: str,
    result: ClipResult,
) -> None:
    if not result.output_path:
        return
    try:
        append_history_entry(
            config.history_path,
            ClipHistoryEntry(
                source_url=url,
                normalized_url=normalize_history_url(url),
                output_path=result.output_path,
                clipped_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                title=title,
                type=result.type,
                mode=result.mode,
                capture=result.capture,
                adapter=result.adapter,
                provider_used=result.provider_used,
                engine_used=result.engine_used,
                browser_backend=result.browser_backend,
                assets_path=result.assets_path,
            ),
        )
    except OSError:
        # History should improve local ergonomics, not break clipping.
        return


def clip_url(
    url: str,
    mode: str = "auto",
    capture: str | None = None,
    adapter: str = "auto",
    save: str | None = None,
    out_dir: str | None = None,
    response_format: str | None = None,
    download_media: str | None = None,
    browser_backend: str | None = None,
    profile_dir: str | None = None,
    bootstrap_session: bool = False,
    config: AppConfig | None = None,
) -> dict:
    try:
        if config is None:
            effective_config = resolve_config(
                cli_overrides={
                    "browser_backend": browser_backend,
                    "download_media": download_media,
                    "profile_dir": profile_dir,
                }
            )
        else:
            effective_config = replace(
                config,
                browser_backend=browser_backend or config.browser_backend,
                download_media=download_media or config.download_media,
                profile_dir=profile_dir or config.profile_dir,
            )
    except Exception as exc:
        return ClipResult(
            ok=False,
            source_url=url,
            type=classify_url(url),
            mode=mode,
            capture=normalize_capture(mode=mode, capture=capture),
            adapter=adapter,
            error_code=E_CONFIG_INVALID,
            error_message=f"Invalid clip-url configuration: {exc}",
            next_action="Run `clip-url config show` and fix ~/.config/clip-url/config.toml or conflicting env vars",
        ).to_dict()

    effective_save = save or effective_config.default_save
    effective_response_format = response_format or effective_config.default_format
    effective_download_media = download_media or effective_config.download_media
    effective_browser_backend = browser_backend or effective_config.browser_backend
    effective_profile_dir = profile_dir or effective_config.profile_dir
    effective_out_dir = effective_config.output_dir if effective_save == "inbox" else out_dir

    if effective_save == "path" and not out_dir:
        payload = ClipResult(
            ok=False,
            source_url=url,
            type=classify_url(url),
            mode=mode,
            capture=normalize_capture(mode=mode, capture=capture),
            adapter=adapter,
            error_code=E_OUTPUT_PATH_REQUIRED,
            error_message="save=path requires an explicit output directory via --out",
            next_action=f"Retry with: clip-url '{url}' --save path --out /absolute/output/dir",
        ).to_dict()
        payload["download_media"] = effective_download_media
        payload["response_format"] = effective_response_format
        return payload

    effective_capture = normalize_capture(mode=mode, capture=capture)
    reusable = find_latest_history_entry(effective_config.history_path, url)
    if reusable and _can_reuse_history(
        reusable,
        save=effective_save,
        out_dir=effective_out_dir,
        capture=effective_capture,
        adapter=adapter,
        bootstrap_session=bootstrap_session,
    ):
        return _payload_from_history(
            reusable,
            url=url,
            mode=mode,
            capture=effective_capture,
            adapter=adapter,
            response_format=effective_response_format,
            download_media=effective_download_media,
        )

    extracted = route_extract(
        url,
        mode=mode,
        capture=effective_capture,
        adapter=adapter,
        browser_backend=effective_browser_backend,
        web_access_url=effective_config.web_access_url,
        profile_dir=effective_profile_dir,
        baoyu_fetch_cmd=effective_config.baoyu_fetch_cmd,
        baoyu_fetch_timeout_secs=effective_config.baoyu_fetch_timeout_secs,
        interactive_timeout_secs=effective_config.interactive_timeout_secs,
        bootstrap_session=bootstrap_session,
        save=effective_save,
    )

    if isinstance(extracted, ClipResult):
        payload = extracted.to_dict()
        if effective_download_media != "never":
            payload.setdefault("warnings", []).append(
                "download_media is accepted by the orchestration layer but media localization is not implemented yet; remote URLs are kept as-is"
            )
        payload["download_media"] = effective_download_media
        payload["response_format"] = effective_response_format
        return payload

    assert isinstance(extracted, ExtractedContent)
    if not extracted.markdown.strip():
        payload = ClipResult(
            ok=False,
            source_url=url,
            type=classify_url(url),
            mode=mode,
            capture=effective_capture,
            adapter=adapter,
            provider_used=extracted.provider,
            engine_used=extracted.engine,
            browser_backend=extracted.browser_backend,
            interaction_required=extracted.interaction_required,
            warnings=extracted.warnings,
            error_code=E_EXTRACTION_EMPTY,
            error_message="Extraction returned empty markdown content",
            next_action="Retry with --capture interactive or a different adapter",
        ).to_dict()
        payload["download_media"] = effective_download_media
        payload["response_format"] = effective_response_format
        return payload

    slug = timestamped_slug(extracted.title)
    markdown = normalize_markdown(
        title=extracted.title,
        content=extracted.markdown,
        source_url=url,
        provider=extracted.provider,
        mode=effective_capture,
    )
    output_path = None
    if effective_save != "none":
        try:
            output_path = write_markdown(effective_out_dir, slug, markdown)
        except OSError as exc:
            payload = ClipResult(
                ok=False,
                source_url=url,
                type=classify_url(url),
                mode=mode,
                capture=effective_capture,
                adapter=adapter,
                provider_used=extracted.provider,
                engine_used=extracted.engine,
                browser_backend=extracted.browser_backend,
                interaction_required=extracted.interaction_required,
                warnings=extracted.warnings,
                error_code=E_OUTPUT_WRITE_FAILED,
                error_message=f"Failed to write markdown output: {exc}",
                next_action="Check output directory permissions or retry with --save none",
            ).to_dict()
            payload["download_media"] = effective_download_media
            payload["response_format"] = effective_response_format
            return payload

    result = ClipResult(
        ok=True,
        source_url=url,
        type=classify_url(url),
        mode=mode,
        capture=effective_capture,
        adapter=adapter,
        provider_used=extracted.provider,
        engine_used=extracted.engine,
        browser_backend=extracted.browser_backend,
        interaction_required=extracted.interaction_required,
        output_path=str(output_path) if output_path else None,
        assets_path=extracted.assets_path,
        warnings=extracted.warnings,
    )
    _record_successful_clip(effective_config, url, extracted.title, result)
    payload = result.to_dict()
    if payload["type"] == "unsupported":
        payload["type"] = "generic_web"
    if effective_response_format == "markdown":
        payload["markdown"] = markdown
    if effective_download_media != "never":
        payload.setdefault("warnings", []).append(
            "download_media is accepted by the orchestration layer but media localization is not implemented yet; remote URLs are kept as-is"
        )
    payload["download_media"] = effective_download_media
    payload["response_format"] = effective_response_format
    return payload
