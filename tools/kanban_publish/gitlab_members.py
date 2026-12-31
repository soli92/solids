#!/usr/bin/env python3
"""Resolve a person named in the kanban (assignee:, owner:) to a member of the GitLab project.

No mapping table is versioned: users are matched at run time against the project's members API,
so no personal names end up in tracked files. Rules, all evaluated:

  email     the local part of one of the person's emails equals a member username
  name      the person's name and the member's display name have the same words, in any order
            (case, accents and apostrophes ignored)
  slug      the person's slug with dots instead of hyphens equals a member username

A person is resolved when the rules that match agree on exactly one active member; ambiguous when
they point to different members (or one rule matches several), missing when nothing matches.
Ambiguous and missing people are never assigned.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

RESOLVED = "resolved"
AMBIGUOUS = "ambiguous"
MISSING = "missing"


@dataclass
class Resolution:
    slug: str
    status: str
    username: str | None = None
    user_id: int | None = None
    rules: list[str] = field(default_factory=list)
    candidates: list[str] = field(default_factory=list)


def name_key(text: str) -> tuple[str, ...]:
    """Order-independent key of a person name: lowercase words without accents or apostrophes."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    for sep in ("'", "\u2019", "-", ".", ","):
        text = text.replace(sep, " ")
    return tuple(sorted(word for word in text.split() if word))


def active_members(members: list[dict]) -> list[dict]:
    return [m for m in members
            if m.get("username") and m.get("state", "active") == "active"
            and m.get("membership_state", "active") == "active"]


def resolve_person(person: dict, members: list[dict]) -> Resolution:
    """`person`: {"slug": str, "name": str, "email": [str]}; `members`: already active members."""
    by_username = {m["username"].lower(): m["username"] for m in members}
    matches: dict[str, set[str]] = {}

    def add(rule: str, username: str) -> None:
        matches.setdefault(rule, set()).add(username)

    for email in person.get("email") or []:
        local = email.split("@", 1)[0].lower()
        if local in by_username:
            add("email", by_username[local])
    key = name_key(person.get("name", ""))
    if key:
        for member in members:
            if name_key(member.get("name", "")) == key:
                add("name", member["username"])
    slug_user = person["slug"].replace("-", ".").lower()
    if slug_user in by_username:
        add("slug", by_username[slug_user])

    found = set().union(*matches.values()) if matches else set()
    rules = sorted(matches)
    if not found:
        return Resolution(person["slug"], MISSING)
    if len(found) > 1:
        return Resolution(person["slug"], AMBIGUOUS, rules=rules, candidates=sorted(found))
    username = found.pop()
    user_id = next((m.get("id") for m in members if m["username"] == username), None)
    return Resolution(person["slug"], RESOLVED, username=username, user_id=user_id, rules=rules)
