"""Masking and reduction of logs before they reach whoever reads them.

Everything that comes out of log_access.py (lines, errors, dumps) goes through `mask()`: emails, names in
structured fields and the personal-data patterns chosen in the configuration become placeholders with
a short hash (HMAC with a new key on every run: stable only within the same run, to
correlate lines without exposing the datum); tokens, JWTs, passwords and keys are replaced without a hash.

Personal-data patterns specific to a country or a customer are NOT hard-wired: they are named sets
(`PATTERN_SETS`) to activate with `log_access.mask_patterns` or custom regexes declared in
`log_access.mask_custom_patterns`. Without configuration only emails and person keys stay active. Personal data can be left in clear with an
explicit choice (`--no-mask`, `personal=False`); secrets always stay masked.

Here also live the functions that shorten logs without losing the meaning: message
schema (`template`), reduced stack trace (`trim_stack`), summary of JSON messages.
Standard library only.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets

# New on every run: hashes are not comparable between different runs.
MASK_KEY = secrets.token_bytes(16)

APP_PACKAGE = ""                # prefix of the application frames kept in shortened stack traces (empty: only the first frame)
APP_FRAMES = 3                  # application frames kept for every stack trace block

# Pattern opt-in (vedi PATTERN_SETS): codice fiscale e partita IVA italiani.
CF_RE = re.compile(r"\b[A-Z]{6}[0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]\b", re.IGNORECASE)
VAT_RE = re.compile(r"(?<![0-9A-Za-z])\d{11}(?![0-9A-Za-z])")     # also the numeric tax code of organizations
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]*")
AUTH_HEADER_RE = re.compile(r"\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{8,}", re.IGNORECASE)
# Opaque or truncated tokens (not complete JWTs): long strings with uppercase, lowercase and digits together.
# They do not touch uuids and trace ids (lowercase hex only) nor class names (no digits).
TOKEN_RE = re.compile(r"(?<![\w-])(?=[\w-]*[a-z])(?=[\w-]*[A-Z])(?=[\w-]*\d)[\w-]{20,}={0,2}")
# Secrets with a format of their own, the same that tools/docs/redact.py looks for in documents.
ADO_PAT_RE = re.compile(r"(?<![A-Za-z0-9])(?=[a-z2-7]*[2-7])[a-z2-7]{52}(?![A-Za-z0-9])")
VENDOR_TOKEN_RE = re.compile(r"\b(?:gh[po]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|(?:AKIA|ASIA)[A-Z0-9]{16})\b")
PRIVATE_KEY_RE = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----[\s\S]*?(?:-----END (?:[A-Z0-9]+ )*PRIVATE KEY-----|$)")

# Person names in structured texts ("key":"value" or key=value): they have no recognizable
# format, they are recognized by the key. The quoted value may contain spaces and commas
# ("MARIO ROSSI,ANNA BIANCHI"). "name" alone is the name of services, categories, process types: it is
# masked only if the text also contains "surname".
PERSON_KEYS = (r"signer\w*|(?:note_?)?author|first_?name|last_?name|full_?name|"
               r"display_?name|user_?name|name_user|surname|nome|cognome")
SURNAME_RE = re.compile(r"\bsurname\b", re.IGNORECASE)
# Password in the user part of a URI: scheme://user:password@host (connection string of DB, broker, etc.).
URI_PASSWORD_RE = re.compile(r"(\b[A-Za-z][A-Za-z0-9+.-]*://[^:/\s@]*:)[^@\s/]+(@)")
SECRET_RE = re.compile(r"\b(password|passwd|pwd|secret|client_secret|api[_-]?key|access_token|refresh_token)"
                       r"([\"']?\s*[:=]\s*[\"']?)[^\s\"',;&}]+", re.IGNORECASE)


def _build_person_res(keys: str):
    quoted = re.compile(rf"([\"']?\b(?:{keys})[\"']?\s*[:=]\s*)([\"'])([^\"']*)\2", re.IGNORECASE)
    plain = re.compile(rf"(\b(?:{keys})\s*[:=]\s*)(?![\"'\s{{\[]|null\b|<)([^,;&}}\]\n]+)", re.IGNORECASE)
    return quoted, plain


PERSON_RES = _build_person_res(PERSON_KEYS)
PERSON_WITH_NAME_RES = _build_person_res(PERSON_KEYS + "|name")

PATTERN_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")


def tag(kind: str, value: str) -> str:
    digest = hmac.new(MASK_KEY, value.upper().encode(), hashlib.sha256).hexdigest()[:6]
    return f"<{kind}#{digest}>"


def valid_vat(digits: str) -> bool:
    """Check digit of the VAT number: avoids masking arbitrary 11-digit numbers."""
    total = 0
    for position, char in enumerate(digits[:10]):
        value = int(char)
        if position % 2:
            value = value * 2 - 9 if value > 4 else value * 2
        total += value
    return (10 - total % 10) % 10 == int(digits[10])


def mask_secrets(text: str) -> str:
    """Secrets and credentials: always masked, even with personal-data masking off."""
    text = PRIVATE_KEY_RE.sub("<CHIAVE-PRIVATA>", text)
    text = URI_PASSWORD_RE.sub(r"\1<SECRET>\2", text)
    text = JWT_RE.sub("<JWT>", text)
    text = AUTH_HEADER_RE.sub(lambda m: f"{m.group(1)} <TOKEN>", text)
    text = SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}<SECRET>", text)
    text = VENDOR_TOKEN_RE.sub("<TOKEN>", text)
    text = ADO_PAT_RE.sub("<TOKEN>", text)
    return TOKEN_RE.sub("<TOKEN>", text)


def _mask_with(spec: dict, text: str) -> str:
    check = spec.get("validator")
    return spec["regex"].sub(
        lambda m: tag(spec["kind"], m.group(0)) if check is None or check(m.group(0)) else m.group(0), text)


# Named sets of personal-data patterns, activatable from the configuration (`mask_patterns`).
PATTERN_SETS: dict = {
    "it-codice-fiscale": {"regex": CF_RE, "kind": "CF", "template": "cf"},
    "it-partita-iva": {"regex": VAT_RE, "kind": "PIVA", "validator": valid_vat, "template": None},
}

# Stato configurato (processo corrente): pattern attivi e chiavi di persona. Vedi configure().
_active: list = []
_person_pair = (PERSON_RES, PERSON_WITH_NAME_RES)


def configure(patterns=(), custom=None, person_keys=()) -> None:
    """Set the active personal-data patterns, the custom regexes and the additional person keys.

    patterns: names of PATTERN_SETS. custom: {name: regex}. person_keys: extra key names (literals).
    Called without arguments: only email and default person keys. Raises ValueError on invalid names or regexes.
    """
    global _active, _person_pair
    active = []
    for name in patterns or ():
        if name not in PATTERN_SETS:
            raise ValueError(f"unknown masking pattern: {name} (available: {', '.join(sorted(PATTERN_SETS))})")
        active.append(PATTERN_SETS[name])
    for name, expression in (custom or {}).items():
        if not PATTERN_NAME_RE.match(str(name)):
            raise ValueError(f"invalid pattern name (lowercase, digits, hyphens): {name}")
        try:
            compiled = re.compile(str(expression))
        except re.error as error:
            raise ValueError(f"invalid regex for the pattern {name}: {error}") from None
        active.append({"regex": compiled, "kind": str(name).upper(), "template": str(name)})
    extra = "|".join(re.escape(str(key)) for key in person_keys or ())
    _active = active
    suffix = f"|{extra}" if extra else ""
    _person_pair = (_build_person_res(PERSON_KEYS + suffix), _build_person_res(PERSON_KEYS + "|name" + suffix))


def mask_personal(text: str) -> str:
    """Dati personali: nomi nei campi strutturati, email e i pattern attivati in configurazione."""
    quoted, plain = _person_pair[1] if SURNAME_RE.search(text) else _person_pair[0]
    text = quoted.sub(lambda m: f"{m.group(1)}{m.group(2)}{tag('PERSONA', m.group(3)) if m.group(3) else ''}{m.group(2)}",
                      text)
    text = plain.sub(lambda m: f"{m.group(1)}{tag('PERSONA', m.group(2).strip())}", text)
    text = EMAIL_RE.sub(lambda m: tag("EMAIL", m.group(0)), text)
    for spec in _active:
        text = _mask_with(spec, text)
    return text


def mask(text: str, personal: bool = True) -> str:
    """Segreti sempre; dati personali salvo `personal=False` (scelta esplicita di chi invoca)."""
    text = mask_secrets(text)
    return mask_personal(text) if personal else text


# --- Schemi dei messaggi e stack trace ----------------------------------------------------------------------

UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE)
HEX_RE = re.compile(r"\b[0-9a-f]{16,}\b", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d+")
PLACEHOLDER_RE = re.compile(r"<[a-z][a-z0-9-]*>|[\"\\]")
FRAME_RE = re.compile(r"^\s+at\s")

JSON_SUMMARY_KEYS = ("msg", "err.type", "err.message", "err.statusCode", "method", "req_method", "url", "req_path",
                     "resp_status", "statusCode")


def nested(source, dotted: str):
    """Read 'kubernetes.container_name' both from nested fields and from dotted keys."""
    if not isinstance(source, dict):
        return None
    if dotted in source:
        return source[dotted]
    value = source
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def json_summary(text: str):
    """For JSON messages (structured loggers): the fields that say what happened, not the raw JSON."""
    if not text.startswith("{"):
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    parts = [f"{key}={value}" for key in JSON_SUMMARY_KEYS
             if (value := nested(data, key)) not in (None, "", {}, [])]
    return " ".join(parts) or None


def template(message) -> str:
    """Message schema: first line with personal data, ids, hex and numbers replaced by placeholders.

    Personal data must be removed BEFORE the numbers: a tax code with the digits already replaced would no longer be
    recognized by the masking and would partly come out in clear.
    """
    first = json_summary(str(message).strip()) or str(message).strip().split("\n", 1)[0]
    first = JWT_RE.sub("<jwt>", first)          # on the whole line: a truncated token would no longer be recognized
    first = AUTH_HEADER_RE.sub(lambda m: f"{m.group(1)} <token>", first)
    first = TOKEN_RE.sub("<token>", first)
    for spec in _active:
        if spec.get("template"):
            first = spec["regex"].sub(f"<{spec['template']}>", first)
    first = EMAIL_RE.sub("<email>", first)
    return NUMBER_RE.sub("<n>", HEX_RE.sub("<hex>", UUID_RE.sub("<id>", first)))[:200]


def literal(schema: str) -> str:
    """The longest fixed stretch of a schema (between placeholders and quotes), to use as a match phrase."""
    return max((part.strip(" :;,=[](){}'") for part in PLACEHOLDER_RE.split(schema)), key=len, default="")


def trim_stack(message: str, app_package: str = APP_PACKAGE) -> str:
    """Keep the exception lines, the first frame of each block and up to APP_FRAMES application frames."""
    lines = message.split("\n")
    if sum(1 for line in lines if FRAME_RE.match(line)) < 5:
        return message
    kept, in_block, app_kept, omitted = [], 0, 0, 0
    for line in lines:
        if not FRAME_RE.match(line):
            if omitted:
                kept.append(f"\t... {omitted} frame omessi")
            kept.append(line)
            in_block, app_kept, omitted = 0, 0, 0
            continue
        in_block += 1
        is_app = bool(app_package) and app_package in line
        if in_block == 1 or (is_app and app_kept < APP_FRAMES):
            kept.append(line)
            app_kept += is_app
        else:
            omitted += 1
    if omitted:
        kept.append(f"\t... {omitted} frame omessi")
    return "\n".join(kept)
