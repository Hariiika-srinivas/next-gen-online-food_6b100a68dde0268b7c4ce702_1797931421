export type DayCode = 'mon' | 'tue' | 'wed' | 'thu' | 'fri' | 'sat' | 'sun';

export const DAY_CODES: DayCode[] = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];

export const DAY_LABELS: Record<DayCode, string> = {
  mon: 'Mon',
  tue: 'Tue',
  wed: 'Wed',
  thu: 'Thu',
  fri: 'Fri',
  sat: 'Sat',
  sun: 'Sun',
};

export interface AvailabilityWindow {
  days: DayCode[];
  start: string; // HH:MM (24-hour)
  end: string;   // HH:MM (24-hour); if end < start, crosses midnight into next day
  label?: string;
}

export interface RestaurantSchedule {
  isOpen: boolean;
  timezone?: string;
  openTime?: string;
  closeTime?: string;
  operatingDays?: string | DayCode[];
}

export type AvailabilityState =
  | 'AVAILABLE_NOW'
  | 'AVAILABLE_FROM'
  | 'AVAILABLE_UNTIL'
  | 'UNAVAILABLE';

export interface ComputedAvailability {
  isAvailableNow: boolean;
  state: AvailabilityState;
  label: string;
  nextAvailableAt: string | null;
  availableUntil: string | null;
  reason: string;
  timezone: string;
  scheduleLabel: string;
}

export const SCHEDULE_PRESETS: Array<{ id: string; label: string; windows: AvailabilityWindow[] }> = [
  {
    id: 'all_day',
    label: 'All Day (Restaurant Hours)',
    windows: [],
  },
  {
    id: 'breakfast',
    label: 'Breakfast (7:00 AM–11:00 AM)',
    windows: [{ days: [...DAY_CODES], start: '07:00', end: '11:00', label: 'Breakfast' }],
  },
  {
    id: 'lunch',
    label: 'Lunch (11:30 AM–3:30 PM)',
    windows: [{ days: [...DAY_CODES], start: '11:30', end: '15:30', label: 'Lunch' }],
  },
  {
    id: 'evening',
    label: 'Evening Street Snacks (4:00 PM–9:00 PM)',
    windows: [{ days: [...DAY_CODES], start: '16:00', end: '21:00', label: 'Evening Snacks' }],
  },
  {
    id: 'dinner',
    label: 'Dinner (6:30 PM–11:00 PM)',
    windows: [{ days: [...DAY_CODES], start: '18:30', end: '23:00', label: 'Dinner' }],
  },
  {
    id: 'lunch_dinner',
    label: 'Lunch & Dinner',
    windows: [
      { days: [...DAY_CODES], start: '11:30', end: '15:30', label: 'Lunch' },
      { days: [...DAY_CODES], start: '18:30', end: '23:00', label: 'Dinner' },
    ],
  },
  {
    id: 'late_night',
    label: 'Late Night (9:00 PM–1:00 AM)',
    windows: [{ days: [...DAY_CODES], start: '21:00', end: '01:00', label: 'Late Night' }],
  },
];

const TIME_RE = /^([01]\d|2[0-3]):([0-5]\d)$/;

export function isValidTimeHHMM(value?: string | null): boolean {
  return typeof value === 'string' && TIME_RE.test(value.trim());
}

export function timeToMinutes(hhmm: string): number {
  const match = TIME_RE.exec(hhmm.trim());
  if (!match) return -1;
  return Number(match[1]) * 60 + Number(match[2]);
}

export function formatTime12h(hhmm: string): string {
  const mins = timeToMinutes(hhmm);
  if (mins < 0) return hhmm;
  const hours24 = Math.floor(mins / 60);
  const minutes = mins % 60;
  const suffix = hours24 >= 12 ? 'PM' : 'AM';
  const hours12 = hours24 % 12 === 0 ? 12 : hours24 % 12;
  return `${hours12}:${String(minutes).padStart(2, '0')} ${suffix}`;
}

export function parseDays(input?: string | DayCode[] | null): DayCode[] {
  if (!input) return [...DAY_CODES];
  const raw = Array.isArray(input) ? input : String(input).split(',');
  const valid = raw
    .map((d) => String(d).trim().toLowerCase().slice(0, 3) as DayCode)
    .filter((d): d is DayCode => DAY_CODES.includes(d));
  return valid.length > 0 ? Array.from(new Set(valid)) : [...DAY_CODES];
}

export function parseAvailabilitySchedule(
  raw?: string | AvailabilityWindow[] | null
): AvailabilityWindow[] {
  if (!raw) return [];
  let arr: unknown = raw;
  if (typeof raw === 'string') {
    const trimmed = raw.trim();
    if (!trimmed) return [];
    try {
      arr = JSON.parse(trimmed);
    } catch {
      return [];
    }
  }
  if (!Array.isArray(arr)) return [];
  const cleaned: AvailabilityWindow[] = [];
  for (const entry of arr) {
    if (!entry || typeof entry !== 'object') continue;
    const obj = entry as Record<string, unknown>;
    const start = String(obj.start || '').trim();
    const end = String(obj.end || '').trim();
    if (!isValidTimeHHMM(start) || !isValidTimeHHMM(end)) continue;
    if (start === end) continue;
    const days = parseDays(obj.days as string | DayCode[] | undefined);
    const label = typeof obj.label === 'string' && obj.label.trim() ? obj.label.trim().slice(0, 40) : undefined;
    cleaned.push({ days, start, end, ...(label ? { label } : {}) });
  }
  return cleaned;
}

export function formatScheduleSummary(
  windows: AvailabilityWindow[],
  openTime = '07:00',
  closeTime = '23:00'
): string {
  if (!windows || windows.length === 0) {
    return `All day · ${formatTime12h(openTime)}–${formatTime12h(closeTime)}`;
  }
  return windows
    .map((w) => {
      const timeRange = `${formatTime12h(w.start)}–${formatTime12h(w.end)}`;
      const isEveryDay = w.days.length === 7;
      const prefix = w.label ? `${w.label} · ` : '';
      const daySuffix = isEveryDay ? '' : ` (${w.days.map((d) => DAY_LABELS[d]).join(', ')})`;
      return `${prefix}${timeRange}${daySuffix}`;
    })
    .join(' / ');
}

function getSafeTimezone(tz?: string | null): string {
  const candidate = (tz || 'Asia/Kolkata').trim() || 'Asia/Kolkata';
  try {
    Intl.DateTimeFormat('en-US', { timeZone: candidate });
    return candidate;
  } catch {
    return 'Asia/Kolkata';
  }
}

function getLocalClock(date: Date, timezone: string): { dayIdx: number; minutes: number } {
  const fmt = new Intl.DateTimeFormat('en-US', {
    timeZone: timezone,
    weekday: 'short',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  });
  const parts = fmt.formatToParts(date);
  const weekday = (parts.find((p) => p.type === 'weekday')?.value || 'Mon').toLowerCase().slice(0, 3) as DayCode;
  const hourRaw = Number(parts.find((p) => p.type === 'hour')?.value || '0');
  const minute = Number(parts.find((p) => p.type === 'minute')?.value || '0');
  const hour = hourRaw === 24 ? 0 : hourRaw;
  const dayIdx = DAY_CODES.indexOf(weekday);
  return { dayIdx: dayIdx >= 0 ? dayIdx : 0, minutes: hour * 60 + minute };
}

function isMinuteInsideWindow(
  dayIdx: number,
  minutes: number,
  window: AvailabilityWindow
): { inside: boolean; remainingMinutes: number } {
  const start = timeToMinutes(window.start);
  const end = timeToMinutes(window.end);
  if (start < 0 || end < 0 || start === end) return { inside: false, remainingMinutes: 0 };

  const currentDay = DAY_CODES[dayIdx];
  const prevDay = DAY_CODES[(dayIdx + 6) % 7];

  if (end > start) {
    // Standard same-day window
    if (window.days.includes(currentDay) && minutes >= start && minutes < end) {
      return { inside: true, remainingMinutes: end - minutes };
    }
    return { inside: false, remainingMinutes: 0 };
  }

  // Midnight-crossing window (e.g. 21:00 -> 01:00)
  if (window.days.includes(currentDay) && minutes >= start) {
    return { inside: true, remainingMinutes: 1440 - minutes + end };
  }
  if (window.days.includes(prevDay) && minutes < end) {
    return { inside: true, remainingMinutes: end - minutes };
  }
  return { inside: false, remainingMinutes: 0 };
}

function formatMinutesAs12h(totalMinutes: number): string {
  const m = ((totalMinutes % 1440) + 1440) % 1440;
  const hh = Math.floor(m / 60);
  const mm = m % 60;
  return formatTime12h(`${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`);
}

export function evaluateDishAvailability(
  item: { isAvailable: boolean; availabilitySchedule?: string | AvailabilityWindow[] | null },
  restaurant: RestaurantSchedule,
  now: Date = new Date()
): ComputedAvailability {
  const timezone = getSafeTimezone(restaurant.timezone);
  const openTime = isValidTimeHHMM(restaurant.openTime) ? restaurant.openTime!.trim() : '07:00';
  const closeTime = isValidTimeHHMM(restaurant.closeTime) ? restaurant.closeTime!.trim() : '23:00';
  const operatingDays = parseDays(restaurant.operatingDays);
  const restWindow: AvailabilityWindow = {
    days: operatingDays,
    start: openTime,
    end: closeTime,
    label: 'Restaurant Hours',
  };

  const dishWindows = parseAvailabilitySchedule(item.availabilitySchedule);
  const effectiveWindows = dishWindows.length > 0 ? dishWindows : [restWindow];
  const scheduleLabel = formatScheduleSummary(dishWindows, openTime, closeTime);

  if (!item.isAvailable) {
    return {
      isAvailableNow: false,
      state: 'UNAVAILABLE',
      label: 'Currently unavailable',
      nextAvailableAt: null,
      availableUntil: null,
      reason: 'Sold out by restaurant',
      timezone,
      scheduleLabel,
    };
  }

  if (!restaurant.isOpen) {
    return {
      isAvailableNow: false,
      state: 'UNAVAILABLE',
      label: 'Currently unavailable',
      nextAvailableAt: null,
      availableUntil: null,
      reason: 'Restaurant is currently closed',
      timezone,
      scheduleLabel,
    };
  }

  const { dayIdx, minutes } = getLocalClock(now, timezone);

  // Check restaurant operating hours first
  const restCheck = isMinuteInsideWindow(dayIdx, minutes, restWindow);
  let activeDishRemaining = 0;
  let activeDishWindow: AvailabilityWindow | null = null;

  for (const w of effectiveWindows) {
    const check = isMinuteInsideWindow(dayIdx, minutes, w);
    if (check.inside && check.remainingMinutes > activeDishRemaining) {
      activeDishRemaining = check.remainingMinutes;
      activeDishWindow = w;
    }
  }

  if (restCheck.inside && activeDishWindow) {
    const effectiveRemaining = Math.min(restCheck.remainingMinutes, activeDishRemaining);
    const closingStr = formatMinutesAs12h(minutes + effectiveRemaining);
    if (effectiveRemaining <= 90) {
      return {
        isAvailableNow: true,
        state: 'AVAILABLE_UNTIL',
        label: `Available until ${closingStr}`,
        nextAvailableAt: null,
        availableUntil: closingStr,
        reason: activeDishWindow.label ? `${activeDishWindow.label} ends soon` : 'Closing soon',
        timezone,
        scheduleLabel,
      };
    }
    return {
      isAvailableNow: true,
      state: 'AVAILABLE_NOW',
      label: 'Available now',
      nextAvailableAt: null,
      availableUntil: closingStr,
      reason: activeDishWindow.label ? `Serving ${activeDishWindow.label}` : 'Open for ordering',
      timezone,
      scheduleLabel,
    };
  }

  // Otherwise scan forward up to 7 days in 15-minute increments for the next time
  // when BOTH restaurant operating hours AND a dish window are open.
  const step = 15;
  for (let delta = 15; delta <= 7 * 1440; delta += step) {
    const futureTotal = dayIdx * 1440 + minutes + delta;
    const fDayIdx = Math.floor(futureTotal / 1440) % 7;
    const fMin = futureTotal % 1440;
    // Align to exact window starts if close
    if (!isMinuteInsideWindow(fDayIdx, fMin, restWindow).inside) continue;
    const matched = effectiveWindows.find((w) => isMinuteInsideWindow(fDayIdx, fMin, w).inside);
    if (matched) {
      // Snap back slightly to exact minute boundary (restaurant or dish start)
      let exactDelta = delta;
      for (let back = 1; back < step && exactDelta - 1 >= 1; back++) {
        const prevTot = dayIdx * 1440 + minutes + exactDelta - 1;
        const pDay = Math.floor(prevTot / 1440) % 7;
        const pMin = prevTot % 1440;
        if (
          isMinuteInsideWindow(pDay, pMin, restWindow).inside &&
          effectiveWindows.some((w) => isMinuteInsideWindow(pDay, pMin, w).inside)
        ) {
          exactDelta -= 1;
        } else {
          break;
        }
      }
      const nextTot = dayIdx * 1440 + minutes + exactDelta;
      const nDayIdx = Math.floor(nextTot / 1440) % 7;
      const nMin = nextTot % 1440;
      const timeStr = formatMinutesAs12h(nMin);
      const isToday = nDayIdx === dayIdx;
      const isTomorrow = nDayIdx === (dayIdx + 1) % 7;
      const nextLabel = isToday
        ? timeStr
        : isTomorrow
        ? `tomorrow ${timeStr}`
        : `${DAY_LABELS[DAY_CODES[nDayIdx]]} ${timeStr}`;

      return {
        isAvailableNow: false,
        state: 'AVAILABLE_FROM',
        label: `Available from ${nextLabel}`,
        nextAvailableAt: nextLabel,
        availableUntil: null,
        reason: restCheck.inside
          ? `Outside dish serving window (${scheduleLabel})`
          : `Restaurant opens at ${nextLabel}`,
        timezone,
        scheduleLabel,
      };
    }
  }

  return {
    isAvailableNow: false,
    state: 'UNAVAILABLE',
    label: 'Currently unavailable',
    nextAvailableAt: null,
    availableUntil: null,
    reason: 'No upcoming serving window',
    timezone,
    scheduleLabel,
  };
}
