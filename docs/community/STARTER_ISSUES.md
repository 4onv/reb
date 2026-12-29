# Starter issues

Ten bounded tasks, checked against the code of version 0.2.0. Seven need no programming.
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

**Why.** `factory-capacity` asks what a line can make, not how it is kept running. No profile
asks about breakdowns, spare parts, planned maintenance or who can repair what.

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

## 4. Say where the evidence is: `factory-capacity`

**Programming:** none. **Difficulty:** easy. **Knowledge:** production.

**Why.** Hints tell the user which record answers a question. Four of the six questions have none:
`ops.shifts`, `ops.utilities`, `quality.certs` and `supply.inputs`.

**Files.** `src/reb/profiles/factory-capacity.yaml`.

**Done when**
- Each of the four has 2 to 4 hints naming real records (for example a kind of register or bill),
  not general advice.
- At least one hint per question can be obtained without relying on the factory's own word.
- The pull request says, for each question, why these records and not others.

## 5. Say where the evidence is: `hiring-system`

**Programming:** none. **Difficulty:** easy. **Knowledge:** HR or recruitment.

**Why.** Four of the five questions have no hints: `hire.selection`, `hire.onboarding`,
`hire.pay` and `hire.retention`.

**Files.** `src/reb/profiles/hiring-system.yaml`.

**Done when**
- Each of the four has 2 to 4 hints naming real records.
- Hints for pay and retention use totals or anonymous lists where possible, not named employees.
- The pull request gives the reason for each choice in a sentence.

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

## 8. Name detection misses names, depending on the word before

**Programming:** Python, regular expressions. **Difficulty:** medium.

**Why.** This is a privacy gap. In `اتصل يوسف العلي أمس` the name is stored as written, while in
`ثم اتصل يوسف العلي أمس` it is found. `detect_person_names` reads words in pairs that do not
overlap, so the word before a name can swallow its first half. The same happens in Latin script:
`Contact Ahmed Hassan` finds nothing, `The manager Ahmed Hassan left` finds the name. Common names
such as عثمان and بشير are also missing from `GIVEN_NAMES`.

**Files.** `src/reb/domain/guardrails.py`, `tests/test_engine.py`.

**Done when**
- All four sentences above are handled, in tests that fail before the change.
- Names are found at the start, middle and end of a sentence in both scripts.
- Tests show ordinary sentences without names are still unchanged.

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
