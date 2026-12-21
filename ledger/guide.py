"""Offline badge reference. Each entry includes its evidence and availability."""
from .activity import TARGETS
from .profile import TIERS

TRACKER = "https://github.com/Schweinepriester/github-profile-achievements"
OFFICIAL = "https://docs.github.com/en/account-and-profile/reference/profile-reference"
GUIDE = {
    "pull-shark": ("Tiered", "Author pull requests that get merged.",
                   "https://github.com/ljharb?achievement=pull-shark&tab=achievements"),
    "pair-extraordinaire": ("Tiered", "Coauthor changes in merged pull requests with real collaborators.",
                            TRACKER + "#tiers"),
    "galaxy-brain": ("Tiered", "Have helpful replies accepted in eligible Q&A discussions.",
                     "https://github.com/ljharb?achievement=galaxy-brain&tab=achievements"),
    "starstruck": ("Tiered", "Earn stars on one repository. Stars across projects are separate.",
                   "https://github.com/torvalds?achievement=starstruck&tab=achievements"),
    "public-sponsor": ("Single", "Sponsor an eligible creator through GitHub Sponsors.",
                       "https://docs.github.com/en/sponsors"),
    "quickdraw": ("Single", "Close an issue or pull request within five minutes of opening.",
                  TRACKER + "#achievements"),
    "yolo": ("Single", "Merge your own PR without review where project rules permit it.",
             TRACKER + "#achievements"),
    "arctic-code-vault-contributor": ("Historical", "Contributed to the 2 February 2020 snapshot.",
                                      "https://archiveprogram.github.com/arctic-vault/"),
    "mars-2020-contributor": ("Historical", "Contributed to specific versions used by Ingenuity.",
                              OFFICIAL),
    "heart-on-your-sleeve": ("Unconfirmed", "No verified current path. Reported disabled.",
                             TRACKER + "#disabled"),
    "open-sourcerer": ("Unconfirmed", "No verified current path. Reported disabled.",
                       TRACKER + "#disabled"),
    "finishing-touch": ("Restricted scope", "GitHub UI quality merges. External eligibility is unclear.",
                        "https://github.com/dylanatsmith?achievement=finishing-touch&tab=achievements"),
    "proxima-pioneer": ("Internal", "Participation in GitHub's Proxima proof of concept.", TRACKER),
    "proxima-staffshipper": ("Internal", "Participation in the Proxima Staffship launch.", TRACKER),
    "proxima-staffuser": ("Internal", "Internal team onboarding to Proxima.", TRACKER),
}


def entries(name=None):
    key = name.strip().lower().replace(" ", "-") if name else None
    if key is not None and key not in GUIDE:
        raise ValueError("Unknown badge. Run guide to list the supported names.")
    for slug, (status, description, link) in GUIDE.items():
        if key and slug != key:
            continue
        counts = TARGETS.get(slug, ())
        if slug == "finishing-touch":
            counts = (1, 4, 16, 32)
        yield {"badge": slug, "availability": status, "description": description,
               "milestones": dict(zip(TIERS, counts)), "source": link}


def guide_text(records):
    yield "Milestones are estimates. Only the profile confirms an award."
    for item in records:
        yield f"\n{item['badge']} [{item['availability']}]"
        yield item["description"]
        if item["milestones"]:
            yield " | ".join(f"{key} {n:,}" for key, n in item["milestones"].items())
        yield item["source"]
