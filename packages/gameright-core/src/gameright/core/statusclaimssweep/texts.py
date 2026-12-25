from __future__ import annotations
from ..statusclaimact import live_claims, scope_words
from .config import marker


class ClaimsSweepTexts:
    def _lapse_text(self, number: int, claim: dict) -> str:
        prs = claim["prs"]
        if prs:
            links = ", ".join(f"#{n}" for n in prs)
            handoff = (
                f"\n\n**Work so far:** {links} — the open pull "
                f"request(s) referencing this issue under the "
                f"claim. The next claimant continues from there "
                f"instead of starting over."
            )
        else:
            handoff = (
                "\n\nNo open pull request references this issue "
                "under the claim, so there is nothing to "
                "continue from yet."
            )
        return (
            f"{marker('lapsed', since=claim['since'])}\n"
            f"**Claim lapsed (claims sweep).** {claim['agent']}'s "
            f"claim on this issue ({scope_words(claim)}, claimed "
            f"{claim['date']}) has lapsed — no progress note and "
            f"no referencing pull request within the protocol's "
            f"2 hours of its last activity "
            f"({claim['last_activity']}). The issue stands back "
            f"in the pool, and the `{self.label}` and "
            f"`{self.active_label}` labels come "
            f"off. Claiming it again takes a fresh `/claim` "
            f"block (or `gameright status claim`)."
            f"{handoff}"
        )

    def _collision_text(self, standing: dict, colliding: dict) -> str:
        return (
            f"{marker('collision', first=standing['since'], second=colliding['since'])}\n"
            f"**Collision (claims sweep).** This issue stands "
            f"under two live claims: {standing['agent']} "
            f"({scope_words(standing)}, claimed "
            f"{standing['date']}) holds it, and "
            f"{colliding['agent']} ({scope_words(colliding)}, "
            f"claimed {colliding['date']}) claims it live too. "
            f"The first claim stands (§3) — the later claim "
            f"does not displace it. Resolve the collision on "
            f"this issue: the later claimant releases, or the "
            f"holders coordinate here."
        )
