"""Size limits for formats that are zip archives: a file of a few kilobytes can expand to
gigabytes, or claim a table of billions of empty cells."""

from __future__ import annotations

import zipfile
from pathlib import Path

from ..domain.errors import RebError

MAX_EXPANDED_BYTES = 100_000_000
MAX_CELLS = 5_000_000


def check_archive(path: Path, what: str) -> None:
    """Refuse a DOCX/XLSX that expands beyond the limit. zipfile never returns more bytes
    than the size declared in the archive, so checking the declared sizes is enough."""
    try:
        with zipfile.ZipFile(path) as zf:
            size = sum(info.file_size for info in zf.infolist())
    except zipfile.BadZipFile:
        raise RebError("unreadable_file", f"{path.name} is not a readable {what}.") from None
    if size > MAX_EXPANDED_BYTES:
        raise RebError(
            "file_too_large",
            f"{path.name} expands to {size / 1e6:,.0f} MB; the limit is {MAX_EXPANDED_BYTES / 1e6:,.0f} MB. "
            "Export the part you need as CSV or text.",
        )
