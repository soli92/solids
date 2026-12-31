"""Technical support of log_access.py: credentials, TLS connection, login and read-only calls.

There are no search or masking rules here. The only policy is channel security:
only the read operations in ALLOWED_OPERATIONS, validated index, certificate never disabled.

Two ways to access a cluster (`auth` field of the registry):
  dashboards-login  login on OpenSearch Dashboards (POST /auth/login, cookie in memory) and calls
                    through the console proxy (/api/console/proxy)
  basic             direct REST on the cluster with Basic auth
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import ssl
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

# The only operations allowed towards a cluster, all of them reads.
ALLOWED_OPERATIONS = ("_search", "_count", "_field_caps")

INDEX_RE = re.compile(r"^[A-Za-z0-9_.*-]+$")        # niente virgole, slash o query string: nessun path injection

DEFAULT_TIMEOUT = 60
TLS_PAUSE = 2

EXIT_CONNECT = 2
EXIT_QUERY = 5
EXIT_TIMEOUT = 6


class ClientError(Exception):
    """Login or search error. The text may contain pieces of log: whoever prints it must mask it."""

    def __init__(self, code: int, error: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code = code
        self.payload = {"ok": False, "error": error, "message": message, **extra}


# --- Credenziali ---------------------------------------------------------------------------------------------

def resolve_credentials(cluster: dict, env_values: dict[str, str],
                        environ: dict[str, str] | None = None) -> dict[str, Any] | None:
    """First complete source among: registry pairs in the .env, the same pairs in the process environment.
    Return {user, password, source} (source is only a label, never the value)."""
    environ = os.environ if environ is None else environ
    cut = cluster.get("username_strip_from")

    def pick(user: str, password: str, source: str) -> dict[str, Any]:
        # username_strip_from: the login username is the part before that suffix (e.g. ".corp")
        if cut and cut in user:
            user = user.split(cut, 1)[0]
        return {"user": user, "password": password, "source": source}

    for user_var, pwd_var in cluster.get("credentials") or []:
        if env_values.get(user_var) and env_values.get(pwd_var):
            return pick(env_values[user_var], env_values[pwd_var], f"env-file:{user_var}")
    for user_var, pwd_var in cluster.get("credentials") or []:
        if environ.get(user_var) and environ.get(pwd_var):
            return pick(environ[user_var], environ[pwd_var], f"environ:{user_var}")
    return None


def credentials_ready(cluster: dict, env_values: dict[str, str],
                      environ: dict[str, str] | None = None) -> str | None:
    """Label of the source if the credentials are there, otherwise None. It does not expose values."""
    found = resolve_credentials(cluster, env_values, environ)
    return found["source"] if found else None


# --- Connessione ---------------------------------------------------------------------------------------------

def cert_fingerprint(cert_file: Path) -> str:
    """SHA-256 (hex) of the first certificate of the PEM: it is the pin of the cluster."""
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert_file.read_text(encoding="utf-8"))).hexdigest()


def _pinned_adapter(cert_file: Path, ssl_module=ssl):
    """Adapter that trusts only the certificate of the cluster.

    With OpenSSL the PEM acts as a trust anchor (VERIFY_X509_PARTIAL_CHAIN): hostname and
    expiry stay verified. The macOS system Python is built with LibreSSL, which lacks that flag and rejects the
    chain even with the right certificate: there the SHA-256 fingerprint of the presented certificate is compared with
    that of the PEM. A different certificate, even a valid one, makes the connection fail.
    """
    from requests.adapters import HTTPAdapter

    partial_chain = getattr(ssl_module, "VERIFY_X509_PARTIAL_CHAIN", None)

    if partial_chain is not None:
        class PinnedCertAdapter(HTTPAdapter):
            pin_mode = "partial-chain"

            def init_poolmanager(self, *args, **kwargs):
                context = ssl_module.create_default_context(cafile=str(cert_file))
                context.verify_flags |= partial_chain
                kwargs["ssl_context"] = context
                return super().init_poolmanager(*args, **kwargs)

        return PinnedCertAdapter()

    fingerprint = cert_fingerprint(cert_file)

    class FingerprintAdapter(HTTPAdapter):
        # The chain verification is replaced by the fingerprint comparison, which urllib3 performs at every
        # connection (assert_fingerprint) and which counts as verification: no InsecureRequestWarning.
        pin_mode = "fingerprint"

        def init_poolmanager(self, *args, **kwargs):
            kwargs.update(assert_fingerprint=fingerprint, cert_reqs="CERT_NONE", assert_hostname=False)
            return super().init_poolmanager(*args, **kwargs)

        def cert_verify(self, conn, url, verify, cert):
            super().cert_verify(conn, url, False, cert)

        def build_connection_pool_key_attributes(self, request, verify, cert=None):   # requests >= 2.32
            host_params, pool_kwargs = super().build_connection_pool_key_attributes(request, False, cert)
            pool_kwargs.update(assert_fingerprint=fingerprint, assert_hostname=False)
            return host_params, pool_kwargs

    return FingerprintAdapter()


def presented_fingerprint(base_url: str) -> str:
    """SHA-256 of the certificate presented now by the server, read WITHOUT verifying it: for diagnosis only."""
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    host, _, port = base_url.split("//", 1)[1].split("/", 1)[0].partition(":")
    try:
        with socket.create_connection((host, int(port or 443)), timeout=10) as raw, \
                context.wrap_socket(raw, server_hostname=host) as tls:
            return hashlib.sha256(tls.getpeercert(True)).hexdigest()
    except OSError as error:
        return f"non leggibile ({error})"


class Client:
    """Session towards a cluster. Created with `open_client`; tests replace it with a fake one."""

    def __init__(self, cluster: dict, session, timeout: int, attempts: int, cert_file: Path | None) -> None:
        self.cluster = cluster
        self.session = session
        self.timeout = timeout
        self.attempts = max(1, attempts)
        self.cert_file = cert_file
        self.base_url = cluster["base_url"].rstrip("/")
        self.auth = cluster.get("auth", "dashboards-login")

    def _post(self, url: str, **kwargs):
        import requests

        for attempt in range(1, self.attempts + 1):
            try:
                return self.session.post(url, timeout=self.timeout, **kwargs)
            except requests.exceptions.SSLError as error:
                if attempt == self.attempts:
                    extra = {}
                    if self.cert_file:
                        extra = {"expected_fingerprint": cert_fingerprint(self.cert_file),
                                 "presented_fingerprint": presented_fingerprint(self.base_url)}
                    raise ClientError(EXIT_CONNECT, "tls", f"errore TLS dopo {self.attempts} tentativi: "
                                      f"{error.args[0]}", **extra) from None
                time.sleep(TLS_PAUSE)
            except requests.exceptions.Timeout:
                raise ClientError(EXIT_TIMEOUT, "timeout", f"nessuna risposta entro {self.timeout} s") from None
            except requests.exceptions.ConnectionError as error:
                raise ClientError(EXIT_CONNECT, "connection", f"cluster non raggiungibile (VPN?): "
                                  f"{str(error)[:200]}") from None

    def login(self, user: str, password: str) -> None:
        if self.auth == "basic":
            self.session.auth = (user, password)
            return
        response = self._post(f"{self.base_url}/auth/login", json={"username": user, "password": password})
        if response.status_code in (401, 403):
            raise ClientError(EXIT_CONNECT, "login", f"login rifiutato: HTTP {response.status_code}",
                              detail=response.text[:300],
                              hint="credenziali rifiutate: verificare username e password del .env e che "
                                   "l'utenza sia abilitata su Dashboards dal browser; non ripetere i tentativi "
                                   "di fila, per non bloccare l'utenza")
        if response.status_code != 200:
            raise ClientError(EXIT_CONNECT, "login", f"login fallito: HTTP {response.status_code}",
                              detail=response.text[:300])

    def query(self, index: str, operation: str, body: dict, params: str = "") -> dict:
        """POST <index>/<operation>?<params>. Solo ALLOWED_OPERATIONS e index validati."""
        if operation not in ALLOWED_OPERATIONS:
            raise ValueError(f"operazione non ammessa: {operation}")
        if not INDEX_RE.match(index):
            raise ValueError(f"index non ammesso: {index}")
        if operation == "_search":
            # With per-document security of the Dashboards roles, the request cache of the cluster
            # returns counts and aggregations computed for other users: never the cache.
            params = "&".join(p for p in (params, "request_cache=false") if p)
        path = f"{index}/{operation}" + (f"?{params}" if params else "")
        if self.auth == "basic":
            response = self._post(f"{self.base_url}/{path}", data=json.dumps(body))
        else:
            response = self._post(f"{self.base_url}/api/console/proxy?path={quote(path, safe='')}&method=POST",
                                  data=json.dumps(body))
        if response.status_code == 403:
            raise ClientError(EXIT_QUERY, "forbidden", f"login riuscito, ricerca negata su {index}: HTTP 403",
                              detail=response.text[:500],
                              hint="il ruolo dell'utenza non copre questo index: usare un index pattern del "
                                   "registro (niente wildcard globali) o chiedere l'estensione del ruolo")
        if response.status_code != 200:
            raise ClientError(EXIT_QUERY, "query", f"ricerca fallita: HTTP {response.status_code}",
                              detail=response.text[:500])
        return response.json()


def open_client(cluster: dict, creds: dict[str, Any], root: Path, timeout: int = DEFAULT_TIMEOUT,
                attempts: int = 3) -> Client:
    """Login on the cluster; the session cookie lives only in memory, so expiry is never a problem."""
    import requests

    session = requests.Session()
    session.trust_env = False       # niente proxy ne' .netrc dall'ambiente
    session.headers.update({"osd-xsrf": "true", "Content-Type": "application/json"})
    cert_file = None
    if cluster.get("cert_file"):
        cert_file = (root / cluster["cert_file"])
        if not cert_file.is_file():
            raise ClientError(EXIT_CONNECT, "cert_missing",
                              f"certificato del cluster non trovato: {cluster['cert_file']}",
                              hint="esportarlo dal browser (formato PEM) e salvarlo in quel percorso")
        session.mount("https://", _pinned_adapter(cert_file))
    client = Client(cluster, session, timeout, attempts, cert_file)
    client.login(creds["user"], creds["password"])
    return client
