import React, { useState, useEffect, useMemo } from 'react';
import { Globe, MapPin } from 'lucide-react';
import type { AstroState, GrahaState } from '../types/astro';
import { formatDateTimeDDMMYYYY } from '../utils/timezone';
import { NorthIndianChart } from './NorthIndianChart';
import { SouthIndianChart } from './SouthIndianChart';

type MundaneSubTab = 'ingresses' | 'eclipses' | 'lunations';
type LunationFilter = 'all' | 'new' | 'full';

interface MundanePlanetItem {
  longitude: number;
  rashi: number;
  degree: number;
  house?: number;
  retrograde?: boolean;
}

interface MundaneLagna {
  rashi: number;
  degree: number;
  rashi_en: string;
  rashi_hi?: string;
}

interface MundaneEvent {
  type?: string;
  type_hi?: string;
  subtype?: string;
  sankranti_name?: string;
  sign_index?: number;
  sign_en?: string;
  sign_hi?: string;
  sun_sign_en?: string;
  sun_sign_hi?: string;
  ingress_utc?: string;
  ingress_local?: string;
  datetime_utc?: string;
  datetime_local?: string;
  julian_day: number;
  lagna?: MundaneLagna;
  planets?: Record<string, MundanePlanetItem>;
}

interface Props {
  lang: 'en' | 'hi';
  activeTz: string;
  kundalis?: Array<{ id: string; name: string; place_name?: string; lat: number; lon: number }>;
  chartStyle?: 'north' | 'south';
  onChangeChartStyle?: (style: 'north' | 'south') => void;
  showDegrees?: boolean;
}

const PLANET_ORDER = ['sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn', 'rahu', 'ketu'] as const;

const PLANET_NAMES: Record<string, { en: string; hi: string }> = {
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

const RASHI_NAMES: Array<{ en: string; hi: string }> = [
  { en: 'Aries', hi: 'मेष' },
  { en: 'Taurus', hi: 'वृषभ' },
  { en: 'Gemini', hi: 'मिथुन' },
  { en: 'Cancer', hi: 'कर्क' },
  { en: 'Leo', hi: 'सिंह' },
  { en: 'Virgo', hi: 'कन्या' },
  { en: 'Libra', hi: 'तुला' },
  { en: 'Scorpio', hi: 'वृश्चिक' },
  { en: 'Sagittarius', hi: 'धनु' },
  { en: 'Capricorn', hi: 'मकर' },
  { en: 'Aquarius', hi: 'कुम्भ' },
  { en: 'Pisces', hi: 'मीन' },
];

const PRESET_LOCATIONS = [
  { key: '28.6139,77.209', label: 'New Delhi, India (28.61N, 77.21E)', lat: 28.6139, lon: 77.209 },
  { key: '25.3176,82.9739', label: 'Varanasi, India (25.32N, 82.97E)', lat: 25.3176, lon: 82.9739 },
  { key: '23.1765,75.7885', label: 'Ujjain, India (23.18N, 75.79E)', lat: 23.1765, lon: 75.7885 },
  { key: '19.076,72.8777', label: 'Mumbai, India (19.08N, 72.88E)', lat: 19.076, lon: 72.8777 },
  { key: '22.5726,88.3639', label: 'Kolkata, India (22.57N, 88.36E)', lat: 22.5726, lon: 88.3639 },
  { key: '12.9716,77.5946', label: 'Bengaluru, India (12.97N, 77.59E)', lat: 12.9716, lon: 77.5946 },
  { key: '38.9072,-77.0369', label: 'Washington, DC (38.91N, 77.04W)', lat: 38.9072, lon: -77.0369 },
  { key: '51.5072,-0.1276', label: 'London, UK (51.51N, 0.13W)', lat: 51.5072, lon: -0.1276 },
  { key: '35.6762,139.6503', label: 'Tokyo, Japan (35.68N, 139.65E)', lat: 35.6762, lon: 139.6503 },
];

const YEAR_OPTIONS = [2020, 2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2031, 2032];

const TAB_CONFIG: Array<{ key: MundaneSubTab; id: string; labelEn: string; labelHi: string }> = [
  { key: 'ingresses', id: 'mundane-tab-ingresses', labelEn: '12 Sun Ingresses', labelHi: '12 संक्रान्तियां' },
  { key: 'eclipses', id: 'mundane-tab-eclipses', labelEn: 'Eclipses', labelHi: 'ग्रहण (Eclipses)' },
  { key: 'lunations', id: 'mundane-tab-lunations', labelEn: 'Lunations (New/Full)', labelHi: 'अमावस्या व पूर्णिमा' },
];

function formatDegMin(degVal?: number | null): string {
  if (degVal === undefined || degVal === null || Number.isNaN(degVal)) return '—';
  const norm = ((degVal % 30) + 30) % 30;
  let d = Math.floor(norm);
  let m = Math.round((norm - d) * 60);
  if (m === 60) {
    d = (d + 1) % 30;
    m = 0;
  }
  return `${String(d).padStart(2, '0')}°${String(m).padStart(2, '0')}'`;
}

function buildMundaneAstroState(
  ev: MundaneEvent,
  lat: number,
  lon: number,
  tz: string,
): AstroState | null {
  if (!ev.lagna || !ev.planets) return null;
  const ascRashi = ev.lagna.rashi || 1;
  const ascDeg = ev.lagna.degree ?? 0;

  const grahas: Record<string, GrahaState> = {};
  for (const [planetKey, info] of Object.entries(ev.planets)) {
    const rashi = info.rashi || 1;
    const deg = info.degree ?? ((info.longitude || 0) % 30);
    const house = info.house ?? (((rashi - ascRashi) % 12) + 12) % 12 + 1;
    grahas[planetKey] = {
      planet: planetKey,
      tropical_lon: info.longitude ?? 0,
      ayanamsa_value: 0,
      sidereal_lon: info.longitude ?? 0,
      rashi,
      degree: deg,
      deg_dms: formatDegMin(deg),
      nakshatra: 1,
      pada: 1,
      speed: info.retrograde ? -1 : 1,
      retrograde: Boolean(info.retrograde),
      combust: false,
      vargottama: false,
      declination: 0,
      latitude: 0,
      sun_elongation: 0,
      moon_illumination: 0,
      rashi_lord: '',
      nakshatra_lord: '',
      house,
      house_from_lagna_refs: {},
      house_from_moon_refs: {},
    };
  }

  return {
    datetime_utc: ev.ingress_utc || ev.datetime_utc || '',
    datetime_local: ev.ingress_local || ev.datetime_local || '',
    latitude: lat,
    longitude: lon,
    altitude: 0,
    timezone: tz,
    ayanamsa_id: 'lahiri_chitra_paksha',
    ayanamsa_value: 0,
    ephemeris_mode: 'SWIEPH',
    engine_version: 'mundane',
    ascendant_tropical: ascDeg,
    ascendant_sidereal: (ascRashi - 1) * 30 + ascDeg,
    ascendant_rashi: ascRashi,
    ascendant_degree: ascDeg,
    ascendant_deg_dms: formatDegMin(ascDeg),
    ascendant_nakshatra: 1,
    ascendant_pada: 1,
    grahas,
    bhavas: [],
    panchanga: {
      vara_idx: 0,
      vara_name: '',
      tithi_idx: 0,
      tithi_name: '',
      tithi_paksha: '',
      tithi_fraction: 0,
      yoga_idx: 0,
      yoga_name: '',
      karana_idx: 0,
      karana_name: '',
    },
    drishtis: [],
    pairs: [],
  };
}

function getEventHeadline(ev: MundaneEvent, subTab: MundaneSubTab, lang: 'en' | 'hi'): string {
  if (subTab === 'ingresses') {
    const signLabel = lang === 'hi' ? ev.sign_hi : ev.sign_en;
    return ev.sankranti_name ? `${signLabel || ''} (${ev.sankranti_name})` : (signLabel || 'Sankranti');
  }
  if (subTab === 'eclipses') {
    const kind = ev.type === 'Solar'
      ? (lang === 'hi' ? 'सूर्य ग्रहण' : 'Solar Eclipse')
      : (lang === 'hi' ? 'चन्द्र ग्रहण' : 'Lunar Eclipse');
    return ev.subtype ? `${kind} — ${ev.subtype}` : kind;
  }
  const isNew = Boolean(ev.type?.toLowerCase().includes('new') || ev.type?.toLowerCase().includes('amavasya'));
  if (lang === 'hi') {
    return isNew ? 'अमावस्या (New Moon)' : 'पूर्णिमा (Full Moon)';
  }
  return isNew ? 'New Moon (Amavasya)' : 'Full Moon (Purnima)';
}

function getEventLocalTimestamp(ev: MundaneEvent): string {
  return formatDateTimeDDMMYYYY(ev.ingress_local || ev.datetime_local);
}

export const MundaneTab: React.FC<Props> = ({
  lang,
  activeTz,
  kundalis = [],
  chartStyle: propChartStyle,
  onChangeChartStyle,
  showDegrees = true,
}) => {
  const [subTab, setSubTab] = useState<MundaneSubTab>('ingresses');
  const [selectedYear, setSelectedYear] = useState<number>(2026);
  const [lunationFilter, setLunationFilter] = useState<LunationFilter>('all');
  const [localChartStyle, setLocalChartStyle] = useState<'north' | 'south'>('north');

  const activeChartStyle = propChartStyle ?? localChartStyle;
  const setActiveChartStyle = onChangeChartStyle ?? setLocalChartStyle;

  const [lat, setLat] = useState<number>(() => {
    const saved = localStorage.getItem('astro_last_lat');
    const parsed = saved ? parseFloat(saved) : NaN;
    return Number.isFinite(parsed) ? parsed : 28.6139;
  });
  const [lon, setLon] = useState<number>(() => {
    const saved = localStorage.getItem('astro_last_lon');
    const parsed = saved ? parseFloat(saved) : NaN;
    return Number.isFinite(parsed) ? parsed : 77.209;
  });
  const [placeName, setPlaceName] = useState<string>(
    () => localStorage.getItem('astro_last_place') || 'New Delhi, India (28.61N, 77.21E)',
  );

  const [items, setItems] = useState<MundaneEvent[]>([]);
  const [selectedIdx, setSelectedIdx] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const handlePlaceChange = (newLat: number, newLon: number, newPlace: string) => {
    setLat(newLat);
    setLon(newLon);
    setPlaceName(newPlace);
    try {
      localStorage.setItem('astro_last_lat', String(newLat));
      localStorage.setItem('astro_last_lon', String(newLon));
      localStorage.setItem('astro_last_place', newPlace);
    } catch {
      // Ignore storage failures in restricted contexts
    }
  };

  useEffect(() => {
    const controller = new AbortController();
    const qsBase = `lat=${lat}&lon=${lon}&tz_str=${encodeURIComponent(activeTz)}`;
    const urlByTab: Record<MundaneSubTab, string> = {
      ingresses: `/api/v1/mundane/ingresses?year=${selectedYear}&${qsBase}`,
      eclipses: `/api/v1/mundane/eclipses?start_year=${selectedYear}&end_year=${selectedYear}&${qsBase}`,
      lunations: `/api/v1/mundane/lunations?start_year=${selectedYear}&end_year=${selectedYear}&${qsBase}`,
    };

    const loadMundane = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch(urlByTab[subTab], { signal: controller.signal });
        if (!res.ok) {
          const errJson = await res.json().catch(() => null);
          throw new Error(errJson?.detail || `Server error (${res.status})`);
        }
        const data: MundaneEvent[] = await res.json();
        setItems(Array.isArray(data) ? data : []);
        setSelectedIdx(0);
      } catch (err: any) {
        if (err?.name === 'AbortError') return;
        setError(err?.message || 'Failed to load mundane data');
        setItems([]);
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    };

    loadMundane();
    return () => controller.abort();
  }, [subTab, selectedYear, lat, lon, activeTz]);

  const visibleItems = useMemo(() => {
    if (subTab !== 'lunations' || lunationFilter === 'all') return items;
    return items.filter((ev) => {
      const isNew = Boolean(ev.type?.toLowerCase().includes('new') || ev.type?.toLowerCase().includes('amavasya'));
      return lunationFilter === 'new' ? isNew : !isNew;
    });
  }, [items, subTab, lunationFilter]);

  useEffect(() => {
    if (selectedIdx >= visibleItems.length) {
      setSelectedIdx(0);
    }
  }, [visibleItems.length, selectedIdx]);

  const selectedEvent = visibleItems[selectedIdx] || null;

  const selectedAstroState = useMemo(() => {
    if (!selectedEvent) return null;
    return buildMundaneAstroState(selectedEvent, lat, lon, activeTz);
  }, [selectedEvent, lat, lon, activeTz]);

  const handleTabKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, idx: number) => {
    let nextIdx: number | null = null;
    if (e.key === 'ArrowRight') nextIdx = (idx + 1) % TAB_CONFIG.length;
    else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + TAB_CONFIG.length) % TAB_CONFIG.length;
    else if (e.key === 'Home') nextIdx = 0;
    else if (e.key === 'End') nextIdx = TAB_CONFIG.length - 1;
    if (nextIdx === null) return;
    e.preventDefault();
    const nextTab = TAB_CONFIG[nextIdx];
    setSubTab(nextTab.key);
    document.getElementById(nextTab.id)?.focus();
  };

  const activeTabMeta = TAB_CONFIG.find((t) => t.key === subTab) || TAB_CONFIG[0];
  const currentLocationKey = `${lat},${lon}`;
  const isKnownLocation =
    PRESET_LOCATIONS.some((p) => Math.abs(p.lat - lat) < 0.005 && Math.abs(p.lon - lon) < 0.005) ||
    kundalis.some((k) => Math.abs(k.lat - lat) < 0.005 && Math.abs(k.lon - lon) < 0.005);

  return (
    <div className="workbench-section-stack" style={{ padding: 'var(--space-3)' }}>
      {/* Header & Controls Bar */}
      <div className="toolbar-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <Globe size={16} color="var(--accent)" />
          <h3 style={{ fontSize: '14px', fontWeight: 600, margin: 0 }}>
            {lang === 'hi' ? 'मेदनीय ज्योतिष (संक्रान्ति, ग्रहण एवं युति-वियोग)' : 'Mundane Charts (Ingress, Eclipse, Lunation)'}
          </h3>
          <span className="badge tabular-nums" style={{ fontSize: '11px' }}>
            {visibleItems.length}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
          <div className="segmented-group" role="tablist" aria-label="Mundane Views">
            {TAB_CONFIG.map((tab, idx) => (
              <button
                key={tab.key}
                id={tab.id}
                type="button"
                role="tab"
                aria-selected={subTab === tab.key}
                className="segmented-btn"
                aria-pressed={subTab === tab.key}
                tabIndex={subTab === tab.key ? 0 : -1}
                onKeyDown={(e) => handleTabKeyDown(e, idx)}
                onClick={() => setSubTab(tab.key)}
              >
                {lang === 'hi' ? tab.labelHi : tab.labelEn}
              </button>
            ))}
          </div>

          {subTab === 'lunations' && (
            <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'तिथि फ़िल्टर' : 'Lunation Filter'}>
              {([
                { k: 'all', en: 'All', hi: 'सभी' },
                { k: 'new', en: 'New', hi: 'अमावस्या' },
                { k: 'full', en: 'Full', hi: 'पूर्णिमा' },
              ] as const).map((f) => (
                <button
                  key={f.k}
                  type="button"
                  className="segmented-btn"
                  aria-pressed={lunationFilter === f.k}
                  onClick={() => setLunationFilter(f.k)}
                >
                  {lang === 'hi' ? f.hi : f.en}
                </button>
              ))}
            </div>
          )}

          {/* Location Picker */}
          <label style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11.5px', color: 'var(--text-muted)' }}>
            <MapPin size={13} />
            <span className="sr-only">{lang === 'hi' ? 'स्थान चुनें' : 'Observer Location'}</span>
            <select
              aria-label={lang === 'hi' ? 'स्थान चुनें' : 'Observer Location'}
              value={currentLocationKey}
              onChange={(e) => {
                const [nLat, nLon] = e.target.value.split(',').map(Number);
                const preset = PRESET_LOCATIONS.find((p) => Math.abs(p.lat - nLat) < 0.005 && Math.abs(p.lon - nLon) < 0.005);
                const matchK = kundalis.find((k) => Math.abs(k.lat - nLat) < 0.005 && Math.abs(k.lon - nLon) < 0.005);
                const nextName = preset?.label || (matchK ? `${matchK.place_name || matchK.name}` : `${nLat.toFixed(2)}N, ${nLon.toFixed(2)}E`);
                handlePlaceChange(nLat, nLon, nextName);
              }}
              style={{ fontSize: '11.5px', padding: '3px 6px', background: 'var(--surface-2)', maxWidth: '210px' }}
            >
              {!isKnownLocation && <option value={currentLocationKey}>{placeName}</option>}
              {PRESET_LOCATIONS.map((loc) => (
                <option key={loc.key} value={`${loc.lat},${loc.lon}`}>
                  {loc.label}
                </option>
              ))}
              {kundalis.map((k) => (
                <option key={k.id} value={`${k.lat},${k.lon}`}>
                  {k.place_name || k.name} ({k.name})
                </option>
              ))}
            </select>
          </label>

          {/* Year Selector */}
          <select
            aria-label={lang === 'hi' ? 'वर्ष चुनें' : 'Select Year'}
            value={selectedYear}
            onChange={(e) => setSelectedYear(Number(e.target.value))}
            style={{ fontSize: '12px', padding: '3px 8px', background: 'var(--surface-2)' }}
          >
            {YEAR_OPTIONS.map((y) => (
              <option key={y} value={y}>{y}</option>
            ))}
          </select>

          {/* North / South Chart Style Toggle */}
          <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'चक्र शैली' : 'Chart Style'}>
            <button
              type="button"
              className="segmented-btn"
              aria-pressed={activeChartStyle === 'north'}
              onClick={() => setActiveChartStyle('north')}
            >
              {lang === 'hi' ? 'उत्तर' : 'North'}
            </button>
            <button
              type="button"
              className="segmented-btn"
              aria-pressed={activeChartStyle === 'south'}
              onClick={() => setActiveChartStyle('south')}
            >
              {lang === 'hi' ? 'दक्षिण' : 'South'}
            </button>
          </div>
        </div>
      </div>

      {/* Contextual Note */}
      <div className="info-banner-note" style={{ color: 'var(--text-muted)' }}>
        {subTab === 'ingresses' && (
          <span>
            {lang === 'hi'
              ? 'सूर्य का प्रत्येक राशि में प्रवेश काल (संक्रान्ति लग्न व ग्रह स्थिति)। किसी भी कार्ड पर क्लिक कर कुण्डली देखें। नियम परिणाम [?] स्थिति में हैं।'
              : 'Exact sidereal Sun ingress moments with chart cast for the selected observer location and timezone. Select any event to inspect its chart & planetary degrees.'}
          </span>
        )}
        {subTab === 'eclipses' && (
          <span>
            {lang === 'hi'
              ? 'नासा 5-सहस्त्राब्दी ग्रहण सूची (NASA 5-Millennium Catalogue) से प्रमाणित (<2 मिनट सहनशीलता)। किसी भी ग्रहण पर क्लिक कर कुण्डली देखें।'
              : 'Solar and Lunar greatest eclipse instants computed with Swiss Ephemeris (benchmarked against NASA 5-Millennium Eclipse Catalogue, ≤2 min tolerance). Select any eclipse to inspect its chart.'}
          </span>
        )}
        {subTab === 'lunations' && (
          <span>
            {lang === 'hi'
              ? 'अमावस्या (सूर्य-चन्द्र सम युति 0°) एवं पूर्णिमा (सूर्य-चन्द्र सम वियोग 180°)। किसी भी युति-वियोग पर क्लिक कर कुण्डली देखें।'
              : 'New Moon (Amavasya, 0° Sun-Moon separation) and Full Moon (Purnima, 180° Sun-Moon separation) exact instants with Solar, Lunar, and Ascendant positions.'}
          </span>
        )}
      </div>

      {/* Main Tab Panel */}
      <div role="tabpanel" aria-labelledby={activeTabMeta.id} tabIndex={0}>
        {loading ? (
          <div className="panel" style={{ padding: 'var(--space-5)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12.5px' }}>
            {lang === 'hi' ? 'गणना हो रही है...' : 'Calculating mundane ephemeris...'}
          </div>
        ) : error ? (
          <div className="error-banner">{error}</div>
        ) : visibleItems.length === 0 ? (
          <div className="panel" style={{ padding: 'var(--space-5)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12.5px' }}>
            {lang === 'hi' ? `${selectedYear} के लिए कोई डेटा नहीं मिला।` : `No mundane events found for ${selectedYear}.`}
          </div>
        ) : (
          <div className="mundane-workbench-grid">
            {/* Left Column: Event List */}
            <div className="mundane-list-col">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(245px, 1fr))', gap: 'var(--space-2)' }}>
                {visibleItems.map((ev, idx) => {
                  const isSelected = idx === selectedIdx;
                  const localTimeStr = getEventLocalTimestamp(ev);
                  const lagnaSign = lang === 'hi'
                    ? (ev.lagna?.rashi_hi || ev.lagna?.rashi_en || '—')
                    : (ev.lagna?.rashi_en || '—');

                  return (
                    <button
                      key={`${ev.julian_day}-${idx}`}
                      type="button"
                      aria-pressed={isSelected}
                      className="mundane-event-card"
                      onClick={() => setSelectedIdx(idx)}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '6px', marginBottom: '4px' }}>
                        <span style={{ fontWeight: 600, fontSize: '12.5px', lineHeight: 1.3 }}>
                          {getEventHeadline(ev, subTab, lang)}
                        </span>
                        {subTab === 'eclipses' && ev.type && (
                          <span className="badge" style={{ fontSize: '10px', flexShrink: 0 }}>
                            {ev.type}
                          </span>
                        )}
                      </div>

                      <div className="tabular-nums" style={{ color: 'var(--text-muted)', fontSize: '11.5px', fontFamily: 'var(--font-mono)', marginBottom: '6px' }}>
                        {localTimeStr}
                      </div>

                      <div style={{ borderTop: '1px solid var(--border)', paddingTop: '6px', display: 'flex', flexDirection: 'column', gap: '2px', fontSize: '11px' }}>
                        <div>
                          <strong>{lang === 'hi' ? 'लग्न' : 'Lagna'}:</strong> {lagnaSign} ({formatDegMin(ev.lagna?.degree)})
                        </div>

                        {subTab === 'eclipses' && (
                          <div style={{ color: 'var(--text-muted)' }}>
                            <strong>{ev.type === 'Solar' ? (lang === 'hi' ? 'सूर्य राशि' : 'Sun Sign') : (lang === 'hi' ? 'चन्द्र राशि' : 'Moon Sign')}:</strong>{' '}
                            {lang === 'hi' ? (ev.sign_hi || ev.sign_en) : (ev.sign_en || '—')}
                          </div>
                        )}

                        {subTab === 'lunations' && (
                          <div style={{ color: 'var(--text-muted)' }}>
                            <strong>{lang === 'hi' ? 'सूर्य / चन्द्र' : 'Sun / Moon'}:</strong>{' '}
                            {lang === 'hi'
                              ? `${ev.sun_sign_hi || ev.sign_hi || '—'} / ${ev.sign_hi || '—'}`
                              : `${ev.sun_sign_en || ev.sign_en || '—'} / ${ev.sign_en || '—'}`}
                          </div>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Right Column: Live Chart + 9-Graha Table Inspector */}
            {selectedEvent && selectedAstroState && (
              <aside className="mundane-inspector-col panel" aria-label={lang === 'hi' ? 'चयनित कुण्डली विवरण' : 'Selected Event Chart'}>
                <div className="panel-header">
                  <div style={{ minInlineSize: 0 }}>
                    <div style={{ fontWeight: 600, fontSize: '13px', overflowWrap: 'anywhere' }}>
                      {getEventHeadline(selectedEvent, subTab, lang)}
                    </div>
                    <div className="tabular-nums" style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', marginTop: '2px' }}>
                      {getEventLocalTimestamp(selectedEvent)}
                    </div>
                  </div>
                  <span className="badge" style={{ fontSize: '10.5px', flexShrink: 0 }}>
                    {activeChartStyle === 'north' ? (lang === 'hi' ? 'उत्तर' : 'North') : (lang === 'hi' ? 'दक्षिण' : 'South')}
                  </span>
                </div>

                <div style={{ padding: 'var(--space-2)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: 'var(--space-2)', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '4px' }}>
                    <span>
                      <strong>{lang === 'hi' ? 'स्थान' : 'Location'}:</strong> {placeName.split('(')[0].trim()}
                    </span>
                    <span className="tabular-nums">
                      <strong>{lang === 'hi' ? 'लग्न' : 'Lagna'}:</strong>{' '}
                      {lang === 'hi' ? (selectedEvent.lagna?.rashi_hi || selectedEvent.lagna?.rashi_en) : selectedEvent.lagna?.rashi_en}{' '}
                      ({formatDegMin(selectedEvent.lagna?.degree)})
                    </span>
                  </div>

                  {/* Chart SVG */}
                  {activeChartStyle === 'north' ? (
                    <NorthIndianChart
                      state={selectedAstroState}
                      lang={lang}
                      showDegrees={showDegrees}
                      id="mundane-north-chart"
                      compact
                    />
                  ) : (
                    <SouthIndianChart
                      state={selectedAstroState}
                      lang={lang}
                      showDegrees={showDegrees}
                      id="mundane-south-chart"
                      centerLabel={subTab === 'ingresses' ? 'SANKRANTI' : subTab === 'eclipses' ? 'ECLIPSE' : 'LUNATION'}
                      compact
                    />
                  )}

                  {/* Compact Planetary Table */}
                  <div className="data-table-scroll" style={{ marginTop: 'var(--space-2)' }}>
                    <table style={{ width: '100%', fontSize: '11.5px', borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ borderBottom: '1px solid var(--border)', color: 'var(--text-muted)', textAlign: 'left' }}>
                          <th style={{ padding: '4px 6px' }}>{lang === 'hi' ? 'ग्रह' : 'Planet'}</th>
                          <th style={{ padding: '4px 6px' }}>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                          <th style={{ padding: '4px 6px' }}>{lang === 'hi' ? 'अंश' : 'Deg'}</th>
                          <th style={{ padding: '4px 6px', textAlign: 'right' }}>{lang === 'hi' ? 'भाव' : 'H'}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {PLANET_ORDER.map((pk) => {
                          const pData = selectedEvent.planets?.[pk];
                          if (!pData) return null;
                          const signIdx = ((pData.rashi - 1) % 12 + 12) % 12;
                          const signMeta = RASHI_NAMES[signIdx];
                          const houseNum = pData.house ?? (((pData.rashi - (selectedEvent.lagna?.rashi || 1)) % 12 + 12) % 12 + 1);
                          return (
                            <tr key={pk} style={{ borderBottom: '1px solid color-mix(in srgb, var(--border) 60%, transparent)' }}>
                              <td style={{ padding: '4px 6px', fontWeight: 500 }}>
                                {lang === 'hi' ? PLANET_NAMES[pk].hi : PLANET_NAMES[pk].en}
                                {pData.retrograde ? <span style={{ color: 'var(--danger)', marginInlineStart: '3px', fontSize: '10px' }}>(R)</span> : null}
                              </td>
                              <td style={{ padding: '4px 6px' }}>
                                {lang === 'hi' ? signMeta.hi : signMeta.en}
                              </td>
                              <td className="tabular-nums" style={{ padding: '4px 6px', fontFamily: 'var(--font-mono)' }}>
                                {formatDegMin(pData.degree)}
                              </td>
                              <td className="tabular-nums" style={{ padding: '4px 6px', textAlign: 'right' }}>
                                {houseNum}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              </aside>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
