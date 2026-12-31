#!/usr/bin/env python3
"""Push-only mirror of the factory kanban on a GitLab project (skill gitlab-mapping, PATTERN §17).

EP → project milestone, non-closed US/TSK → issue with labels; the TSK assignee (assignee:, else
owner:) is resolved against the project members and set only on TSK created after the first load
or reassigned in the kanban, so that GitLab creates a To-Do. Identity is a `kanban-id: <ID>` marker
in the issue body and the `<ID>: ` title prefix: nothing is written into the kanban. Issues are never
closed, reopened or deleted; a closed artifact only gets its `status:` label updated. The milestone
of a closed epic with no open children is closed.

Configuration: factory.config.yaml `kanban_publish` (provider: gitlab, target: <group/project>,
auth_env: <token variable, default GITLAB_TOKEN>) and the GITLAB_URL environment variable.

Commands:
  check                                  provider, project reachable, permissions, target coherent
  plan [--no-assignees] [--no-deferred] [--json]
                                         read-only plan with a confirmation token
  apply --confirm <token> [same flags] [--allow-assignments]
                                         recompute the plan, refuse if the token differs, execute

Exit codes: 0 ok, 1 errors in execution or refused token, 2 GitLab/config not usable.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for sub in ("tools/kanban_publish", "tools/lint", "tools/security"):
    if str(ROOT / sub) not in sys.path:
        sys.path.insert(0, str(ROOT / sub))

import gitlab_client  # noqa: E402
import gitlab_members  # noqa: E402
import lint_comune as lc  # noqa: E402

PROVIDER = "gitlab"
CLOSED = {"done", "completed", "superseded", "cancelled", "wontfix", "obsolete"}
DEFERRED = {"deferred", "on_hold", "on-hold"}
MIRROR_LABEL = "kanban"
TYPE_LABEL = {"US": "kanban:story", "TSK": "kanban:task"}
MARKER = "kanban-id:"
ASSIGNEE_MARKER = "kanban-assignee:"
TITLE_MAX = 255
BODY_MAX = 1_000_000
PAUSE_S = 0.2
RETRY_WAITS = (1.5, 3.0)
MAX_NETWORK_ERRORS = 3
MAX_ASSIGNMENTS = 20   # above this, apply needs --allow-assignments (To-Do flood)
MIN_ACCESS_LEVEL = 30  # Developer: milestones and issues
DYNAMIC_PREFIXES = ("status:", "layer:", "consumer:", "priority:", "estimate:", "kanban:")
ID_PREFIX = r"(?:[A-Z][A-Z0-9]*-)?"   # optional namespace prefix (e.g. XX-TSK-12)
TRUNCATED = "\n\n[Corpo troncato: vedi il file nel repo della factory]"


# ---------------------------------------------------------------------- kanban side


@dataclass
class Artifact:
    id: str
    kind: str          # EP | US | TSK
    rel: str
    title: str
    status: str
    epic: str | None
    fm: dict
    body: str

    @property
    def closed(self) -> bool:
        return self.status in CLOSED

    @property
    def deferred(self) -> bool:
        return self.status in DEFERRED


def norm_status(value: str) -> str:
    return (value or "").strip().strip("\"'").lower().replace(" ", "_").replace("in-progress", "in_progress")


def split_body(text: str) -> str:
    m = re.match(r"^---\n.*?\n---\n?(.*)$", text or "", re.S)
    return (m.group(1) if m else text or "").strip()


def load_artifacts(root: Path) -> list[Artifact]:
    out = []
    for a in lc.raccogli_kanban(str(root)):
        if a.tipo not in ("EP", "US", "TSK"):
            continue
        fm = a.fm or {}
        title = lc.testo_di(fm.get("title")).strip().strip("\"'") or a.id
        epic = a.id if a.tipo == "EP" else (a.ep or None)
        out.append(Artifact(a.id, a.tipo, a.rel, title, norm_status(lc.testo_di(fm.get("status"))),
                            epic, fm, split_body(a.testo or "")))
    return out


def field_text(fm: dict, *keys: str) -> str:
    for key in keys:
        value = lc.testo_di(fm.get(key)).strip().strip("\"'")
        if value and value.lower() not in ("null", "~", "none", "-"):
            return value
    return ""


def labels_for(a: Artifact) -> set[str]:
    labels = {MIRROR_LABEL, TYPE_LABEL[a.kind], f"status:{a.status or 'none'}"}
    for key, prefix in (("layer", "layer:"), ("consumer", "consumer:"), ("priority", "priority:")):
        value = field_text(a.fm, key)
        if value:
            labels.add(prefix + value.lower())
    size = field_text(a.fm, "estimate", "size")
    if a.kind == "TSK" and size:
        labels.add("estimate:" + size.lower())
    return labels


def issue_title(a: Artifact) -> str:
    return f"{a.id}: {a.title}"[:TITLE_MAX]


def issue_body(a: Artifact, assignee_name: str | None = None) -> str:
    """Body with the identity marker and, for TSK, the kanban assignee at publication time.

    The recorded assignee is what makes reassignment detectable without state in the kanban: an
    issue is (re)assigned only when the kanban name differs from the recorded one."""
    head = f"> **Kanban:** `{a.rel}` · mirror push-only, fonte di verità nel repo della factory\n\n"
    tail = f"\n\n---\n`{MARKER} {a.id}`\n"
    if a.kind == "TSK":
        tail += f"`{ASSIGNEE_MARKER} {assignee_name or '-'}`\n"
    body = a.body
    room = BODY_MAX - len(head) - len(tail) - len(TRUNCATED)
    if len(body) > room:
        body = body[:room] + TRUNCATED
    return head + body + tail


def milestone_title(a: Artifact) -> str:
    return f"{a.id}: {a.title}"[:TITLE_MAX]


def milestone_body(a: Artifact) -> str:
    return f"> **Kanban:** `{a.rel}` · mirror push-only\n\n" + a.body[:BODY_MAX - 200]


# ---------------------------------------------------------------------- GitLab side


def marker_id(description: str) -> str | None:
    # The last match: the marker lines are appended at the end, the body may quote them.
    found = re.findall(rf"^`?{re.escape(MARKER)} ({ID_PREFIX}(?:US|TSK)-\d+)`?\s*$", description or "", re.M)
    return found[-1] if found else None


def recorded_assignee(description: str) -> str | None:
    found = re.findall(rf"^`?{re.escape(ASSIGNEE_MARKER)} (.+?)`?\s*$", description or "", re.M)
    if not found:
        return None
    return None if found[-1].strip() == "-" else found[-1].strip()


def milestone_id_of(title: str) -> str | None:
    m = re.match(rf"^({ID_PREFIX}EP-\d+): ", title or "")
    return m.group(1) if m else None


def read_remote(client) -> tuple[dict, dict, list[str]]:
    """({kanban id: issue}, {epic id: milestone}, warnings)."""
    warnings = []
    issues: dict[str, dict] = {}
    path = f"/projects/{client.settings.project_ref}/issues"
    for issue in client.get_paginated(path, {"labels": MIRROR_LABEL, "state": "all"}):
        kid = marker_id(issue.get("description") or "")
        if not kid:
            continue
        if kid in issues:
            warnings.append(f"{kid}: several issues with the same marker (#{issues[kid]['iid']}, "
                            f"#{issue.get('iid')}): skipped, to be fixed by hand")
            issues[kid]["duplicate"] = True
            continue
        issues[kid] = issue
    milestones: dict[str, dict] = {}
    for ms in client.get_paginated(f"/projects/{client.settings.project_ref}/milestones", {"state": "all"}):
        eid = milestone_id_of(ms.get("title", ""))
        if eid and eid not in milestones:
            milestones[eid] = ms
    return issues, milestones, warnings


# ---------------------------------------------------------------------- plan


@dataclass
class Op:
    action: str                # create-milestone | update-milestone | close-milestone | create-issue | update-issue
    kid: str
    kind: str
    data: dict = field(default_factory=dict)
    target: int | None = None  # milestone id or issue iid
    note: str = ""

    def key(self) -> dict:
        return {"a": self.action, "k": self.kid, "t": self.target, "d": self.data}


@dataclass
class Plan:
    ops: list[Op]
    skipped: list[str]
    warnings: list[str]
    counts: dict
    token: str = ""


def resolve_assignee(a: Artifact, members: list[dict]) -> tuple[int | None, str | None]:
    name = field_text(a.fm, "assignee", "owner")
    name = re.sub(r"\s*\([^)]*\)\s*", " ", name).strip()  # "First Last (username)"
    if not name:
        return None, None
    person = {"slug": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"), "name": name, "email": []}
    if "@" in name:
        person["email"] = [name.lower()]
    res = gitlab_members.resolve_person(person, gitlab_members.active_members(members))
    if res.status != gitlab_members.RESOLVED:
        return None, name
    return res.user_id, name


def build_plan(artifacts: list[Artifact], issues: dict, milestones: dict, members: list[dict],
               remote_warnings: list[str], without_assignees: bool, without_deferred: bool,
               blocked: set[str] | None = None) -> Plan:
    blocked = blocked or set()
    ops: list[Op] = []
    skipped: list[str] = []
    warnings = list(remote_warnings)
    counts = {"issue_create": 0, "issue_update": 0, "milestone_create": 0, "milestone_update": 0,
              "milestone_close": 0, "assignments": 0, "deferred_included": 0, "unchanged": 0}
    by_id = {a.id: a for a in artifacts}

    def wanted(a: Artifact) -> bool:
        return not a.closed and not (without_deferred and a.deferred)

    items = [a for a in artifacts if a.kind in ("US", "TSK")]
    in_scope = [a for a in items if wanted(a) or a.id in issues]
    epics_needed = {a.epic for a in in_scope if a.epic and wanted(a)}

    # milestones
    for eid in sorted(set(epics_needed) | {e.id for e in artifacts if e.kind == "EP" and wanted(e)}):
        epic = by_id.get(eid)
        if epic is None:
            warnings.append(f"{eid}: epic referenced by children but without a file: no milestone")
            continue
        if eid in blocked:
            skipped.append(f"{eid}: text blocked by the secrets check")
            continue
        title, desc = milestone_title(epic), milestone_body(epic)
        ms = milestones.get(eid)
        if ms is None:
            ops.append(Op("create-milestone", eid, "EP", {"title": title, "description": desc}))
            counts["milestone_create"] += 1
        elif ms.get("title") != title or (ms.get("description") or "").strip() != desc.strip():
            ops.append(Op("update-milestone", eid, "EP", {"title": title, "description": desc}, ms.get("id")))
            counts["milestone_update"] += 1
    for eid, ms in sorted(milestones.items()):
        epic = by_id.get(eid)
        if epic and epic.closed and ms.get("state") == "active" and eid not in epics_needed:
            ops.append(Op("close-milestone", eid, "EP", {"state_event": "close"}, ms.get("id")))
            counts["milestone_close"] += 1

    # issues
    for a in sorted(in_scope, key=lambda x: x.id):
        if a.id in blocked:
            skipped.append(f"{a.id}: text blocked by the secrets check")
            continue
        existing = issues.get(a.id)
        if existing and existing.get("duplicate"):
            continue
        labels = labels_for(a)
        assignee_id, who = (None, None)
        recorded = recorded_assignee(existing.get("description") or "") if existing else None
        if a.kind == "TSK" and not a.closed:
            assignee_id, who = resolve_assignee(a, members)
        title = issue_title(a)
        milestone = {"epic": a.epic} if a.epic and (a.epic in epics_needed or a.epic in milestones) else {}
        if a.deferred and wanted(a):
            counts["deferred_included"] += 1
        if existing is None:
            if not wanted(a):
                continue
            # The record says who the issue stands for. A resolved name is recorded also under
            # --no-assignees: that is the deliberate baseline of the first load, so later runs do
            # not flood To-Do. An unresolved name is not recorded: it is assigned once it resolves.
            data = {"title": title, "description": issue_body(a, who if assignee_id else None),
                    "labels": sorted(labels), **milestone}
            note = ""
            if assignee_id and not without_assignees:
                data["assignee_ids"] = [assignee_id]
                counts["assignments"] += 1
                note = f"assigned to {who}"
            ops.append(Op("create-issue", a.id, a.kind, data, note=note))
            counts["issue_create"] += 1
            continue
        current_assignees = [x.get("id") for x in existing.get("assignees") or []]
        record = recorded
        note = ""
        assign = False
        if a.kind == "TSK" and not a.closed and not assignee_id:
            record = None                    # unresolved: not recorded, assigned once it resolves
        elif a.kind == "TSK" and not a.closed and assignee_id and who != recorded:
            if assignee_id in current_assignees:
                record = who                 # already assigned on GitLab: just record it
            elif not without_assignees:
                assign, record = True, who   # reassigned in the kanban
            # else: kept as it was, so a later run without the flag still assigns
        desc = issue_body(a, record)
        current = set(existing.get("labels") or [])
        managed = {lb for lb in current if lb == MIRROR_LABEL or lb.startswith(DYNAMIC_PREFIXES)}
        data: dict = {}
        if existing.get("title") != title:
            data["title"] = title
        if (existing.get("description") or "").strip() != desc.strip():
            data["description"] = desc
        if labels - current:
            data["add_labels"] = sorted(labels - current)
        if managed - labels:
            data["remove_labels"] = sorted(managed - labels)
        current_ms = (existing.get("milestone") or {}).get("title")
        if milestone and milestone_id_of(current_ms or "") != a.epic:
            data.update(milestone)
        if assign:
            data["assignee_ids"] = [assignee_id]
            counts["assignments"] += 1
            note = f"reassigned to {who}"
        if data:
            ops.append(Op("update-issue", a.id, a.kind, data, existing.get("iid"), note))
            counts["issue_update"] += 1
        else:
            counts["unchanged"] += 1
    plan = Plan(ops, skipped, warnings, counts)
    plan.token = hashlib.sha256(json.dumps([o.key() for o in ops], sort_keys=True,
                                           ensure_ascii=False).encode()).hexdigest()[:12]
    return plan


def secrets_blocked(root: Path, artifacts: list[Artifact]) -> set[str]:
    """IDs whose title or body has a gitleaks finding. Raises if the check cannot run (fail-closed)."""
    import secrets_guard
    texts = {f"{a.id}.txt": f"{a.title}\n\n{a.body}" for a in artifacts}
    if not texts:
        return set()
    result = secrets_guard.scan_texts(texts, str(root))
    if result.stato == secrets_guard.PASS:
        return set()
    if result.stato == secrets_guard.FAIL:
        return {Path(f.get("File", "")).stem for f in result.findings if isinstance(f, dict)}
    raise gitlab_client.TextRejected("secrets check (gitleaks) could not run: nothing published")


# ---------------------------------------------------------------------- execution


def execute(client, plan: Plan, log=print, sleep=time.sleep) -> dict:
    ref = client.settings.project_ref
    milestone_ids: dict[str, int] = {}
    done = {"ok": 0, "errors": 0}
    network_errors = 0
    results: list[str] = []

    def call(fn, retry=True):
        nonlocal network_errors
        # A create whose reply is lost may have succeeded: retrying would duplicate it. The next
        # plan finds it by marker (or title prefix for milestones) and plans nothing for it.
        for wait in ((*RETRY_WAITS, None) if retry else (None,)):
            try:
                out = fn()
                network_errors = 0
                return out
            except gitlab_client.GitlabUnavailable:
                if wait is None:
                    network_errors += 1
                    raise
                sleep(wait)

    for op in plan.ops:
        if network_errors >= MAX_NETWORK_ERRORS:
            log(f"ABORT: {MAX_NETWORK_ERRORS} consecutive network errors; run plan and apply again later")
            done["interrupted"] = True
            break
        data = dict(op.data)
        try:
            if "epic" in data:
                epic = data.pop("epic")
                if epic in milestone_ids:
                    data["milestone_id"] = milestone_ids[epic]
            if "assignee_ids" in data:
                data["assignee_ids[]"] = [str(i) for i in data.pop("assignee_ids")]
            for key in ("labels", "add_labels", "remove_labels"):
                if key in data:
                    data[key] = ",".join(data[key])
            if op.action == "create-milestone":
                out = call(lambda: client.post(f"/projects/{ref}/milestones", data), retry=False)
                milestone_ids[op.kid] = out["id"]
                msg = f"CREATE milestone {op.kid} → {out.get('web_url', out['id'])}"
            elif op.action in ("update-milestone", "close-milestone"):
                out = call(lambda: client.put(f"/projects/{ref}/milestones/{op.target}", data))
                milestone_ids[op.kid] = out["id"]
                msg = f"{'CLOSE' if op.action == 'close-milestone' else 'UPDATE'} milestone {op.kid}"
            elif op.action == "create-issue":
                out = call(lambda: client.post(f"/projects/{ref}/issues", data), retry=False)
                msg = f"CREATE {op.kid} → #{out['iid']}" + (f" ({op.note})" if op.note else "")
            else:
                out = call(lambda: client.put(f"/projects/{ref}/issues/{op.target}", data))
                msg = f"UPDATE {op.kid} → #{op.target}" + (f" ({op.note})" if op.note else "")
            done["ok"] += 1
            results.append(msg)
            log(msg)
        except gitlab_client.GitlabError as exc:
            done["errors"] += 1
            log(f"ERROR {op.action} {op.kid}: {exc}")
        sleep(PAUSE_S)
    done["results"] = results
    return done


def collect_milestones_for_updates(plan: Plan, milestones: dict) -> None:
    """Existing milestones are referenced by id; new ones are resolved during execution."""
    for op in plan.ops:
        epic = op.data.get("epic")
        if epic and epic in milestones:
            op.data.pop("epic")
            op.data["milestone_id"] = milestones[epic]["id"]


# ---------------------------------------------------------------------- CLI


def config(root: Path) -> dict:
    spec = importlib.util.spec_from_file_location("check_publisher", root / "tools" / "lint" / "check-publisher.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.blocco_config(str(root), "kanban_publish") or {}


class NotUsable(Exception):
    """Project or configuration not usable for publishing (exit 2)."""


def make_client(root: Path):
    cfg = config(root)
    if cfg.get("provider") != PROVIDER:
        raise NotUsable(f"kanban_publish.provider is {cfg.get('provider') or '(missing)'!r}, not {PROVIDER!r}: "
                        "this script publishes only with provider gitlab")
    return gitlab_client.GitlabClient(gitlab_client.load_settings(cfg))


def validate(root: Path, client) -> dict:
    """Project reachable, target coherent, at least Developer. Run by check, plan and apply."""
    project = client.project()
    access = max(((project.get("permissions") or {}).get(k) or {}).get("access_level") or 0
                 for k in ("project_access", "group_access"))
    cfg = config(root)
    target = cfg.get("target", "")
    found = project.get("path_with_namespace") or ""
    if found and found.lower() != client.settings.project_path.lower():
        # a renamed or moved project answers on its old path through a redirect: publish nowhere
        raise NotUsable(f"GitLab answered for project {found!r}, not kanban_publish.target "
                        f"{client.settings.project_path!r}: stopped")
    if access < MIN_ACCESS_LEVEL:
        raise NotUsable(f"at least Developer ({MIN_ACCESS_LEVEL}) is needed to create milestones and issues")
    return {"project": found or client.settings.project_path, "project_id": project.get("id"),
            "access": access, "provider": cfg.get("provider", "(block missing)"), "target": target}


def cmd_check(args, root: Path, client=None) -> int:
    try:
        client = client or make_client(root)
        info = validate(root, client)
    except (gitlab_client.GitlabError, NotUsable) as exc:
        print(f"GitLab: {exc}")
        return 2
    print(f"project {info['project']} (id {info['project_id']}), access level {info['access']}")
    print(f"configured provider: {info['provider']}; check ok")
    return 0


def compute(args, root: Path, client, validate_fn=None) -> tuple[Plan, dict]:
    info = (validate_fn or validate)(root, client)
    artifacts = load_artifacts(root)
    issues, milestones, warns = read_remote(client)
    members = client.project_members()
    in_scope = [a for a in artifacts if (not a.closed) or a.id in issues or a.id in milestones]
    blocked = secrets_blocked(root, in_scope)
    without_assignees = args.no_assignees
    forced = False
    if not issues and not without_assignees:
        # first load on an empty mirror: never assign (gitlab-mapping), whatever the flags
        without_assignees, forced = True, True
    plan = build_plan(artifacts, issues, milestones, members, warns, without_assignees,
                      args.no_deferred, blocked)
    collect_milestones_for_updates(plan, milestones)
    # the token also binds the destination (instance and project)
    destination = client.settings.api_base + "|" + client.settings.project_path
    plan.token = hashlib.sha256((plan.token + "|" + destination).encode()).hexdigest()[:12]
    return plan, {"artifacts": len(artifacts), "mirror_issues": len(issues), "mirror_milestones": len(milestones),
                  "project": info.get("project") or client.settings.project_path,
                  "provider": info.get("provider"), "assignees_forced_off": forced}


def render_plan(plan: Plan, meta: dict, args) -> str:
    c = plan.counts
    by_kind: dict = {}
    for op in plan.ops:
        by_kind[(op.action, op.kind)] = by_kind.get((op.action, op.kind), 0) + 1
    lines = [f"PUBLISH PLAN (provider: gitlab) — token {plan.token}",
             f"destination project: {meta.get('project')} (kanban_publish.provider in config: "
             f"{meta.get('provider')})",
             f"kanban: {meta['artifacts']} artifacts; on GitLab: {meta['mirror_issues']} mirror issues and "
             f"{meta['mirror_milestones']} mirror milestones",
             f"CREATE: milestone×{c['milestone_create']}, US×{by_kind.get(('create-issue', 'US'), 0)}, "
             f"TSK×{by_kind.get(('create-issue', 'TSK'), 0)}",
             f"UPDATE: milestone×{c['milestone_update']}, US×{by_kind.get(('update-issue', 'US'), 0)}, "
             f"TSK×{by_kind.get(('update-issue', 'TSK'), 0)}; unchanged {c['unchanged']}",
             f"CLOSE milestone (closed epic, no open child): {c['milestone_close']}",
             f"assignments (To-Do): {c['assignments']}"
             + (" — first load: --no-assignees" if args.no_assignees else "")
             + (" — empty mirror: assignees turned off automatically" if meta.get("assignees_forced_off") else "")
             + (f" — ABOVE {MAX_ASSIGNMENTS}: apply needs --allow-assignments"
                if c["assignments"] > MAX_ASSIGNMENTS else ""),
             f"deferred (deferred/on_hold) included: {c['deferred_included']}"
             + (" — excluded with --no-deferred" if args.no_deferred else ""),
             f"total operations: {len(plan.ops)}"]
    for s in plan.skipped:
        lines.append(f"SKIP {s}")
    for w in plan.warnings:
        lines.append(f"WARNING {w}")
    flags = " ".join(f for f, on in (("--no-assignees", args.no_assignees),
                                     ("--no-deferred", args.no_deferred),
                                     ("--allow-assignments", c["assignments"] > MAX_ASSIGNMENTS)) if on)
    lines.append(f"To execute: gitlab_publish.py apply --confirm {plan.token} {flags}".rstrip())
    return "\n".join(lines)


def cmd_plan(args, root: Path, client=None) -> int:
    try:
        client = client or make_client(root)
        plan, meta = compute(args, root, client)
    except (gitlab_client.GitlabError, NotUsable) as exc:
        print(f"GitLab: {exc}")
        return 2
    if args.json:
        print(json.dumps({"token": plan.token, "counts": plan.counts, "meta": meta, "skipped": plan.skipped,
                          "warnings": plan.warnings,
                          "ops": [{"action": o.action, "id": o.kid, "target": o.target, "note": o.note}
                                  for o in plan.ops]}, ensure_ascii=False, indent=2))
    else:
        print(render_plan(plan, meta, args))
    return 0


def cmd_apply(args, root: Path, client=None, sleep=time.sleep) -> int:
    try:
        client = client or make_client(root)
        plan, meta = compute(args, root, client)
    except (gitlab_client.GitlabError, NotUsable) as exc:
        print(f"GitLab: {exc}")
        return 2
    if plan.token != args.confirm:
        print(f"token {args.confirm} does not match the current plan ({plan.token}): the kanban or GitLab "
              "changed. Run plan again and confirm again.")
        return 1
    if not plan.ops:
        print("nothing to do")
        return 0
    if plan.counts["assignments"] > MAX_ASSIGNMENTS and not args.allow_assignments:
        print(f"{plan.counts['assignments']} assignments (above {MAX_ASSIGNMENTS}): as many To-Do at once. "
              "Use --no-assignees, or --allow-assignments if this is intended.")
        return 1
    done = execute(client, plan, sleep=sleep)
    created = sum(1 for o in plan.ops if o.action.startswith("create"))
    updated = len(plan.ops) - created
    # The block below is wiki content (template `publish` of publisher-protocol), hence Italian.
    print("\n--- entry for wiki/log.md ---")
    print(f"## [{time.strftime('%Y-%m-%d %H:%M')}] publish | gitlab (created={created}, updated={updated})")
    print("**Operatore:** gitlab-publisher")
    print(f"**Provider:** gitlab @ {client.settings.project_path}")
    print(f"**Esito:** {done['ok']} operazioni riuscite, {done['errors']} errori"
          + (", interrotto per errori di rete" if done.get("interrupted") else ""))
    print(f"**Assegnazioni:** {plan.counts['assignments']}")
    return 0 if not done["errors"] and not done.get("interrupted") else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Push-only mirror of the kanban on GitLab (gitlab-mapping)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    for name in ("plan", "apply"):
        p = sub.add_parser(name)
        p.add_argument("--no-assignees", action="store_true",
                       help="no assignee (first load: no To-Do flood)")
        p.add_argument("--no-deferred", action="store_true",
                       help="exclude deferred and on_hold US/TSK not yet published")
        if name == "plan":
            p.add_argument("--json", action="store_true")
        else:
            p.add_argument("--confirm", required=True, help="token printed by plan")
            p.add_argument("--allow-assignments", action="store_true",
                           help=f"allow more than {MAX_ASSIGNMENTS} assignments (To-Do) in one run")
    args = parser.parse_args(argv)
    try:
        return {"check": cmd_check, "plan": cmd_plan, "apply": cmd_apply}[args.cmd](args, ROOT)
    except gitlab_client.GitlabError as exc:
        print(f"GitLab: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
