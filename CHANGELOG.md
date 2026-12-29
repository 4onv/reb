# Changelog

Versions follow [Semantic Versioning](https://semver.org/). While the version starts
with `0.`, a minor release may change commands or the ledger format.

## 0.2.0 (unreleased)

This will be the first published version. The code called "v0.1" existed only in the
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

### Changed after a pre-release review
- **Privacy.** Phones and ids that were stored as written are now replaced: after a comma in a
  CSV, with Arabic digits, with 00 or no prefix, in groups, brackets or dots; Saudi, Emirati,
  Egyptian and Sudanese ids; IBANs in lower case or with dashes. Names in titles, notes, file names
  and crawled pages are covered. Ingesting a file again with `--name` cleans what is already stored.
- `.reb/` and the pseudonym map can be opened by their owner only, in existing workspaces too.
- **Chats.** Exports with two messages, or whose messages start late in the file, are recognized
  and need a consent reference like any other chat.
- **Files.** CSV and text in Turkish or Arabic Windows encodings are recognized, or `--encoding` is
  asked for. All sheets of a workbook are read. Word and Excel files that expand to more than
  100 MB, or 5 million cells, are refused.
- **Crawler.** The address actually connected to is checked, for robots.txt too; NAT64 and 6to4
  addresses are refused; an HTTP proxy is used only with `REB_ALLOW_PROXY=1`.
- **MCP.** Reports are written only inside the workspace, and replace an existing file only with
  `overwrite=true`. `REB_READ_ROOTS` can limit which files may be ingested.
- **Reports** list every ingested source, and the Arabic report explains obligations in Arabic.
- Digits inside a pseudonym no longer lower a grade, and quotes stay valid when a longer or shorter
  form of a name is learned later.
- Words such as كريم, job titles and place names are no longer taken for people.
- Errors in a profile name the question and the field.
- New example: `examples/supplier-check`.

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
