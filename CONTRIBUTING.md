# Contributing

[العربية](CONTRIBUTING.ar.md)

You can write in Arabic or English, in issues and in pull requests.

## If you are not a programmer

REB needs people who know how accounting, manufacturing, hiring or any other work really
runs. Pick one:

| You want to | Do this |
|---|---|
| Suggest a checklist for your trade | Fill in the [new profile form](https://github.com/samimeseik/reb/issues/new?template=new-profile.yml). Arabic is enough |
| Write the checklist yourself | Follow the [profile guide](docs/PROFILE_GUIDE.md), then the steps below |
| Correct a question that is wrong or unclear in practice | Open the file in [`src/reb/profiles/`](src/reb/profiles), press the pencil icon and propose the change |
| Tell us how a real try went, good or bad | Fill in the [experience form](https://github.com/samimeseik/reb/issues/new?template=experience.yml) |

**Contribute a profile from the browser**

1. Create a free GitHub account and sign in.
2. Open [`src/reb/profiles/`](src/reb/profiles) and choose **Add file → Create new file**.
   GitHub makes your own copy (a "fork") if it needs to.
3. Name it `<id>.yaml`, paste the [template](docs/profile-template.yaml) and edit it.
4. Press **Commit changes**, then **Create pull request**. Say in one or two sentences what
   your experience with this work is.
5. A check runs on the file. For a first contribution the maintainer has to start it. If it
   fails, press **Details** next to the check marked ✗ (or open the **Checks** tab) and look for your
   file's name: the message names the question and field to fix. You can also just ask in the pull request.

A profile is reviewed for clear questions, realistic evidence and no overlap with an
existing profile. Expect questions about your reasons.

**Never include** real company documents, customer or employee names, or anything you were
told in confidence. Use invented examples.

[docs/community/STARTER_ISSUES.md](docs/community/STARTER_ISSUES.md) lists bounded tasks and
says which ones need programming.

## If you are a programmer

```bash
git clone https://github.com/samimeseik/reb && cd reb
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,mcp,excel,pdf]"
pytest -q tests audit/tests
REB=reb examples/furniture-workshop/run.sh
REB=reb examples/supplier-check/run.sh
```

The last two commands rewrite the examples' reports with today's date. Do not commit that change
unless the content changed too.

Rules of the codebase:

- **Layering:** `domain/` (records, grading, guardrails, ledger) → `providers/` (one source kind each) → `application/` (workflows shared by CLI and MCP) → `cli.py` and `mcp_server.py`. Domain code imports nothing from the layers above it.
- **Providers own parsing.** Consumers read a provider's normalized facts and never re-parse the raw source.
- **Grades are computed.** Never add a parameter that lets a caller choose a grade or a claim status.
- **Missing coverage is unknown.** A new analysis must report its limitations and must never claim absence from partial data.
- **No warranty language** in code-generated text. `check_vocabulary` exists for this reason.
- **Privacy:** new providers must return person names in `Extraction.names` so they are pseudonymized before storage. Never write raw personal data under `.reb/` without scrubbing it first.
- **Tests:** every guardrail and grading rule needs a test proving it refuses what it should.
- **Profiles:** `tests/test_profiles.py` checks them; the rules are in the [profile guide](docs/PROFILE_GUIDE.md).

Open an issue before a large change, so nobody builds something that will not be merged.

## For everyone

- One subject per pull request.
- All example data must be invented.
- If an AI tool wrote a substantial part of your contribution, say so, and check it yourself first.
- Contributions are under the [MIT licence](LICENSE).
- Report security or privacy problems privately: see [SECURITY.md](SECURITY.md).
- Behaviour: see the [code of conduct](CODE_OF_CONDUCT.md).
