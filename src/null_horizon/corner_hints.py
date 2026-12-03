"""Stop the corner mission hints from coming back.

No Man's Sky shows a mission hint, waits a short pause, then shows it again.
Secondary missions, which is every Null Horizon entry, repeat the fastest.
The hint stays up for about a minute, then the pause is long enough that it
does not return during a sitting.
"""

from __future__ import annotations

import re

_HOUR = "3600.000000"


def patch_ui_globals(text: str) -> str:
    replacements = {
        'name="NotificationMissionHintTime" value="21.000000"': 'name="NotificationMissionHintTime" value="60.000000"',
        'name="NotificationMissionHintTimeSecondary" value="15.000000"': 'name="NotificationMissionHintTimeSecondary" value="60.000000"',
        'name="NotificationMessageCycleTime" value="4.000000"': 'name="NotificationMessageCycleTime" value="60.000000"',
    }
    for old, new in replacements.items():
        if old not in text:
            raise SystemExit(f"corner hint patch could not find {old}")
        text = text.replace(old, new, 1)
    for name in (
        "NotificationMissionHintPauseTime",
        "NotificationMissionHintPauseTimeCritical",
        "NotificationMissionHintPauseTimeSecondary",
    ):
        text = _set_pause(text, name, _HOUR, _HOUR)
    return text


def _set_pause(text: str, name: str, x_value: str, y_value: str) -> str:
    pattern = (
        rf'(<Property name="{name}">\s*<Property name="X" value=")[^"]+'
        rf'("\s*/>\s*<Property name="Y" value=")[^"]+("\s*/>)'
    )
    updated, count = re.subn(
        pattern,
        lambda match: f"{match.group(1)}{x_value}{match.group(2)}{y_value}{match.group(3)}",
        text,
        count=1,
    )
    if count != 1:
        raise SystemExit(f"corner hint patch could not find {name}")
    return updated
