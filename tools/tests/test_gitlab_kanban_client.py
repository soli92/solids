"""
Tests for tools/kanban_publish/gitlab_client.py and gitlab_members.py: settings from config and
environment, error classes, pagination, token handling and member resolution. Simulated API only;
all names are fictitious.
"""

from __future__ import annotations

import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "kanban_publish"))

import gitlab_client as gc  # noqa: E402
import gitlab_members as gm  # noqa: E402

TOKEN = "fake-token-value-for-tests"


def person(slug, name, *emails):
    return {"slug": slug, "name": name, "email": [e.lower() for e in emails]}


def member(username, name, state="active"):
    return {"username": username, "name": name, "state": state, "membership_state": "active"}


MEMBERS = [member("mario.rossi", "Mario Rossi"), member("a.bianchi", "Anna Bianchi"),
           member("bruno.verdi", "Verdi Bruno"), member("carla.nicolo", "Carla Nicolò"),
           member("old.user", "Piero Neri", state="blocked")]
ACTIVE = gm.active_members(MEMBERS)


# ------------------------------------------------------------------ members


def test_email_name_and_slug_agree():
    res = gm.resolve_person(person("mario-rossi", "Mario Rossi", "mario.rossi@example.com"), ACTIVE)
    assert (res.status, res.username, res.rules) == ("resolved", "mario.rossi", ["email", "name", "slug"])


def test_name_in_any_order_and_accents_ignored():
    assert gm.resolve_person(person("x", "Bruno Verdi"), ACTIVE).username == "bruno.verdi"
    assert gm.resolve_person(person("y", "Carla Nicolo"), ACTIVE).username == "carla.nicolo"


def test_missing_ambiguous_and_blocked():
    assert gm.resolve_person(person("ugo-gialli", "Ugo Gialli"), ACTIVE).status == "missing"
    homonyms = [member("m.rossi", "Mario Rossi"), member("mario.rossi2", "Rossi Mario")]
    res = gm.resolve_person(person("mario-r", "Mario Rossi"), homonyms)
    assert res.status == "ambiguous" and res.username is None
    assert gm.resolve_person(person("piero-neri", "Piero Neri", "old.user@example.com"), ACTIVE).status == "missing"


# ------------------------------------------------------------------ settings


def test_settings_from_config_and_env():
    s = gc.load_settings({"target": "grp/proj", "auth_env": "MY_TOKEN"},
                         {"GITLAB_URL": "https://user@gitlab.example.com:8443/", "MY_TOKEN": TOKEN})
    assert (s.api_base, s.project_path, s.project_ref) == (
        "https://gitlab.example.com:8443/api/v4", "grp/proj", "grp%2Fproj")


def test_settings_default_token_var_and_api_suffix():
    s = gc.load_settings({"target": "g/p"}, {"GITLAB_URL": "http://h/prefix/api/v4", "GITLAB_TOKEN": TOKEN})
    assert s.api_base == "http://h/prefix/api/v4"


@pytest.mark.parametrize("cfg,env,needle", [
    ({"target": "noslash"}, {"GITLAB_URL": "http://h", "GITLAB_TOKEN": TOKEN}, "target"),
    ({"target": "g/p"}, {"GITLAB_TOKEN": TOKEN}, "GITLAB_URL"),
    ({"target": "g/p"}, {"GITLAB_URL": "http://h"}, "GITLAB_TOKEN"),
    ({"target": "g/p"}, {"GITLAB_URL": "ftp://h", "GITLAB_TOKEN": TOKEN}, "GITLAB_URL"),
])
def test_settings_errors(cfg, env, needle):
    with pytest.raises(gc.GitlabNotConfigured) as exc:
        gc.load_settings(cfg, env)
    assert needle in str(exc.value) and TOKEN not in str(exc.value)


# ------------------------------------------------------------------ client


class FakeResponse:
    def __init__(self, data, next_page=""):
        self._body = json.dumps(data).encode()
        self.headers = {"X-Next-Page": next_page}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def settings():
    return gc.GitlabSettings(api_base="http://h/api/v4", project_path="g/p", token=TOKEN)


def raising(exc):
    def opener(req, timeout):
        raise exc
    return opener


def test_members_paginated_and_token_only_in_header():
    pages = {"1": FakeResponse(MEMBERS[:2], "2"), "2": FakeResponse(MEMBERS[2:], "")}
    seen = []

    def opener(req, timeout):
        seen.append(req)
        return pages[req.full_url.rsplit("page=", 1)[1]]

    members = gc.GitlabClient(settings(), opener=opener).project_members()
    assert [m["username"] for m in members] == [m["username"] for m in MEMBERS]
    assert all("/projects/g%2Fp/members/all" in r.full_url for r in seen)
    assert all(TOKEN not in r.full_url for r in seen)
    assert all(r.get_header("Private-token") == TOKEN for r in seen)


def test_post_sends_form_data():
    seen = []

    def opener(req, timeout):
        seen.append(req)
        return FakeResponse({"iid": 1})

    out = gc.GitlabClient(settings(), opener=opener).post("/projects/g%2Fp/issues", {"title": "t", "labels": "a,b"})
    assert out == {"iid": 1} and seen[0].get_method() == "POST"
    assert seen[0].data == b"title=t&labels=a%2Cb"


def test_error_classes_and_no_token_in_messages():
    unreachable = urllib.error.URLError(ConnectionRefusedError())
    with pytest.raises(gc.GitlabUnavailable) as exc:
        gc.GitlabClient(settings(), opener=raising(unreachable)).project()
    assert TOKEN not in str(exc.value)
    for code, retryable in ((401, False), (404, False), (422, False), (429, True), (502, True)):
        err = urllib.error.HTTPError("http://h", code, "x", {}, io.BytesIO(b""))
        with pytest.raises(gc.GitlabError) as exc:
            gc.GitlabClient(settings(), opener=raising(err)).project()
        assert isinstance(exc.value, gc.GitlabUnavailable) is retryable
        assert str(code) in str(exc.value) and TOKEN not in str(exc.value)


def test_pagination_beyond_limit_raises(monkeypatch):
    monkeypatch.setattr(gc, "MAX_PAGES", 3)
    with pytest.raises(gc.GitlabUnavailable):
        gc.GitlabClient(settings(), opener=lambda req, timeout: FakeResponse([{"iid": 1}], "999")).get_paginated("/x")


def test_invalid_project_payload():
    with pytest.raises(gc.GitlabUnavailable):
        gc.GitlabClient(settings(), opener=lambda req, timeout: FakeResponse([1, 2])).project()
