"""An agent may be steered by text in a document, so the MCP server limits where it writes and reads."""

import asyncio
import json
import os

import pytest

pytest.importorskip("mcp")


@pytest.fixture
def call(ledger, monkeypatch):
    from reb.mcp_server import build_server

    monkeypatch.setenv("REB_WORKSPACE", str(ledger.workspace))
    monkeypatch.delenv("REB_READ_ROOTS", raising=False)
    server = build_server()

    def run(tool, **args):
        result = asyncio.run(server.call_tool(tool, args))
        content = getattr(result, "content", None) or (result[0] if isinstance(result, tuple) else result)
        return json.loads(content[0].text)

    return run


@pytest.mark.parametrize("tool, field", [("render_report", "out_path"), ("render_blueprint", "md_path"),
                                         ("render_blueprint", "html_path"), ("render_blueprint", "pdf_path")])
def test_output_stays_in_the_workspace(call, ledger, tmp_path_factory, tool, field):
    outside = tmp_path_factory.mktemp("elsewhere")
    (ledger.workspace / "link").symlink_to(outside)
    for bad in (str(outside / "x.md"), "../x.md", "link/x.md", ".reb/ledger.json", "."):
        assert call(tool, **{field: bad})["error"] == "path_outside_workspace", bad
    assert list(outside.iterdir()) == []


def test_existing_files_are_replaced_only_on_request(call, ledger):
    mine = ledger.workspace / "report.md"
    mine.write_text("my notes")
    assert call("render_report", out_path="report.md")["error"] == "file_exists"
    assert mine.read_text() == "my notes"
    assert call("render_report", out_path="report.md", overwrite=True)["written"] == str(mine.resolve())
    assert mine.read_text() != "my notes"
    assert call("render_blueprint", md_path="new.md")["md"].endswith("new.md")


def test_read_roots_limit_what_can_be_ingested(call, tmp_path_factory, monkeypatch):
    allowed, other = tmp_path_factory.mktemp("allowed"), tmp_path_factory.mktemp("other")
    for folder in (allowed, other):
        (folder / "a.txt").write_text(f"text in {folder.name}")
    (allowed / "link.txt").symlink_to(other / "a.txt")
    args = {"custody": "subject_held", "origin_party": "owner"}
    monkeypatch.setenv("REB_READ_ROOTS", os.pathsep.join([str(allowed), "/nonexistent"]))
    assert call("ingest_source", path=str(allowed / "a.txt"), **args)["created"] is True
    for bad in (other / "a.txt", allowed / "link.txt", allowed / ".." / other.name / "a.txt"):
        assert call("ingest_source", path=str(bad), **args)["error"] == "path_not_allowed"
    assert call("inspect_coverage", profile=str(other / "p.yaml"))["error"] == "path_not_allowed"
    monkeypatch.delenv("REB_READ_ROOTS")
    assert call("ingest_source", path=str(other / "a.txt"), **args)["created"] is True
