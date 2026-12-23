"""Timezone-aware time-based food availability evaluation for Flask backend.

Supports:
- Multiple availability windows per dish
- Per-day-of-week filtering (mon..sun)
- Midnight-crossing windows (e.g., 21:00 -> 01:00)
- Restaurant operating hours + local IANA timezone (default Asia/Kolkata)
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone as dt_timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DAY_CODES: tuple[str, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DAY_LABELS: dict[str, str] = {
    "mon": "Mon",
    "tue": "Tue",
    "wed": "Wed",
    "thu": "Thu",
    "fri": "Fri",
    "sat": "Sat",
    "sun": "Sun",
}

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def is_valid_time_hhmm(value: str | None) -> bool:
    return isinstance(value, str) and bool(_TIME_RE.match(value.strip()))


def _time_to_minutes(hhmm: str) -> int:
    match = _TIME_RE.match(hhmm.strip())
    if not match:
        return -1
    return int(match.group(1)) * 60 + int(match.group(2))


def format_time_12h(hhmm: str) -> str:
    mins = _time_to_minutes(hhmm)
    if mins < 0:
        return hhmm
    hours24 = mins // 60
    minutes = mins % 60
    suffix = "PM" if hours24 >= 12 else "AM"
    hours12 = 12 if hours24 % 12 == 0 else hours24 % 12
    return f"{hours12}:{minutes:02d} {suffix}"


def _format_minutes_12h(total_minutes: int) -> str:
    m = total_minutes % 1440
    return format_time_12h(f"{m // 60:02d}:{m % 60:02d}")


def parse_days(value: Any) -> list[str]:
    if not value:
        return list(DAY_CODES)
    raw = value if isinstance(value, list) else str(value).split(",")
    valid: list[str] = []
    for entry in raw:
        code = str(entry).strip().lower()[:3]
        if code in DAY_CODES and code not in valid:
            valid.append(code)
    return valid if valid else list(DAY_CODES)


def parse_availability_schedule(raw: Any) -> list[dict]:
    if not raw:
        return []
    parsed = raw
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return []
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return []
    if not isinstance(parsed, list):
        return []
    cleaned: list[dict] = []
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        start = str(entry.get("start") or "").strip()
        end = str(entry.get("end") or "").strip()
        if not is_valid_time_hhmm(start) or not is_valid_time_hhmm(end) or start == end:
            continue
        days = parse_days(entry.get("days"))
        win: dict[str, Any] = {"days": days, "start": start, "end": end}
        label = str(entry.get("label") or "").strip()
        if label:
            win["label"] = label[:40]
        cleaned.append(win)
    return cleaned


def validate_schedule_payload(raw: Any) -> str:
    """Validate and serialize an availability schedule array to JSON string."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return ""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("availabilitySchedule must be valid JSON") from exc
    if not isinstance(raw, list):
        raise ValueError("availabilitySchedule must be a list of time windows")
    if len(raw) == 0:
        return ""
    cleaned = parse_availability_schedule(raw)
    if len(cleaned) != len(raw):
        raise ValueError("Each schedule window needs valid HH:MM start and end times (start != end)")
    return json.dumps(cleaned)


def format_schedule_summary(windows: list[dict], open_time: str = "07:00", close_time: str = "23:00") -> str:
    if not windows:
        return f"All day · {format_time_12h(open_time)}–{format_time_12h(close_time)}"
    parts: list[str] = []
    for w in windows:
        time_range = f"{format_time_12h(w['start'])}–{format_time_12h(w['end'])}"
        prefix = f"{w['label']} · " if w.get("label") else ""
        day_suffix = "" if len(w["days"]) == 7 else f" ({', '.join(DAY_LABELS[d] for d in w['days'])})"
        parts.append(f"{prefix}{time_range}{day_suffix}")
    return " / ".join(parts)


def get_safe_timezone(tz_name: str | None) -> str:
    candidate = (tz_name or "Asia/Kolkata").strip() or "Asia/Kolkata"
    try:
        ZoneInfo(candidate)
        return candidate
    except ZoneInfoNotFoundError:
        return "Asia/Kolkata"


def _is_inside_window(day_idx: int, minutes: int, window: dict) -> tuple[bool, int]:
    start = _time_to_minutes(window["start"])
    end = _time_to_minutes(window["end"])
    if start < 0 or end < 0 or start == end:
        return (False, 0)
    cur_day = DAY_CODES[day_idx]
    prev_day = DAY_CODES[(day_idx + 6) % 7]
    if end > start:
        if cur_day in window["days"] and start <= minutes < end:
            return (True, end - minutes)
        return (False, 0)
    # Midnight crossing (e.g., 21:00 -> 01:00)
    if cur_day in window["days"] and minutes >= start:
        return (True, (1440 - minutes) + end)
    if prev_day in window["days"] and minutes < end:
        return (True, end - minutes)
    return (False, 0)


def evaluate_dish_availability(
    *,
    item_is_available: bool,
    item_schedule: Any,
    restaurant_is_open: bool,
    restaurant_timezone: str | None = "Asia/Kolkata",
    restaurant_open_time: str | None = "07:00",
    restaurant_close_time: str | None = "23:00",
    restaurant_operating_days: Any = None,
    now: datetime | None = None,
) -> dict:
    tz_name = get_safe_timezone(restaurant_timezone)
    open_time = restaurant_open_time.strip() if is_valid_time_hhmm(restaurant_open_time) else "07:00"
    close_time = restaurant_close_time.strip() if is_valid_time_hhmm(restaurant_close_time) else "23:00"
    operating_days = parse_days(restaurant_operating_days)
    rest_window = {"days": operating_days, "start": open_time, "end": close_time, "label": "Restaurant Hours"}

    dish_windows = parse_availability_schedule(item_schedule)
    effective_windows = dish_windows if dish_windows else [rest_window]
    schedule_label = format_schedule_summary(dish_windows, open_time, close_time)

    if not item_is_available:
        return {
            "isAvailableNow": False,
            "state": "UNAVAILABLE",
            "label": "Currently unavailable",
            "nextAvailableAt": None,
            "availableUntil": None,
            "reason": "Sold out by restaurant",
            "timezone": tz_name,
            "scheduleLabel": schedule_label,
        }

    if not restaurant_is_open:
        return {
            "isAvailableNow": False,
            "state": "UNAVAILABLE",
            "label": "Currently unavailable",
            "nextAvailableAt": None,
            "availableUntil": None,
            "reason": "Restaurant is currently closed",
            "timezone": tz_name,
            "scheduleLabel": schedule_label,
        }

    current_utc = now if now is not None else datetime.now(dt_timezone.utc)
    if current_utc.tzinfo is None:
        current_utc = current_utc.replace(tzinfo=dt_timezone.utc)
    local_dt = current_utc.astimezone(ZoneInfo(tz_name))
    day_idx = local_dt.weekday()  # Mon=0 .. Sun=6
    minutes = local_dt.hour * 60 + local_dt.minute

    rest_inside, rest_rem = _is_inside_window(day_idx, minutes, rest_window)
    active_rem = 0
    active_win: dict | None = None
    for w in effective_windows:
        inside, rem = _is_inside_window(day_idx, minutes, w)
        if inside and rem > active_rem:
            active_rem = rem
            active_win = w

    if rest_inside and active_win is not None:
        effective_rem = min(rest_rem, active_rem)
        closing_str = _format_minutes_12h(minutes + effective_rem)
        if effective_rem <= 90:
            return {
                "isAvailableNow": True,
                "state": "AVAILABLE_UNTIL",
                "label": f"Available until {closing_str}",
                "nextAvailableAt": None,
                "availableUntil": closing_str,
                "reason": f"{active_win['label']} ends soon" if active_win.get("label") else "Closing soon",
                "timezone": tz_name,
                "scheduleLabel": schedule_label,
            }
        return {
            "isAvailableNow": True,
            "state": "AVAILABLE_NOW",
            "label": "Available now",
            "nextAvailableAt": None,
            "availableUntil": closing_str,
            "reason": f"Serving {active_win['label']}" if active_win.get("label") else "Open for ordering",
            "timezone": tz_name,
            "scheduleLabel": schedule_label,
        }

    step = 15
    for delta in range(step, 7 * 1440 + 1, step):
        future_tot = day_idx * 1440 + minutes + delta
        f_day = (future_tot // 1440) % 7
        f_min = future_tot % 1440
        if not _is_inside_window(f_day, f_min, rest_window)[0]:
            continue
        if any(_is_inside_window(f_day, f_min, w)[0] for w in effective_windows):
            exact = delta
            for _ in range(1, step):
                if exact <= 1:
                    break
                p_tot = day_idx * 1440 + minutes + exact - 1
                p_day = (p_tot // 1440) % 7
                p_min = p_tot % 1440
                if _is_inside_window(p_day, p_min, rest_window)[0] and any(
                    _is_inside_window(p_day, p_min, w)[0] for w in effective_windows
                ):
                    exact -= 1
                else:
                    break
            next_tot = day_idx * 1440 + minutes + exact
            n_day = (next_tot // 1440) % 7
            n_min = next_tot % 1440
            time_str = _format_minutes_12h(n_min)
            if n_day == day_idx:
                next_label = time_str
            elif n_day == (day_idx + 1) % 7:
                next_label = f"tomorrow {time_str}"
            else:
                next_label = f"{DAY_LABELS[DAY_CODES[n_day]]} {time_str}"
            return {
                "isAvailableNow": False,
                "state": "AVAILABLE_FROM",
                "label": f"Available from {next_label}",
                "nextAvailableAt": next_label,
                "availableUntil": None,
                "reason": (
                    f"Outside dish serving window ({schedule_label})"
                    if rest_inside
                    else f"Restaurant opens at {next_label}"
                ),
                "timezone": tz_name,
                "scheduleLabel": schedule_label,
            }

    return {
        "isAvailableNow": False,
        "state": "UNAVAILABLE",
        "label": "Currently unavailable",
        "nextAvailableAt": None,
        "availableUntil": None,
        "reason": "No upcoming serving window",
        "timezone": tz_name,
        "scheduleLabel": schedule_label,
    }
