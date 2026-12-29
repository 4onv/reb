# Starter issues

Ten bounded tasks, checked against the code of version 0.2.0. Five need no programming.
They are drafts for the maintainer to open as GitHub issues; before starting one, comment on
its issue (or open one) so two people do not do the same work.

Profile tasks follow the [profile guide](../PROFILE_GUIDE.md)
([العربية](../PROFILE_GUIDE.ar.md)). "The profile check" means the automatic check in
`tests/test_profiles.py`, which runs on every pull request.

---

## 1. Profile: month-end close in a small company

**Programming:** none. **Difficulty:** medium. **Knowledge:** accounting.

**Why.** No shipped profile covers bookkeeping. `sop-replication` asks for unit cost and
`dd-evidence` compares bank movements with invoices, but nothing asks how the books are closed:
cut-off, reconciliations, who posts corrections, how late the figures are.

**Files.** New `src/reb/profiles/month-end-close.yaml`; one row in the profile tables of
`README.md` and `README.ar.md`.

**Done when**
- 6 to 12 questions in Arabic and English, each with at least one hint naming a concrete record.
- At least two questions are about exceptions (late invoices, corrections after closing).
- No rule of a particular country unless the description names the country.
- The description says it gives no opinion on the accounts. The profile check passes.

## 2. Profile: machine maintenance in a factory or workshop

**Programming:** none. **Difficulty:** medium. **Knowledge:** maintenance or production.

**Why.** `factory-capacity` asks what a line can make, not how it is kept running. The existing profiles
only touch the subject: `sop-replication` names a maintenance log as a hint for the machine register, and
`factory-capacity` names a downtime log as a hint for output. No question asks about breakdowns, spare
parts, planned maintenance or who can repair what.

**Files.** New `src/reb/profiles/maintenance.yaml`; one row in both README profile tables.

**Done when**
- 6 to 12 bilingual questions, each with at least one hint.
- They cover breakdown records, spare parts, planned work, outside contractors and dependence on
  one technician.
- At least one question has `obligation: true` with the case `staff_absence`. The profile check
  passes.

## 3. Profile: a private school

**Programming:** none. **Difficulty:** medium. **Knowledge:** running or administering a school.

**Why.** The blueprint layer has a `school-training` archetype, but there is no profile for
schools; the README says so.

**Files.** New `src/reb/profiles/school.yaml`; one row in both README profile tables, and their
opening paragraphs, which say schools have no profile.

**Done when**
- 8 to 15 bilingual questions on enrolment, fees and collection, staffing, timetable, licensing
  and safeguarding.
- No question asks for data about an individual pupil. The profile check passes.

## 4. Hide people's names in customer columns

**Programming:** a little Python. **Difficulty:** easy to medium. **Knowledge:** what the columns are called in
the exports you use (Logo, Netsis, Mikro, a shop system, a clinic system…).

**Why.** REB hides every value in columns such as "employee name" or "اسم الموظف". A column such as
`customer_name` or "اسم العميل" is not on the list, because its values may be companies, whose names
should stay readable. So a person's name in it is stored as written, unless the name recognizer
happens to know it.

**Files.** `_PRIVATE_COLUMNS` in `src/reb/providers/spreadsheet.py`; `tests/test_privacy.py`; the Privacy
section of both READMEs if the behaviour they describe changes.

**Done when**
- The pull request proposes a rule for telling a person from a company in such a column (for example
  company words such as Ltd, A.Ş. or شركة) and says what it does when unsure.
- Tests use invented names in Arabic, Turkish and English, with at least two companies that stay readable.
- Customer totals and process mining still work on the same file.

## 5. Arabic wording for the facts REB writes itself

**Programming:** a little Python. **Difficulty:** easy. **Knowledge:** good formal Arabic.

**Why.** The annex of the Arabic report still has English sentences: the facts REB writes when it reads a
file or runs an analysis ("Process discovered from 8 cases…", "5 sales invoices, 3 counterparties…") and
their limitations. See the end of
[the supplier check report](../../examples/supplier-check/report.ar.md).

**Files.** `src/reb/application/report.py` (follow `_REASONS_AR` and `_reason`), `tests/test_sources.py`.

**Done when**
- The facts and limitations of tables, invoices, chats and process discovery appear in Arabic in the
  Arabic report, with the same numbers. The English report does not change.
- A test fails if one of these sentences reaches the Arabic report in English.
- Text written by the analyst is left as it is.

## 6. Arabic version of the legal and ethical guide

**Programming:** none. **Difficulty:** medium. **Knowledge:** good formal Arabic; legal or privacy
background helps.

**Why.** `docs/LEGAL.md` says what REB must not be used for and what consent is needed. It exists
in English only, yet the Arabic README sends readers to it.

**Files.** New `docs/LEGAL.ar.md`; the links to `docs/LEGAL.md` in `README.ar.md`; a language link
at the top of both guides.

**Done when**
- Every section is translated in meaning, with none dropped or softened.
- Law names keep their official Arabic name where one exists; otherwise the original name stays.
- It keeps the statement that this is orientation, not legal advice.

## 7. Equipment library: building-materials machines

**Programming:** none (one text file). **Difficulty:** medium. **Knowledge:** block, tile,
ready-mix or similar plants.

**Why.** The library has 23 machine types in furniture, food, textile, metal, plastics, printing
and general use. It has none for building materials.

**Files.** `src/reb/kernel/equipment.yaml`; the count "23" in `README.md` and `README.ar.md`.

**Done when**
- 3 to 6 machines with every field the existing entries have, in the same format.
- The pull request gives a source for each rate range (a public datasheet, or your own experience,
  said plainly).
- `tests/test_readme.py` passes, which checks the count.

## 8. Measure how many names REB misses

**Programming:** none for the sentences; a little Python for the count. **Difficulty:** medium.
**Knowledge:** Arabic, Turkish or Gulf/Sudanese naming habits.

**Why.** Names are found with a list and a few rules (`GIVEN_NAMES` in `privacy.py`). Nobody has
measured how many are missed. Names standing alone, and family names whose first name is not in
the list, are known misses.

**Files.** a new `tests/data/names.csv`, `tests/test_privacy.py`, `src/reb/domain/privacy.py`.

**Done when**
- At least 100 **invented** sentences, in at least two languages, mark every name they contain.
  No real person or real document.
- A test prints how many names were found and missed, and fails if the result gets worse.
- The READMEs' Privacy section gives the measured figure and its limits.

## 9. Find out what works on Windows

**Programming:** GitHub Actions and Python. **Difficulty:** medium.

**Why.** CI runs on Linux only, and many of the people REB is for use Windows. File locking is
already skipped there (`fcntl` in `src/reb/domain/ledger.py`), so two commands at once can lose
data. Nobody has recorded what else fails.

**Files.** `.github/workflows/ci.yml`, whatever fails, and the install section of both READMEs.

**Done when**
- The tests run on `windows-latest` in CI, and any skipped test says why.
- Arabic output of `reb report` can be redirected to a file without an error.
- The READMEs say what works on Windows and what does not.

## 10. A command that checks a profile: `reb profile-check FILE`

**Programming:** Python. **Difficulty:** easy to medium.

**Why.** The loader ignores misspelled fields: `required_grades: A` is dropped and the question
silently gets the default, `C`. Only the test suite catches this, and authors who are not
programmers do not run tests.

**Files.** `src/reb/profiles/__init__.py`, `src/reb/cli.py`, `tests/test_profiles.py`,
`docs/PROFILE_GUIDE.md`, `docs/PROFILE_GUIDE.ar.md`.

**Done when**
- The rules now in `problems()` in `tests/test_profiles.py` move into the package, and the tests
  use them from there.
- The command lists every problem in plain words and exits with an error code if there is one.
- Both guides show the command.
