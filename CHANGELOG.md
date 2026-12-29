# Changelog

Versions follow [Semantic Versioning](https://semver.org/). While the version starts
with `0.`, a minor release may change commands or the ledger format.

## 0.2.0: first published release

Nothing was published before this version. The code called "v0.1" existed only in the
repository, without a tag, so everything below is new to anyone installing from PyPI.

### Evidence engine (v0.1 in the repository)
- Evidence grades A to E, computed from authority, custody and confidence.
- Source independence, stated-vs-enacted comparison, unknowns with revisions, obligation
  ledger, coverage across 11 layers, vocabulary guardrail, pseudonymization at ingest.
- Readers for text, Markdown, DOCX, PDF, images (OCR), CSV/XLSX, WhatsApp exports, UBL
  e-invoices and interview audio.
- Process discovery from tables and chats; invoice concentration.
- Command line, MCP server, agent skill, reports in Arabic and English.
- Profiles: `sop-replication`, `dd-evidence`, `factory-capacity`, `hiring-system`,
  `it-systems`, `desk-scan`.

### Blueprint layer (exploratory)
- Design kernel, organization families, equipment library, archetypes, hypotheses with
  computed confidence, redesign items and consistency checks.
- Website crawler that respects robots.txt.
- Blueprint report as Markdown, HTML and PDF, and the `blueprint` profile.

### Changed after the AI-run audit (`audit/`)
- An observation without a photo or count sheet is capped at grade B.
- The organization's own website, aliases and domains no longer count as independent.
- `ready` needs a recorded verification run (`reb verify`), distinct evidence per case and
  no blocking unknown on the layer.
- Evidence can be withdrawn (`reb retract`); whatever cites it is re-evaluated.
- Facts that go beyond their quote are graded down; near-duplicate sources are flagged.
- Weak evidence against a strong claim is `disputed_weak`, not `contradicted`.
- Chat exports are recognized by content, whatever the file extension.
- Names are looked for in all text, and tokens are salted per engagement.
- The crawler refuses private and loopback addresses.
- New `ngo-funder` profile.

### Fixed
- Names are found whatever word comes before them. Before, `Contact Ahmed Hassan` and
  `اتصل يوسف العلي` were stored as written. Joined Arabic particles (ويوسف، لأحمد), names of
  three words and عبد الـ… names are covered too.

### Removed
- The `process` extra. It installed pm4py (AGPL-3.0), which no code used.

### Known limits
- Whether REB gives better results than a careful agent with a plain evidence table has
  not been measured.
- Name detection is a heuristic and misses names. Pass `--name` for people you know are in
  a file, and check the stored text with `reb read`.
- Continuous integration runs on Linux only. Windows is untested, and there the ledger is
  not locked against two commands running at once.
- OCR, audio and extraction accuracy for Arabic and Turkish have not been measured.
