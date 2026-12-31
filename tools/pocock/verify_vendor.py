#!/usr/bin/env python3
"""
verify_vendor.py — check that a copy in vendor/<folder>/ is faithful to the declared commit.

For every line of MANIFEST.sha1 it recomputes the git fingerprint (blob SHA-1) of the file and compares it.
It reports missing files, files with a different fingerprint and files present but not declared.
With --clone it also compares the manifest with `git ls-tree` of a clone of the source repo
at the commit written in ORIGINE.md of the folder.

Usage:
  python3 tools/pocock/verify_vendor.py                              # mattpocock-skills (default)
  python3 tools/pocock/verify_vendor.py --vendor emilkowalski-skills
  python3 tools/pocock/verify_vendor.py --all                        # every vendor/ folder with MANIFEST.sha1
  python3 tools/pocock/verify_vendor.py --clone /path/to/clone
--vendor accepts a name (under vendor/) or a folder path.
Exit: 0 faithful copy, 1 differences. Stdlib only (+ git for --clone). No writes.
"""
import argparse
import hashlib
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
VENDOR_DIR = ROOT / "vendor"
DEFAULT = "mattpocock-skills"
VENDOR = VENDOR_DIR / DEFAULT
EXTRA_OK = {"LICENSE", "ORIGINE.md", "MANIFEST.sha1"}


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def resolve(name: str) -> pathlib.Path:
    p = pathlib.Path(name)
    return p if (p.is_absolute() or len(p.parts) > 1) else VENDOR_DIR / name


def manifest(vendor=VENDOR):
    rows = {}
    for line in (vendor / "MANIFEST.sha1").read_text(encoding="utf-8").splitlines():
        if line.strip():
            sha, path = line.split(None, 1)
            rows[path.strip()] = sha
    return rows


def verify(vendor, clone=None):
    if not (vendor / "MANIFEST.sha1").is_file():
        print(f"{vendor.name}: MANIFEST.sha1 assente")
        return 1
    rows = manifest(vendor)
    errors = []
    for path, sha in rows.items():
        f = vendor / path
        if not f.is_file():
            errors.append(f"mancante: {path}")
        elif blob_sha(f.read_bytes()) != sha:
            errors.append(f"modificato: {path}")
    present = {str(p.relative_to(vendor)) for p in vendor.rglob("*") if p.is_file()}
    for path in sorted(present - set(rows) - EXTRA_OK):
        errors.append(f"non dichiarato: {path}")

    if clone:
        m = re.search(r"`([0-9a-f]{40})`", (vendor / "ORIGINE.md").read_text(encoding="utf-8"))
        if not m:
            errors.append("ORIGINE.md: commit a 40 caratteri non trovato")
        else:
            commit = m.group(1)
            r = subprocess.run(["git", "-C", clone, "ls-tree", "-r", commit, "--", *rows],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                errors.append(f"clone: commit {commit[:7]} non leggibile ({r.stderr.strip()})")
            else:
                upstream = {l.split("\t", 1)[1]: l.split()[2] for l in r.stdout.splitlines()}
                for path, sha in rows.items():
                    if upstream.get(path) != sha:
                        errors.append(f"diverso dal commit {commit[:7]}: {path}")

    for e in errors:
        print(e)
    print(f"verify_vendor [{vendor.name}]: {len(rows)} file dichiarati, {len(errors)} differenze")
    return 1 if errors else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clone", help="local clone of the source repo (not allowed with --all)")
    ap.add_argument("--vendor", default=DEFAULT, help="cartella in vendor/ (nome o percorso)")
    ap.add_argument("--all", action="store_true", help="check every vendor/ folder with MANIFEST.sha1")
    a = ap.parse_args()
    if a.all:
        if a.clone:
            ap.error("--clone non si combina con --all")
        if not VENDOR_DIR.is_dir():
            print(f"verify_vendor: cartella {VENDOR_DIR.name}/ assente, nessuna copia da verificare")
            return 1
        dirs = sorted(d for d in VENDOR_DIR.iterdir() if (d / "MANIFEST.sha1").is_file())
        if not dirs:
            print(f"verify_vendor: nessuna cartella con MANIFEST.sha1 in {VENDOR_DIR.name}/")
        return 1 if [d for d in dirs if verify(d)] or not dirs else 0
    return verify(resolve(a.vendor), a.clone)


if __name__ == "__main__":
    sys.exit(main())
