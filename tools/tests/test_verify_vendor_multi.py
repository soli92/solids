"""Tests of verify_vendor with several copies in vendor/ (default, --vendor, --all, tampering)."""
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "pocock" / "verify_vendor.py"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def test_default_unchanged():
    r = run()
    assert r.returncode == 0, r.stdout
    assert "mattpocock-skills" in r.stdout and "0 differenze" in r.stdout


def test_vendor_emilkowalski():
    r = run("--vendor", "emilkowalski-skills")
    assert r.returncode == 0, r.stdout
    assert "9 file dichiarati" in r.stdout


def test_all():
    r = run("--all")
    assert r.returncode == 0, r.stdout
    assert "mattpocock-skills" in r.stdout and "emilkowalski-skills" in r.stdout


def test_tampered_file(tmp_path):
    copy_dir = tmp_path / "emilkowalski-skills"
    shutil.copytree(ROOT / "vendor" / "emilkowalski-skills", copy_dir)
    with open(copy_dir / "skills" / "break-ui" / "SKILL.md", "ab") as f:
        f.write(b"\nmodifica\n")
    r = run("--vendor", str(copy_dir))
    assert r.returncode == 1
    assert "modificato: skills/break-ui/SKILL.md" in r.stdout


def test_undeclared_file(tmp_path):
    copy_dir = tmp_path / "emilkowalski-skills"
    shutil.copytree(ROOT / "vendor" / "emilkowalski-skills", copy_dir)
    (copy_dir / "extra.md").write_text("x", encoding="utf-8")
    r = run("--vendor", str(copy_dir))
    assert r.returncode == 1
    assert "non dichiarato: extra.md" in r.stdout


def test_all_without_vendor_folder_no_traceback(tmp_path):
    """Derived factory updated before EP-090: vendor/ missing -> message and exit 1, not a crash."""
    tools = tmp_path / "tools" / "pocock"
    tools.mkdir(parents=True)
    shutil.copy(SCRIPT, tools / "verify_vendor.py")
    r = subprocess.run([sys.executable, str(tools / "verify_vendor.py"), "--all"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 1
    assert "Traceback" not in r.stderr
    assert "vendor/ assente" in r.stdout
