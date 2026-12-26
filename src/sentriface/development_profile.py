"""Simulated Civilian or Defence application profile for source development (#242).

A developer can ask an unpackaged, unlicensed source runtime to apply the same
Rank/Country policy that a verified Civilian or Defence licence applies. The
selection is a startup argument only. It never creates, reads, changes or
replaces licence state, and the API never accepts it from a client.
"""

from __future__ import annotations

import sys
from pathlib import Path

from sentriface import recognition_policy

PROFILES = ("civilian", "defence")


class DevelopmentProfileRefused(ValueError):
    """The runtime is not eligible for a simulated development profile."""


def require_eligible(profile: str | None, *, license_enforced: bool, source_root: Path | None = None) -> str | None:
    """Return the accepted profile, or refuse outside unenforced source development."""
    if profile is None:
        return None
    if profile not in PROFILES:
        raise DevelopmentProfileRefused("The development profile must be civilian or defence")
    checkout = source_root or Path(__file__).resolve().parents[2]
    if (
        recognition_policy.edition() != "source"
        or getattr(sys, "frozen", False)
        or "__compiled__" in globals()
        or not (checkout / ".git").exists()
    ):
        raise DevelopmentProfileRefused(
            "A development profile is available only when running from an unpackaged Git checkout"
        )
    if license_enforced:
        raise DevelopmentProfileRefused(
            "A development profile cannot be used where licensing is enforced. The verified licence decides the profile"
        )
    return profile


def rank_country(profile: str | None) -> bool | None:
    """Map a profile to the existing tri-state Rank/Country request policy.

    ``None`` keeps the established unenforced source behaviour.
    """
    if profile is None:
        return None
    return profile == "defence"


def describe(profile: str) -> str:
    return (
        f"Simulated development profile: {profile.capitalize()}. "
        "Licensing is not enforced; no licence is issued, activated or changed."
    )
