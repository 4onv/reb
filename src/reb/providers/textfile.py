"""Read text files whose encoding is not declared.

Excel on a Turkish or Arabic Windows saves CSV in cp1254 or cp1256, not UTF-8. The two
cannot be told apart byte by byte, but they can by shape: Turkish letters outside ASCII sit
inside words with ASCII letters (müşteri), Arabic words have none. When that does not
settle it, REB asks instead of storing garbage."""

from __future__ import annotations

import codecs
import re
from dataclasses import dataclass
from pathlib import Path

from ..domain.errors import RebError

_WORD = re.compile(rb"[A-Za-z\x80-\xff]+")
_HIGH = re.compile(rb"[\x80-\xff]")
_BOMS = [(codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16")]


@dataclass
class TextFile:
    text: str
    encoding: str
    guessed: bool = False

    @property
    def limitations(self) -> list[str]:
        if not self.guessed:
            return []
        return [f"The file does not say its text encoding; it was read as {self.encoding}. "
                "If letters look wrong, ingest it in a new workspace with --encoding."]


def _guess(data: bytes) -> str | None:
    """cp1254 or cp1256, or None when the bytes fit neither clearly."""
    latin = arabic = 0
    for word in _WORD.findall(data):
        high = len(_HIGH.findall(word))
        if high and high < len(word):
            latin += 1
        elif high >= 3:
            arabic += 1
    if latin == arabic == 0:
        high_bytes = b" ".join(_HIGH.findall(data))
        same = high_bytes.decode("cp1254", "replace") == high_bytes.decode("cp1256", "replace")
        return "cp1254" if same else None
    if max(latin, arabic) < 9 * min(latin, arabic):
        return None
    return "cp1254" if latin > arabic else "cp1256"


def decode(data: bytes, encoding: str | None = None, *, name: str = "The file") -> TextFile:
    if encoding:
        try:
            return TextFile(data.decode(encoding), codecs.lookup(encoding).name)
        except LookupError:
            raise RebError("unknown_encoding", f"'{encoding}' is not an encoding Python knows. "
                           "Common ones: utf-8, cp1254 (Turkish), cp1256 (Arabic).") from None
        except UnicodeDecodeError:
            raise RebError("wrong_encoding", f"{name} is not valid {encoding}. Try another --encoding.") from None
    for bom, bom_encoding in _BOMS:
        if data.startswith(bom):
            try:
                return TextFile(data.decode(bom_encoding), bom_encoding)
            except UnicodeDecodeError:
                break
    try:
        return TextFile(data.decode("utf-8"), "utf-8")
    except UnicodeDecodeError:
        pass
    guess = None if b"\x00" in data else _guess(data)
    if guess:
        try:
            return TextFile(data.decode(guess), guess, guessed=True)
        except UnicodeDecodeError:
            pass
    raise RebError(
        "encoding_ambiguous",
        f"{name} is not UTF-8 text, and REB cannot tell which encoding it uses. Say it with --encoding "
        "(MCP: encoding): usually cp1254 for Turkish, cp1256 for Arabic. If it is not a text file, convert it first.",
    )


def read(path: Path, encoding: str | None = None) -> TextFile:
    return decode(path.read_bytes(), encoding, name=path.name)
