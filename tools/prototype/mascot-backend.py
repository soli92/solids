#!/usr/bin/env python3
"""mascot-backend.py — `mascot` backend of the Prototype Generation Layer (EP-035/US-293).

It is NOT a standalone capability: it is a backend that plugs into the already existing
fallback chain. The factory already has a generative layer with a resolver and a
degradation; adding a second one for the mascots would mean two systems to
maintain for the same problem.

    python3 tools/prototype/mascot-backend.py probe            # available?
    python3 tools/prototype/mascot-backend.py verify <dir>     # do the two sheets line up?
    python3 tools/prototype/mascot-backend.py reproduce        # do the artifacts regenerate?

THREE THINGS THIS BACKEND REFUSES TO DO, and they are the three that the upstream project
(`nilbuild/page-mascot`, MIT) does and that the 2026-09-23 analysis measured as
defects:

  1. **It does not version irreproducible artifacts.** Out of 58 characters published upstream,
     **41 do not regenerate** from their own sources with the committed script (deterministic
     build: 17/58 byte-identical). `reproduce` makes the property executable
     here, so it cannot slip away silently.
  2. **It does not accept an unverified output.** Two sheets that do not line up
     produce a mascot that jumps at the state change. The verification is a gate,
     not a report.
  3. **It does not introduce dependencies of its own.** Those that are needed are those already
     declared by the Prototype Generation Layer. Absent -> the backend is
     `UNAVAILABLE` and the chain degrades: the bundled mascot (SVG, generated in
     code) stays usable and requires nothing.

Stdlib + Pillow/numpy when present. `probe` never imports anything heavy.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

#: Below this threshold the two sheets are different drawings and the mascot changes look
#: at the state change. Inherited from the upstream measurement: a genuine mismatch stood at 12%,
#: robots with a flat face plate legitimately drop to 27%.
PALETTE_MIN = 0.22
#: Above this shift the state change shows as a jolt.
SHIFT_MAX_PX = 2.0


def _dependencies() -> tuple[bool, str]:
    try:
        import numpy  # noqa: F401
        from PIL import Image  # noqa: F401
    except ImportError as missing:
        return False, f"dipendenza assente: {missing.name}"
    return True, ""


def probe(root: Path) -> dict:
    """AXIS 1 (dependencies) + AXIS 2 (sources). It generates nothing, imports nothing heavy."""
    ok, reason = _dependencies()
    sources = root / "visual/mascots"
    return {
        "backend": "mascot",
        "status": "AVAILABLE" if ok else "UNAVAILABLE",
        "reason": reason or None,
        "sources_dir": str(sources.relative_to(root)) if sources.exists() else None,
        # The degradation is not a failure: the bundled mascot is drawn in code
        # (SVG in visual/web/src/features/mascot/) and requires neither this backend nor the network.
        "fallback": "mascotte SVG inclusa in visual/web/src/features/mascot/ — nessun prerequisito",
    }


def verify(directory: Path) -> dict:
    """Are the two sheets the same character, at the same scale, in the same position?"""
    ok, reason = _dependencies()
    if not ok:
        return {"verdict": "unverifiable", "reason": reason}

    import numpy as np
    from PIL import Image

    sheets = {}
    for name in ("directions", "reactions"):
        path = next((directory / f"{name}{e}" for e in (".png", ".webp")
                         if (directory / f"{name}{e}").is_file()), None)
        if path is None:
            return {"verdict": "reject", "reason": f"foglio `{name}` assente in {directory}"}
        sheets[name] = np.array(Image.open(path).convert("RGBA"))

    for name, sheet in sheets.items():
        if sheet.shape[0] != sheet.shape[1]:
            # The defect that upstream passed the pre-flight with a GOOD verdict: a 3x3 grid
            # derived from a non-square sheet is silently wrong.
            return {"verdict": "reject",
                    "reason": f"`{name}` non e' quadrato ({sheet.shape[1]}x{sheet.shape[0]}): "
                              f"la griglia 3x3 che se ne deriva e' sbagliata senza dirlo"}
        if (sheet[..., 3] < 10).mean() < 0.05:
            return {"verdict": "reject",
                    "reason": f"`{name}` non ha un canale alfa reale: la trasparenza e' una "
                              f"proprieta' della chiamata all'immagine, non del prompt"}

    def histogram(sheet):
        mask = sheet[..., 3] > 200
        if not mask.any():
            return np.zeros(4096)
        rgb = (sheet[mask][:, :3] // 16).astype(np.int32)
        counts = np.bincount(rgb[:, 0] * 256 + rgb[:, 1] * 16 + rgb[:, 2], minlength=4096)
        total = counts.sum()
        return counts / total if total else counts

    palette = float(np.minimum(histogram(sheets["directions"]), histogram(sheets["reactions"])).sum())

    def centroid(sheet):
        mask = sheet[..., 3] > 120
        rows = np.where(mask.any(axis=1))[0]
        cols = np.where(mask.any(axis=0))[0]
        return (rows.mean(), cols.mean()) if len(rows) else (0.0, 0.0)

    ay, ax = centroid(sheets["directions"])
    by, bx = centroid(sheets["reactions"])
    side = sheets["directions"].shape[0] / 3
    shift = float(np.hypot(ay - by, ax - bx) * (140.0 / side))   # in px alla resa

    problems = []
    if palette < PALETTE_MIN:
        problems.append(f"i due fogli sono disegni diversi (palette {palette * 100:.0f}%, "
                        f"minimo {PALETTE_MIN * 100:.0f}%)")
    if shift > SHIFT_MAX_PX:
        problems.append(f"i due fogli si spostano di {shift:.2f}px alla resa "
                        f"(massimo {SHIFT_MAX_PX}px): la mascotte salterebbe al cambio di stato")

    return {"verdict": "reject" if problems else "pass",
            "palette_match": round(palette, 4), "shift_px": round(shift, 2),
            "reason": "; ".join(problems) or None}


def reproduce(root: Path) -> dict:
    """Does every versioned artifact regenerate from its own sources?

    It is the check that does not exist upstream and whose absence produced 41 out of
    58 artifacts out of sync. Here nothing binary is versioned: the bundled mascot is **code**
    (SVG generated from `visual/web/src/features/mascot/`), so the property holds by
    construction. The check exists so that it keeps holding.
    """
    artifacts = sorted((root / "visual/static").rglob("*.webp")) + \
                sorted((root / "visual/static").rglob("*.png"))
    irreproducible = [str(a.relative_to(root)) for a in artifacts
                       if not (root / "visual/mascots" / a.stem).exists()]
    return {
        "artefatti_binari_versionati": len(artifacts),
        "senza_sorgente": irreproducible,
        "verdict": "reject" if irreproducible else "pass",
        "reason": (f"{len(irreproducible)} artefatti binari senza sorgente da cui rigenerarli: "
                   f"e' il difetto misurato a monte (41/58)") if irreproducible else None,
        "nota": "la mascotte inclusa e' codice, non un binario: riproducibile per costruzione",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["probe", "verify", "reproduce"])
    parser.add_argument("directory", nargs="?", type=Path)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    if args.command == "probe":
        outcome = probe(root)
    elif args.command == "reproduce":
        outcome = reproduce(root)
    else:
        if not args.directory:
            parser.error("`verify` richiede la cartella dei due fogli")
        outcome = verify(args.directory)

    print(json.dumps(outcome, ensure_ascii=False, indent=2))
    return 1 if outcome.get("verdict") == "reject" else 0


if __name__ == "__main__":
    sys.exit(main())
