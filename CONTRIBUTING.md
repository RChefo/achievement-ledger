# Contributing to Achievement Ledger

## Decide where to start

For a usage question, try the [offline walkthrough](examples/README.md) and ask in [Q&A](https://github.com/RChefo/achievement-ledger/discussions/categories/q-a). For a reproducible defect, include the smallest example you can. Suggest a change in [Ideas](https://github.com/RChefo/achievement-ledger/discussions/categories/ideas) when it would change existing output or the snapshot format.

A discrepancy between an activity total and a badge can be a timing or eligibility difference. Check the profile card before treating it as a parser error. Only GitHub can award the achievement.

## Keep examples safe to share

Use fictional names, dates and counts. Never attach saved GitHub pages, raw API results, private snapshot files, access tokens or local paths. To reproduce a parser error, start with the synthetic HTML in `examples/` and change only the markup that matters.

## Test a change

Run `python -m unittest discover -v` from the project root with Python 3.10 or newer. Tests must run offline and work in a temporary directory. Mock profile requests and `gh` calls. If you change the display of a badge, check both a visible card and a missing card.

- Keep changes for a single problem together, including the user-facing example and regression test.
- Keep files from previous releases readable. Document any intentional change to JSON or command exit codes.
- For a new runtime module or stylesheet, update the source list in `build.py` and check the installed distribution as described in the [README](README.md#distribution-checks).
- Preserve read-only operation. The tool should never post content, change settings or generate interactions.

## Submit a pull request

Explain the problem, the behavior after the change and the checks you ran. For genuinely shared work, agree on attribution with the people who contributed. Reviews and testing help even when you have no code to submit. Please avoid placeholder pull requests, unsolicited solicitations and requests for stars or accepted answers.
