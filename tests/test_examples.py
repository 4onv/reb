"""The examples must run from a clean copy and give the reports that are in the repository."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def run(name, tmp_path):
    reb = Path(sys.executable).parent / "reb"
    if not shutil.which("bash") or not reb.exists():
        pytest.skip("needs bash and an installed reb command")
    copy = tmp_path / name
    shutil.copytree(EXAMPLES / name, copy, ignore=shutil.ignore_patterns("engagement", "report.*"))
    done = subprocess.run([str(copy / "run.sh")], env={**os.environ, "REB": str(reb)}, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return copy


def comparable(path: Path) -> str:
    """Without the report date and the pseudonyms, which are salted anew in every run, and the
    ids computed from them."""
    text = re.sub(r"\d{4}-\d\d-\d\d\n", "DATE\n", path.read_text(encoding="utf-8"), count=1)
    text = re.sub(r"\[([A-Z_]+)-[0-9a-f]{6}\]", r"[\1]", text)
    return "\n".join(sorted(re.sub(r"\b(ev|unk|clm)_[0-9a-f]{12}", r"\1", line) for line in text.splitlines()))


@pytest.mark.parametrize("name", ["furniture-workshop", "supplier-check"])
def test_example_gives_the_committed_reports(name, tmp_path):
    copy = run(name, tmp_path)
    for report in ("report.ar.md", "report.en.md"):
        assert comparable(copy / report) == comparable(EXAMPLES / name / report), report


def test_supplier_check_shows_the_gap_the_unknowns_and_no_personal_data(tmp_path):
    copy = run("supplier-check", tmp_path)
    english, arabic = ((copy / f"report.{lang}.md").read_text(encoding="utf-8") for lang in ("en", "ar"))
    assert "stated delivery_days (15 days) differ from the enacted delivery_days (24 days)" in english
    assert "المُعلَن: 25%، والفعلي: 82%" in arabic and "Why does" not in arabic
    assert english.count("| not covered |") == 13 and "Who owns the company" in english
    stored = "".join(p.read_text(encoding="utf-8") for p in copy.glob("engagement/*/.reb/text/*.txt"))
    assert "Dolap" in stored and "Selim" not in stored + english + arabic and "0532" not in stored
