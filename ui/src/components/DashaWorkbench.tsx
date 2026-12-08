import React, { useState, useEffect } from 'react';
import { ChevronRight, ChevronDown, AlertCircle, Info, Download, Calendar, X, Clock, Sparkles, Copy, Check } from 'lucide-react';
import { API_BASE } from '../services/api';
import { formatDateDDMMYYYY, formatDateTimeDDMMYYYY, formatInSelectedZone } from '../utils/timezone';
import { ScrollableTabBar } from './ScrollableTabBar';

const formatLocalDateTimeInput = (d: Date = new Date()) => {
  const yyyy = d.getFullYear();
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  const hh = String(d.getHours()).padStart(2, '0');
  const min = String(d.getMinutes()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd}T${hh}:${min}`;
};

const MONTHS_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const formatDdMmmYyyy = (iso?: string | null) => {
  const m = (iso || '').match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!m) return iso || '';
  const mon = MONTHS_SHORT[Number(m[2]) - 1] || m[2];
  return `${m[3]}-${mon}-${m[1]}`;
};

const formatHumanDuration = (days: number) => {
  if (!Number.isFinite(days) || days <= 0) return '0h';
  if (days < 1) {
    return `${Math.max(1, Math.round(days * 24))}h`;
  }
  const totalDays = Math.round(days);
  const y = Math.floor(totalDays / 365);
  const remAfterY = totalDays % 365;
  const m = Math.floor(remAfterY / 30);
  const d = remAfterY % 30;
  const parts: string[] = [];
  if (y > 0) parts.push(`${y}y`);
  if (m > 0) parts.push(`${m}m`);
  if (d > 0 || parts.length === 0) parts.push(`${d}d`);
  return parts.join(' ');
};
import { DateDDMMYYYYInput, DateTimeDDMMYYYYInput } from './DateInputs';
import { DashaInsightsView, type DashaInsightsPayload } from './DashaInsightsView';

interface DashaWorkbenchProps {
  kundali: any;
  lang?: string;
  activeTz?: string;
}

export const GRAHA_MAP: Record<string, { en: string; hi: string }> = {
  sun: { en: 'Sun', hi: 'सूर्य' },
  moon: { en: 'Moon', hi: 'चन्द्र' },
  mars: { en: 'Mars', hi: 'मंगल' },
  mercury: { en: 'Mercury', hi: 'बुध' },
  jupiter: { en: 'Jupiter', hi: 'गुरु' },
  venus: { en: 'Venus', hi: 'शुक्र' },
  saturn: { en: 'Saturn', hi: 'शनि' },
  rahu: { en: 'Rahu', hi: 'राहु' },
  ketu: { en: 'Ketu', hi: 'केतु' },
};

export const RASHI_MAP: Record<string, { en: string; hi: string }> = {
  '1': { en: 'Aries', hi: 'मेष' },
  '2': { en: 'Taurus', hi: 'वृषभ' },
  '3': { en: 'Gemini', hi: 'मिथुन' },
  '4': { en: 'Cancer', hi: 'कर्क' },
  '5': { en: 'Leo', hi: 'सिंह' },
  '6': { en: 'Virgo', hi: 'कन्या' },
  '7': { en: 'Libra', hi: 'तुला' },
  '8': { en: 'Scorpio', hi: 'वृश्चिक' },
  '9': { en: 'Sagittarius', hi: 'धनु' },
  '10': { en: 'Capricorn', hi: 'मकर' },
  '11': { en: 'Aquarius', hi: 'कुम्भ' },
  '12': { en: 'Pisces', hi: 'मीन' },
  aries: { en: 'Aries', hi: 'मेष' },
  taurus: { en: 'Taurus', hi: 'वृषभ' },
  gemini: { en: 'Gemini', hi: 'मिथुन' },
  cancer: { en: 'Cancer', hi: 'कर्क' },
  leo: { en: 'Leo', hi: 'सिंह' },
  virgo: { en: 'Virgo', hi: 'कन्या' },
  libra: { en: 'Libra', hi: 'तुला' },
  scorpio: { en: 'Scorpio', hi: 'वृश्चिक' },
  sagittarius: { en: 'Sagittarius', hi: 'धनु' },
  capricorn: { en: 'Capricorn', hi: 'मकर' },
  aquarius: { en: 'Aquarius', hi: 'कुम्भ' },
  pisces: { en: 'Pisces', hi: 'मीन' },
};

export const YOGINI_MAP: Record<string, { en: string; hi: string; planet_en: string; planet_hi: string }> = {
  mangala: { en: 'Mangala', hi: 'मंगला', planet_en: 'Moon', planet_hi: 'चन्द्र' },
  pingala: { en: 'Pingala', hi: 'पिंगला', planet_en: 'Sun', planet_hi: 'सूर्य' },
  dhanya: { en: 'Dhanya', hi: 'धान्या', planet_en: 'Jupiter', planet_hi: 'गुरु' },
  bhramari: { en: 'Bhramari', hi: 'भ्रामरी', planet_en: 'Mars', planet_hi: 'मंगल' },
  bhadrika: { en: 'Bhadrika', hi: 'भद्रिका', planet_en: 'Mercury', planet_hi: 'बुध' },
  ulka: { en: 'Ulka', hi: 'उल्का', planet_en: 'Saturn', planet_hi: 'शनि' },
  siddha: { en: 'Siddha', hi: 'सिद्धा', planet_en: 'Venus', planet_hi: 'शुक्र' },
  sankata: { en: 'Sankata', hi: 'संकटा', planet_en: 'Rahu', planet_hi: 'राहु' },
};

export const LEVEL_MAP: Record<number, { en: string; hi: string; code: string }> = {
  1: { en: 'Mahadasha', hi: 'महादशा', code: 'MD' },
  2: { en: 'Antardasha', hi: 'अंतरदशा', code: 'AD' },
  3: { en: 'Pratyantardasha', hi: 'प्रत्यंतरदशा', code: 'PD' },
  4: { en: 'Sookshma', hi: 'सूक्ष्म', code: 'SD' },
  5: { en: 'Prana', hi: 'प्राण', code: 'PR' },
  6: { en: 'Deha', hi: 'देह', code: 'DE' },
};

export const YOGINI_PLANET_MAP: Record<string, string> = {
  Mangala: 'Moon',
  Pingala: 'Sun',
  Dhanya: 'Jupiter',
  Bhramari: 'Mars',
  Bhadrika: 'Mercury',
  Ulka: 'Saturn',
  Siddha: 'Venus',
  Sankata: 'Rahu',
};

export function formatDashaLabel(rawName: string, dashaSys: string, mode: 'both' | 'hi' | 'en'): string {
  if (!rawName) return '';
  const lower = rawName.trim().toLowerCase();

  if (dashaSys === 'yogini') {
    const y = YOGINI_MAP[lower];
    if (y) {
      if (mode === 'hi') return `${y.hi} (${y.planet_hi})`;
      if (mode === 'en') return `${y.en} (${y.planet_en})`;
      return `${y.en} (${y.planet_en}) · ${y.hi} (${y.planet_hi})`;
    }
    return rawName;
  }

  if (dashaSys === 'chara') {
    const r = RASHI_MAP[lower];
    if (r) {
      if (mode === 'hi') return r.hi;
      if (mode === 'en') return r.en.toUpperCase();
      return `${r.en.toUpperCase()} (${r.hi})`;
    }
    return rawName;
  }

  // Default: Vimshottari / Graha
  const g = GRAHA_MAP[lower];
  if (g) {
    if (mode === 'hi') return g.hi;
    if (mode === 'en') return g.en.toUpperCase();
    return `${g.en.toUpperCase()} (${g.hi})`;
  }
  return rawName.toUpperCase();
}

const LEVEL_LABELS: Record<number, string> = {
  1: 'Mahadasha (MD)',
  2: 'Antardasha (AD)',
  3: 'Pratyantardasha (PD)',
  4: 'Sookshma (SD)',
  5: 'Prana Dasha',
  6: 'Deha Dasha',
};

const LEVEL_SHORT_CODES: Record<number, string> = {
  1: 'MD',
  2: 'AD',
  3: 'PD',
  4: 'SD',
  5: 'PR',
  6: 'DE',
};

function getNowLocalString(tz: string = 'Asia/Kolkata'): string {
  try {
    const formatter = new Intl.DateTimeFormat('en-CA', {
      timeZone: tz,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
    });
    const parts = formatter.formatToParts(new Date());
    const findPart = (t: string) => parts.find((p) => p.type === t)?.value || '';
    return `${findPart('year')}-${findPart('month')}-${findPart('day')}T${findPart('hour')}:${findPart('minute')}`;
  } catch {
    return formatLocalDateTimeInput(new Date());
  }
}

export function toMinutePrecision(asOf: string): string {
  if (!asOf) return '';
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(asOf)) return asOf;
  try {
    const d = new Date(asOf);
    if (!isNaN(d.getTime())) {
      const roundedMs = Math.round(d.getTime() / 60000) * 60000;
      return new Date(roundedMs).toISOString().slice(0, 16);
    }
  } catch {
    // fallback
  }
  return asOf.slice(0, 16);
}

export const DashaWorkbench: React.FC<DashaWorkbenchProps> = ({ kundali, lang = 'en', activeTz }) => {
  const [system, setSystem] = useState<'vimshottari' | 'yogini' | 'chara' | 'ashtottari'>('vimshottari');
  const [level, setLevel] = useState<number>(3);
  const [yearLength, setYearLength] = useState<number>(365.25);
  const [asOfDate, setAsOfDate] = useState<string>(() => getNowLocalString(activeTz || kundali?.timezone || 'Asia/Kolkata'));
  const [fromDate, setFromDate] = useState<string>('');
  const [toDate, setToDate] = useState<string>('');
  const [ashtottariVariant, setAshtottariVariant] = useState<string>('rahu_kendra_trikona');

  // Name display mode: 'both' (English + Hindi) | 'hi' (Hindi only) | 'en' (English only)
  const [nameMode, setNameMode] = useState<'both' | 'hi' | 'en'>('en');

  const [data, setData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Sync with global header language button: when user toggles to Hindi, display bilingual/Hindi
  useEffect(() => {
    if (lang === 'hi') {
      setNameMode('en');
    }
  }, [lang]);

  // Tab switching handler that immediately invalidates old data to prevent stale display
  const handleSystemChange = (newSys: 'vimshottari' | 'yogini' | 'chara' | 'ashtottari') => {
    setSystem(newSys);
    setData(null);
    setExpandedNodes({});
    setLazyChildrenCache({});
  };

  // Expanded nodes map: key = node path joined by '>', val = boolean
  const [expandedNodes, setExpandedNodes] = useState<Record<string, boolean>>({});
  // Cache of lazily fetched children: key = node path joined by '>', val = child array
  const [lazyChildrenCache, setLazyChildrenCache] = useState<Record<string, any[]>>({});
  const [loadingNodeKey, setLoadingNodeKey] = useState<string | null>(null);

  // Period Analysis Modal state
  const [selectedInsightPeriod, setSelectedInsightPeriod] = useState<{
    system: 'vimshottari' | 'yogini' | 'chara';
    lineage: string[];
    breadcrumb: string;
    startStr: string;
    endStr: string;
    maxLevel: number;
  } | null>(null);
  const [periodInsights, setPeriodInsights] = useState<DashaInsightsPayload | null>(null);
  const [loadingPeriodInsights, setLoadingPeriodInsights] = useState<boolean>(false);
  const [periodInsightsError, setPeriodInsightsError] = useState<string | null>(null);

  const openPeriodInsights = async (node: any, nodeKey: string) => {
    if (!kundali?.id || system === 'ashtottari') return;
    const rawLineage = (node.path && Array.isArray(node.path) && node.path.length > 0)
      ? node.path.map((p: any) => String(p))
      : nodeKey.split('>').filter(Boolean);
    const maxLvl = Math.max(1, Math.min(4, Number(node.level || rawLineage.length || 1)));
    const lineage = rawLineage.slice(0, maxLvl);
    const sysTitle = system === 'vimshottari' ? 'Vimshottari' : system === 'yogini' ? 'Yogini' : 'Chara';
    const crumbParts = lineage.map((seg: string, i: number) => {
      const lbl = formatDashaLabel(seg, system, nameMode === 'hi' ? 'hi' : 'en');
      const lvlCode = LEVEL_SHORT_CODES[i + 1] || `L${i + 1}`;
      return `${lbl} ${lvlCode}`;
    });
    const startStr = formatDateTimeDDMMYYYY((node.start_local || node.start_utc || '').slice(0, 16));
    const endStr = formatDateTimeDDMMYYYY((node.end_local || node.end_utc || '').slice(0, 16));

    setSelectedInsightPeriod({
      system,
      lineage,
      breadcrumb: `${sysTitle}: ${crumbParts.join(' > ')}`,
      startStr,
      endStr,
      maxLevel: maxLvl,
    });
    setPeriodInsights(null);
    setPeriodInsightsError(null);
    setLoadingPeriodInsights(true);

    try {
      const qs = new URLSearchParams({
        kundali_id: kundali.id,
        system,
        max_level: String(maxLvl),
        lineage: lineage.join(','),
      });
      if (node.start_utc) {
        qs.set('target_datetime', String(node.start_utc));
      }
      const res = await fetch(`${API_BASE}/bphs-reference/dasha-insights?${qs.toString()}`);
      if (!res.ok) {
        const errJ = await res.json().catch(() => null);
        throw new Error(errJ?.detail || `HTTP ${res.status}`);
      }
      const payload = await res.json();
      setPeriodInsights(payload);
    } catch (err: any) {
      setPeriodInsightsError(err.message || 'Failed to evaluate Dasha period');
    } finally {
      setLoadingPeriodInsights(false);
    }
  };

  // Export Modal state
  const [isExportOpen, setIsExportOpen] = useState<boolean>(false);
  const [copiedExport, setCopiedExport] = useState<boolean>(false);
  const [exportLevel, setExportLevel] = useState<number>(3);
  const [exportFormat, setExportFormat] = useState<'markdown' | 'csv' | 'json'>('markdown');
  const [exportFrom, setExportFrom] = useState<string>(() => (kundali?.local_datetime ? kundali.local_datetime.slice(0, 10) : ''));
  const [exportTo, setExportTo] = useState<string>(() => {
    if (kundali?.local_datetime) {
      const bYear = parseInt(kundali.local_datetime.slice(0, 4), 10);
      return `${bYear + 120}-12-31`;
    }
    return '';
  });
  const [exportYearLength, setExportYearLength] = useState<number>(365.25);

  useEffect(() => {
    if (!kundali) return;
    let isMounted = true;
    setIsLoading(true);
    setError(null);
    setData(null);
    setLazyChildrenCache({});

    const queryParams = new URLSearchParams({
      system,
      level: String(level),
      year_length: String(yearLength),
      as_of: asOfDate,
      ashtottari_variant: ashtottariVariant,
    });
    if (activeTz) queryParams.set('tz', activeTz);
    if (fromDate) queryParams.set('from', fromDate);
    if (toDate) queryParams.set('to', toDate);

    fetch(`${API_BASE}/kundalis/${kundali.id}/dashas?${queryParams.toString()}`)
      .then(async (res) => {
        if (!res.ok) {
          const errJson = await res.json().catch(() => null);
          throw new Error(errJson?.detail || `Server error (${res.status}): Failed to load dasha data`);
        }
        return res.json();
      })
      .then((resData) => {
        if (isMounted) {
          setData(resData);
          setIsLoading(false);
          // Auto-expand ONLY the currently running dasha lineage at target as-of; past and future MDs remain collapsed
          if (resData.tree && Array.isArray(resData.tree)) {
            const initial: Record<string, boolean> = {};
            const targetAsOf = resData.as_of_utc || asOfDate;
            if (targetAsOf) {
              const asOfMs = Date.parse(targetAsOf);
              const expandRunningBranch = (nodes: any[], pKey: string = '') => {
                for (const node of nodes) {
                  const s = Date.parse(node.start_utc || node.start);
                  const e = Date.parse(node.end_utc || node.end);
                  if (!isNaN(s) && !isNaN(e) && s <= asOfMs && asOfMs < e) {
                    const cRaw = system === 'yogini' ? (node.name || node.lord || '') : (node.lord || node.name || node.sign_name || '');
                    const k = (node.path && node.path.length > 0) ? node.path.join('>') : (pKey ? `${pKey}>${cRaw}` : cRaw);
                    initial[k] = true;
                    const children = node.children || node.antardashas;
                    if (children && Array.isArray(children)) {
                      expandRunningBranch(children, k);
                    }
                    break;
                  }
                }
              };
              expandRunningBranch(resData.tree);
            }
            setExpandedNodes(initial);
          }
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message);
          setIsLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [kundali, system, level, yearLength, asOfDate, fromDate, toDate, ashtottariVariant, activeTz]);

  const toggleNodeExpand = async (node: any, parentKey: string = '') => {
    const currentRaw = system === 'yogini' ? (node.name || node.lord || '') : (node.lord || node.name || node.sign_name || '');
    const nodeKey = (node.path && node.path.length > 0) ? node.path.join('>') : (parentKey ? `${parentKey}>${currentRaw}` : currentRaw);
    const isCurrentlyExpanded = !!expandedNodes[nodeKey];

    if (isCurrentlyExpanded) {
      setExpandedNodes((prev) => ({ ...prev, [nodeKey]: false }));
      return;
    }

    const effectiveAsOf = asOfDate || data?.as_of_utc || '';
    const minuteAsOf = toMinutePrecision(effectiveAsOf);
    const cacheKey = `${kundali?.id || ''}:${system}:${nodeKey}@${minuteAsOf}:${yearLength}`;

    // Expanding: check if children exist in tree or in lazy cache
    const existingChildren = node.children || lazyChildrenCache[cacheKey];
    if (existingChildren && existingChildren.length > 0) {
      setExpandedNodes((prev) => ({ ...prev, [nodeKey]: true }));
      return;
    }

    // Need to lazily fetch if level < 6
    if (node.level < 6 && kundali) {
      setLoadingNodeKey(nodeKey);
      try {
        const pParams = new URLSearchParams({
          parent_lord: currentRaw,
          parent_start: node.start_utc,
          parent_end: node.end_utc,
          target_level: String(node.level + 1),
          parent_path: (node.path || [currentRaw]).join(','),
          system: system,
        });
        if (effectiveAsOf) pParams.set('as_of', effectiveAsOf);
        if (activeTz) pParams.set('tz', activeTz);
        const res = await fetch(`${API_BASE}/kundalis/${kundali.id}/dashas/children?${pParams.toString()}`);
        if (res.ok) {
          const cData = await res.json();
          setLazyChildrenCache((prev) => ({ ...prev, [cacheKey]: cData.children }));
          setExpandedNodes((prev) => ({ ...prev, [nodeKey]: true }));
        }
      } catch (err) {
        console.error('Failed to lazy load children:', err);
      } finally {
        setLoadingNodeKey(null);
      }
    } else {
      setExpandedNodes((prev) => ({ ...prev, [nodeKey]: true }));
    }
  };

  const jumpToToday = () => {
    setAsOfDate(formatLocalDateTimeInput(new Date()));
  };

  const yearLengthLabel =
    yearLength === 365.25 ? '365.25d (Solar)' :
    yearLength === 360.0 ? '360.00d (Savana)' : '365.256d (Sidereal)';

  // Calculate estimated rows for export
  const estimateExportRows = (): number => {
    let spanYears = 120.0;
    if (exportFrom && exportTo) {
      const s = Date.parse(exportFrom);
      const e = Date.parse(exportTo);
      if (!isNaN(s) && !isNaN(e) && e > s) {
        const spanDays = (e - s) / 86400000.0;
        spanYears = Math.min(120.0, spanDays / 365.25);
      }
    }
    const fraction = Math.min(1.0, spanYears / 120.0);
    const totalNodes = Math.pow(9, exportLevel);
    return Math.max(1, Math.round(totalNodes * fraction));
  };

  const estRows = estimateExportRows();
  const isMarkdownRefused = estRows > 50000 && exportFormat === 'markdown';

  const triggerExportDownload = async () => {
    if (!kundali || isMarkdownRefused) return;
    const q = new URLSearchParams({
      format: exportFormat,
      level: String(exportLevel),
      year_length: String(exportYearLength),
    });
    if (exportFrom) q.set('from', exportFrom);
    if (exportTo) q.set('to', exportTo);

    try {
      const res = await fetch(`${API_BASE}/kundalis/${kundali.id}/dashas/export?${q.toString()}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const ext = exportFormat === 'markdown' ? 'md' : exportFormat;
      const safeName = (kundali.name || kundali.id).toLowerCase().replace(/[^a-z0-9_-]+/g, '_');
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `dashas_${safeName}_L${exportLevel}.${ext}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      console.error('Export download failed', e);
    }
  };

  // Helper to test if a node is currently RUNNING based strictly on start <= as_of < end
  const isNodeRunning = (node: any): boolean => {
    const targetAsOf = data?.as_of_utc;
    if (!targetAsOf || !node) return false;
    const startStr = node.start_utc || node.start;
    const endStr = node.end_utc || node.end;
    if (!startStr || !endStr) return false;
    const asOfMs = Date.parse(targetAsOf);
    const startMs = Date.parse(startStr);
    const endMs = Date.parse(endStr);
    if (isNaN(asOfMs) || isNaN(startMs) || isNaN(endMs)) return false;
    return startMs <= asOfMs && asOfMs < endMs;
  };

  // Recursive tree row renderer
  const renderDashaRows = (nodeList: any[], depth: number = 0, parentKey: string = ''): React.ReactNode => {
    const effectiveAsOf = asOfDate || data?.as_of_utc || '';
    const minuteAsOf = toMinutePrecision(effectiveAsOf);
    return nodeList.map((node: any, idx: number) => {
      const currentRaw = system === 'yogini' ? (node.name || node.lord || '') : (node.lord || node.name || node.sign_name || '');
      const nodeKey = (node.path && node.path.length > 0) ? node.path.join('>') : (parentKey ? `${parentKey}>${currentRaw}` : currentRaw);
      const cacheKey = `${kundali?.id || ''}:${system}:${nodeKey}@${minuteAsOf}:${yearLength}`;
      const isExpanded = !!expandedNodes[nodeKey];
      const children = node.children || lazyChildrenCache[cacheKey] || node.antardashas || [];
      const canExpand = node.level < 6 || (children && children.length > 0);
      const isRunning = isNodeRunning(node);
      const isLoadingThis = loadingNodeKey === nodeKey;

      const label = formatDashaLabel(currentRaw, system, nameMode);
      const code = node.level_code || LEVEL_SHORT_CODES[node.level] || '';
      const rowKey = `${system}-${depth}-${nodeKey}-${idx}-${node.start_utc || node.start || ''}`;

      const canInspect = system !== 'ashtottari' && Number(node.level || 1) <= 4;

      return (
        <React.Fragment key={rowKey}>
          <tr
            data-testid={`dasha-row-${system}-${nodeKey}`}
            onClick={() => {
              if (canInspect) {
                openPeriodInsights(node, nodeKey);
              } else if (canExpand) {
                toggleNodeExpand(node, parentKey);
              }
            }}
            style={{
              cursor: canInspect || canExpand ? 'pointer' : 'default',
              background: isRunning ? 'var(--accent-subtle)' : (isExpanded ? 'var(--surface-2)' : 'transparent'),
              borderLeft: isRunning ? '3px solid var(--accent)' : '3px solid transparent',
              borderBottom: '1px solid var(--border)',
            }}
          >
            <td
              style={{
                padding: '6px 12px',
                paddingLeft: `${12 + depth * 22}px`,
                fontWeight: depth === 0 ? 600 : (isRunning ? 600 : 400),
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              {canExpand ? (
                <button
                  type="button"
                  aria-label="Toggle sub-periods"
                  onClick={(e) => {
                    e.stopPropagation();
                    toggleNodeExpand(node, parentKey);
                  }}
                  style={{
                    border: 'none',
                    background: 'transparent',
                    padding: '2px',
                    display: 'inline-flex',
                    alignItems: 'center',
                    color: 'inherit',
                    cursor: 'pointer',
                  }}
                >
                  {isLoadingThis ? (
                    <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>...</span>
                  ) : isExpanded ? (
                    <ChevronDown size={14} />
                  ) : (
                    <ChevronRight size={14} />
                  )}
                </button>
              ) : (
                <span style={{ width: '18px' }} />
              )}
              {code && (
                <span
                  style={{
                    fontSize: '9.5px',
                    padding: '1px 5px',
                    borderRadius: '3px',
                    background: 'var(--surface-3)',
                    color: 'var(--text-muted)',
                    fontFamily: 'monospace',
                  }}
                >
                  {code}
                </span>
              )}
              <span>{label}</span>
              {canInspect && (
                <button
                  type="button"
                  className="desktop-only"
                  data-testid={`inspect-dasha-${nodeKey}`}
                  title="Click to analyse"
                  onClick={(e) => {
                    e.stopPropagation();
                    openPeriodInsights(node, nodeKey);
                  }}
                  style={{
                    marginLeft: 'auto',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '10px',
                    fontWeight: 600,
                    padding: '2px 7px',
                    borderRadius: '10px',
                    border: '1px solid var(--border)',
                    background: 'var(--surface)',
                    color: 'var(--accent)',
                    cursor: 'pointer',
                    whiteSpace: 'nowrap',
                  }}
                >
                  <Sparkles size={10} />
                  <span>{nameMode === 'hi' ? 'विश्लेषण देखें' : 'Click to analyse'}</span>
                </button>
              )}
              <span
                className="mobile-only tabular-nums"
                style={{
                  marginLeft: 'auto',
                  fontSize: '10px',
                  color: 'var(--text-muted)',
                  whiteSpace: 'nowrap',
                }}
              >
                {formatDdMmmYyyy(node.start_local || node.start_utc)} → {formatDdMmmYyyy(node.end_local || node.end_utc)} ({formatHumanDuration(
                  node.duration_days ??
                    ((node.end_utc && node.start_utc ? Date.parse(node.end_utc) - Date.parse(node.start_utc) : 0) / 86400000),
                )})
              </span>
            </td>
            <td className="desktop-table-cell" style={{ padding: '6px 12px', fontFamily: 'var(--font-mono)', fontSize: '11px', whiteSpace: 'nowrap' }}>
              {formatDdMmmYyyy(node.start_local || node.start_utc)}
            </td>
            <td className="desktop-table-cell" style={{ padding: '6px 12px', fontFamily: 'var(--font-mono)', fontSize: '11px', whiteSpace: 'nowrap' }}>
              {formatDdMmmYyyy(node.end_local || node.end_utc)}
            </td>
            <td className="desktop-table-cell" style={{ padding: '6px 12px', textAlign: 'right', color: 'var(--text-muted)', fontSize: '11px', whiteSpace: 'nowrap' }}>
              {formatHumanDuration(
                node.duration_days ??
                  ((node.end_utc && node.start_utc ? Date.parse(node.end_utc) - Date.parse(node.start_utc) : 0) / 86400000),
              )}
            </td>
          </tr>

          {/* Expanded Children */}
          {isExpanded && children.length > 0 && renderDashaRows(children, depth + 1, nodeKey)}
        </React.Fragment>
      );
    });
  };

  return (
    <div className="workbench-section-stack">
      {/* Unified System Tabs & Controls Toolbar (Sticky Top) */}
      <div className="panel" style={{ position: 'sticky', top: 0, zIndex: 10, background: 'var(--surface)', boxShadow: '0 -16px 0 var(--bg)' }}>
        <div className="panel-header" style={{ flexDirection: 'column', alignItems: 'stretch', gap: '4px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', width: '100%' }}>
            <span style={{ fontWeight: 700, fontSize: '13.5px', color: 'var(--text)' }}>Dashas</span>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <div className="segmented-group" role="group" aria-label="Dasha Name Display">
                {[
                  { id: 'en', label: 'EN' },
                  { id: 'hi', label: 'HI' },
                ].map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    className="segmented-btn"
                    aria-pressed={nameMode === m.id}
                    onClick={() => setNameMode(m.id as any)}
                  >
                    {m.label}
                  </button>
                ))}
              </div>

              <button
                type="button"
                onClick={() => setIsExportOpen(true)}
                style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', padding: '3px 8px', fontSize: '11.5px', background: 'var(--surface)' }}
                title="Export Dasha schedule"
              >
                <Download size={13} />
                <span>{nameMode === 'hi' ? 'निर्यात' : 'Export'}</span>
              </button>
            </div>
          </div>

          <span id="dashas-running-as-of" style={{ fontSize: '10.5px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            Running: {formatInSelectedZone(data?.as_of_utc || new Date().toISOString(), activeTz || 'Asia/Kolkata', { showTime: true, includeOffset: false })}
          </span>
        </div>

        <ScrollableTabBar className="workbench-tablist" role="tablist" aria-label="Dasha Systems">
          {[
            { id: 'vimshottari', label: nameMode === 'hi' ? 'विंशोत्तरी' : 'Vimshottari' },
            { id: 'yogini', label: nameMode === 'hi' ? 'योगिनी' : 'Yogini' },
            { id: 'chara', label: nameMode === 'hi' ? 'चर' : 'Chara' },
            { id: 'ashtottari', label: nameMode === 'hi' ? 'अष्टोत्तरी' : 'Ashtottari' },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={system === tab.id}
              className="workbench-tab"
              onClick={() => handleSystemChange(tab.id as any)}
            >
              {tab.label}
            </button>
          ))}
        </ScrollableTabBar>
      </div>

      {/* Secondary Controls Bar: Depth Selector + Range Filter + Jump Date */}
      <div className="toolbar-bar" style={{ fontSize: '11px' }}>
        {/* Level Selector (Vimshottari, Yogini, Chara) */}
        {(system === 'vimshottari' || system === 'yogini' || system === 'chara') && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ color: 'var(--text-muted)', fontWeight: 500 }}>
              {nameMode === 'hi' ? 'गहराई स्तर:' : 'Depth:'}
            </span>
            <div className="segmented-group">
              {[
                { lvl: 1, label: 'L1' },
                { lvl: 2, label: 'L2' },
                { lvl: 3, label: 'L3' },
                { lvl: 4, label: 'L4' },
                { lvl: 5, label: 'L5' },
                { lvl: 6, label: 'L6' },
              ].map((item) => (
                <button
                  key={item.lvl}
                  type="button"
                  className="segmented-btn"
                  aria-pressed={level === item.lvl}
                  onClick={() => setLevel(item.lvl)}
                  title={LEVEL_MAP[item.lvl] ? `${LEVEL_MAP[item.lvl].en} (${LEVEL_MAP[item.lvl].hi})` : ''}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Date Range Filters */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
          <span style={{ color: 'var(--text-muted)' }}>Range:</span>
          <DateDDMMYYYYInput
            value={fromDate}
            onChange={(val) => setFromDate(val)}
            style={{ fontSize: '11px' }}
          />
          <span style={{ color: 'var(--text-muted)' }}>to</span>
          <DateDDMMYYYYInput
            value={toDate}
            onChange={(val) => setToDate(val)}
            style={{ fontSize: '11px' }}
          />
          {(fromDate || toDate) && (
            <button
              type="button"
              onClick={() => { setFromDate(''); setToDate(''); }}
              style={{ padding: '2px 6px', fontSize: '10.5px', background: 'transparent', color: 'var(--text-muted)', border: 'none' }}
            >
              Clear
            </button>
          )}
        </div>

        {/* As-Of Date & Jump to Today */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
          <span style={{ color: 'var(--text-muted)' }}>As Of:</span>
          <DateTimeDDMMYYYYInput
            value={asOfDate}
            onChange={(val) => setAsOfDate(val)}
            style={{ fontSize: '11px' }}
          />
          <button
            type="button"
            onClick={jumpToToday}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '3px', padding: '2px 7px', fontSize: '10.5px', background: 'var(--surface-2)' }}
          >
            <Calendar size={11} />
            <span>Today</span>
          </button>
        </div>

        {/* Year Duration */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          <span style={{ color: 'var(--text-muted)' }}>Year:</span>
          <select
            value={yearLength}
            onChange={(e) => setYearLength(parseFloat(e.target.value))}
            style={{
              padding: '2px 6px',
              fontSize: '11px',
              background: 'var(--bg)',
              color: 'var(--text)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
            }}
          >
            <option value={365.25}>365.25d (Solar)</option>
            <option value={360.0}>360.00d (Savana)</option>
            <option value={365.256363}>365.256d (Sidereal)</option>
          </select>
        </div>
      </div>

      {isLoading && (
        <div style={{ padding: 'var(--space-3)', color: 'var(--text-muted)', fontSize: '12px', textAlign: 'center' }}>
          Loading dasha schedule...
        </div>
      )}

      {error && (
        <div style={{ padding: 'var(--space-3)', color: 'var(--danger, #ef4444)', fontSize: '12px' }}>
          {error}
        </div>
      )}

      {/* Ashtottari Applicability Workbench */}
      {data && system === 'ashtottari' && (
        <div
          style={{
            padding: 'var(--space-3)',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            display: 'flex',
            flexDirection: 'column',
            gap: 'var(--space-2)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <AlertCircle size={17} color={data.is_applicable ? 'var(--text)' : 'var(--accent)'} />
              <span style={{ fontWeight: 600, fontSize: '13px' }}>
                Ashtottari Applicability: {data.is_applicable ? 'APPLICABLE' : 'NOT APPLICABLE'}
              </span>
            </div>
            <div style={{ display: 'flex', gap: '4px' }}>
              {[
                { id: 'rahu_kendra_trikona', label: 'BPHS Affirmative' },
                { id: 'rahu_non_kendra', label: 'BPHS Prohibitive' },
                { id: 'kendra_plus_paksha', label: 'BPHS Combined' },
              ].map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setAshtottariVariant(r.id)}
                  style={{
                    padding: '3px 8px',
                    fontSize: '10.5px',
                    borderRadius: 'var(--radius)',
                    border: '1px solid var(--border)',
                    background: ashtottariVariant === r.id ? 'var(--accent)' : 'var(--surface-2)',
                    color: ashtottariVariant === r.id ? 'var(--accent-text, #fff)' : 'var(--text)',
                    cursor: 'pointer',
                  }}
                >
                  {r.label}
                </button>
              ))}
            </div>
          </div>
          <p style={{ fontSize: '11.5px', color: 'var(--text-muted)', margin: 0 }}>
            {data.applicability_reason}
          </p>
        </div>
      )}

      {/* 6-Level Active Lineage Card (Vimshottari, Yogini, Chara) */}
      {data && data.system === system && (system === 'vimshottari' || system === 'yogini' || system === 'chara') && data.running_path && Array.isArray(data.running_path) && (
        <div
          style={{
            padding: 'var(--space-3)',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            display: 'flex',
            flexDirection: 'column',
            gap: 'var(--space-2)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Clock size={15} color="var(--accent)" />
              <span style={{ fontWeight: 600, fontSize: '12.5px' }}>
                Active Running Dasha
              </span>
            </div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Evaluated at {formatDateTimeDDMMYYYY(data.as_of_local || data.as_of_utc)} ({yearLengthLabel})
            </div>
          </div>

          {/* Lineage Pills Grid */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))',
              gap: 'var(--space-2)',
            }}
          >
            {data.running_path.map((lvl: any) => {
              const remDays = lvl.remaining_seconds ? lvl.remaining_seconds / 86400.0 : 0;
              const remText = remDays >= 1
                ? (nameMode === 'hi' ? `${remDays.toFixed(1)} दिन शेष` : `${remDays.toFixed(1)}d remaining`)
                : (nameMode === 'hi' ? `${(lvl.remaining_seconds / 3600).toFixed(1)} घंटे शेष` : `${(lvl.remaining_seconds / 3600).toFixed(1)}h remaining`);
              const pct = (lvl.fraction_elapsed * 100).toFixed(1);
              const lvlInfo = LEVEL_MAP[lvl.level];
              const lvlTitle = nameMode === 'hi'
                ? `${lvlInfo?.code || lvl.level_code} · ${lvlInfo?.hi}`
                : nameMode === 'both'
                ? `${lvlInfo?.code || lvl.level_code} · ${lvlInfo?.en} (${lvlInfo?.hi})`
                : `${lvlInfo?.code || lvl.level_code} · ${lvlInfo?.en}`;

              const canClickPill = lvl.level <= 4;
              const pillNode = {
                ...lvl,
                path: data.running_path.slice(0, lvl.level).map((x: any) => x.lord),
              };
              return (
                <div
                  key={lvl.level}
                  data-testid={`active-lineage-pill-L${lvl.level}`}
                  role={canClickPill ? 'button' : undefined}
                  tabIndex={canClickPill ? 0 : undefined}
                  title={canClickPill ? 'Click to inspect BPHS Fruits & Caution Warnings' : undefined}
                  onClick={() => canClickPill && openPeriodInsights(pillNode, pillNode.path.join('>'))}
                  onKeyDown={(e) => {
                    if (canClickPill && (e.key === 'Enter' || e.key === ' ')) {
                      e.preventDefault();
                      openPeriodInsights(pillNode, pillNode.path.join('>'));
                    }
                  }}
                  style={{
                    padding: '6px 10px',
                    background: 'var(--surface-2)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    fontSize: '11px',
                    cursor: canClickPill ? 'pointer' : 'default',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)', fontSize: '10px' }}>
                    <span>{lvlTitle}</span>
                    <span>{pct}%</span>
                  </div>
                  <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--accent)', margin: '2px 0' }}>
                    {formatDashaLabel(lvl.lord, system, nameMode)}
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                    {formatDateDDMMYYYY(lvl.start_local || lvl.start_utc)} → {formatDateDDMMYYYY(lvl.end_local || lvl.end_utc)}
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>
                    {remText}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Yogini / Chara Active Period Badge */}
      {data && data.system === system && (system === 'yogini' || system === 'chara') && data.active_md && (
        <div
          style={{
            padding: 'var(--space-3)',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            display: 'flex',
            gap: 'var(--space-3)',
            flexWrap: 'wrap',
          }}
        >
          <div>
            <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
              {nameMode === 'hi' ? 'सक्रिय महादशा' : 'ACTIVE MAHADASHA'} ({yearLengthLabel})
            </div>
            <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--accent)' }}>
              {formatDashaLabel(data.active_md.name || data.active_md.sign_name || data.active_md.lord || '', system, nameMode)}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
              {formatDateDDMMYYYY(data.active_md.start_local || data.active_md.start_utc)} to {formatDateDDMMYYYY(data.active_md.end_local || data.active_md.end_utc)}
            </div>
          </div>
          {data.active_ad && (
            <div>
              <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                {nameMode === 'hi' ? 'सक्रिय अंतरदशा' : 'ACTIVE ANTARDASHA'}
              </div>
              <div style={{ fontSize: '13px', fontWeight: 600 }}>
                {formatDashaLabel(data.active_ad.name || data.active_ad.sign_name || data.active_ad.lord || '', system, nameMode)}
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                {formatDateDDMMYYYY(data.active_ad.start_local || data.active_ad.start_utc)} to {formatDateDDMMYYYY(data.active_ad.end_local || data.active_ad.end_utc)}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Dasha Tree Table */}
      {data && data.system === system && data.tree && (
        <div
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            overflow: 'hidden',
          }}
        >
          <table className="table" style={{ width: '100%', fontSize: '11.5px', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ background: 'var(--surface-2)', borderBottom: '1px solid var(--border)' }}>
                <th style={{ padding: '6px 12px', textAlign: 'left', width: '38%' }}>
                  {nameMode === 'hi' ? 'दशा / क्रम' : nameMode === 'both' ? 'Period / Lineage (दशा / क्रम)' : 'Period / Lineage'}
                </th>
                <th className="desktop-table-cell" style={{ padding: '6px 12px', textAlign: 'left', width: '22%' }}>
                  {nameMode === 'hi' ? 'प्रारम्भ तिथि' : nameMode === 'both' ? 'Start Date (प्रारम्भ)' : 'Start Date'}
                </th>
                <th className="desktop-table-cell" style={{ padding: '6px 12px', textAlign: 'left', width: '22%' }}>
                  {nameMode === 'hi' ? 'समाप्ति तिथि' : nameMode === 'both' ? 'End Date (समाप्ति)' : 'End Date'}
                </th>
                <th className="desktop-table-cell" style={{ padding: '6px 12px', textAlign: 'right', width: '18%' }}>
                  {nameMode === 'hi' ? 'अवधि' : nameMode === 'both' ? 'Duration (अवधि)' : 'Duration'} ({yearLengthLabel})
                </th>
              </tr>
            </thead>
            <tbody>
              {renderDashaRows(data.tree)}
            </tbody>
          </table>
        </div>
      )}

      {/* Classical Source Citation Panel */}
      {data && (
        <div
          style={{
            padding: 'var(--space-2) var(--space-3)',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            fontSize: '11px',
            color: 'var(--text-muted)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <Info size={14} />
          <span>
            {system === 'vimshottari' && 'Source: Brihat Parashara Hora Shastra (BPHS) Chapter 46 (120-Year Solar Standard); Exact Rational Cumulative Arithmetic.'}
            {system === 'yogini' && 'Source: BPHS Chapter 46, Verses 70-76 (36-Year Cycle). Traditional Lords: Mangala (Moon), Pingala (Sun), Dhanya (Jupiter), Bhramari (Mars), Bhadrika (Mercury), Ulka (Saturn), Siddha (Venus), Sankata (Rahu).'}
            {system === 'chara' && (data.source_citation || 'Source: K.N. Rao, Jaimini Upadesha Sutras 1.2.')}
            {system === 'ashtottari' && (data.source_citation || 'Source: BPHS Chapter 46, Verses 13-14.')}
          </span>
        </div>
      )}

      {/* Export Schedule Modal */}
      {isExportOpen && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            width: '100vw',
            height: '100vh',
            background: 'rgba(0,0,0,0.5)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 9999,
          }}
        >
          <div
            style={{
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              width: '460px',
              maxWidth: '90vw',
              padding: 'var(--space-4)',
              display: 'flex',
              flexDirection: 'column',
              gap: 'var(--space-3)',
              boxShadow: '0 10px 25px rgba(0,0,0,0.3)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ fontWeight: 600, fontSize: '14px' }}>Export Dasha Schedule</div>
              <button
                type="button"
                onClick={() => setIsExportOpen(false)}
                style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--text-muted)' }}
              >
                <X size={16} />
              </button>
            </div>

            {/* Controls */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '11.5px' }}>
              {/* Deepest Level */}
              <div>
                <label style={{ display: 'block', marginBottom: '4px', color: 'var(--text-muted)' }}>Deepest Hierarchy Level (1..6):</label>
                <select
                  value={exportLevel}
                  onChange={(e) => setExportLevel(parseInt(e.target.value, 10))}
                  style={{ width: '100%', padding: '5px', background: 'var(--bg)', color: 'var(--text)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}
                >
                  {[1, 2, 3, 4, 5, 6].map((lvl) => (
                    <option key={lvl} value={lvl}>
                      Level {lvl}: {LEVEL_LABELS[lvl]}
                    </option>
                  ))}
                </select>
              </div>

              {/* Format */}
              <div>
                <label style={{ display: 'block', marginBottom: '4px', color: 'var(--text-muted)' }}>Export Format:</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {(['markdown', 'csv', 'json'] as const).map((fmt) => (
                    <button
                      key={fmt}
                      type="button"
                      onClick={() => setExportFormat(fmt)}
                      style={{
                        flex: 1,
                        padding: '5px',
                        textTransform: 'uppercase',
                        fontSize: '11px',
                        fontWeight: exportFormat === fmt ? 600 : 400,
                        background: exportFormat === fmt ? 'var(--accent)' : 'var(--surface-2)',
                        color: exportFormat === fmt ? 'var(--accent-text, #fff)' : 'var(--text)',
                        border: '1px solid var(--border)',
                        borderRadius: 'var(--radius)',
                        cursor: 'pointer',
                      }}
                    >
                      {fmt}
                    </button>
                  ))}
                </div>
              </div>

              {/* Date Range */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                <div>
                  <label style={{ display: 'block', marginBottom: '4px', color: 'var(--text-muted)' }}>From Date:</label>
                  <DateDDMMYYYYInput
                    value={exportFrom}
                    onChange={(val) => setExportFrom(val)}
                    style={{ width: '100%', fontSize: '11px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', marginBottom: '4px', color: 'var(--text-muted)' }}>To Date:</label>
                  <DateDDMMYYYYInput
                    value={exportTo}
                    onChange={(val) => setExportTo(val)}
                    style={{ width: '100%', fontSize: '11px' }}
                  />
                </div>
              </div>

              {/* Year Duration */}
              <div>
                <label style={{ display: 'block', marginBottom: '4px', color: 'var(--text-muted)' }}>Year Duration:</label>
                <select
                  value={exportYearLength}
                  onChange={(e) => setExportYearLength(parseFloat(e.target.value))}
                  style={{ width: '100%', padding: '5px', background: 'var(--bg)', color: 'var(--text)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}
                >
                  <option value={365.25}>365.25 days (Solar Standard)</option>
                  <option value={360.0}>360.00 days (Savana)</option>
                  <option value={365.256363}>365.256 days (Sidereal)</option>
                </select>
              </div>

              {/* Estimated Row Count Card */}
              <div
                style={{
                  padding: '8px 12px',
                  background: 'var(--surface-2)',
                  borderRadius: 'var(--radius)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <span style={{ color: 'var(--text-muted)' }}>Estimated Terminal Rows:</span>
                <span style={{ fontWeight: 700, fontFamily: 'monospace', fontSize: '12.5px' }}>
                  {estRows.toLocaleString()}
                </span>
              </div>

              {/* Safeguard Warning if > 50,000 and Markdown */}
              {isMarkdownRefused && (
                <div
                  style={{
                    padding: '8px 12px',
                    background: 'rgba(239, 68, 68, 0.1)',
                    border: '1px solid #ef4444',
                    borderRadius: 'var(--radius)',
                    color: '#ef4444',
                    fontSize: '11px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                  }}
                >
                  <AlertCircle size={15} />
                  <span>
                    Markdown export is disabled for &gt; 50,000 rows. Please select <strong>CSV</strong> or narrow the date range.
                  </span>
                </div>
              )}
            </div>

            {/* Modal Actions */}
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '4px' }}>
              <button
                type="button"
                onClick={() => setIsExportOpen(false)}
                style={{
                  padding: '6px 14px',
                  fontSize: '11.5px',
                  background: 'transparent',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  cursor: 'pointer',
                }}
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={isMarkdownRefused}
                onClick={async () => {
                  try {
                    const params = new URLSearchParams({
                      format: exportFormat,
                      level: String(exportLevel),
                      year_length: String(yearLength),
                    });
                    if (exportFrom) params.set('from', exportFrom);
                    if (exportTo) params.set('to', exportTo);
                    const res = await fetch(`${API_BASE}/kundalis/${kundali.id}/dashas/export?${params.toString()}`);
                    if (!res.ok) throw new Error(`HTTP ${res.status}`);
                    const text = await res.text();
                    await navigator.clipboard.writeText(text);
                    setCopiedExport(true);
                    setTimeout(() => setCopiedExport(false), 2000);
                  } catch (e) {
                    console.error('Copy failed', e);
                  }
                }}
                style={{
                  padding: '6px 12px',
                  fontSize: '11.5px',
                  fontWeight: 600,
                  background: 'var(--surface-2)',
                  color: copiedExport ? 'var(--success)' : 'var(--text)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  cursor: isMarkdownRefused ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '5px',
                }}
              >
                {copiedExport ? <Check size={13} /> : <Copy size={13} />}
                <span>{copiedExport ? 'Copied!' : 'Copy'}</span>
              </button>
              <button
                type="button"
                disabled={isMarkdownRefused}
                onClick={triggerExportDownload}
                style={{
                  padding: '6px 14px',
                  fontSize: '11.5px',
                  fontWeight: 600,
                  background: isMarkdownRefused ? 'var(--surface-3)' : 'var(--accent)',
                  color: isMarkdownRefused ? 'var(--text-muted)' : 'var(--accent-text)',
                  border: 'none',
                  borderRadius: 'var(--radius)',
                  cursor: isMarkdownRefused ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '5px',
                }}
              >
                <Download size={13} />
                <span>Download {exportFormat.toUpperCase()}</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Dasha Period Analysis Modal (Fruits & Caution Warnings) */}
      {selectedInsightPeriod && (
        <div
          data-testid="dasha-period-modal"
          role="dialog"
          aria-modal="true"
          onClick={() => setSelectedInsightPeriod(null)}
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            width: '100vw',
            height: '100vh',
            background: 'rgba(0,0,0,0.58)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 10000,
            padding: 'var(--space-3)',
          }}
        >
          <div
            data-testid="dasha-period-modal-card"
            onClick={(e) => e.stopPropagation()}
            style={{
              background: 'var(--surface-2)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius-md)',
              width: 'min(1040px, 95vw)',
              height: 'min(88vh, 780px)',
              overflow: 'hidden',
              padding: 'clamp(12px, 2vw, 18px)',
              display: 'flex',
              flexDirection: 'column',
              gap: 'var(--space-3)',
              boxShadow: '0 14px 36px rgba(0,0,0,0.4)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '12px', borderBottom: '1px solid var(--border)', paddingBottom: '10px', flexShrink: 0 }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '7px', fontWeight: 700, fontSize: '14.5px', color: 'var(--text)' }}>
                  <Sparkles size={15} color="var(--accent)" />
                  <span data-testid="dasha-modal-breadcrumb">{selectedInsightPeriod.breadcrumb}</span>
                </div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  {selectedInsightPeriod.startStr} → {selectedInsightPeriod.endStr} · Depth L1–L{selectedInsightPeriod.maxLevel}
                </div>
              </div>
              <button
                type="button"
                data-testid="close-dasha-modal"
                aria-label="Close period analysis"
                onClick={() => setSelectedInsightPeriod(null)}
                style={{
                  background: 'var(--surface)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '4px',
                  cursor: 'pointer',
                  color: 'var(--text)',
                  display: 'flex',
                }}
              >
                <X size={16} />
              </button>
            </div>

            {loadingPeriodInsights ? (
              <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12.5px' }}>
                Evaluating BPHS Houses, Shadbala, Ishta/Kashta & SAV triggers...
              </div>
            ) : periodInsightsError ? (
              <div style={{ padding: 'var(--space-3)', color: 'var(--danger)', fontSize: '12px' }}>
                {periodInsightsError}
              </div>
            ) : periodInsights ? (
              <DashaInsightsView insights={periodInsights} fillHeight />
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
};
