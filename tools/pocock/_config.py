"""Read the registry and kanban paths from the engineering_practices block of factory.config.yaml."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULTS = {"kanban_path": "management/kanban", "analytics_path": "analytics/pocock-pilota"}


def settings(root=ROOT):
    """Values of engineering_practices.{kanban_path,analytics_path}; defaults if the config or keys are missing."""
    out = dict(DEFAULTS)
    cfg = pathlib.Path(root) / "factory.config.yaml"
    if cfg.is_file():
        try:
            import yaml
            block = (yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}).get("engineering_practices") or {}
            for k in out:
                if block.get(k):
                    out[k] = str(block[k])
        except Exception:
            pass
    return out
