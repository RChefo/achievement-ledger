# Reading GitHub achievement evidence

Ledger uses three views. Start with `scan` for visible profile cards, `verify` for the history behind them, and `progress` for activity estimates. A missed threshold, an inaccessible event or an invisible card does not establish that GitHub lost a contribution.

[GitHub's profile reference](https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements) explains that exact eligibility rules are unpublished. Awards are automatic and Support cannot manually adjust them. Private contributions can count depending on profile settings. Ledger does not change those settings.

## What the numbers mean

These are the milestones observed in public histories or compiled by the community. Each row runs from Base to Gold. Follow the name to see the source.

| Badge | Base | Bronze | Silver | Gold | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| [Pull Shark](https://github.com/ljharb?achievement=pull-shark&tab=achievements) | 2 | 16 | 128 | 1,024 | Numbered merges of authored pull requests |
| [Galaxy Brain](https://github.com/ljharb?achievement=galaxy-brain&tab=achievements) | 2 | 8 | 16 | 32 | Numbered accepted answers |
| [Starstruck](https://github.com/torvalds?achievement=starstruck&tab=achievements) | 16 | 128 | 512 | 4,096 | Stars on one repository |
| [Pair Extraordinaire](https://github.com/Schweinepriester/github-profile-achievements#tiers) | 1 | 10 | 24 | 48 | Community estimates for shared commits in merged PRs |
| [Finishing Touch](https://github.com/dylanatsmith?achievement=finishing-touch&tab=achievements) | 1 | 4 | 16 | 32 | Numbered PRs improving GitHub's own UI |

For example, a reading of 132 merged PRs and a Pull Shark history ending at 128 can both be accurate. GitHub displays an event at each tier. It does not publish a live eligibility counter. For Pair Extraordinaire, even the [Gold history](https://github.com/Rongronggg9?achievement=pair-extraordinaire&tab=achievements) lists examples without ordinal counts.

## Why activity totals differ

### Merges and co-authorship

A [pull request can come from a branch in the same repository](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request). Opening a PR, reviewing one, and merging one that somebody else opened are different activities. Ledger measures merged PRs opened by the signed-in account. A public-only reading uses current visibility, which can change.

For work written together, GitHub supports [explicit co-author attribution](https://docs.github.com/en/pull-requests/how-tos/commit-changes/creating-a-commit-with-multiple-authors) and [applying review suggestions](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/incorporating-feedback-in-your-pull-request). In the second case, the person applying a suggestion and the person who wrote it can both receive authorship. Both routes require a real contribution. An account link shows attribution. GitHub determines award eligibility separately.

Run `project REPOSITORY` to check one public project. An unlinked author, truncated history or separate commits can explain why the number of PRs with confirmed joint work is lower than expected. Ledger never uses this single-project count as the account's eligible total.

### Discussion answers

[Discussion permissions](https://docs.github.com/en/discussions/collaborating-with-your-community-using-discussions/participating-in-a-discussion#marking-a-comment-as-an-answer) determine who can select a reply. The category must support answers. The original poster or someone with sufficient repository permissions can select a useful response. The category's display name can vary.

[GitHub Community stopped awarding achievements there in 2024](https://github.com/orgs/community/discussions/106536). Ledger excludes that venue. In your own project, look for real unanswered questions from others. The `--independent-answers` filter excludes discussions you started and answers you marked yourself. An unavailable selector also drops out of that count.

### Stars and transfers

The activity estimate is the highest star count among public, owned, non-fork projects. Adding stars across repositories would overstate the best single-project count. [GitHub transfers preserve stars](https://docs.github.com/en/repositories/creating-and-managing-repositories/transferring-a-repository), but the transfer documentation gives no assurance that an achievement follows the repository.

## Other cards

- **Quickdraw** records a closure within five minutes. **YOLO** records an unreviewed merge. These are single awards in [the community reference](https://github.com/Schweinepriester/github-profile-achievements#achievements). Follow the project's review rules.
- **Public Sponsor** records support through [GitHub Sponsors](https://docs.github.com/en/sponsors/sponsoring-open-source-contributors/sponsoring-an-open-source-contributor-through-github). An earlier award can remain visible after a sponsorship ends.
- **Finishing Touch** concerns GitHub's interface. [External eligibility remains unclear](https://github.com/orgs/community/discussions/212486). Ledger does not count ordinary frontend changes as progress toward it.
- **Arctic Code Vault Contributor** concerns the [February 2020 snapshot](https://archiveprogram.github.com/arctic-vault/). **Mars 2020 Contributor** concerns [specific software versions used by Ingenuity](https://docs.github.com/en/account-and-profile/reference/profile-reference#list-of-qualifying-repositories-for-mars-2020-helicopter-contributor-achievement). Both are historical. Several repository names in one timeline still represent a single award.
- **Heart On Your Sleeve** and **Open Sourcerer** appear in [older guides](https://github.com/4xmen/Get-Github-Achievements) as tests. The [community tracker](https://github.com/Schweinepriester/github-profile-achievements#disabled) reports them disabled. The same tracker identifies **Proxima** cards as internal milestones. Ledger does not project current progress for these.
- [Profile highlights](https://docs.github.com/en/account-and-profile/reference/profile-reference#displaying-badges-on-your-profile) such as Developer Program Member are separate from achievement tiers.

## If a reading looks wrong

1. Check the account with `doctor --github USER`. Open the profile's Achievements tab to confirm what is visible.
2. Use `verify USER` to compare the visible card with its history. A first unlock date belongs to the first award, even when a later tier is displayed.
3. Compare readings taken with the same filters. When investigating a discrepancy, keep private records local. A saved page can be older than its scan timestamp.
4. Let GitHub process genuine activity. Avoid repeated submissions, arranged engagement or extra accounts. See [GitHub's acceptable use policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies#4-spam-and-inauthentic-activity-on-github).
