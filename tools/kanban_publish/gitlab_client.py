#!/usr/bin/env python3
"""Minimal GitLab REST v4 client for the kanban publisher (standard library only).

Settings, all generic:

  GITLAB_URL                    base URL of the GitLab instance, e.g. https://gitlab.example.com
                                (a trailing /api/v4 is accepted); environment only
  kanban_publish.target         project path, e.g. group/project (factory.config.yaml)
  kanban_publish.auth_env       name of the environment variable that holds the personal access
                                token (default GITLAB_TOKEN); the token itself is never in a file

The token is sent only in the PRIVATE-TOKEN header and is never printed, logged or put into an
exception. Network failures, 429 and 5xx raise GitlabUnavailable (retryable); 401/403/404 and
other 4xx raise GitlabError (not retryable).
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

URL_VAR = "GITLAB_URL"
DEFAULT_TOKEN_VAR = "GITLAB_TOKEN"
TIMEOUT_S = 10
PER_PAGE = 100
MAX_PAGES = 100  # 10,000 items; beyond that the read is refused, never truncated


class GitlabError(Exception):
    """Base error; messages never contain the token."""


class GitlabNotConfigured(GitlabError):
    pass


class GitlabUnavailable(GitlabError):
    """Network error, rate limit or server error: the request may be retried."""


class TextRejected(GitlabError):
    """The text to publish did not pass the secrets check (finding, or check not possible)."""


@dataclass(frozen=True)
class GitlabSettings:
    api_base: str
    project_path: str
    token: str

    @property
    def project_ref(self) -> str:
        return urllib.parse.quote(self.project_path, safe="")


def api_base_of(url: str) -> str:
    """https://user@host:8443/prefix[/api/v4] -> https://host:8443/prefix/api/v4 (credentials dropped)."""
    parts = urllib.parse.urlsplit((url or "").strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise GitlabNotConfigured(f"{URL_VAR} is not a valid http(s) URL")
    path = parts.path.rstrip("/")
    if path.endswith("/api/v4"):
        path = path[: -len("/api/v4")]
    host = parts.hostname + (f":{parts.port}" if parts.port else "")
    return f"{parts.scheme}://{host}{path}/api/v4"


def load_settings(publish_config: dict, environ: dict[str, str] | None = None) -> GitlabSettings:
    """Settings from the kanban_publish block (target, auth_env) and the environment."""
    env = environ if environ is not None else os.environ
    target = (publish_config.get("target") or "").strip().strip("/")
    if "/" not in target:
        raise GitlabNotConfigured("kanban_publish.target must be the GitLab project path (group/project)")
    token_var = (publish_config.get("auth_env") or "").strip() or DEFAULT_TOKEN_VAR
    if not env.get(URL_VAR):
        raise GitlabNotConfigured(f"{URL_VAR} is not set in the environment")
    if not env.get(token_var):
        raise GitlabNotConfigured(f"{token_var} (kanban_publish.auth_env) is not set in the environment")
    return GitlabSettings(api_base=api_base_of(env[URL_VAR]), project_path=target, token=env[token_var])


class GitlabClient:
    def __init__(self, settings: GitlabSettings, opener=None, timeout: int = TIMEOUT_S):
        self.settings = settings
        self._open = opener or urllib.request.urlopen
        self.timeout = timeout

    def _request(self, method: str, path: str, params: dict | None = None,
                 data: dict | None = None) -> tuple[object, dict[str, str]]:
        query = urllib.parse.urlencode(params or {}, doseq=True)
        url = f"{self.settings.api_base}{path}" + (f"?{query}" if query else "")
        body = urllib.parse.urlencode(data, doseq=True).encode("utf-8") if data is not None else None
        headers = {"PRIVATE-TOKEN": self.settings.token, "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with self._open(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise GitlabError(f"GitLab rejected the token (HTTP {exc.code})") from None
            if exc.code == 404:
                raise GitlabError("GitLab: resource not found (HTTP 404)") from None
            if exc.code == 429 or exc.code >= 500:
                raise GitlabUnavailable(f"GitLab answered HTTP {exc.code}") from None
            # 400/409/422: the request itself is wrong, retrying does not help
            raise GitlabError(f"GitLab rejected the request (HTTP {exc.code})") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise GitlabUnavailable(f"GitLab not reachable ({type(reason).__name__})") from None
        try:
            return json.loads(raw), resp_headers
        except ValueError:
            raise GitlabUnavailable("GitLab returned a non-JSON answer") from None

    def _get(self, path: str, params: dict | None = None) -> tuple[object, dict[str, str]]:
        return self._request("GET", path, params=params)

    def get_paginated(self, path: str, params: dict[str, str | int] | None = None) -> list:
        items: list = []
        page = 1
        while page and page <= MAX_PAGES:
            data, headers = self._get(path, {**(params or {}), "per_page": PER_PAGE, "page": page})
            if not isinstance(data, list):
                raise GitlabUnavailable("GitLab returned an invalid list")
            items.extend(data)
            nxt = headers.get("x-next-page", "")
            page = int(nxt) if nxt.isdigit() else 0
        if page:
            # a partial list would look complete to the callers (duplicates, missed closures)
            raise GitlabUnavailable(f"list longer than {MAX_PAGES} pages of {PER_PAGE}: read stopped")
        return items

    def post(self, path: str, data: dict) -> object:
        return self._request("POST", path, data=data)[0]

    def put(self, path: str, data: dict) -> object:
        return self._request("PUT", path, data=data)[0]

    def project(self) -> dict:
        data, _ = self._get(f"/projects/{self.settings.project_ref}")
        if not isinstance(data, dict):
            raise GitlabUnavailable("GitLab returned an invalid project")
        return data

    def project_members(self) -> list[dict]:
        """Direct and inherited members of the project (members/all)."""
        return self.get_paginated(f"/projects/{self.settings.project_ref}/members/all")
