# Helping with Milaan

Thank you. Bug reports from real offices are worth the most, then papers that Milaan reads badly, then code.

**Never put real papers in an issue** unless they are public and you may share them. No names, no account numbers, no signatures. A photo of an invented page with the same problem is perfect. Security problems go to [SECURITY.md](SECURITY.md), not into an issue.

## Report a problem

Say what you did, what you expected, what happened, and add the output of `./milaan.sh check`. The forms ask for this.

## Change the code

```bash
uv sync --extra engine                    # Python 3.12 or newer comes with it
(cd web && npm ci)                        # Node 22 or newer
uv run milaan demo                        # everything but the reader, on http://localhost:8000
```

How the parts fit together is in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

Before you open a pull request:

```bash
uv run pytest                             # server, jobs, reader, rules
sh tests/rules/run.sh                     # 5,000 invented bills against the rules
(cd web && npm run check && npx playwright test)
```

Three rules are not up for discussion, because the product stands on them:

1. **A figure counts only when something proves it**: a sum on the paper, a second paper, or a person. A model that says it is sure proves nothing.
2. **A clerk's mistake is a finding, never repaired.** Milaan shows what stands on the paper.
3. **People at a question never see the machine's guess.**

A change to a rule needs a test with an invented paper that fails without it. A change that touches reading needs the numbers before and after, from `results/`, also when they got worse. One change in one pull request.

New dependencies: only when a few lines of our own would not do, with a licence that fits Apache 2.0, and named in [NOTICE](NOTICE).

By sending a change you agree that it is published under the [Apache 2.0 licence](LICENSE).
