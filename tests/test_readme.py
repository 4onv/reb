"""The READMEs are also the PyPI page and the first thing a newcomer copies, so check
that their commands run, their links resolve and their counts are true."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
READMES = ["README.md", "README.ar.md"]
REPO_URL = re.compile(r"https://github\.com/samimeseik/reb/(?:blob|tree)/main/([^)#\s]+)")


def run_block(name, marker, tmp_path):
    """Run the block after `<!-- marker: … -->` in an empty folder, exactly as printed."""
    reb = Path(sys.executable).parent / "reb"
    if not shutil.which("bash") or not reb.exists():
        pytest.skip("needs bash and an installed reb command")
    text = (ROOT / name).read_text(encoding="utf-8")
    block = re.search(rf"<!-- {marker}:.*?-->\n```bash\n(.*?)```", text, re.S).group(1)
    env = {**os.environ, "PATH": f"{reb.parent}{os.pathsep}{os.environ['PATH']}"}
    done = subprocess.run(["bash", "-euc", block], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


@pytest.mark.parametrize("name", READMES)
def test_first_run_block_works_as_written(name, tmp_path):
    run_block(name, "first-run", tmp_path)
    report = (tmp_path / "first-run" / "report.md").read_text(encoding="utf-8")
    assert "**[C]**" in report
    # One item below the required grade, the other ten not covered, as the text says.
    below, missing = ("below required grade", "not covered") if name == "README.md" else ("أقل من الدرجة المطلوبة", "غير مغطّى")
    assert report.count(f"| {below} |") == 1 and report.count(f"| {missing} |") == 10


@pytest.mark.parametrize("name", READMES)
def test_walkthrough_ends_in_a_report_with_findings(name, tmp_path):
    run_block(name, "walkthrough", tmp_path)
    report = (tmp_path / "my-workshop" / "report.md").read_text(encoding="utf-8")
    findings = report.split("## Findings" if name == "README.md" else "## النتائج")[1].split("\n## ")[0]
    assert findings.count("**[C]**") == findings.count("**[D]**") == 1 and "14" in findings
    assert not [n for n in ("Layla", "Samer", "ليلى", "سامر") if n in report]


@pytest.mark.parametrize("name", READMES)
def test_links_work_on_pypi_and_point_to_real_files(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)]+)\)", text)
    assert [u for u in links if not u.startswith(("https://", "#"))] == [], "relative links break on PyPI"
    missing = [path for path in REPO_URL.findall(text) if not (ROOT / path).exists()]
    # audit/ is in the repository but not in the source archive.
    assert [p for p in missing if (ROOT / "audit").exists() or not p.startswith("audit")] == []


def test_counts_in_readme_are_true():
    pytest.importorskip("mcp")
    import asyncio

    from reb.archetypes import archetypes, modules
    from reb.kernel import equipment
    from reb.mcp_server import build_server

    tools = len(asyncio.run(build_server().list_tools()))
    en, ar = ((ROOT / n).read_text(encoding="utf-8") for n in READMES)
    assert f"\n{tools} tools:" in en and f"{tools} أداة" in ar
    assert f"{len(equipment())} machine types" in en and f"{len(equipment())} نوعاً من المكائن" in ar
    assert f"{len(modules())} composable modules" in en and f"{len(archetypes())} ready-made models" in en
