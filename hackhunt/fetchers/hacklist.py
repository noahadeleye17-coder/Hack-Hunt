"""HackList source (hacklist.io). There's no public API or feed, but the
discover page ships every listing as JSON inside the Next.js payload, so one
request gets them all. Only hackathons are kept, not bounties, grants or programs."""

import json
import re
from datetime import date
from urllib.parse import urlsplit, urlunsplit

import requests

from .. import prizes
from ..models import Hackathon

SOURCE = "hacklist"
BASE_URL = "https://hacklist.io"
LIST_URL = BASE_URL + "/discover"
TIMEOUT = 20

_PUSH = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')
_ITEM_START = '{"key":"hackathons:'
_ONLINE = re.compile(r"\b(online|virtual|remote|hybrid)\b", re.I)


def fetch_listing(session: requests.Session) -> tuple[list[Hackathon], list[str]]:
    """All open HackList hackathons. Never raises; problems come back as error strings."""
    try:
        r = session.get(LIST_URL, timeout=TIMEOUT)
        r.raise_for_status()
    except requests.RequestException as e:
        return [], [f"HackList listing failed: {e}"]
    try:
        raws = extract_items(r.text)
    except ValueError as e:
        return [], [f"HackList: couldn't read the page data: {e}"]
    if not raws:
        return [], ["HackList: page layout not recognised (no hackathons found)"]
    hackathons, errors = [], []
    for raw in raws:
        try:
            hackathons.append(parse_item(raw))
        except (KeyError, TypeError, ValueError) as e:
            errors.append(f"HackList: couldn't parse hackathon {raw.get('id')!r}: {e}")
    return hackathons, errors


def extract_items(page: str) -> list[dict]:
    """The hackathon objects from the page's Next.js payload, once each."""
    payload = "".join(json.loads(s) for s in _PUSH.findall(page))
    decoder = json.JSONDecoder()
    items: dict[str, dict] = {}
    pos = payload.find(_ITEM_START)
    while pos != -1:
        try:
            obj, end = decoder.raw_decode(payload, pos)
        except ValueError:
            end = pos + len(_ITEM_START)
        else:
            if isinstance(obj, dict) and obj.get("id"):
                items.setdefault(obj["id"], obj)
        pos = payload.find(_ITEM_START, end)
    return list(items.values())


def parse_item(raw: dict) -> Hackathon:
    prize_text = _unescape(raw.get("amount"))
    fmt = raw.get("format") or ""
    location = raw.get("location") or ""
    kind = prizes.classify(prize_text)
    href = raw.get("href") or f"/hackathon/{raw['id']}"
    return Hackathon(
        id=f"hacklist:{raw['id']}",
        source=SOURCE,
        title=raw["title"].strip(),
        url=_apply_url(raw.get("applyUrl")) or BASE_URL + href,
        organizer=raw.get("organizer") or "",
        end_date=date.fromisoformat(raw["deadline"]) if raw.get("deadline") else None,
        online=_ONLINE.search(f"{fmt} {location}") is not None,
        location=location or fmt,
        prize_usd=prizes.usd_value(prize_text) if kind == prizes.CASH else None,
        prize_text=prize_text,
        prize_kind=kind,
        themes=[t for t in (raw.get("category"), raw.get("ecosystem")) if t],
        # HackList has no eligibility field; the description is where it's stated.
        eligibility=[raw["description"]] if raw.get("description") else [],
    )


def link_key(url: str) -> str:
    """Comparable form of a hackathon link, for spotting the same event on two sources."""
    parts = urlsplit(url.strip().lower())
    host = parts.netloc.removeprefix("www.")
    return f"{host}{parts.path.rstrip('/')}"


def title_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def _apply_url(url: str | None) -> str:
    """The organiser's link, without HackList's tracking parameters."""
    if not url or not url.startswith("https://"):
        return ""
    parts = urlsplit(url)
    query = "&".join(p for p in parts.query.split("&") if p and not p.startswith("utm_"))
    return urlunsplit(parts._replace(query=query))


def _unescape(text: str | None) -> str:
    # React's payload escapes a leading "$" as "$$".
    text = (text or "").strip()
    return text[1:] if text.startswith("$$") else text
