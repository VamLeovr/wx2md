"""Optional Firecrawl paid provider switch."""

from __future__ import annotations

import os



def is_firecrawl_enabled() -> bool:
    return bool(os.getenv("FIRECRAWL_API_KEY"))
