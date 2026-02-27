"""Optional Jina paid provider switch."""

from __future__ import annotations

import os



def is_jina_enabled() -> bool:
    return bool(os.getenv("JINA_API_KEY"))
