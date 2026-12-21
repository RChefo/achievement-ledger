# Achievement Ledger

Read the achievement cards GitHub actually displays on a profile. Keep a small local record of the names and tiers without storing page HTML or a GitHub token.

## Quick start

With Python 3.10 or newer, run these commands from the repository root. Replace `octocat` with your username.

```sh
python -m ledger scan octocat
python -m ledger scan octocat --json
```

The default scan makes one public request to the [Achievements tab](https://github.com/octocat?tab=achievements). To work offline, save the HTML of your own Achievements tab and read it locally.

```sh
python -m ledger scan octocat --from-html profile.html
```

## Track changes over time

Save a baseline, take another snapshot after contributing and compare the two offline.

```sh
python -m ledger scan octocat --save before.json
python -m ledger scan octocat --save after.json
python -m ledger diff before.json after.json
```

An existing file is never overwritten. The comparison checks the account and timestamps. A change from Bronze to Silver appears as an upgrade. A newly visible card could have been unhidden. A card that disappears is reported as no longer visible. Add `--json` to `diff` to consume the changes in another tool.

## What a scan means

- **Base** means GitHub displays the card without a tier multiplier. Bronze, Silver and Gold come from the tier labels on the cards.
- A missing card may be hidden. A scan with no readable cards exits with an error so a blank or redesigned page cannot silently replace your record.
- A local scan records the time the file was read. The saved page may be older. Keep saved HTML private.
- The page layout can change. [GitHub explains how achievement visibility and eligibility work](https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements).

The reader does not edit repositories, generate activity or request credentials. It uses only the Python standard library.

## Development

Run `python -m unittest discover -v`. The tests use synthetic pages and require no network access. When reporting a parsing issue, share a minimal example with personal and private repository information removed.
