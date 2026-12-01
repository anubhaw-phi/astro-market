/**
 * Global Timezone Utilities (IANA Support, Formatting, Offset & Zone Abbreviation)
 */

export function canonicalizeTimezone(tz?: string): string {
  if (!tz) return 'Asia/Kolkata';
  const clean = tz.trim();
  if (clean.toLowerCase() === 'asia/calcutta' || clean.toLowerCase() === 'calcutta' || clean.toLowerCase() === 'ist') {
    return 'Asia/Kolkata';
  }
  return clean;
}

export function getBrowserTimezone(): string {
  try {
    const raw = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
    return canonicalizeTimezone(raw);
  } catch {
    return 'UTC';
  }
}

export function getSavedTimezoneSelection(): string {
  try {
    const saved = localStorage.getItem('astro_display_tz') || 'browser';
    return canonicalizeTimezone(saved);
  } catch {
    return 'browser';
  }
}

export function saveTimezoneSelection(val: string): void {
  try {
    localStorage.setItem('astro_display_tz', canonicalizeTimezone(val));
  } catch {
    // LocalStorage might be disabled in private browsing
  }
}

export function resolveEffectiveTimezone(selection: string, birthTz?: string): string {
  if (selection === 'browser') {
    return getBrowserTimezone();
  }
  if (selection === 'birth') {
    return canonicalizeTimezone(birthTz || getBrowserTimezone());
  }
  return canonicalizeTimezone(selection || 'UTC');
}

/**
 * Returns the offset string (+05:30, -04:00, +00:00) and abbreviation (IST, EDT, UTC) for a date in target timezone.
 */
export function getTimezoneOffsetAndAbbr(date: Date, targetTz: string): { offsetStr: string; abbr: string; fullZoneStr: string } {
  try {
    // Abbreviation using short timeZoneName
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: targetTz,
      timeZoneName: 'short',
      hour12: false,
    }).formatToParts(date);

    const abbrPart = parts.find((p) => p.type === 'timeZoneName');
    const abbr = abbrPart ? abbrPart.value : targetTz;

    // Offset calculation
    const utcDate = new Date(date.toISOString());
    const tzStr = date.toLocaleString('en-US', { timeZone: targetTz });
    const localDate = new Date(tzStr);
    const diffMs = localDate.getTime() - utcDate.getTime();
    const totalMinutes = Math.round(diffMs / 60000);
    const sign = totalMinutes >= 0 ? '+' : '-';
    const absMinutes = Math.abs(totalMinutes);
    const hours = Math.floor(absMinutes / 60);
    const mins = absMinutes % 60;
    const offsetStr = `${sign}${String(hours).padStart(2, '0')}:${String(mins).padStart(2, '0')}`;

    return {
      offsetStr,
      abbr,
      fullZoneStr: `${abbr} ${offsetStr}`,
    };
  } catch {
    return {
      offsetStr: '+00:00',
      abbr: 'UTC',
      fullZoneStr: 'UTC +00:00',
    };
  }
}

/**
 * Converts any ISO date string (YYYY-MM-DD...) to DD-MM-YYYY.
 */
export function formatDateDDMMYYYY(raw?: string | null): string {
  if (!raw) return '—';
  const match = String(raw).trim().match(/(\d{4})-(\d{2})-(\d{2})/);
  if (match) {
    return `${match[3]}-${match[2]}-${match[1]}`;
  }
  return String(raw);
}

/**
 * Converts any ISO datetime string (YYYY-MM-DD[T ]HH:MM[:SS]...) to DD-MM-YYYY HH:MM[:SS]...
 */
export function formatDateTimeDDMMYYYY(raw?: string | null): string {
  if (!raw) return '—';
  return String(raw)
    .trim()
    .replace(/(\d{4})-(\d{2})-(\d{2})T/g, '$3-$2-$1 ')
    .replace(/(\d{4})-(\d{2})-(\d{2})/g, '$3-$2-$1');
}

/**
 * Formats any UTC date or ISO string in the target timezone with abbreviation and offset.
 * Example: "27-10-2026 18:00:00 (IST +05:30)"
 */
export function formatInSelectedZone(
  utcDateStr: string | Date | null | undefined,
  targetTz: string,
  options?: {
    showTime?: boolean;
    dateOnly?: boolean;
    includeOffset?: boolean;
  }
): string {
  if (!utcDateStr) return '—';

  try {
    const d = typeof utcDateStr === 'string' ? new Date(utcDateStr) : utcDateStr;
    if (isNaN(d.getTime())) return formatDateTimeDDMMYYYY(String(utcDateStr));

    const showTime = options?.showTime ?? !options?.dateOnly;
    const includeOffset = options?.includeOffset ?? true;

    const formatter = new Intl.DateTimeFormat('en-GB', {
      timeZone: targetTz,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: showTime ? '2-digit' : undefined,
      minute: showTime ? '2-digit' : undefined,
      second: showTime ? '2-digit' : undefined,
      hour12: false,
    });

    const parts = formatter.formatToParts(d);
    const getPart = (type: string) => parts.find((p) => p.type === type)?.value || '';
    const datePart = `${getPart('day')}-${getPart('month')}-${getPart('year')}`;
    const timePart = showTime
      ? ` ${getPart('hour') === '24' ? '00' : getPart('hour')}:${getPart('minute')}:${getPart('second')}`
      : '';
    const formatted = `${datePart}${timePart}`;
    if (!includeOffset) return formatted;

    const { fullZoneStr } = getTimezoneOffsetAndAbbr(d, targetTz);
    return `${formatted} (${fullZoneStr})`;
  } catch {
    return formatDateTimeDDMMYYYY(String(utcDateStr));
  }
}

/**
 * Returns available IANA timezones.
 */
export function getSupportedTimezones(): string[] {
  try {
    // Modern ECMAScript API
    if (typeof Intl !== 'undefined' && 'supportedValuesOf' in Intl) {
      // @ts-ignore
      return Intl.supportedValuesOf('timeZone');
    }
  } catch {
    // Fallback list
  }

  return [
    'Asia/Kolkata',
    'UTC',
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'Europe/London',
    'Europe/Paris',
    'Europe/Berlin',
    'Asia/Dubai',
    'Asia/Singapore',
    'Asia/Tokyo',
    'Australia/Sydney',
    'Pacific/Auckland',
  ];
}
