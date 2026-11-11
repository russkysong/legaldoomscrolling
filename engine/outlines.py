"""Static-only outline access.

The upload / extraction / local-storage system has been removed.
Outlines are now read from the built-in `default_outlines/` directory.
"""

from __future__ import annotations

from default_outlines import available_areas, exists, find_path, load

__all__ = ["available_areas", "exists", "find_path", "load"]
