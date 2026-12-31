"""
Tests for tools/kanban_publish/gitlab_publish.py: plan building (create, update, labels, milestones,
assignees and reassignment, deferred, token), execution (retries, abort, milestone ids), the
confirmation token and the provider/target guards. Simulated API only, no network.
"""

from __future__ import annotations

import sys
from argparse import Namespace
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "tools" / "kanban_publish"))

import gitlab_publish as gp  # noqa: E402
import gitlab_client as gc  # noqa: E402

MEMBERS = [
    {"id": 11, "username": "mario.rossi", "name": "Mario Rossi", "state": "active"},
    {"id": 12, "username": "anna.bianchi", "name": "Anna Bianchi", "state": "active"},
]


def art(aid, kind, status="todo", epic="EP-001", **fm):
    if kind == "EP":
        epic = aid
    return gp.Artifact(aid, kind, f"management/kanban/{aid}.md", f"title {aid}", status, epic,
                       {"status": status, **fm}, f"body {aid}")


def plan(artifacts, issues=None, milestones=None, without_assignees=False, without_deferred=False,
         blocked=None):
    return gp.build_plan(artifacts, issues or {}, milestones or {}, MEMBERS, [], without_assignees,
                         without_deferred, blocked)


def remote_issue(a, iid, who=None, assignees=(), labels=None, milestone=True):
    return {"iid": iid, "title": gp.issue_title(a), "description": gp.issue_body(a, who),
            "labels": sorted(labels if labels is not None else gp.labels_for(a)),
            "assignees": [{"id": i} for i in assignees],
            "milestone": {"title": f"{a.epic}: title {a.epic}"} if milestone else None}


def args(**kw):
    base = dict(no_assignees=False, no_deferred=False, allow_assignments=False, confirm="", json=False)
    base.update(kw)
    return Namespace(**base)


BASE = [art("EP-001", "EP", "in_progress"),
        art("US-001", "US", "in_progress"),
        art("TSK-001", "TSK", "todo", layer="docs", owner="Mario Rossi", estimate="S")]


# ---------------------------------------------------------------------- plan


def test_first_load_creates_milestone_and_issues():
    p = plan(BASE)
    actions = [(o.action, o.kid) for o in p.ops]
    assert actions[0] == ("create-milestone", "EP-001")
    assert ("create-issue", "US-001") in actions and ("create-issue", "TSK-001") in actions
    tsk = next(o for o in p.ops if o.kid == "TSK-001")
    assert {"kanban", "kanban:task", "status:todo", "layer:docs", "estimate:s"} <= set(tsk.data["labels"])
    assert tsk.data["epic"] == "EP-001"
    assert tsk.data["assignee_ids"] == [11]
    assert "kanban-id: TSK-001" in tsk.data["description"]
    assert "kanban-assignee: Mario Rossi" in tsk.data["description"]


def test_without_assignees_records_name_but_does_not_assign():
    p = plan(BASE, without_assignees=True)
    tsk = next(o for o in p.ops if o.kid == "TSK-001")
    assert "assignee_ids" not in tsk.data
    assert "kanban-assignee: Mario Rossi" in tsk.data["description"]
    assert p.counts["assignments"] == 0


def test_closed_items_not_created_and_closed_epic_without_children_has_no_milestone():
    arts = [art("EP-002", "EP", "done"), art("US-009", "US", "done", epic="EP-002"),
            art("TSK-009", "TSK", "done", epic="EP-002")]
    assert plan(arts).ops == []


def test_deferred_included_by_default_and_excluded_with_flag():
    arts = BASE + [art("TSK-002", "TSK", "deferred")]
    assert any(o.kid == "TSK-002" for o in plan(arts).ops)
    assert plan(arts).counts["deferred_included"] == 1
    assert not any(o.kid == "TSK-002" for o in plan(arts, without_deferred=True).ops)


def test_unchanged_remote_gives_no_ops():
    issues = {"US-001": remote_issue(BASE[1], 1),
              "TSK-001": remote_issue(BASE[2], 2, who="Mario Rossi", assignees=[11])}
    ms = {"EP-001": {"id": 7, "title": gp.milestone_title(BASE[0]),
                     "description": gp.milestone_body(BASE[0]), "state": "active"}}
    p = plan(BASE, issues, ms)
    assert p.ops == []
    assert p.counts["unchanged"] == 2


def test_status_change_updates_labels_only_and_keeps_foreign_labels():
    tsk = art("TSK-001", "TSK", "in_progress", layer="docs", owner="Mario Rossi", estimate="S")
    old = art("TSK-001", "TSK", "todo", layer="docs", owner="Mario Rossi", estimate="S")
    issues = {"TSK-001": remote_issue(old, 2, who="Mario Rossi", assignees=[11],
                                      labels=gp.labels_for(old) | {"bug"})}
    p = plan([BASE[0], tsk], issues, {"EP-001": {"id": 7, "title": gp.milestone_title(BASE[0]),
                                                 "description": gp.milestone_body(BASE[0])}})
    (op,) = [o for o in p.ops if o.kid == "TSK-001"]
    assert op.action == "update-issue" and op.target == 2
    assert op.data == {"add_labels": ["status:in_progress"], "remove_labels": ["status:todo"]}


def test_closed_artifact_with_issue_only_relabels_never_closes():
    old = art("TSK-001", "TSK", "todo", owner="Mario Rossi")
    done = art("TSK-001", "TSK", "done", owner="Mario Rossi")
    issues = {"TSK-001": remote_issue(old, 2, who="Mario Rossi", assignees=[11])}
    p = plan([BASE[0], done], issues)
    (op,) = [o for o in p.ops if o.kid == "TSK-001"]
    assert "state_event" not in op.data
    assert op.data["add_labels"] == ["status:done"]
    assert "description" not in op.data  # recorded assignee kept


def test_assignee_recorded_on_first_load_is_not_assigned_later():
    issues = {"TSK-001": remote_issue(BASE[2], 2, who="Mario Rossi", assignees=[])}
    p = plan(BASE, issues)
    assert not any("assignee_ids" in o.data for o in p.ops)


def test_reassignment_in_kanban_assigns_and_records():
    old = art("TSK-001", "TSK", "todo", layer="docs", owner="Mario Rossi", estimate="S")
    new = art("TSK-001", "TSK", "todo", layer="docs", owner="Mario Rossi", estimate="S",
              assignee="Anna Bianchi")
    issues = {"TSK-001": remote_issue(old, 2, who="Mario Rossi", assignees=[11])}
    p = plan([BASE[0], new], issues)
    (op,) = [o for o in p.ops if o.kid == "TSK-001"]
    assert op.data["assignee_ids"] == [12]
    assert "kanban-assignee: Anna Bianchi" in op.data["description"]
    assert op.note == "reassigned to Anna Bianchi"


def test_unknown_assignee_is_not_assigned():
    t = art("TSK-003", "TSK", owner="Unknown Person")
    op = next(o for o in plan([BASE[0], t]).ops if o.kid == "TSK-003")
    assert "assignee_ids" not in op.data


def test_closed_epic_milestone_closed_when_no_open_children():
    ep = art("EP-003", "EP", "done")
    ms = {"EP-003": {"id": 9, "title": gp.milestone_title(ep), "state": "active"}}
    p = plan([ep], {}, ms)
    assert [(o.action, o.target) for o in p.ops] == [("close-milestone", 9)]


def test_secrets_blocked_items_are_skipped():
    p = plan(BASE, blocked={"TSK-001"})
    assert not any(o.kid == "TSK-001" for o in p.ops)
    assert any("TSK-001" in s for s in p.skipped)


def test_duplicate_marker_is_skipped():
    issues = {"US-001": {**remote_issue(BASE[1], 1), "duplicate": True}}
    assert not any(o.kid == "US-001" for o in plan(BASE, issues).ops)


def test_token_is_stable_and_changes_with_the_plan():
    assert plan(BASE).token == plan(BASE).token
    assert plan(BASE).token != plan(BASE, without_assignees=True).token
    assert len(plan(BASE).token) == 12


def test_markers_parse_with_and_without_namespace_prefix():
    body = gp.issue_body(BASE[2], "Mario Rossi")
    assert gp.marker_id(body) == "TSK-001"
    assert gp.recorded_assignee(body) == "Mario Rossi"
    assert gp.recorded_assignee(gp.issue_body(BASE[2], None)) is None
    assert gp.milestone_id_of("EP-001: title") == "EP-001"
    assert gp.milestone_id_of("XX-EP-001: title") == "XX-EP-001"
    assert gp.marker_id(gp.issue_body(art("XX-TSK-4", "TSK"), None)) == "XX-TSK-4"


def test_markers_quoted_in_the_body_are_ignored():
    a = art("TSK-005", "TSK", owner="Mario Rossi")
    a.body = "example:\n`kanban-assignee: <name>`\n`kanban-id: TSK-999`\nend"
    body = gp.issue_body(a, "Mario Rossi")
    assert gp.marker_id(body) == "TSK-005"
    assert gp.recorded_assignee(body) == "Mario Rossi"
    assert gp.recorded_assignee("text quoting (`kanban-assignee: <name>`) inline") is None
    assert gp.milestone_id_of("Sprint 3") is None


def test_long_body_is_truncated_with_a_visible_marker():
    a = art("TSK-008", "TSK")
    a.body = "x" * (gp.BODY_MAX + 10)
    body = gp.issue_body(a)
    assert len(body) <= gp.BODY_MAX and gp.TRUNCATED in body and gp.marker_id(body) == "TSK-008"


# ---------------------------------------------------------------------- execution


class FakeClient:
    def __init__(self, fail=None, project_path="g/p"):
        self.settings = gc.GitlabSettings(api_base="http://h/api/v4", project_path=project_path, token="x")
        self.calls = []
        self.fail = fail or (lambda method, path: None)
        self.iid = 100

    def _do(self, method, path, data):
        self.calls.append((method, path, dict(data)))
        exc = self.fail(method, path)
        if exc:
            raise exc
        if path.endswith("/milestones"):
            return {"id": 55}
        if method == "PUT" and "/milestones/" in path:
            return {"id": int(path.rsplit("/", 1)[1])}
        self.iid += 1
        return {"iid": self.iid}

    def post(self, path, data):
        return self._do("POST", path, data)

    def put(self, path, data):
        return self._do("PUT", path, data)


def test_execute_resolves_new_milestone_and_formats_fields():
    client = FakeClient()
    done = gp.execute(client, plan(BASE), log=lambda m: None, sleep=lambda s: None)
    assert done["ok"] == 3 and done["errors"] == 0
    tsk_call = next(c for c in client.calls if "TSK-001" in c[2].get("title", ""))
    assert tsk_call[2]["milestone_id"] == 55
    assert tsk_call[2]["assignee_ids[]"] == ["11"]
    assert "," in tsk_call[2]["labels"] and "epic" not in tsk_call[2]


def test_execute_never_sends_delete_or_close_on_issues():
    client = FakeClient()
    gp.execute(client, plan(BASE), log=lambda m: None, sleep=lambda s: None)
    assert all(m in ("POST", "PUT") for m, _, _ in client.calls)
    assert not any(d.get("state_event") for _, p, d in client.calls if "/issues" in p)


def test_execute_aborts_after_consecutive_network_errors():
    arts = BASE + [art(f"TSK-1{i:02d}", "TSK") for i in range(5)]
    client = FakeClient(lambda m, p: gc.GitlabUnavailable("network"))
    logs = []
    done = gp.execute(client, plan(arts), log=logs.append, sleep=lambda s: None)
    assert done.get("interrupted") is True
    assert done["ok"] == 0 and done["errors"] == gp.MAX_NETWORK_ERRORS
    assert any(line.startswith("ABORT") for line in logs)


def test_execute_counts_api_errors_and_continues():
    client = FakeClient(lambda m, p: gc.GitlabError("403") if p.endswith("/issues") else None)
    done = gp.execute(client, plan(BASE), log=lambda m: None, sleep=lambda s: None)
    assert done["ok"] == 1 and done["errors"] == 2 and not done.get("interrupted")


def test_collect_milestones_uses_existing_ids():
    p = plan(BASE, {}, {"EP-001": {"id": 7, "title": gp.milestone_title(BASE[0]),
                                   "description": gp.milestone_body(BASE[0])}})
    gp.collect_milestones_for_updates(p, {"EP-001": {"id": 7}})
    tsk = next(o for o in p.ops if o.kid == "TSK-001")
    assert tsk.data["milestone_id"] == 7 and "epic" not in tsk.data


def test_create_is_not_retried_on_network_error():
    client = FakeClient(lambda m, p: gc.GitlabUnavailable("network") if p.endswith("/issues") else None)
    waits = []
    done = gp.execute(client, plan(BASE), log=lambda m: None, sleep=waits.append)
    posts = [c for c in client.calls if c[1].endswith("/issues")]
    assert len(posts) == 2  # one attempt per issue
    assert done["errors"] == 2 and not any(w in gp.RETRY_WAITS for w in waits)


def test_update_is_retried_on_network_error():
    tsk = art("TSK-001", "TSK", "in_progress", owner="Mario Rossi")
    old = art("TSK-001", "TSK", "todo", owner="Mario Rossi")
    issues = {"TSK-001": remote_issue(old, 2, who="Mario Rossi", assignees=[11], milestone=False)}
    n = {"c": 0}

    def fail(m, p):
        if m == "PUT" and n["c"] == 0:
            n["c"] += 1
            return gc.GitlabUnavailable("network")

    done = gp.execute(FakeClient(fail), plan([tsk], issues), log=lambda m: None, sleep=lambda s: None)
    assert done["ok"] == 1 and done["errors"] == 0


# ---------------------------------------------------------------------- confirmation token


def test_apply_refuses_wrong_token(monkeypatch, capsys):
    monkeypatch.setattr(gp, "compute", lambda a, root, client: (plan(BASE), {}))
    client = FakeClient()
    assert gp.cmd_apply(args(confirm="000000000000"), _ROOT, client, sleep=lambda s: None) == 1
    assert client.calls == []
    assert "does not match" in capsys.readouterr().out


def test_apply_runs_with_right_token(monkeypatch, capsys):
    p = plan(BASE)
    monkeypatch.setattr(gp, "compute", lambda a, root, client: (p, {}))
    client = FakeClient()
    assert gp.cmd_apply(args(confirm=p.token), _ROOT, client, sleep=lambda s: None) == 0
    assert len(client.calls) == 3
    assert "publish | gitlab (created=3, updated=0)" in capsys.readouterr().out


def test_apply_refuses_too_many_assignments(monkeypatch):
    arts = [BASE[0]] + [art(f"TSK-2{i:02d}", "TSK", owner="Mario Rossi") for i in range(gp.MAX_ASSIGNMENTS + 1)]
    p = plan(arts)
    monkeypatch.setattr(gp, "compute", lambda a, root, client: (p, {}))
    client = FakeClient()
    assert gp.cmd_apply(args(confirm=p.token), _ROOT, client, sleep=lambda s: None) == 1
    assert client.calls == []


# ---------------------------------------------------------------------- assignee record


def test_unresolved_assignee_is_not_recorded_so_it_is_assigned_once_resolved():
    t = art("TSK-003", "TSK", owner="Unknown Person")
    op = next(o for o in plan([BASE[0], t]).ops if o.kid == "TSK-003")
    assert gp.recorded_assignee(op.data["description"]) is None
    issues = {"TSK-003": {**remote_issue(t, 5, who=None), "assignees": []}}
    later = gp.build_plan([BASE[0], t], issues, {}, MEMBERS + [
        {"id": 13, "username": "unknown.person", "name": "Unknown Person", "state": "active"}],
        [], False, False)
    (upd,) = [o for o in later.ops if o.kid == "TSK-003"]
    assert upd.data["assignee_ids"] == [13]


def test_reassignment_under_flag_keeps_old_record_and_assigns_later():
    old = art("TSK-001", "TSK", "todo", layer="docs", owner="Mario Rossi", estimate="S")
    new = art("TSK-001", "TSK", "todo", layer="docs", owner="Mario Rossi", estimate="S",
              assignee="Anna Bianchi")
    issues = {"TSK-001": remote_issue(old, 2, who="Mario Rossi", assignees=[11])}
    ms = {"EP-001": {"id": 7, "title": gp.milestone_title(BASE[0]), "description": gp.milestone_body(BASE[0])}}
    assert not any(o.kid == "TSK-001" for o in plan([BASE[0], new], issues, ms, without_assignees=True).ops)
    (op,) = [o for o in plan([BASE[0], new], issues, ms).ops if o.kid == "TSK-001"]
    assert op.data["assignee_ids"] == [12]


def test_already_assigned_on_gitlab_only_updates_record():
    t = art("TSK-001", "TSK", "todo", layer="docs", owner="Mario Rossi", estimate="S")
    issues = {"TSK-001": remote_issue(t, 2, who=None, assignees=[11])}
    ms = {"EP-001": {"id": 7, "title": gp.milestone_title(BASE[0]), "description": gp.milestone_body(BASE[0])}}
    (op,) = [o for o in plan([BASE[0], t], issues, ms).ops if o.kid == "TSK-001"]
    assert "assignee_ids" not in op.data
    assert gp.recorded_assignee(op.data["description"]) == "Mario Rossi"


def test_unresolved_name_recorded_by_old_runs_is_cleared():
    t = art("TSK-006", "TSK", owner="to be decided")
    issues = {"TSK-006": remote_issue(t, 9, who="to be decided", milestone=False)}
    (op,) = [o for o in plan([t], issues).ops if o.kid == "TSK-006"]
    assert gp.recorded_assignee(op.data["description"]) is None and "assignee_ids" not in op.data


def test_parenthesis_in_owner_is_ignored():
    t = art("TSK-007", "TSK", owner="Mario Rossi (mrossi)")
    assert gp.resolve_assignee(t, MEMBERS) == (11, "Mario Rossi")


# ---------------------------------------------------------------------- compute, guards, secrets


def _compute_env(monkeypatch, issues):
    monkeypatch.setattr(gp, "load_artifacts", lambda root: BASE)
    monkeypatch.setattr(gp, "read_remote", lambda c: (issues, {}, []))
    monkeypatch.setattr(gp, "secrets_blocked", lambda root, arts: set())
    client = FakeClient()
    client.project_members = lambda: MEMBERS
    return client


def test_empty_mirror_forces_no_assignees(monkeypatch):
    client = _compute_env(monkeypatch, {})
    p, meta = gp.compute(args(), _ROOT, client, validate_fn=lambda r, c: {"project": "g/p"})
    assert p.counts["assignments"] == 0 and meta["assignees_forced_off"]


def test_token_binds_the_destination_project(monkeypatch):
    client = _compute_env(monkeypatch, {})
    t1 = gp.compute(args(no_assignees=True), _ROOT, client, validate_fn=lambda r, c: {})[0].token
    client.settings = gc.GitlabSettings(api_base="http://h/api/v4", project_path="other/p", token="x")
    t2 = gp.compute(args(no_assignees=True), _ROOT, client, validate_fn=lambda r, c: {})[0].token
    client.settings = gc.GitlabSettings(api_base="http://other/api/v4", project_path="g/p", token="x")
    t3 = gp.compute(args(no_assignees=True), _ROOT, client, validate_fn=lambda r, c: {})[0].token
    assert len({t1, t2, t3}) == 3


def test_validate_refuses_other_project_and_low_access(monkeypatch):
    monkeypatch.setattr(gp, "config", lambda root: {"provider": "gitlab", "target": "g/p"})
    client = FakeClient()
    client.project = lambda: {"path_with_namespace": "moved/elsewhere",
                              "permissions": {"project_access": {"access_level": 40}}}
    with pytest.raises(gp.NotUsable):
        gp.validate(_ROOT, client)
    client.project = lambda: {"path_with_namespace": "g/p", "permissions": {"project_access": {"access_level": 20}}}
    with pytest.raises(gp.NotUsable):
        gp.validate(_ROOT, client)
    client.project = lambda: {"path_with_namespace": "g/p", "permissions": {"group_access": {"access_level": 30}}}
    assert gp.validate(_ROOT, client)["access"] == 30


def test_make_client_refuses_other_provider(monkeypatch, capsys):
    monkeypatch.setattr(gp, "config", lambda root: {"provider": "github", "target": "g/p"})
    with pytest.raises(gp.NotUsable):
        gp.make_client(_ROOT)
    assert gp.cmd_check(args(), _ROOT) == 2
    assert "not 'gitlab'" in capsys.readouterr().out


def test_make_client_reads_target_and_auth_env(monkeypatch):
    monkeypatch.setattr(gp, "config", lambda root: {"provider": "gitlab", "target": "grp/proj",
                                                    "auth_env": "MY_GL_TOKEN"})
    monkeypatch.setenv("GITLAB_URL", "https://gitlab.example.com")
    monkeypatch.setenv("MY_GL_TOKEN", "t")
    client = gp.make_client(_ROOT)
    assert client.settings.project_path == "grp/proj"
    assert client.settings.api_base == "https://gitlab.example.com/api/v4"


class FakeGuard:
    PASS, FAIL = "PASS", "FAIL"

    def __init__(self, stato, findings=()):
        self.seen = None
        result = type("R", (), {"stato": stato, "findings": list(findings)})()
        self.scan_texts = lambda texts, root: (setattr(self, "seen", texts), result)[1]


def test_secrets_blocked_maps_findings_to_ids(monkeypatch):
    guard = FakeGuard("FAIL", [{"File": "TSK-001.txt"}])
    monkeypatch.setitem(sys.modules, "secrets_guard", guard)
    assert gp.secrets_blocked(_ROOT, BASE) == {"TSK-001"}
    assert set(guard.seen) == {"EP-001.txt", "US-001.txt", "TSK-001.txt"}


def test_secrets_check_not_runnable_is_fail_closed(monkeypatch):
    monkeypatch.setitem(sys.modules, "secrets_guard", FakeGuard("NON_VERIFICABILE"))
    with pytest.raises(gc.TextRejected):
        gp.secrets_blocked(_ROOT, BASE)
