# Try Ledger without an account

This walkthrough uses two synthetic GitHub pages. It requires no sign-in, network access or real activity. The HTML contains just the markup the parser reads.

Run each command from a source checkout with Python 3.10 or newer. Use a fresh output directory each time because Ledger preserves existing files. Windows users can replace `python` with `py` if needed.

## 1. Start with a known record

```sh
python -m ledger scan Sandpiper --from-html examples/first.html --archive demo
```

The archive contains one UTC-dated JSON file in `demo/user-sandpiper`. It records Pull Shark at Base and Quickdraw at Base. Keep real HTML captures separate from the archive.

## 2. Record a later observation

Run the next command at least one second later. The sample shows a tier change and a card disappearing from view.

```sh
python -m ledger scan Sandpiper --from-html examples/later.html --archive demo
python -m ledger timeline demo/user-sandpiper
```

The timeline should include these entries.

```text
pull-shark: upgraded (Base -> Bronze)
quickdraw: no longer visible (Base -> -)
```

The second entry only records a difference in visibility. The card might have been hidden. Dates on this timeline describe the local scans. Historical award dates must be checked separately against the live profile.

## 3. Inspect and share the result

```sh
python -m ledger report demo/user-sandpiper demo/history.html
python -m ledger report demo/user-sandpiper demo/summary.html --redact
python -m ledger csv demo/user-sandpiper demo/table.csv
```

Open both HTML files locally. The history includes both changes. The redacted summary excludes the name and timeline. Neither report has activity totals because these pages only describe badges. Blank activity cells in the CSV mean unmeasured.

## Move to real data

Use a fresh directory for your own readings. For a public check, drop `--from-html` and replace Sandpiper with your username. For activity totals, use `progress` with the active GitHub CLI account. Do not commit your local records or include them in a bug report.

See the [command overview](../README.md) for the available formats.
