"""Profiles are configuration on top of the generic engine: a checklist of
questions, the evidence grade each needs, the modes it may run in, and which
items become reconstruction obligations."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, ValidationError

from ..domain.errors import RebError
from ..domain.models import Grade, Layer, Mode


class ProfileItem(BaseModel):
    id: str
    layer: Layer
    question: str
    question_ar: str | None = None
    required_grade: Grade = Grade.C
    obligation: bool = False
    cases: list[str] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)  # where the evidence usually is


class Profile(BaseModel):
    id: str
    name: str
    name_ar: str | None = None
    description: str
    allowed_modes: list[Mode]
    items: list[ProfileItem]

    def item(self, item_id: str) -> ProfileItem | None:
        return next((i for i in self.items if i.id == item_id), None)


def _builtin_dir() -> Path:
    return Path(str(resources.files(__package__)))


def list_profiles() -> list[Profile]:
    return [load_profile(p.stem) for p in sorted(_builtin_dir().glob("*.yaml"))]


def load_profile(name_or_path: str) -> Profile:
    path = Path(name_or_path)
    if not path.suffix:
        path = _builtin_dir() / f"{name_or_path}.yaml"
    if not path.exists():
        names = ", ".join(p.stem for p in _builtin_dir().glob("*.yaml"))
        raise RebError("unknown_profile", f"No profile '{name_or_path}'. Built-in profiles: {names}.")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        raise RebError("invalid_profile", f"{path.name} is not saved as UTF-8 text.") from None
    except yaml.YAMLError as exc:
        raise RebError("invalid_profile", f"{path.name}: {_explain_yaml(exc)}") from None
    if not isinstance(data, dict):
        raise RebError("invalid_profile", f"{path.name} must start with 'id:', 'name:' and the other profile fields.")
    try:
        return Profile.model_validate(data)
    except ValidationError as exc:
        raise RebError("invalid_profile", f"{path.name}: " + " ".join(_explain(e, data) for e in exc.errors())) from None


def _explain_yaml(exc: yaml.YAMLError) -> str:
    mark = getattr(exc, "problem_mark", None)
    where = f"line {mark.line + 1} cannot be read. " if mark else "it cannot be read. "
    return where + ("Check the spaces at the start of the line, and put double quotes around any text that contains "
                    "a colon followed by a space.")


def _explain(error: dict, data: dict) -> str:
    """One validation error in plain words, naming the question and the field."""
    loc = list(error["loc"])
    where = ""
    if loc[:1] == ["items"] and len(loc) > 1:
        item = data["items"][loc[1]]
        name = item.get("id") if isinstance(item, dict) else None
        where = f"question {loc[1] + 1}{f' ({name})' if name else ''}: "
        loc = loc[2:]
    field = next((str(part) for part in loc if isinstance(part, str)), "")
    if error["type"] == "missing":
        return f"{where}'{field}' is missing."
    if not field:
        return f"{where}expected fields such as 'id:' and 'question:'; check the indentation."
    if error["type"] == "enum":
        return f"{where}'{field}' is {error['input']!r}; allowed: {error['ctx']['expected']}."
    hint = ""
    if isinstance(error["input"], dict):
        hint = " Put double quotes around text that contains a colon followed by a space."
    wanted = {"string_type": "text", "list_type": "a list", "bool_parsing": "true or false",
              "bool_type": "true or false"}.get(error["type"], error["msg"])
    return f"{where}'{field}' is {error['input']!r}; it must be {wanted}.{hint}"
