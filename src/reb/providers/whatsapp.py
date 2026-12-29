"""WhatsApp chat exports (iOS and Android; Arabic / Turkish / English locales;
24h and 12h clocks, including Arabic ص/م).

In many small businesses the real order book is a WhatsApp group. Message
timestamps are system records; what a message *says* is testimony.
Sender names are pseudonymized before the text is stored. If the format is not
recognized, the text is NOT stored, because sender names could not be removed.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ..timeparse import infer_dayfirst, parse_timestamp
from . import Extraction, FactDraft, textfile

_INVISIBLE = re.compile(r"[‎‏‪-‮﻿]")
_TS = r"\d{1,4}[./-]\d{1,2}[./-]\d{1,4}[,،]?\s\d{1,2}:\d{2}(?::\d{2})?(?:[\s ]?(?:[AaPp]\.?\s?[Mm]\.?|ص|م))?"
_IOS = re.compile(r"^\[(?P<ts>[^\]]+)\]\s*(?P<sender>[^:]{1,80}):\s(?P<body>.*)$")
_ANDROID = re.compile(rf"^(?P<ts>{_TS})\s[-–]\s(?P<sender>[^:]{{1,80}}):\s(?P<body>.*)$")


@dataclass
class Message:
    line: int
    timestamp: datetime
    sender: str
    body: str


def _matches(text: str) -> list[tuple[int, re.Match[str] | None, str]]:
    out: list[tuple[int, re.Match[str] | None, str]] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = _INVISIBLE.sub("", raw).strip()
        if line:
            out.append((number, _IOS.match(line) or _ANDROID.match(line), line))
    return out


# "2026-10-16 09:15 - ERROR: disk full" is a program's log, not a message.
_LOG_LEVEL = re.compile(r"(?:TRACE|DEBUG|INFO|NOTICE|WARN|WARNING|ERROR|CRITICAL|FATAL)$", re.IGNORECASE)
_TIMESTAMPED = re.compile(rf"^(?:\[{_TS}\]\s|{_TS}\s[-–]\s)")


def looks_like_chat(text: str, filename: str = "") -> bool:
    """Two messages anywhere make a chat: it then needs consent and its senders are hidden,
    so a dated list written like messages is treated as one too. A single message counts
    when it opens the file in the iPhone format, when another line carries a timestamp
    (WhatsApp's own notices), or when the file is named as an export; one dated line inside
    a memo does not."""
    messages, stamped, first = 0, 0, None
    for index, (_, match, line) in enumerate(_matches(text)):
        stamped += bool(_TIMESTAMPED.match(line))
        if match and not _LOG_LEVEL.match(match.group("sender").strip()) and (
            parse_timestamp(match.group("ts")) or parse_timestamp(match.group("ts"), dayfirst=False)
        ):
            messages += 1
            if messages == 2:
                return True
            first = (index, match.re is _IOS)
    named = re.search(r"whats\s?app|واتس", filename, re.IGNORECASE)
    return messages == 1 and (first == (0, True) or stamped >= 2 or bool(named))


def parse_text(text: str) -> list[Message]:
    rows = _matches(text)
    dayfirst, _ = infer_dayfirst(m.group("ts").split()[0].rstrip(",،") for _, m, _ in rows if m)
    messages: list[Message] = []
    for number, match, line in rows:
        ts = parse_timestamp(match.group("ts"), dayfirst=dayfirst) if match else None
        if match and ts:
            messages.append(Message(number, ts, match.group("sender").strip(), match.group("body").strip()))
        elif messages:
            messages[-1].body += "\n" + line
    return messages


def _contact_in_filename(stem: str) -> str | None:
    m = re.match(r"WhatsApp Chat (?:with|-) (.+)$|(.+) ile WhatsApp Sohbeti$|.*واتس.* مع (.+)$", stem, re.IGNORECASE)
    return next((g.strip() for g in m.groups() if g), None) if m else None


def extract(path: Path, encoding: str | None = None) -> Extraction:
    file = textfile.read(path, encoding)
    text = file.text
    messages = parse_text(text)
    senders = Counter(m.sender for m in messages)
    _, ambiguous = infer_dayfirst(
        m.group("ts").split()[0].rstrip(",،") for _, m, _ in _matches(text) if m
    )
    limitations = [
        "A chat export covers one chat only; deleted messages, calls and other chats are absent.",
        "Message timestamps are records; message content is testimony.",
        *file.limitations,
    ]
    if ambiguous:
        limitations.append("Date order (day/month) could not be determined from the data; day-first was assumed.")
    if not messages:
        limitations.append(
            "No messages recognized: unsupported export format. Text was not stored because "
            "sender names could not be pseudonymized."
        )
        return Extraction(provider="whatsapp", text=None, encoding=file.encoding, limitations=limitations)
    start, end = messages[0].timestamp, messages[-1].timestamp
    facts = [
        FactDraft(
            fact=(
                f"Chat export with {len(messages)} messages from {len(senders)} participants "
                f"between {start.date()} and {end.date()}."
            ),
            operation="inventory_chat",
            normalized={
                "messages": len(messages),
                "participants": len(senders),
                "start": start.isoformat(),
                "end": end.isoformat(),
            },
            layer="operations",
            limitations=limitations,
        )
    ]
    names = list(senders)
    if len(senders) <= 2 and (contact := _contact_in_filename(path.stem)):
        names.append(contact)  # a private chat is named after a person, who may never have written
    return Extraction(provider="whatsapp", text=text, facts=facts, names=names, encoding=file.encoding,
                      limitations=limitations)
