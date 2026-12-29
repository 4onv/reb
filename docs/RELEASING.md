# Releasing REB to PyPI

For the maintainer. No programming is needed, but follow the order. Parts 1 to 4 are done once.

How it works: when you publish a release on GitHub, GitHub builds and tests the package and
uploads it to PyPI. PyPI trusts this repository directly, so **there is no token or password to
create, copy or store**. If a page or a person asks you to paste a PyPI token somewhere, stop.

Button names on PyPI and GitHub change from time to time. The values in the tables do not.

## 1. Create a PyPI account

1. Register at <https://pypi.org/account/register/> and confirm your e-mail.
2. In **Account settings**, generate **recovery codes** and keep them somewhere safe outside your
   computer. Without them, losing your phone can mean losing the account.
3. Turn on **two-factor authentication** with an authenticator app or a security key.

## 2. Create the environment on GitHub

In the repository: **Settings → Environments → New environment**. Name it exactly `pypi`.

Then, on its page:
- Under **Required reviewers**, add yourself, and leave "Prevent self-review" off. Each upload then
  waits for your approval.
- Under **Deployment branches and tags**, choose selected tags and add the pattern `v*`.

## 3. Tell PyPI to trust the repository

Open <https://pypi.org/manage/account/publishing/>. Under "Add a new pending publisher", choose
**GitHub** and enter:

| Field | Value |
|---|---|
| PyPI project name | `reb-agents` |
| Owner | `samimeseik` |
| Repository name | `reb` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

Check each letter, then press **Add**.

"Pending" means the project does not exist yet; the first release creates it. **It does not
reserve the name.** If someone else publishes `reb-agents` first, you will need another name, so do
not wait long between this step and the release.

## 4. Turn on private security reports

**Settings → Advanced Security → Private vulnerability reporting → Enable.** `SECURITY.md` sends
people there.

## 5. Optional: rehearse on TestPyPI

TestPyPI is a separate practice site with its own account.

1. Register at <https://test.pypi.org/account/register/>.
2. On GitHub, create an environment named `testpypi`.
3. At <https://test.pypi.org/manage/account/publishing/>, add the same values as in part 3, but
   with the environment name `testpypi`.
4. On GitHub: **Actions → release → Run workflow**, on the branch `main`.

The page should appear at <https://test.pypi.org/project/reb-agents/>. A version number can be
uploaded there only once; a second rehearsal of the same version fails, and that is harmless.

## 6. Make a release

Before you start:
- The changes are merged into `main`, and the latest **ci** run on `main` is green.
- `__version__` in `src/reb/__init__.py` is the version you want. It is written nowhere else in the
  package.
- `CHANGELOG.md` has a section for that version. Replace "(unreleased)" in its heading with the date of
  the release, for example `## 0.2.0 (2027-01-15)`, and merge that into `main` first.

Then:

1. Open **Releases → Draft a new release**.
2. Under **Choose a tag**, type `v0.2.0` (the letter `v`, then the version) and choose to create it
   on publish. The target is `main`.
3. The title is `REB 0.2.0`. Paste the changelog section as the description.
4. Press **Publish release**. This starts the upload.
5. Open **Actions → release**. When the **build**, **test** and **check** jobs are green, press **Review deployments**, select
   `pypi` and approve.

## 7. Check it

1. Open <https://pypi.org/project/reb-agents/>. Look at the version, and click a few links.
2. In a new terminal:

   ```bash
   python3 -m venv check-reb && source check-reb/bin/activate
   pip install "reb-agents[mcp,excel,pdf]"
   reb --version
   ```

   It should print `reb 0.2.0`. A new release can take a few minutes to appear.
3. Run the "First run" block from the README.
4. After the first release, shorten the install section in `README.md` and `README.ar.md`: PyPI
   first, and without the "once version 0.2.0 is published" note.

## 8. If something goes wrong

| What you see | What to do |
|---|---|
| "The release tag is … but the package version is …" | Nothing was uploaded. Delete the release and its tag on GitHub, correct the tag or the version, and publish again |
| A test or build step is red | Nothing was uploaded. Fix it on `main`, delete the release and its tag, and publish again |
| `invalid-publisher` in the **publish** job | A value in part 3 differs from the table. Correct it on PyPI, then press **Re-run failed jobs** |
| "File already exists" | That version is already on PyPI. A version can never be uploaded twice. Raise the version and release again |
| The release is on PyPI but broken | Yank it (below), then release a fixed version such as `0.2.1` |

**Yank, do not delete.** On PyPI: **Your projects → reb-agents → Manage → Releases → Options →
Yank**, and give the reason. New installs then skip that version, while anyone who asked for exactly
that version can still install it. Yanking can be undone. Deleting cannot, and the deleted version
number can never be used again.

**If private data was published by mistake**, yanking is not enough, because the files stay
downloadable. Delete that release on PyPI, and treat the data as public, since copies may exist.

**If you suspect someone else got into your account**, change the password, check the two-factor
devices, and remove the publisher at the page in part 3 before anything else.
