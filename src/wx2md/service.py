"""Top-level clipping service that produces final vault output."""

from __future__ import annotations

from pathlib import Path

from wx2md.classifier import classify_url
from wx2md.markdown_normalizer import normalize_markdown
from wx2md.models import ClipResult, ExtractedContent
from wx2md.router import route_extract
from wx2md.vault_writer import timestamped_slug, write_markdown


DEFAULT_OUT_DIR = "/Users/vamlevord/Documents/Base/Inbox"



def clip_url(
    url: str,
    mode: str = "auto",
    out_dir: str = DEFAULT_OUT_DIR,
    profile_dir: str | None = None,
    bootstrap_session: bool = False,
) -> dict:
    extracted = route_extract(
        url,
        mode=mode,
        profile_dir=profile_dir,
        bootstrap_session=bootstrap_session,
    )

    if isinstance(extracted, ClipResult):
        return extracted.to_dict()

    assert isinstance(extracted, ExtractedContent)

    slug = timestamped_slug(extracted.title)
    markdown = normalize_markdown(
        title=extracted.title,
        content=extracted.markdown,
        source_url=url,
        provider=extracted.provider,
        mode=mode,
    )
    output_path = write_markdown(out_dir, slug, markdown)

    source_type = classify_url(url)
    result = ClipResult(
        ok=True,
        source_url=url,
        type=source_type if source_type != "unsupported" else "generic_web",
        mode=mode,
        provider_used=extracted.provider,
        output_path=str(output_path),
        assets_path=extracted.assets_path,
        warnings=extracted.warnings,
    )
    return result.to_dict()
