"""Which shell a compiled build serves (#236 W3).

The experimental desktop build (-DesktopExperimental) replaces the marker below in its
private compile tree, exactly like the edition marker in recognition_policy.
Source checkouts and the existing browser installer keep "browser".
"""
from __future__ import annotations

import re

BUILD_SHELL = "browser"
DESKTOP = "desktop"

# Windows Defender Firewall rules. The experimental desktop installer uses its own
# names so it never rewrites the rule an installed browser edition depends on.
BROWSER_RULE = "SentriFaceEdge-BlockOutbound"
DESKTOP_BACKEND_RULE = "SentriFaceEdgeDesktop-BlockOutbound-Backend"
DESKTOP_HOST_RULE = "SentriFaceEdgeDesktop-BlockOutbound-Host"
DESKTOP_HOST_EXECUTABLE = "SentriFaceEdgeDesktop.exe"
RULE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{2,79}$")


def shell() -> str:
    return DESKTOP if BUILD_SHELL == DESKTOP else "browser"


def backend_rule_name() -> str:
    """The outbound rule that must cover this compiled backend executable."""
    return DESKTOP_BACKEND_RULE if shell() == DESKTOP else BROWSER_RULE
