"""Checks for every profile in src/reb/profiles/ and for the template in docs/.
If you contributed a profile and this failed, the message says which file and question to fix.
The rules are explained in docs/PROFILE_GUIDE.md (Arabic: docs/PROFILE_GUIDE.ar.md)."""

import re
from pathlib import Path

import pytest
import yaml

from reb.domain.errors import RebError
from reb.domain.models import Grade, Layer, Mode
from reb.profiles import Profile, ProfileItem, load_profile

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "docs" / "profile-template.yaml"
FOLDER = ROOT / "src" / "reb" / "profiles"
SHIPPED = sorted(FOLDER.glob("*.yaml"))
CASES = {"happy_path", "exception_rework", "peak_load", "staff_absence", "supplier_failure"}
ARABIC = re.compile(r"[\u0600-\u06FF]")


def problems(path: Path) -> list[str]:
    """Everything wrong with a profile file, in plain words."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"the file is not valid YAML: {exc}"]
    if not isinstance(data, dict):
        return ["the file must start with 'id:', 'name:' and the other fields of the template"]
    out = []

    def check(ok: object, message: str) -> None:
        if not ok:
            out.append(message)

    def one_of(value: object, allowed: set[str], where: str) -> None:
        check(isinstance(value, str) and value in allowed, f"{where} is {value!r}; allowed: {', '.join(sorted(allowed))}")

    for key in set(data) - set(Profile.model_fields):
        out.append(f"unknown field '{key}' (misspelled?)")
    check(data.get("id") == path.stem or path == TEMPLATE, f"id must equal the file name: '{path.stem}'")
    check(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(data.get("id"))), "id: small English letters, digits and hyphens only")
    for key in ("name", "description"):
        check(str(data.get(key) or "").strip(), f"'{key}' is missing")
    check(ARABIC.search(str(data.get("name_ar") or "")), "'name_ar' is missing or not in Arabic")
    modes = data.get("allowed_modes") or []
    check(modes, "'allowed_modes' is missing")
    for mode in modes:
        one_of(mode, {m.value for m in Mode}, "allowed_modes")
    items = data.get("items") or []
    check(items, "there are no questions under 'items'")
    seen = set()
    for number, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            out.append(f"question {number}: not a list of fields; check the indentation")
            continue
        where = f"question {number} ({item.get('id')})"
        for key in set(item) - set(ProfileItem.model_fields):
            out.append(f"{where}: unknown field '{key}' (misspelled?)")
        check(re.fullmatch(r"[a-z0-9]+\.[a-z0-9]+([-_][a-z0-9]+)*", str(item.get("id"))),
              f"{where}: id must look like 'fin.bank-match'")
        check(item.get("id") not in seen, f"{where}: this id is used twice")
        seen.add(item.get("id"))
        one_of(item.get("layer"), {x.value for x in Layer}, f"{where}: layer")
        one_of(item.get("required_grade"), {g.value for g in Grade}, f"{where}: required_grade")
        check(str(item.get("question") or "").strip().endswith("?"), f"{where}: 'question' must be an English question ending in ?")
        arabic = str(item.get("question_ar") or "").strip()
        check(ARABIC.search(arabic) and arabic.endswith("؟"), f"{where}: 'question_ar' must be an Arabic question ending in ؟")
        cases = item.get("cases") or []
        for case in cases:
            one_of(case, CASES, f"{where}: cases")
        check(bool(cases) == bool(item.get("obligation")), f"{where}: 'obligation: true' and 'cases' go together")
        hints = item.get("hints") or []
        check(isinstance(hints, list) and all(isinstance(h, str) and h.strip() for h in hints),
              f"{where}: every hint must be plain text (put quotes around it if it contains ': ')")
    return out


def misnamed(folder: Path) -> list[str]:
    """Files REB would silently ignore: only names ending in .yaml are read."""
    return sorted(p.name for p in folder.iterdir()
                  if p.suffix != ".yaml" and p.name not in ("__init__.py", "__pycache__", ".DS_Store"))


def test_profile_files_end_in_yaml(tmp_path):
    assert not misnamed(FOLDER), f"rename to <id>.yaml: {misnamed(FOLDER)}"
    for name in ("good.yaml", "a.yml", "b.yaml.txt", "c"):
        (tmp_path / name).write_text("id: x")
    assert misnamed(tmp_path) == ["a.yml", "b.yaml.txt", "c"]


@pytest.mark.parametrize("old, new, expected", [
    ("layer: finance", "layer: money", ["question 1 (fin.bank-match)", "'layer' is 'money'", "'finance'"]),
    ("hints: [interview with", "hints: [interview: with", ["question 2 (fin.unmatched)", "'hints'", "double quotes"]),
    ("question: Which bank", "question: Bank: which", ["line 19", "double quotes"]),
    ("name: Bank", "nme: Bank", ["'name' is missing"]),
    ("allowed_modes: [self, engaged]", "allowed_modes: [private]", ["'allowed_modes' is 'private'", "'public'"]),
    ("obligation: true", "obligation: maybe", ["'obligation' is 'maybe'; it must be true or false"]),
])
def test_loader_explains_mistakes_in_plain_words(tmp_path, old, new, expected):
    text = TEMPLATE.read_text(encoding="utf-8")
    assert old in text
    broken = tmp_path / "my-profile.yaml"
    broken.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(RebError) as err:
        load_profile(str(broken))
    assert err.value.code == "invalid_profile"
    assert [e for e in ["my-profile.yaml", *expected] if e not in str(err.value)] == [], str(err.value)


@pytest.mark.parametrize("path", [*SHIPPED, TEMPLATE], ids=lambda p: p.stem)
def test_profile_is_valid(path):
    found = problems(path)
    assert not found, f"{path.name}:\n- " + "\n- ".join(found)
    load_profile(str(path))  # and the real loader accepts it


@pytest.mark.parametrize("old, new, message", [
    ("layer: finance", "layer: money", "layer is 'money'"),
    ("required_grade: B", "required_grades: B", "unknown field 'required_grades'"),
    ("required_grade: B", "required_grade: F", "required_grade is 'F'"),
    ("؟", ".", "question_ar"),
    ("allowed_modes: [self, engaged]", "allowed_modes: [private]", "allowed_modes is 'private'"),
    ("happy_path", "normal_day", "cases is 'normal_day'"),
    ("id: fin.unmatched", "id: fin.bank-match", "used twice"),
])
def test_mistakes_are_reported(tmp_path, old, new, message):
    text = TEMPLATE.read_text(encoding="utf-8")
    assert old in text
    broken = tmp_path / "my-profile.yaml"
    broken.write_text(text.replace(old, new), encoding="utf-8")
    assert any(message in p for p in problems(broken)), problems(broken)
