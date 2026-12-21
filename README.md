# Achievement Ledger

Read the achievement cards GitHub actually displays on a profile. Keep a small local record of the names and tiers without storing page HTML or a GitHub token.

![Example archive with a Pull Shark history and two tier changes](examples/explorer.png)

[Explore an archive offline](#explore-an-archive-in-a-browser) or [verify an award history](#check-when-a-badge-first-appeared).

Download the [interactive sample archive](https://github.com/RChefo/achievement-ledger/releases/latest/download/sample-archive.html) and open it in a browser. It contains fictional readings and needs no account or Python installation.

## Quick start

To explore the full workflow without signing in, follow the [offline walkthrough](examples/README.md). It includes two synthetic pages and expected results.

Download [achievement-ledger.pyz](https://github.com/RChefo/achievement-ledger/releases/latest/download/achievement-ledger.pyz) and use Python 3.10 or newer. No installation is required. Replace `octocat` with your username.

```sh
python achievement-ledger.pyz scan octocat
```

The examples below run from a source checkout. With the single-file download, replace `python -m ledger` with `python achievement-ledger.pyz`.

```sh
python -m ledger scan octocat
python -m ledger scan octocat --json
```

The default scan makes one public request to the [Achievements tab](https://github.com/octocat?tab=achievements). To work offline, save the HTML of your own Achievements tab and read it locally.

On Windows, use `--save` for a portable UTF-8 JSON file. Ledger also reads JSON redirected by Windows PowerShell and saved pages with a UTF-16 byte order mark. The input limits apply to bytes on disk.

If a converted page fails the title check, use the original HTML. When reading a UTF-8 file in Windows PowerShell, specify `Get-Content -Encoding UTF8` to preserve the title separator.

```sh
python -m ledger scan octocat --from-html profile.html
```

### Install from a checkout

To keep a named command in a virtual environment, activate that environment and run `python -m pip install .` from the repository root. This installs the console command and the report stylesheet. Building the package needs setuptools. The installed CLI uses the standard library at runtime.

```sh
achievement-ledger --version
achievement-ledger guide
```

## Check when a badge first appeared

`python -m ledger award octocat pull-shark` checks the public cards and requests the detail view of that one visible badge. The timestamp refers to the initial award, even if the current tier is higher. `--json` provides the original time in UTC, current tier and the GitHub link. Event links and collaborator names are omitted.

To verify all visible cards, run `python -m ledger verify octocat`. This makes one public request for the profile and one per badge. It checks the badge names, first unlock dates, tier counts and number of history entries. If a card and its detail view disagree, the command stops before printing a partial report.

The numbers in parentheses are milestones explicitly shown in GitHub's English history. For example, a history ending with `Silver (128)` for Pull Shark confirms the event at 128. It does not reveal the current count. Missing numbers stay blank or `null` in `--json` output. The verification report is separate from a snapshot and omits event URLs and co-author identities.

## Track changes over time

Save a baseline, take another snapshot after contributing and compare the two offline.

```sh
python -m ledger scan octocat --save before.json
python -m ledger scan octocat --save after.json
python -m ledger diff before.json after.json
```

An existing file is never overwritten. The comparison checks the account and timestamps. A change from Bronze to Silver appears as an upgrade. A newly visible card could have been unhidden. A card that disappears is reported as no longer visible. Add `--json` to `diff` to consume the changes in another tool.

For snapshots taken with `progress`, add `--activity` to see increases and decreases in shared counts. The default `diff --json` stays a list of badge changes. With both flags it returns an object with `badges`, `activity` and `comparable` fields. An unavailable count never becomes a zero.

```sh
python -m ledger diff earlier.json later.json --activity
```

### Review a collection

Use `--archive` instead of `--save` to let Ledger name the file and separate accounts. It creates a per-user folder and refuses a second reading at the same timestamp or an older reading. Each run takes one snapshot. No background process is started.

```sh
python -m ledger scan octocat --archive records
python -m ledger timeline records/user-octocat
```

`progress` also supports `--archive`. Keep the archive outside shared folders and version control.

Keep one account's snapshots together in a dedicated folder. Run `python -m ledger timeline snapshots` for the baseline and each subsequent change. Use `--json` for structured output. Dates are normalized to UTC. Offline scans use the time the HTML was read.

The timeline checks every top-level JSON file. It ignores identical copies and stops if the folder contains mixed profiles, invalid records or conflicting readings at the same time.

## Estimate the distance to Gold

For your own account, sign in with [GitHub CLI](https://cli.github.com/) and substitute its active username.

```sh
python -m ledger progress octocat --save progress.json
```

`progress` uses `gh` to check the authenticated account and read aggregate activity through GitHub GraphQL. Keep this file private. The total number of merged PRs can include private work. The snapshot stores no repository names or discussion text.

| Achievement | Base | Bronze | Silver | Gold | Activity used |
| --- | ---: | ---: | ---: | ---: | --- |
| Pull Shark | 2 | 16 | 128 | 1,024 | Merged PRs you opened |
| Pair Extraordinaire | 1 | 10 | 24 | 48 | Eligible coauthored PR count unavailable |
| Galaxy Brain | 2 | 8 | 16 | 32 | Public accepted replies outside [GitHub Community](https://github.com/orgs/community/discussions/106536) |
| Starstruck | 16 | 128 | 512 | 4,096 | Most stars on one public, owned, non-fork repository |

The [tier estimates](https://github.com/Schweinepriester/github-profile-achievements#tiers) are community observations. Eligibility can differ from visible activity. The tool never infers that a tier was awarded from a count. It reads the profile for that.

Use `progress octocat --public-prs` to count only merged PRs in repositories currently public. This adds a paginated lookup of repository visibility. A change of scope can make a large difference. Comparisons skip the PR delta if the scopes differ, and historical snapshots without a scope keep the default count. This filter cannot determine which contributions GitHub credits.

Use `progress octocat --independent-answers` for a narrower view of public answers. It omits discussions you opened and answers you selected. It also omits selections that cannot be linked to a GitHub user. The question author can accept your reply, or another user with the appropriate permissions can do so. Ledger requests no names for either person. See [who can mark an answer](https://docs.github.com/en/discussions/collaborating-with-your-community-using-discussions/participating-in-a-discussion#marking-a-comment-as-an-answer).

You can combine both filters. The answer filter records `answer_scope` in the snapshot. Ledger skips answer deltas across scopes. The stricter count measures a particular kind of participation. GitHub has not published the exact award criteria.

If `progress` fails, run `gh auth status --hostname github.com` to confirm the active account. The command stops on partial responses or malformed counts. It never treats an unavailable page of results as zero activity. The offline commands remain usable without GitHub CLI.

## Check one project for questions and collaboration

With GitHub CLI signed in, give the name of one public repository you own. Use just its name without the owner.

```sh
python -m ledger project my-project
python -m ledger project my-project --json
```

This read-only check lists open, unlocked, unanswered discussions started by others in categories that accept answers. It also counts stars, open issues and PRs, merged PRs you opened, and merged PRs with at least one commit that links both you and someone else. Separate commits by different people do not establish joint authorship.

Ledger pages through merged PRs and eligible discussion lists. To limit API cost it examines up to 20 commits per PR and 10 authors per commit. If it cannot confirm joint work and encounters an unlinked author or a truncated list, it counts the PR as inconclusive. Large repositories may need many requests. The command omits titles, bodies and contributor names.

These are project observations. GitHub decides which events qualify for achievements. Project JSON is separate from profile snapshots.

## Export a spreadsheet table

```sh
python -m ledger csv records/user-octocat milestones.csv
python -m ledger csv progress.json latest.csv
```

The UTF-8 CSV contains one row per reading for every tracked milestone and each additional visible card. Filter on the achievement column and sort by UTC timestamp. A blank count means the measurement was unavailable. A measured zero remains 0. The file omits the username but can contain private activity totals.

## View or print a report

```sh
python -m ledger report progress.json report.html
python -m ledger report records/user-octocat history.html
```

Open the resulting file in a browser. The report works offline with no JavaScript or external assets. Use the browser's print dialog to save a PDF. A snapshot from `scan` shows the same milestones with unavailable counts clearly marked. The report includes the account name and any aggregate counts from the snapshot. Review it before sharing.

A folder report starts with the newest snapshot, then shows net activity changes between the first and last measurements and every observed badge change in between. Redaction omits the history.

For a copy without the username, profile link, scan time, input source or activity totals, use a neutral filename and request redaction.

```sh
python -m ledger report progress.json summary.html --redact
```

Redaction omits those fields from the file itself. The combination of badges can still identify someone, and a saved signed-in page can include hidden cards. Check the list before sharing.

## Explore an archive in a browser

```sh
python -m ledger explore --example sample.html
python -m ledger explore --archive records/user-octocat history-viewer.html
```

Open the new file locally. The first command builds a demo using fictional records. The second embeds one account's readings. Keep this file private. It includes the account, timestamps, badges and measured totals for every reading.

Choose an achievement to see the trend and the newest observations. The chart spaces readings equally and marks tier or visibility changes in orange. The table lists exact values and changes relative to the previous reading. Select **Only tier or visibility changes** to find transitions even where counts are missing. A blank comparison means the data is missing or its scope changed.

The explorer runs JavaScript in the file without fetching assets or contacting GitHub. For printing, redaction or browsers with scripts turned off, use `report`.

## Summarize visible tiers in Markdown

```sh
python -m ledger markdown progress.json
python -m ledger markdown progress.json --link-profile --out summary.md
```

The first form prints a compact table with no username, timestamp or contribution totals. The second creates a new file and links each card to its public detail page. Only a public snapshot can be linked. Both forms are offline and publish nothing. Check whether you want to share the badge combination.

## Look up a badge offline

See [Reading GitHub achievement evidence](docs/evidence.md) for worked examples, GitHub sources, and explanations of differences between profile history and activity totals.

Use `python -m ledger guide` for the full reference or `python -m ledger guide "Pull Shark"` for a single entry. The optional `--json` flag includes a source URL per badge. Historical and unconfirmed badges stay separate from ordinary milestones. The [community guide](https://github.com/4xmen/Get-Github-Achievements) is a useful introduction. Check the linked evidence for current availability.

## What a scan means

- **Base** means GitHub displays the card without a tier multiplier. Bronze, Silver and Gold come from the tier labels on the cards.
- A missing card may be hidden. A scan with no readable cards exits with an error so a blank or redesigned page cannot silently replace your record.
- Profile cards and API counts can update at different times. If a count reaches a milestone first, wait for the visible card to change before recording an award.
- A local scan records the time the file was read. The saved page may be older. Keep saved HTML private.
- The page layout can change. [GitHub explains how achievement visibility and eligibility work](https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements).

The reader does not edit repositories, generate activity or request credentials. The Python code uses only the standard library.

## Troubleshoot the installation

`python -m ledger doctor` checks the installed version, bundled styles and a sample parser input offline. Missing GitHub CLI is fine for offline use. To test public profile access and verify that the active CLI account matches, run `python -m ledger doctor --github octocat` with your own username. This optional mode contacts GitHub and requires `gh`.

The output omits account names, paths and raw API errors. Use `--json` for a structured diagnostic. Review the system and version details before sharing.

## Command output

Use `--json` with `scan`, `progress`, `diff`, `timeline` or `guide` for machine-readable output. Both `progress --json` and `scan --json` emit a single reusable snapshot. Archive paths and errors go to standard error. The exit status is 0 on success, 1 for data or connection errors and 2 for invalid command arguments.

## Development

See the [contribution guide](CONTRIBUTING.md) for safe example data, compatibility checks and how to submit a focused change.

Run `python -m unittest discover -v`. The tests use synthetic pages and require no network access. When reporting a parsing issue, share a minimal example with personal and private repository information removed.

To build from source, run `python build.py`. The archive and its SHA-256 checksum go to `dist/`. Each build uses a fixed list of runtime files and stable ZIP metadata. The test suite builds the application twice, compares the bytes and exercises the archive from an isolated directory.

The optional browser test uses Playwright with Chromium. Run `python tools/check_explorer.py` or pass `chrome` to use an installed Chrome channel. The browser runs offline against a fictional archive. This test is separate from the standard library suite.

For usage questions, use [Q&A](https://github.com/RChefo/achievement-ledger/discussions/categories/q-a). Please keep snapshots, profile HTML and account details private.

### Distribution checks

For a release, run `python release.py` from a clean checkout. This stages the wheel, portable application, fictional sample archive and a combined SHA-256 manifest in a new version directory under `dist/`. The staging command rejects unexpected archive entries, stale runtime files and an existing destination. It also requires the portable application to reproduce the built-in sample byte for byte. It never creates a tag or uploads anything.

Check an unpacked release directory with `sha256sum -c SHA256SUMS.txt` on Linux or `shasum -a 256 -c SHA256SUMS.txt` on macOS. On Windows, use `Get-FileHash -Algorithm SHA256` on each file and compare the hashes with the matching manifest entries.

CI runs on Linux, Windows and macOS. To repeat the packaging check in an active virtual environment, run `python build.py`, `python -m pip install --no-deps .` and `python -I tools/check_install.py`. The check uses a temporary directory and synthetic HTML. It compares the console command and the archive, including the rendered stylesheet.
