import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowDownUp,
  Calendar,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  MapPin,
  ShieldAlert,
  Sparkles,
  Sun,
  X,
} from 'lucide-react';
import type { AstroState } from '../types/astro';
import { NorthIndianChart } from './NorthIndianChart';
import { SouthIndianChart } from './SouthIndianChart';
import { DashaInsightsView, type DashaInsightsPayload } from './DashaInsightsView';
import {
  formatGraha,
  formatRashi,
  formatNakshatra,
  formatDignity,
  formatAvastha,
  formatHouseShort,
  formatKarana,
  formatYogini,
} from '../i18n/jyotishaGlossary';

interface AuditItem {
  label: string;
  detail: string;
  delta: number;
}

interface BreakdownPillar {
  weight: number;
  sub_score: number;
  points: number;
  reasons: string[];
  score_reasons?: string[];
  audit_items?: AuditItem[];
}

interface AlertCardItem {
  scope: string;
  planet: string;
  source_type: 'graha' | 'house';
  house: number;
  house_name?: string;
  trigger_badges?: string[];
  rule_citation: string;
  reason: string;
  items: string[];
  dasha_system?: string;
}

interface LifeAreaVerdict {
  house: number;
  bhavat_bhavam_house: number;
  bhavesha: string;
  sthira_karakas: string[];
  domain_varga: string;
  label: string;
  label_hi: string;
  bphs_name: string;
  bphs_citation: string;
  natal_promise_pct: number;
  timing_favorability_pct: number;
  timing_risk_pct: number;
  natal_breakdown: Record<string, BreakdownPillar>;
  timing_breakdown: Record<string, BreakdownPillar>;
  favorable_alerts: AlertCardItem[];
  caution_alerts: AlertCardItem[];
  bphs_significations: string[];
}

interface NakLordCondition {
  lord: string;
  house: number;
  dignity: string;
  dignity_tag: string;
  shadbala_pct: number;
  ishta: number;
  kashta: number;
}

interface GrahaCruxRow {
  id: string;
  name: string;
  is_lagna: boolean;
  rashi: number;
  rashi_name: string;
  deg_in_sign: number;
  deg_dms: string;
  speed?: number | null;
  d1_house: number;
  chalit_house: number;
  chalit_shifted: boolean;
  owned_houses: number[];
  badges: string[];
  karaka: string;
  dignity_key: string;
  dignity_label: string;
  panchadha_maitri: string;
  baladi_avastha: string;
  baladi_desc: string;
  jagradadi_avastha: string;
  nakshatra: string;
  nakshatra_pada: number;
  nakshatra_lord: string;
  nakshatra_lord_condition: NakLordCondition;
  strength_pct: number;
  ishta_phala: number | null;
  kashta_phala: number | null;
  natal_bav: number | null;
  varga_rollup: Record<string, string>;
  strong_vargas_count: number;
}

interface BhavaCruxRow {
  house: number;
  label_short: string;
  label_hi: string;
  rashi: number;
  rashi_name: string;
  lord: string;
  lord_shadbala_pct: number;
  lord_house: number;
  d1_occupants: string[];
  chalit_occupants: string[];
  bhava_bala: number;
  bhava_rel_pct: number;
  bhava_rank: number;
  sav_bindus: number;
  double_transit: {
    active: boolean;
    jupiter_aspect: string | null;
    saturn_aspect: string | null;
  };
  graha_drishti: Array<{ planet: string; aspect: string; is_benefic: boolean }>;
  rashi_drishti: Array<{ planet: string; rashi: number; house: number }>;
  arudhas: string[];
  special_lagnas: string[];
}

interface BirthPanchanga {
  tithi_name_en: string;
  tithi_name_hi: string;
  tithi_lord: string;
  vara_name_en: string;
  vara_name_hi: string;
  vara_lord: string;
  nakshatra_name_en: string;
  nakshatra_name_hi: string;
  nakshatra_pada: number;
  nakshatra_lord: string;
  yoga_name_en: string;
  yoga_name_hi: string;
  karana_name_en: string;
  karana_name_hi: string;
  sunrise_local: string;
  sunset_local: string;
  tz_abbr?: string;
}

interface SadeSatiPeriodItem {
  phase_code: string;
  phase_name_en: string;
  phase_name_hi: string;
  saturn_rashi: number;
  saturn_rashi_name: string;
  start_date: string;
  end_date: string;
  is_active: boolean;
}

interface SadeSatiCycle {
  id: string;
  kind: 'sade_sati' | 'dhaiya_4th' | 'dhaiya_8th';
  title: string;
  start_date: string;
  end_date: string;
  is_active: boolean;
  status: 'Active' | 'Completed' | 'Upcoming';
  phases: Array<{
    short_label: string;
    rashi_name: string;
    start_date: string;
    end_date: string;
    is_active: boolean;
  }>;
}

interface WorkbenchPayload {
  target_datetime: string;
  birth_panchanga?: BirthPanchanga;
  overview: LifeAreaVerdict;
  life_areas: Record<string, LifeAreaVerdict>;
  graha_crux: GrahaCruxRow[];
  bhava_crux: BhavaCruxRow[];
  timing_strip: {
    target_datetime: string;
    vimshottari: { system: string; chain: any[]; insights: DashaInsightsPayload };
    chara: { system: string; chain: any[]; insights: DashaInsightsPayload };
    yogini: { system: string; chain: any[]; insights: DashaInsightsPayload };
    varshaphal: {
      target_year: number;
      varsha_lagna_rashi: number;
      varsha_lagna_name: string;
      muntha_rashi: number;
      muntha_name: string;
      muntha_house: number;
      varsheshwara: string;
      active_mudda_lord: string | null;
      top_tajika_yogas: Array<{ name: string; planets: string[]; effect: string }>;
    };
    sade_sati_status: string;
    double_transits: number[];
    transit_location?: { lat: number; lon: number; tz: string };
  };
  charts: {
    d1: AstroState;
    chalit_houses: Record<string, number>;
    shifted_planets: string[];
    sav: number[];
    bav_by_planet?: Record<string, number[]>;
    shodashavarga: Record<
      string,
      {
        varga_name: string;
        ascendant_rashi: number;
        planets: Record<
          string,
          {
            rashi: number;
            house_from_lagna: number;
            deg_in_varga: number;
            deg_dms: string;
            dignity?: string;
            is_vargottama?: boolean;
          }
        >;
      }
    >;
    transits: {
      transit_lagna_rashi: number;
      transit_lagna_deg: number;
      current_sade_sati_status: string;
      planets: Record<
        string,
        {
          planet: string;
          rashi: number;
          rashi_name: string;
          degree_in_rashi: number;
          deg_dms: string;
          retrograde: boolean;
          house_from_lagna: number;
          house_from_moon: number;
          bav_bindus: number;
          sav_bindus: number;
        }
      >;
    };
  };
}

interface Props {
  kundali: {
    id: string;
    name: string;
    place_name?: string;
    lat?: number;
    lon?: number;
    timezone?: string;
  };
  lang: 'en' | 'hi';
  chartStyle: 'north' | 'south';
  showDegrees: boolean;
}

function formatDatetimeLocalInput(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

const PLANET_SHORT: Record<string, string> = {
  sun: 'Su',
  moon: 'Mo',
  mars: 'Ma',
  mercury: 'Me',
  jupiter: 'Ju',
  venus: 'Ve',
  saturn: 'Sa',
  rahu: 'Ra',
  ketu: 'Ke',
  lagna: 'Asc',
};

const CHART_B_OPTIONS: Array<{ key: string; label: string }> = [
  { key: 'D9', label: 'D9 Navamsa (Soul / Spouse)' },
  { key: 'D1', label: 'D1 Rashi (Natal)' },
  { key: 'D2', label: 'D2 Hora (Wealth)' },
  { key: 'D3', label: 'D3 Drekkana (Siblings/Effort)' },
  { key: 'D4', label: 'D4 Chaturthamsa (Assets/Home)' },
  { key: 'D7', label: 'D7 Saptamsa (Intellect/Children)' },
  { key: 'D10', label: 'D10 Dasamsa (Career/Status)' },
  { key: 'D12', label: 'D12 Dwadasamsa (Lineage)' },
  { key: 'D16', label: 'D16 Shodasamsa (Vehicles)' },
  { key: 'D20', label: 'D20 Vimsamsa (Spirituality)' },
  { key: 'D24', label: 'D24 Chaturvimsamsa (Learning)' },
  { key: 'D30', label: 'D30 Trimsamsa (Adversities)' },
  { key: 'D60', label: 'D60 Shashtiamsa (Karma Root)' },
];

const CHART_B_LABELS_HI: Record<string, string> = {
  D9: 'D9 नवांश (आत्मा / जीवनसाथी)',
  D1: 'D1 राशि (जन्म कुण्डली)',
  D2: 'D2 होरा (धन)',
  D3: 'D3 द्रेक्काण (भाई-बहन / पराक्रम)',
  D4: 'D4 चतुर्थांश (संपत्ति / वाहन)',
  D7: 'D7 सप्तांश (संतान / बुद्धि)',
  D10: 'D10 दशमांश (कर्म / प्रतिष्ठा)',
  D12: 'D12 द्वादशांश (माता-पिता / वंश)',
  D16: 'D16 षोडशांश (वाहन / सुख)',
  D20: 'D20 विंशांश (आध्यात्मिकता)',
  D24: 'D24 चतुर्विंशांश (विद्या / शिक्षा)',
  D30: 'D30 त्रिशांश (अनिष्ट / कष्ट)',
  D60: 'D60 षष्ट्यांश (कर्म मूल)',
};

const PILLAR_LABELS: Record<string, string> = {
  bhava_strength: 'Step 1 · Bhava (House) · 25%',
  bhavesha_strength: 'Step 2 · Bhavapati (Lord) · 25%',
  sthira_karaka_strength: 'Step 3 · Karaka (Significator) · 20%',
  nakshatra_varga: 'Step 4 · Nakshatra & Varga · 15%',
  ashtakavarga_capacity: 'Step 5 · Ashtakavarga (SAV/BAV) · 15%',
  vimshottari_dasha: 'Vimshottari MD>AD>PD (45%)',
  secondary_dashas: 'Chara + Yogini (15%)',
  gochar_transit_bav: 'Gochar + Transit BAV (25%)',
  varshaphal_alignment: 'Varshaphal Muntha/Lord (15%)',
};

const PILLAR_LABELS_HI: Record<string, string> = {
  bhava_strength: 'चरण १ · भाव बल · 25%',
  bhavesha_strength: 'चरण २ · भावेश बल · 25%',
  sthira_karaka_strength: 'चरण ३ · स्थिर कारक · 20%',
  nakshatra_varga: 'चरण ४ · नक्षत्र एवं वर्ग · 15%',
  ashtakavarga_capacity: 'चरण ५ · अष्टकवर्ग (SAV/BAV) · 15%',
  vimshottari_dasha: 'विंशोत्तरी MD>AD>PD (45%)',
  secondary_dashas: 'चर + योगिनी (15%)',
  gochar_transit_bav: 'गोचर + BAV (25%)',
  varshaphal_alignment: 'वर्षफल मुंथा/वर्षेश (15%)',
};

const SCOPE_HI: Record<string, string> = {
  Mahadasha: 'महादशा',
  Antardasha: 'अंतर्दशा',
  Pratyantardasha: 'प्रत्यंतर्दशा',
  Sookshmadasha: 'सूक्ष्मदशा',
};

function localizeAlertTitle(houseName: string | undefined, scope: string, lang: string): string {
  const raw = houseName || scope;
  if (lang !== 'hi') return raw;
  if (SCOPE_HI[raw]) return SCOPE_HI[raw];
  const m = raw.match(/^H(\d+)\s+(.*)$/);
  if (m) {
    return formatHouseShort(Number(m[1]), 'hi');
  }
  return SCOPE_HI[scope] || raw;
}

function scoreColor(pct: number): string {
  if (pct >= 68) return 'var(--success)';
  if (pct >= 48) return 'var(--accent)';
  return 'var(--danger)';
}

function scoreBg(pct: number): string {
  if (pct >= 68) return 'var(--success-bg)';
  if (pct >= 48) return 'var(--accent-subtle)';
  return 'var(--danger-bg)';
}

function grahaStrengthColor(planetId: string, pct: number): string {
  const id = (planetId || '').toLowerCase();
  if (id === 'rahu' || id === 'ketu') {
    if (pct >= 65) return 'var(--success)';
    if (pct >= 45) return 'var(--accent)';
    return 'var(--danger)';
  }
  if (id === 'lagna') {
    return scoreColor(pct);
  }
  // Classical 7 Grahas: BPHS Shadbala minimum threshold = 100%
  if (pct >= 100) return 'var(--success)';
  return 'var(--danger)';
}

function formatSadeSati(val: any): string {
  if (!val) return 'None';
  if (typeof val === 'string') return val;
  if (typeof val === 'object') {
    return val.phase_name_en || val.phase_code || 'Active';
  }
  return String(val);
}

function titleCase(s: string): string {
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : '';
}

function groupSadeSatiCycles(periods: SadeSatiPeriodItem[]): SadeSatiCycle[] {
  if (!periods.length) return [];
  const todayIso = new Date().toISOString().slice(0, 10);
  const cycles: SadeSatiCycle[] = [];
  let ssBucket: SadeSatiPeriodItem[] = [];

  const flushSadeSati = () => {
    if (!ssBucket.length) return;
    const start_date = ssBucket[0].start_date;
    const end_date = ssBucket[ssBucket.length - 1].end_date;
    const is_active = ssBucket.some((p) => p.is_active);
    const status: SadeSatiCycle['status'] = is_active
      ? 'Active'
      : end_date < todayIso
        ? 'Completed'
        : 'Upcoming';

    const phaseMap: Record<string, string> = {
      rising: 'Rising (12th)',
      peak: 'Peak (1st)',
      setting: 'Setting (2nd)',
    };
    cycles.push({
      id: `ss-${start_date}`,
      kind: 'sade_sati',
      title: 'Shani Sade Sati (7.5 Yr)',
      start_date,
      end_date,
      is_active,
      status,
      phases: ssBucket.map((p) => ({
        short_label: phaseMap[p.phase_code] || p.phase_code,
        rashi_name: p.saturn_rashi_name,
        start_date: p.start_date,
        end_date: p.end_date,
        is_active: p.is_active,
      })),
    });
    ssBucket = [];
  };

  for (const p of periods) {
    const isSS = p.phase_code === 'rising' || p.phase_code === 'peak' || p.phase_code === 'setting';
    if (isSS) {
      if (ssBucket.length > 0) {
        const prevEnd = new Date(ssBucket[ssBucket.length - 1].end_date).getTime();
        const currStart = new Date(p.start_date).getTime();
        const gapDays = (currStart - prevEnd) / 86400000;
        if (gapDays > 180) {
          flushSadeSati();
        }
      }
      ssBucket.push(p);
    } else {
      flushSadeSati();
      const status: SadeSatiCycle['status'] = p.is_active
        ? 'Active'
        : p.end_date < todayIso
          ? 'Completed'
          : 'Upcoming';
      cycles.push({
        id: `${p.phase_code}-${p.start_date}`,
        kind: p.phase_code === 'dhaiya_4th' ? 'dhaiya_4th' : 'dhaiya_8th',
        title:
          p.phase_code === 'dhaiya_4th'
            ? 'Kantaka Shani · 4th Dhaiya'
            : 'Ashtama Shani · 8th Dhaiya',
        start_date: p.start_date,
        end_date: p.end_date,
        is_active: p.is_active,
        status,
        phases: [
          {
            short_label: p.phase_code === 'dhaiya_4th' ? '4th from Moon' : '8th from Moon',
            rashi_name: p.saturn_rashi_name,
            start_date: p.start_date,
            end_date: p.end_date,
            is_active: p.is_active,
          },
        ],
      });
    }
  }
  flushSadeSati();
  return cycles;
}

function getDefaultSadeSatiIndex(cycles: SadeSatiCycle[]): number {
  if (!cycles.length) return 0;
  const activeIdx = cycles.findIndex((c) => c.is_active);
  if (activeIdx >= 0) return activeIdx;
  const upcomingIdx = cycles.findIndex((c) => c.status === 'Upcoming');
  if (upcomingIdx >= 0) return upcomingIdx;
  return cycles.length - 1;
}

function buildOverlayAstroState(
  baseState: AstroState,
  opts: {
    mode: 'd1' | 'chalit' | 'varga' | 'gochar';
    chalitHouses?: Record<string, number>;
    vargaChart?: WorkbenchPayload['charts']['shodashavarga'][string];
    transits?: WorkbenchPayload['charts']['transits'];
  },
): AstroState {
  if (opts.mode === 'd1') {
    return baseState;
  }

  if (opts.mode === 'chalit' && opts.chalitHouses) {
    const nextGrahas: AstroState['grahas'] = {};
    Object.entries(baseState.grahas).forEach(([p, g]) => {
      const chHouse = opts.chalitHouses?.[p] ?? g.house;
      const chRashi = (((baseState.ascendant_rashi - 1 + (chHouse - 1)) % 12) + 1);
      nextGrahas[p] = {
        ...g,
        house: chHouse,
        rashi: chRashi,
      };
    });
    return { ...baseState, grahas: nextGrahas };
  }

  if (opts.mode === 'varga' && opts.vargaChart) {
    const nextGrahas: AstroState['grahas'] = {};
    Object.entries(baseState.grahas).forEach(([p, g]) => {
      const vp = opts.vargaChart?.planets[p];
      if (!vp) {
        nextGrahas[p] = g;
        return;
      }
      nextGrahas[p] = {
        ...g,
        rashi: vp.rashi,
        house: vp.house_from_lagna,
        degree: vp.deg_in_varga,
        deg_dms: vp.deg_dms,
        vargottama: Boolean(vp.is_vargottama),
      };
    });
    return {
      ...baseState,
      ascendant_rashi: opts.vargaChart.ascendant_rashi,
      grahas: nextGrahas,
    };
  }

  if (opts.mode === 'gochar' && opts.transits) {
    const nextGrahas: AstroState['grahas'] = {};
    Object.entries(opts.transits.planets).forEach(([p, tp]) => {
      const base = baseState.grahas[p];
      if (!base) return;
      nextGrahas[p] = {
        ...base,
        rashi: tp.rashi,
        house: tp.house_from_lagna,
        degree: tp.degree_in_rashi,
        deg_dms: tp.deg_dms,
        retrograde: tp.retrograde,
        combust: false,
        vargottama: false,
      };
    });
    return {
      ...baseState,
      grahas: nextGrahas,
    };
  }

  return baseState;
}

export const AnalysisWorkbenchTab: React.FC<Props> = ({
  kundali,
  lang,
  chartStyle,
  showDegrees,
}) => {
  const [payload, setPayload] = useState<WorkbenchPayload | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [targetDatetimeInput, setTargetDatetimeInput] = useState<string>(() => formatDatetimeLocalInput(new Date()));
  const skipNextDebounceRef = useRef<boolean>(true);

  // Zone 1 selection: 0 = Overview, 1..12 = House focus
  const [selectedHouse, setSelectedHouse] = useState<number>(0);
  const [selectedAlertModal, setSelectedAlertModal] = useState<{
    kind: 'favorable' | 'caution';
    title: string;
    text: string;
    citation?: string;
  } | null>(null);

  // Zone 2 Chart A overlays (Gochar & Bhava Chalit are mutually exclusive; BAV is mutually exclusive with SAV & Deg)
  const [showGocharOverlay, setShowGocharOverlay] = useState<boolean>(false);
  const [showChalitOverlay, setShowChalitOverlay] = useState<boolean>(false);
  const [showSavOverlay, setShowSavOverlay] = useState<boolean>(true);
  const [showChartABav, setShowChartABav] = useState<boolean>(false);
  const [localShowDegrees, setLocalShowDegrees] = useState<boolean>(showDegrees);

  // Zone 2 Chart B mode (D1–D60 Divisional Charts) + auto-switch toggle
  const [chartBMode, setChartBMode] = useState<string>('D9');

  // Unified Analysis Location Modal state (defaults to birth chart location)
  const defaultCityLabel = kundali.place_name || 'Birth Location';
  const defaultTz = kundali.timezone || 'Asia/Kolkata';
  const [isLocationModalOpen, setIsLocationModalOpen] = useState<boolean>(false);
  const [transitLat, setTransitLat] = useState<string>('');
  const [transitLon, setTransitLon] = useState<string>('');
  const [transitTz, setTransitTz] = useState<string>(defaultTz);
  const [transitCityLabel, setTransitCityLabel] = useState<string>(defaultCityLabel);
  const [transitPlaceQuery, setTransitPlaceQuery] = useState<string>('');
  const [transitPlaceResults, setTransitPlaceResults] = useState<Array<{ name: string; display_name?: string; country_code?: string; latitude?: number; longitude?: number; lat?: number; lon?: number; timezone?: string }>>([]);
  const skipTransitPlaceSearchRef = useRef<boolean>(false);

  // Zone 3 sorting & Varga expansion
  const [grahaSortKey, setGrahaSortKey] = useState<'default' | 'house' | 'strength' | 'bav' | 'vargas'>('default');
  const [grahaSortDir, setGrahaSortDir] = useState<'asc' | 'desc'>('desc');
  const [expandedVargaPlanet, setExpandedVargaPlanet] = useState<string | null>(null);

  // Zone 4 sorting
  const [bhavaSortKey, setBhavaSortKey] = useState<'house' | 'rank' | 'sav' | 'lord_str'>('house');
  const [bhavaSortDir, setBhavaSortDir] = useState<'asc' | 'desc'>('asc');

  // Dasha Inspection Modal from Timing Strip
  const [dashaModalSystem, setDashaModalSystem] = useState<'vimshottari' | 'chara' | 'yogini' | null>(null);
  const [scoreAuditModal, setScoreAuditModal] = useState<'gochar' | 'varshaphal' | null>(null);

  useEffect(() => {
    setLocalShowDegrees(showDegrees);
  }, [showDegrees]);

  useEffect(() => {
    if (skipTransitPlaceSearchRef.current) {
      skipTransitPlaceSearchRef.current = false;
      return;
    }
    const q = transitPlaceQuery.trim();
    if (q.length < 2) {
      setTransitPlaceResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/v1/places?q=${encodeURIComponent(q)}&limit=8`);
        if (res.ok) {
          const data = await res.json();
          setTransitPlaceResults(Array.isArray(data) ? data : []);
        }
      } catch {
        // Ignore transient search errors
      }
    }, 220);
    return () => clearTimeout(timer);
  }, [transitPlaceQuery]);

  const fetchWorkbench = async (
    customDt?: string,
    customLoc?: { lat?: string; lon?: string; tz?: string },
  ) => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (customDt) params.set('target_datetime', customDt);
      if (customLoc?.lat && customLoc?.lon) {
        params.set('transit_lat', customLoc.lat);
        params.set('transit_lon', customLoc.lon);
      }
      if (customLoc?.tz) params.set('transit_tz', customLoc.tz);
      params.set('lang', lang || 'en');
      const qs = params.toString() ? `?${params.toString()}` : '';
      const res = await fetch(`/api/v1/kundalis/${kundali.id}/workbench${qs}`);
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }
      const data: WorkbenchPayload = await res.json();
      setPayload(data);
    } catch (err: any) {
      setError(err?.message || 'Failed to load Prediction Workbench');
    } finally {
      setLoading(false);
    }
  };

  const [sadeSatiCycles, setSadeSatiCycles] = useState<SadeSatiCycle[]>([]);
const SHORT_DASHA_MAP: Record<string, string> = {
  Sun: 'Su', Moon: 'Mo', Mars: 'Ma', Mercury: 'Me', Jupiter: 'Ju', Venus: 'Ve', Saturn: 'Sa', Rahu: 'Ra', Ketu: 'Ke',
  Aries: 'Ar', Taurus: 'Ta', Gemini: 'Ge', Cancer: 'Cn', Leo: 'Le', Virgo: 'Vi',
  Libra: 'Li', Scorpio: 'Sc', Sagittarius: 'Sg', Capricorn: 'Cp', Aquarius: 'Aq', Pisces: 'Pi',
  Mangala: 'Man', Pingala: 'Pin', Dhanya: 'Dha', Bhramari: 'Bhr', Bhadrika: 'Bha', Ulka: 'Ulk', Siddha: 'Sid', Sankata: 'San',
};
const shortDashaName = (name: string) => SHORT_DASHA_MAP[name] || name.slice(0, 3);

const MONTHS_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const formatDdMmmYyyy = (iso: string) => {
  const m = (iso || '').match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!m) return iso;
  const mon = MONTHS_SHORT[Number(m[2]) - 1] || m[2];
  return `${m[3]}-${mon}-${m[1]}`;
};

  const [sadeSatiIdx, setSadeSatiIdx] = useState<number>(0);
  const [showSadeSatiDetails, setShowSadeSatiDetails] = useState<boolean>(false);
  const [loadingSadeSati, setLoadingSadeSati] = useState<boolean>(false);
  const [showAllFruits, setShowAllFruits] = useState<boolean>(false);
  const [showAllCautions, setShowAllCautions] = useState<boolean>(false);

  useEffect(() => {
    if (skipNextDebounceRef.current) {
      skipNextDebounceRef.current = false;
      return;
    }
    const timer = setTimeout(() => {
      const isoDt = targetDatetimeInput ? new Date(targetDatetimeInput).toISOString() : undefined;
      fetchWorkbench(
        isoDt,
        transitLat && transitLon ? { lat: transitLat, lon: transitLon, tz: transitTz } : undefined,
      );
    }, 250);
    return () => clearTimeout(timer);
  }, [targetDatetimeInput]);

  useEffect(() => {
    fetchWorkbench();
    let cancelled = false;
    setLoadingSadeSati(true);
    fetch(`/api/v1/kundalis/${kundali.id}/sade-sati`)
      .then((res) => (res.ok ? res.json() : []))
      .then((periods: SadeSatiPeriodItem[]) => {
        if (cancelled || !Array.isArray(periods)) return;
        const grouped = groupSadeSatiCycles(periods);
        setSadeSatiCycles(grouped);
        setSadeSatiIdx(getDefaultSadeSatiIndex(grouped));
      })
      .catch(() => {
        if (!cancelled) setSadeSatiCycles([]);
      })
      .finally(() => {
        if (!cancelled) setLoadingSadeSati(false);
      });
    return () => {
      cancelled = true;
    };
  }, [kundali.id, lang]);

  // Active verdict (Overview or H1..H12)
  const activeVerdict: LifeAreaVerdict | null = useMemo(() => {
    if (!payload) return null;
    if (selectedHouse === 0) return payload.overview;
    return payload.life_areas[String(selectedHouse)] || payload.overview;
  }, [payload, selectedHouse]);

  // Always sync Chart B to domain Varga when selecting a Life Area (H1 & Overview -> D9)
  const handleSelectLifeArea = (houseNum: number) => {
    setSelectedHouse(houseNum);
    if (!payload) return;
    if (houseNum === 0 || houseNum === 1) {
      setChartBMode('D9');
      return;
    }
    const targetArea = payload.life_areas[String(houseNum)];
    if (targetArea) {
      const v = targetArea.domain_varga === 'D1' ? 'D9' : targetArea.domain_varga;
      if (CHART_B_OPTIONS.some((o) => o.key === v)) {
        setChartBMode(v);
      }
    }
  };

  // Highlighted houses & planets for active Life Area
  const focusHighlights = useMemo(() => {
    if (!activeVerdict || selectedHouse === 0) {
      return {
        houses: new Set<number>(),
        planets: new Set<string>(),
      };
    }
    return {
      houses: new Set<number>([activeVerdict.house, activeVerdict.bhavat_bhavam_house]),
      planets: new Set<string>([activeVerdict.bhavesha, ...activeVerdict.sthira_karakas]),
    };
  }, [activeVerdict, selectedHouse]);

  // Chart A AstroState (D1 or Chalit overlay)
  const chartAState = useMemo(() => {
    if (!payload) return null;
    return buildOverlayAstroState(payload.charts.d1, {
      mode: showChalitOverlay ? 'chalit' : 'd1',
      chalitHouses: payload.charts.chalit_houses,
    });
  }, [payload, showChalitOverlay]);

  const shiftedPlanetSet = useMemo(() => {
    if (!payload || !showChalitOverlay) return undefined;
    return new Set<string>(payload.charts.shifted_planets);
  }, [payload, showChalitOverlay]);

  // Chart B AstroState (D1–D60 Divisional Charts)
  const chartBState = useMemo(() => {
    if (!payload) return null;
    if (chartBMode === 'D1') {
      return payload.charts.d1;
    }
    const vChart = payload.charts.shodashavarga[chartBMode] || payload.charts.shodashavarga.D9;
    return buildOverlayAstroState(payload.charts.d1, {
      mode: 'varga',
      vargaChart: vChart,
    });
  }, [payload, chartBMode]);

  // Per-planet Live Transit BAV map for Chart A Gochar Overlay when BAV ON is active
  const gocharPlanetBavMap = useMemo(() => {
    if (!payload || !showGocharOverlay || !showChartABav) return undefined;
    const map: Record<string, number> = {};
    Object.values(payload.charts.transits.planets).forEach((tp) => {
      if (tp.planet !== 'rahu' && tp.planet !== 'ketu') {
        map[tp.planet] = tp.bav_bindus;
      }
    });
    return map;
  }, [payload, showGocharOverlay, showChartABav]);

  // Natal BAV map (0-8) for Chart A BAV ON/OFF toggle (classical 7 grahas only)
  const natalBavMap = useMemo(() => {
    if (!payload || !showChartABav) return undefined;
    const map: Record<string, number> = {};
    payload.graha_crux.forEach((row) => {
      if (!row.is_lagna && row.id !== 'rahu' && row.id !== 'ketu' && typeof row.natal_bav === 'number') {
        map[row.id] = row.natal_bav;
      }
    });
    return map;
  }, [payload, showChartABav]);

  // Gochar AstroState for Chart A D1 + Gochar Overlay & Nadi +-3 degree proximity hits (Conj, 5th, 9th)
  const gocharTransitState = useMemo(() => {
    if (!payload) return undefined;
    return buildOverlayAstroState(payload.charts.d1, {
      mode: 'gochar',
      transits: payload.charts.transits,
    });
  }, [payload]);

  const nadiProximityHits = useMemo(() => {
    const hits: Record<string, string[]> = {};
    if (!payload || !showGocharOverlay) return hits;
    const natalGrahas = Object.values(payload.charts.d1.grahas);
    const transitPlanets = Object.values(payload.charts.transits.planets);
    transitPlanets.forEach((tp) => {
      natalGrahas.forEach((ng) => {
        const orb = Math.abs((tp.degree_in_rashi % 30) - (ng.degree % 30));
        if (orb > 3.0) return;
        const dist = ((tp.house_from_lagna - ng.house + 12) % 12) + 1;
        if (dist !== 1 && dist !== 5 && dist !== 9) return;
        const aspectName = dist === 1 ? 'Conj' : dist === 5 ? '5th Nadi Trine' : '9th Nadi Trine';
        const orbStr = orb.toFixed(1);
        hits[`natal:${ng.planet}`] = hits[`natal:${ng.planet}`] || [];
        hits[`natal:${ng.planet}`].push(`Tr ${titleCase(tp.planet)} ${Math.floor(tp.degree_in_rashi)}° (${aspectName} · ${orbStr}°)`);
        hits[`transit:${tp.planet}`] = hits[`transit:${tp.planet}`] || [];
        hits[`transit:${tp.planet}`].push(`Natal ${titleCase(ng.planet)} ${Math.floor(ng.degree)}° (${aspectName} · ${orbStr}°)`);
      });
    });
    return hits;
  }, [payload, showGocharOverlay]);

  // Sorted Zone 3 Graha Rows (keep Lagna always pinned on top when default sort, or sort planets cleanly)
  const sortedGrahaRows = useMemo(() => {
    if (!payload) return [];
    const rows = [...payload.graha_crux];
    if (grahaSortKey === 'default') return rows;
    const lagnaRow = rows.find((r) => r.is_lagna);
    const bodyRows = rows.filter((r) => !r.is_lagna);
    bodyRows.sort((a, b) => {
      let va = 0;
      let vb = 0;
      if (grahaSortKey === 'house') {
        va = a.d1_house;
        vb = b.d1_house;
      } else if (grahaSortKey === 'strength') {
        va = a.strength_pct;
        vb = b.strength_pct;
      } else if (grahaSortKey === 'bav') {
        va = a.natal_bav ?? -1;
        vb = b.natal_bav ?? -1;
      } else if (grahaSortKey === 'vargas') {
        va = a.strong_vargas_count;
        vb = b.strong_vargas_count;
      }
      return grahaSortDir === 'asc' ? va - vb : vb - va;
    });
    return lagnaRow ? [lagnaRow, ...bodyRows] : bodyRows;
  }, [payload, grahaSortKey, grahaSortDir]);

  // Sorted Zone 4 Bhava Rows
  const sortedBhavaRows = useMemo(() => {
    if (!payload) return [];
    const rows = [...payload.bhava_crux];
    rows.sort((a, b) => {
      let va = 0;
      let vb = 0;
      if (bhavaSortKey === 'house') {
        va = a.house;
        vb = b.house;
      } else if (bhavaSortKey === 'rank') {
        va = a.bhava_rank;
        vb = b.bhava_rank;
      } else if (bhavaSortKey === 'sav') {
        va = a.sav_bindus;
        vb = b.sav_bindus;
      } else if (bhavaSortKey === 'lord_str') {
        va = a.lord_shadbala_pct;
        vb = b.lord_shadbala_pct;
      }
      return bhavaSortDir === 'asc' ? va - vb : vb - va;
    });
    return rows;
  }, [payload, bhavaSortKey, bhavaSortDir]);

  const toggleGrahaSort = (key: typeof grahaSortKey) => {
    if (grahaSortKey === key) {
      setGrahaSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setGrahaSortKey(key);
      setGrahaSortDir(key === 'house' ? 'asc' : 'desc');
    }
  };

  const toggleBhavaSort = (key: typeof bhavaSortKey) => {
    if (bhavaSortKey === key) {
      setBhavaSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setBhavaSortKey(key);
      setBhavaSortDir(key === 'sav' || key === 'lord_str' ? 'desc' : 'asc');
    }
  };

  if (loading && !payload) {
    return (
      <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)' }}>
        {lang === 'hi' ? 'भविष्यवाणी पटल लोड हो रहा है...' : 'Synthesizing Single-Glance Prediction Workbench...'}
      </div>
    );
  }

  if (error && !payload) {
    return (
      <div
        style={{
          padding: 'var(--space-4)',
          border: '1px solid var(--danger)',
          borderRadius: 'var(--radius)',
          background: 'var(--danger-bg)',
          color: 'var(--danger)',
        }}
      >
        {error}
      </div>
    );
  }

  if (!payload || !activeVerdict || !chartAState || !chartBState) return null;

  const modalInsights = dashaModalSystem ? payload.timing_strip[dashaModalSystem].insights : null;

  return (
    <div
      data-testid="prediction-workbench"
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        width: '100%',
        flex: '1 1 0',
        minHeight: 0,
      }}
    >
      {/* FIXED HEADER: Workbench Title, Target Time & Life-Area Quick Focus Pills */}
      <section
        aria-label="Life Area Selector"
        data-testid="workbench-sticky-header"
        style={{
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
          padding: '10px 14px',
          display: 'flex',
          flexDirection: 'column',
          gap: '10px',
          flexShrink: 0,
        }}
      >
        {/* Header + Target Date Control + Analyse Dropdown (Single Row on Wide Screens, Responsive Wrap on Mobile) */}
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '8px',
            width: '100%',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', flexWrap: 'nowrap', flex: '0 1 auto', minWidth: 0 }}>
            <input
              type="datetime-local"
              data-testid="workbench-datetime-input"
              aria-label="Workbench target datetime"
              value={targetDatetimeInput}
              onChange={(e) => setTargetDatetimeInput(e.target.value)}
              style={{
                padding: '3px 6px',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid var(--border)',
                background: 'var(--surface-2)',
                color: 'var(--text)',
                fontSize: '11px',
                minWidth: 0,
                flex: '1 1 auto',
              }}
            />
            <button
              type="button"
              data-testid="workbench-now-btn"
              className="secondary-btn"
              onClick={() => {
                skipNextDebounceRef.current = true;
                setTargetDatetimeInput(formatDatetimeLocalInput(new Date()));
                fetchWorkbench(
                  undefined,
                  transitLat && transitLon ? { lat: transitLat, lon: transitLon, tz: transitTz } : undefined,
                );
              }}
              disabled={loading}
              style={{ fontSize: '11px', padding: '3px 7px', whiteSpace: 'nowrap', flexShrink: 0 }}
              title="Snap to current live date & time"
            >
              {loading ? '...' : (lang === 'hi' ? 'अभी' : 'Now')}
            </button>
            <button
              type="button"
              data-testid="workbench-location-btn"
              className="secondary-btn"
              onClick={() => setIsLocationModalOpen(true)}
              style={{
                fontSize: '11px',
                padding: '3px 7px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '3px',
                whiteSpace: 'nowrap',
                flexShrink: 0,
                maxWidth: '110px',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                borderColor: transitLat && transitLon ? 'var(--accent)' : undefined,
                color: transitLat && transitLon ? 'var(--accent)' : undefined,
              }}
              title={transitCityLabel}
            >
              <MapPin size={11} style={{ flexShrink: 0 }} />
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {transitCityLabel.split(',')[0].trim()}
              </span>
            </button>
          </div>

          {/* Life-Area Analyse Dropdown */}
          <div
            data-testid="life-area-pills"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              flexWrap: 'nowrap',
              minWidth: 0,
              flex: '1 1 240px',
              maxWidth: '460px',
            }}
          >
          <label
            htmlFor="workbench-life-area-select"
            style={{
              fontSize: '11.5px',
              fontWeight: 600,
              color: 'var(--text-muted)',
              whiteSpace: 'nowrap',
              flexShrink: 0,
            }}
          >
            {lang === 'hi' ? 'विश्लेषण:' : 'Analyse:'}
          </label>
          <select
            id="workbench-life-area-select"
            data-testid="life-area-select"
            value={selectedHouse}
            onChange={(e) => handleSelectLifeArea(Number(e.target.value))}
            style={{
              height: '28px',
              fontSize: '11.5px',
              fontWeight: 600,
              padding: '0 8px',
              borderRadius: 'var(--radius)',
              border: '1px solid var(--border)',
              background: 'var(--surface-2)',
              color: 'var(--text)',
              cursor: 'pointer',
              minWidth: 0,
              flex: 1,
              maxWidth: '100%',
            }}
          >
            <option value={0}>
              {lang === 'hi' ? 'समग्र (Overview)' : 'OverAll (Overview)'} · {payload.overview.natal_promise_pct}% / {payload.overview.timing_favorability_pct}%
            </option>
            {Array.from({ length: 12 }, (_, idx) => idx + 1).map((h) => {
              const area = payload.life_areas[String(h)];
              const isMirror = selectedHouse !== 0 && activeVerdict.bhavat_bhavam_house === h;
              return (
                <option key={h} value={h}>
                  {lang === 'hi' ? area.label_hi : area.label} ({area.natal_promise_pct}% / {area.timing_favorability_pct}%){isMirror ? ' (BB)' : ''}
                </option>
              );
            })}
          </select>
          </div>
        </div>
      </section>

      {/* SCROLLABLE WORKBENCH BODY */}
      <div
        data-testid="workbench-scroll-body"
        className="workbench-scroll"
        style={{
          flex: '1 1 0',
          minHeight: 0,
          overflowY: 'auto',
          paddingRight: '4px',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
        {/* BIRTH PANCHANGA STRIP (5-Limb Birth DNA — BPHS Ch. 3) */}
        {payload.birth_panchanga && (
          <section
            data-testid="workbench-birth-panchanga"
            aria-label="Native Birth Panchanga"
            style={{
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              padding: '8px 12px',
              display: 'flex',
              flexWrap: 'wrap',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '10px',
              fontSize: '11.5px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%', gap: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700, color: 'var(--accent)', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                <Calendar size={13} />
                <span>{lang === 'hi' ? 'जन्म पञ्चाङ्ग' : 'Birth Panchanga'}</span>
              </div>
              <div
                className="tabular-nums"
                style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11px', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}
                title="Birth Sunrise & Sunset (Local Time)"
              >
                <Sun size={12} color="var(--accent)" />
                <span>
                  ↑ {payload.birth_panchanga.sunrise_local.slice(11, 16)} · ↓ {payload.birth_panchanga.sunset_local.slice(11, 16)}
                  {payload.birth_panchanga.tz_abbr ? ` ${payload.birth_panchanga.tz_abbr}` : ''}
                </span>
              </div>
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '12px', flex: '1 1 auto' }}>
              <span>
                <strong style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{lang === 'hi' ? 'तिथि:' : 'Tithi:'}</strong>{' '}
                <strong>{lang === 'hi' ? payload.birth_panchanga.tithi_name_hi : payload.birth_panchanga.tithi_name_en}</strong>{' '}
                <span style={{ color: 'var(--text-muted)', fontSize: '10.5px' }}>
                  ({formatGraha(payload.birth_panchanga.tithi_lord, lang)})
                </span>
              </span>
              <span>
                <strong style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{lang === 'hi' ? 'वार:' : 'Vara:'}</strong>{' '}
                <strong>{lang === 'hi' ? payload.birth_panchanga.vara_name_hi : payload.birth_panchanga.vara_name_en}</strong>{' '}
                <span style={{ color: 'var(--text-muted)', fontSize: '10.5px' }}>
                  ({formatGraha(payload.birth_panchanga.vara_lord, lang)})
                </span>
              </span>
              <span>
                <strong style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{lang === 'hi' ? 'नक्षत्र:' : 'Nakshatra:'}</strong>{' '}
                <strong>
                  {lang === 'hi' ? payload.birth_panchanga.nakshatra_name_hi : payload.birth_panchanga.nakshatra_name_en}
                </strong>{' '}
                <span style={{ color: 'var(--text-muted)', fontSize: '10.5px' }}>
                  ({formatGraha(payload.birth_panchanga.nakshatra_lord, lang)})
                </span>
              </span>
              <span>
                <strong style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{lang === 'hi' ? 'योग:' : 'Yoga:'}</strong>{' '}
                <strong>{lang === 'hi' ? payload.birth_panchanga.yoga_name_hi : payload.birth_panchanga.yoga_name_en}</strong>
              </span>
              <span>
                <strong style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{lang === 'hi' ? 'करण:' : 'Karana:'}</strong>{' '}
                <strong>
                  {formatKarana(
                    (lang === 'hi' ? payload.birth_panchanga.karana_name_hi : payload.birth_panchanga.karana_name_en) ||
                      payload.birth_panchanga.karana_name_en,
                    lang,
                  )}
                </strong>
              </span>
            </div>
          </section>
        )}

      {/* ZONE 2: Dual Interactive Chart Viewer — Single Row, Two Columns (Chart A + Chart B) */}
      <section
        aria-label="Dual Interactive Chart Viewer"
        className="workbench-charts-row"
      >
        {/* Chart A Card */}
        <div
          data-testid="workbench-chart-a-card"
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            padding: '12px',
            display: 'flex',
            flexDirection: 'column',
            gap: '10px',
            height: '100%',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <strong style={{ fontSize: '13px' }}>
                <span className="desktop-only">{lang === 'hi' ? 'चार्ट A: ' : 'Chart A: '}</span>
                {lang === 'hi' ? 'लग्न कुण्डली (D1)' : 'Lagna Chart (D1)'}{' '}
                {showGocharOverlay ? (lang === 'hi' ? '+ गोचर' : '+ Gochar') : showChalitOverlay ? (lang === 'hi' ? '(चलित परिवर्तन*)' : '(Chalit Shifts*)') : ''}
              </strong>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
              <button
                type="button"
                data-testid="toggle-chart-a-gochar"
                className="badge"
                onClick={() => {
                  const next = !showGocharOverlay;
                  setShowGocharOverlay(next);
                  if (next) setShowChalitOverlay(false);
                }}
                title={
                  lang === 'hi'
                    ? 'लग्न कुण्डली पर गोचर दिखाएं (एक समय में केवल गोचर या भाव चलित ही सक्रिय रहेगा)'
                    : 'Show Gochar transits (mutually exclusive with Bhava Chalit — automatically switches it off)'
                }
                style={{
                  cursor: 'pointer',
                  fontSize: '11px',
                  background: showGocharOverlay ? 'var(--info-bg)' : 'var(--surface-2)',
                  color: showGocharOverlay ? 'var(--info)' : 'var(--text)',
                  borderColor: showGocharOverlay ? 'var(--info)' : 'var(--border)',
                }}
              >
                {lang === 'hi' ? 'गोचर' : 'Gochar'}
              </button>
              <button
                type="button"
                data-testid="toggle-chalit-overlay"
                className="badge"
                title={
                  lang === 'hi'
                    ? 'भाव चलित दिखाएं (एक समय में केवल गोचर या भाव चलित ही सक्रिय रहेगा)'
                    : 'Toggle Sripati Bhava Chalit (mutually exclusive with Gochar — automatically switches it off)'
                }
                onClick={() => {
                  const next = !showChalitOverlay;
                  setShowChalitOverlay(next);
                  if (next) setShowGocharOverlay(false);
                }}
                style={{
                  cursor: 'pointer',
                  fontSize: '11px',
                  background: showChalitOverlay ? 'var(--accent)' : 'var(--surface-2)',
                  color: showChalitOverlay ? '#fff' : 'var(--text)',
                  borderColor: showChalitOverlay ? 'var(--accent)' : 'var(--border)',
                }}
              >
                {lang === 'hi' ? 'भाव चलित' : 'Bhava Chalit'}
              </button>
              <button
                type="button"
                data-testid="toggle-sav-overlay"
                className="badge"
                onClick={() => {
                  const next = !showSavOverlay;
                  setShowSavOverlay(next);
                  if (next) setShowChartABav(false);
                }}
                style={{
                  cursor: 'pointer',
                  fontSize: '11px',
                  background: showSavOverlay ? 'var(--accent-subtle)' : 'var(--surface-2)',
                  color: showSavOverlay ? 'var(--accent)' : 'var(--text)',
                  borderColor: showSavOverlay ? 'var(--accent)' : 'var(--border)',
                }}
              >
                {lang === 'hi' ? 'सर्वाष्टकवर्ग (SAV)' : 'SAV'}
              </button>
              <button
                type="button"
                data-testid="toggle-deg-overlay"
                className="badge"
                onClick={() => {
                  const next = !localShowDegrees;
                  setLocalShowDegrees(next);
                  if (next) setShowChartABav(false);
                }}
                style={{
                  cursor: 'pointer',
                  fontSize: '11px',
                  background: localShowDegrees ? 'var(--accent-subtle)' : 'var(--surface-2)',
                  color: localShowDegrees ? 'var(--accent)' : 'var(--text-muted)',
                  borderColor: localShowDegrees ? 'var(--accent)' : 'var(--border)',
                }}
              >
                {lang === 'hi' ? 'अंश' : 'Deg'}
              </button>
              <button
                type="button"
                data-testid="toggle-chart-a-bav"
                className="badge"
                onClick={() => {
                  const next = !showChartABav;
                  setShowChartABav(next);
                  if (next) {
                    setShowSavOverlay(false);
                    setLocalShowDegrees(false);
                  }
                }}
                style={{
                  cursor: 'pointer',
                  fontSize: '11px',
                  background: showChartABav ? 'var(--accent-subtle)' : 'var(--surface-2)',
                  color: showChartABav ? 'var(--accent)' : 'var(--text-muted)',
                  borderColor: showChartABav ? 'var(--accent)' : 'var(--border)',
                }}
              >
                BAV
              </button>
            </div>
          </div>

          <div style={{ maxWidth: '410px', width: '100%', margin: '0 auto' }}>
            {chartStyle === 'north' ? (
              <NorthIndianChart
                state={chartAState}
                lang={lang}
                showDegrees={localShowDegrees}
                compact
                highlightedPlanets={shiftedPlanetSet ?? (focusHighlights.planets.size > 0 ? focusHighlights.planets : undefined)}
                savBySign={showSavOverlay ? payload.charts.sav : undefined}
                planetBavByPlanet={showChartABav ? natalBavMap : undefined}
                overlayTransitState={showGocharOverlay ? gocharTransitState : undefined}
                overlayTransitBav={showGocharOverlay && showChartABav ? gocharPlanetBavMap : undefined}
                overlayNadiHits={showGocharOverlay ? nadiProximityHits : undefined}
              />
            ) : (
              <SouthIndianChart
                state={chartAState}
                lang={lang}
                showDegrees={localShowDegrees}
                compact
                highlightedPlanets={shiftedPlanetSet ?? (focusHighlights.planets.size > 0 ? focusHighlights.planets : undefined)}
                savBySign={showSavOverlay ? payload.charts.sav : undefined}
                planetBavByPlanet={showChartABav ? natalBavMap : undefined}
                overlayTransitState={showGocharOverlay ? gocharTransitState : undefined}
                overlayTransitBav={showGocharOverlay && showChartABav ? gocharPlanetBavMap : undefined}
                overlayNadiHits={showGocharOverlay ? nadiProximityHits : undefined}
              />
            )}
          </div>

          {showSavOverlay && (
            <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', fontSize: '11px', color: 'var(--text-muted)', flexWrap: 'wrap' }}>
              <span>SAV:</span>
              <span style={{ color: 'var(--success)', fontWeight: 700 }}>■ {lang === 'hi' ? '30+ बली' : '30+ Strong'}</span>
              <span style={{ color: 'var(--accent)', fontWeight: 700 }}>■ {lang === 'hi' ? '25–29 मध्यम' : '25–29 Moderate'}</span>
              <span style={{ color: 'var(--danger)', fontWeight: 700 }}>■ {lang === 'hi' ? '<25 न्यून' : '<25 Deficit'}</span>
            </div>
          )}

          {showChartABav && (
            <div
              data-testid="chart-a-bav-legend"
              style={{ display: 'flex', justifyContent: 'center', gap: '10px', fontSize: '11px', color: 'var(--text-muted)', flexWrap: 'wrap' }}
            >
              <span>{showGocharOverlay ? 'Natal & Transit BAV (0–8):' : 'Natal Planet BAV (0–8):'}</span>
              <span style={{ color: 'var(--success)', fontWeight: 700 }}>■ 5+ Strong</span>
              <span style={{ color: 'var(--accent)', fontWeight: 700 }}>■ 4 Neutral</span>
              <span style={{ color: 'var(--danger)', fontWeight: 700 }}>■ ≤3 Weak</span>
            </div>
          )}

          {showGocharOverlay && (
            <div
              data-testid="chart-a-gochar-legend"
              style={{ display: 'flex', justifyContent: 'center', gap: '10px', fontSize: '11px', color: 'var(--text-muted)', flexWrap: 'wrap' }}
            >
              <span style={{ color: 'var(--info)', fontWeight: 700 }}>
                {lang === 'hi' ? 'गो· नीला संकेत = गोचर ग्रह' : 'T· Cyan Pill = Gochar Planet'}
              </span>
              <span style={{ color: 'var(--accent)', fontWeight: 700 }}>
                {lang === 'hi' ? 'चमक रिंग = नाड़ी ±3° (युति / 5वीं / 9वीं दृष्टि)' : 'Glow Ring = Nadi ±3° (Conj / 5th / 9th Trine)'}
              </span>
            </div>
          )}

          <div
            data-testid="chart-a-symbols-legend"
            style={{ display: 'flex', justifyContent: 'center', gap: '8px', fontSize: '10.5px', color: 'var(--text-muted)', flexWrap: 'wrap' }}
          >
            {lang === 'hi'
              ? '↑ उच्च · ↓ नीच · (व) वक्री · (अ) अस्त · (V) वर्गोत्तम'
              : '↑ Exalt · ↓ Debil · (R) Retro · (C) Combust · (V) Vargottama'}
          </div>
        </div>

        {/* Chart B Card (D1–D60 Divisional Charts Only) */}
        <div
          data-testid="workbench-chart-b-card"
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            padding: '12px',
            display: 'flex',
            flexDirection: 'column',
            gap: '10px',
            height: '100%',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
              <strong className="desktop-only" style={{ fontSize: '13px' }}>{lang === 'hi' ? 'चार्ट B:' : 'Chart B:'}</strong>
              <select
                data-testid="chart-b-selector"
                value={chartBMode}
                onChange={(e) => {
                  const nextV = e.target.value;
                  setChartBMode(nextV);
                  if (payload) {
                    if (nextV === 'D9') {
                      if (selectedHouse !== 0 && selectedHouse !== 1 && selectedHouse !== 7) {
                        setSelectedHouse(7);
                      }
                    } else {
                      const matchH = Array.from({ length: 12 }, (_, idx) => idx + 1).find(
                        (h) => payload.life_areas[String(h)]?.domain_varga === nextV,
                      );
                      if (matchH) setSelectedHouse(matchH);
                    }
                  }
                }}
                style={{
                  padding: '4px 8px',
                  borderRadius: 'var(--radius-sm)',
                  border: '1px solid var(--border)',
                  background: 'var(--surface-2)',
                  color: 'var(--text)',
                  fontSize: '12px',
                  fontWeight: 600,
                }}
              >
                {CHART_B_OPTIONS.map((opt) => (
                  <option key={opt.key} value={opt.key}>
                    {lang === 'hi' ? (CHART_B_LABELS_HI[opt.key] || opt.label) : opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ maxWidth: '410px', width: '100%', margin: '0 auto' }}>
            {chartStyle === 'north' ? (
              <NorthIndianChart
                state={chartBState}
                lang={lang}
                showDegrees={chartBMode === 'D1' ? localShowDegrees : false}
                compact
                highlightedPlanets={focusHighlights.planets.size > 0 ? focusHighlights.planets : undefined}
              />
            ) : (
              <SouthIndianChart
                state={chartBState}
                lang={lang}
                showDegrees={chartBMode === 'D1' ? localShowDegrees : false}
                compact
                highlightedPlanets={focusHighlights.planets.size > 0 ? focusHighlights.planets : undefined}
              />
            )}
          </div>

          <div
            data-testid="chart-b-symbols-legend"
            style={{ display: 'flex', justifyContent: 'center', gap: '8px', fontSize: '10.5px', color: 'var(--text-muted)', flexWrap: 'wrap' }}
          >
            {lang === 'hi'
              ? '↑ उच्च · ↓ नीच · (व) वक्री · (अ) अस्त · (V) वर्गोत्तम'
              : '↑ Exalt · ↓ Debil · (R) Retro · (C) Combust · (V) Vargottama'}
          </div>
        </div>
      </section>

        {/* ZONE 1: 6-Step Falit Diagnostic Panel (Steps 1–5 Natal Promise Left | Step 6 Active Timing + Fruits/Cautions Right) */}
        <section
          aria-label="6-Step Falit Diagnostic Panel"
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            padding: '12px 14px',
            flexShrink: 0,
          }}
        >
        <div
          data-testid="workbench-verdict-card"
          className="workbench-verdict-grid"
        >
          {/* LEFT COLUMN: Steps 1 to 5 — Natal Promise Diagnostic Breakdown */}
          <div
            data-testid="falit-steps-1-5"
            style={{
              background: 'var(--surface-2)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius-sm)',
              padding: '10px 12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                  {lang === 'hi' ? 'चरण १–५ · जन्म कुण्डली क्षमता' : 'Steps 1–5 · Natal Promise'}
                </div>
                <strong style={{ fontSize: '14px' }}>
                  {activeVerdict.bphs_name}
                </strong>
                {selectedHouse !== 0 && (
                  <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', marginTop: '2px' }}>
                    {lang === 'hi' ? 'भावेश:' : 'Bhavapati:'} <strong>{formatGraha(titleCase(activeVerdict.bhavesha), lang)}</strong> · {lang === 'hi' ? 'कारक:' : 'Karakas:'}{' '}
                    <strong>{activeVerdict.sthira_karakas.map((k) => formatGraha(titleCase(k), lang)).join(', ')}</strong> · {lang === 'hi' ? 'प्रतिबिम्ब:' : 'Mirror:'}{' '}
                    <strong>{lang === 'hi' ? `भाव ${activeVerdict.bhavat_bhavam_house}` : `H${activeVerdict.bhavat_bhavam_house}`}</strong>
                  </div>
                )}
              </div>
              <div
                data-testid="natal-promise-score"
                style={{
                  padding: '6px 10px',
                  borderRadius: 'var(--radius-sm)',
                  background: scoreBg(activeVerdict.natal_promise_pct),
                  color: scoreColor(activeVerdict.natal_promise_pct),
                  fontWeight: 800,
                  fontSize: '18px',
                  fontVariantNumeric: 'tabular-nums',
                }}
              >
                {activeVerdict.natal_promise_pct}%
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {Object.entries(activeVerdict.natal_breakdown).map(([k, p]) => (
                <div
                  key={k}
                  style={{
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius-sm)',
                    padding: '7px 9px',
                    fontSize: '11.5px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px' }}>
                    <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                      {lang === 'hi' ? (PILLAR_LABELS_HI[k] || PILLAR_LABELS[k] || k) : (PILLAR_LABELS[k] || k)}
                    </span>
                    <strong className="tabular-nums" style={{ fontSize: '11px', color: scoreColor(p.sub_score) }}>
                      {p.points} / {p.weight} pts ({p.sub_score}%)
                    </strong>
                  </div>
                  <div style={{ height: '5px', background: 'var(--surface-2)', borderRadius: '3px', overflow: 'hidden' }}>
                    <div style={{ width: `${p.sub_score}%`, height: '100%', background: scoreColor(p.sub_score) }} />
                  </div>
                  {p.reasons.map((r, rIdx) => (
                    <div key={rIdx} style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.35 }}>
                      {r}
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>

          {/* RIGHT COLUMN: Step 6 — Active Timing (3 Dashas + Gochar/Varshaphal + Compact Fruits/Cautions) */}
          <div
            data-testid="falit-step-6"
            style={{
              background: 'var(--surface-2)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius-sm)',
              padding: '10px 12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                  {lang === 'hi' ? 'चरण ६ · वर्तमान दशा एवं गोचर प्रभाव' : 'Step 6 · Active Timing & Risk'}
                </div>
                <strong style={{ fontSize: '14px' }}>
                  {selectedHouse === 0
                    ? (lang === 'hi' ? '३ दशाएँ + गोचर + वर्षफल' : '3 Dashas + Gochar + Varshaphal')
                    : (lang === 'hi' ? `भाव ${selectedHouse} समय सक्रियता` : `H${selectedHouse} Timing Activation`)}
                </strong>
                <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', marginTop: '2px' }}>
                  {lang === 'hi' ? 'जोखिम दबाव:' : 'Risk Pressure:'}{' '}
                  <strong style={{ color: scoreColor(100 - activeVerdict.timing_risk_pct) }}>{activeVerdict.timing_risk_pct}%</strong>
                </div>
              </div>
              <div
                data-testid="timing-favorability-score"
                style={{
                  padding: '6px 10px',
                  borderRadius: 'var(--radius-sm)',
                  background: scoreBg(activeVerdict.timing_favorability_pct),
                  color: scoreColor(activeVerdict.timing_favorability_pct),
                  fontWeight: 800,
                  fontSize: '18px',
                  fontVariantNumeric: 'tabular-nums',
                }}
              >
                {activeVerdict.timing_favorability_pct}%
              </div>
            </div>

            {/* Unified 2x2 Timing Grid (Vimshottari 45% | Chara+Yogini 15% | Gochar+BAV 25% | Varshaphal 15%) */}
            {(() => {
              const vimP = activeVerdict.timing_breakdown.vimshottari_dasha;
              const secP = activeVerdict.timing_breakdown.secondary_dashas;
              const gocP = activeVerdict.timing_breakdown.gochar_transit_bav;
              const varP = activeVerdict.timing_breakdown.varshaphal_alignment;
              return (
                <div
                  data-testid="timing-varshaphal-strip"
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(2, minmax(0, 1fr))',
                    gap: '8px',
                  }}
                >
                  {/* 1. Vimshottari Active (45%) */}
                  <button
                    type="button"
                    data-testid="timing-card-vimshottari"
                    onClick={() => setDashaModalSystem('vimshottari')}
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'stretch',
                      justifyContent: 'flex-start',
                      textAlign: 'left',
                      cursor: 'pointer',
                      background: 'var(--surface)',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '8px 10px',
                      color: 'var(--text)',
                      gap: '4px',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '4px' }}>
                      <span style={{ fontSize: '10px', color: 'var(--accent)', fontWeight: 700, textTransform: 'uppercase' }}>
                        {lang === 'hi' ? 'विंशोत्तरी' : 'Vimshottari'}
                      </span>
                      {vimP && (
                        <strong className="tabular-nums" style={{ fontSize: '10.5px', color: scoreColor(vimP.sub_score) }}>
                          {vimP.points}/{vimP.weight}
                        </strong>
                      )}
                    </div>
                    {vimP && (
                      <div style={{ height: '4px', background: 'var(--surface-2)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${vimP.sub_score}%`, height: '100%', background: scoreColor(vimP.sub_score) }} />
                      </div>
                    )}
                    <div style={{ fontWeight: 700, fontSize: '11.5px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '4px', minWidth: 0 }}>
                      <span className="mobile-only" style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {payload.timing_strip.vimshottari.chain.slice(0, 3).map((c) => shortDashaName(c.raw_name)).join(' > ')}
                      </span>
                      <span className="desktop-only" style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {payload.timing_strip.vimshottari.chain.slice(0, 3).map((c) => formatGraha(c.raw_name, lang)).join(' > ')}
                      </span>
                      <Sparkles size={11} color="var(--accent)" style={{ flexShrink: 0 }} />
                    </div>
                  </button>

                  {/* 2. Jaimini Chara + Yogini (15%) */}
                  <div
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      background: 'var(--surface)',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '8px 10px',
                      gap: '4px',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '4px' }}>
                      <span style={{ fontSize: '10px', color: 'var(--accent)', fontWeight: 700, textTransform: 'uppercase' }}>
                        {lang === 'hi' ? 'चर + योगिनी' : 'Chara + Yogini'}
                      </span>
                      {secP && (
                        <strong className="tabular-nums" style={{ fontSize: '10.5px', color: scoreColor(secP.sub_score) }}>
                          {secP.points}/{secP.weight}
                        </strong>
                      )}
                    </div>
                    {secP && (
                      <div style={{ height: '4px', background: 'var(--surface-2)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${secP.sub_score}%`, height: '100%', background: scoreColor(secP.sub_score) }} />
                      </div>
                    )}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '3px', marginTop: '1px' }}>
                      <button
                        type="button"
                        data-testid="timing-card-chara"
                        onClick={() => setDashaModalSystem('chara')}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          background: 'var(--surface-2)',
                          border: '1px solid var(--border)',
                          borderRadius: '4px',
                          padding: '2px 6px',
                          fontSize: '10.5px',
                          color: 'var(--text)',
                          cursor: 'pointer',
                          textAlign: 'left',
                        }}
                      >
                        <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                          <strong style={{ color: 'var(--accent)' }}>{lang === 'hi' ? 'चर:' : 'Chara:'}</strong>{' '}
                          <span className="mobile-only">
                            {payload.timing_strip.chara.chain.slice(0, 2).map((c) => shortDashaName(c.raw_name)).join(' > ')}
                          </span>
                          <span className="desktop-only">
                            {payload.timing_strip.chara.chain.slice(0, 2).map((c) => formatRashi(c.raw_name, lang)).join(' > ')}
                          </span>
                        </span>
                        <Sparkles size={10} color="var(--accent)" />
                      </button>
                      <button
                        type="button"
                        data-testid="timing-card-yogini"
                        onClick={() => setDashaModalSystem('yogini')}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          background: 'var(--surface-2)',
                          border: '1px solid var(--border)',
                          borderRadius: '4px',
                          padding: '2px 6px',
                          fontSize: '10.5px',
                          color: 'var(--text)',
                          cursor: 'pointer',
                          textAlign: 'left',
                        }}
                      >
                        <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                          <strong style={{ color: 'var(--accent)' }}>{lang === 'hi' ? 'योगिनी:' : 'Yogini:'}</strong>{' '}
                          <span className="mobile-only">
                            {payload.timing_strip.yogini.chain.slice(0, 2).map((c) => (lang === 'hi' ? formatYogini(c.raw_name, 'hi') : shortDashaName(c.raw_name))).join(' > ')}
                          </span>
                          <span className="desktop-only">
                            {payload.timing_strip.yogini.chain.slice(0, 2).map((c) => formatYogini(c.raw_name, lang)).join(' > ')}
                          </span>
                        </span>
                        <Sparkles size={10} color="var(--accent)" />
                      </button>
                    </div>
                  </div>

                  {/* 3. Gochar & Transit BAV (25%) */}
                  <button
                    type="button"
                    data-testid="timing-card-gochar"
                    onClick={() => setScoreAuditModal('gochar')}
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'stretch',
                      justifyContent: 'flex-start',
                      textAlign: 'left',
                      cursor: 'pointer',
                      background: 'var(--surface)',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '8px 10px',
                      color: 'var(--text)',
                      gap: '4px',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '4px' }}>
                      <span style={{ fontSize: '10px', color: 'var(--accent)', fontWeight: 700, textTransform: 'uppercase' }}>
                        {lang === 'hi' ? 'गोचर + BAV' : 'Gochar + BAV'}
                      </span>
                      {gocP && (
                        <strong className="tabular-nums" style={{ fontSize: '10.5px', color: scoreColor(gocP.sub_score) }}>
                          {gocP.points}/{gocP.weight}
                        </strong>
                      )}
                    </div>
                    {gocP && (
                      <div style={{ height: '4px', background: 'var(--surface-2)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${gocP.sub_score}%`, height: '100%', background: scoreColor(gocP.sub_score) }} />
                      </div>
                    )}
                    <div style={{ fontSize: '11px', fontWeight: 700 }}>
                      {lang === 'hi' ? 'साढ़ेसाती:' : 'Sade Sati:'}{' '}
                      {formatSadeSati(payload.timing_strip.sade_sati_status) === 'None' && lang === 'hi'
                        ? 'कोई नहीं'
                        : formatSadeSati(payload.timing_strip.sade_sati_status)}
                      {payload.timing_strip.double_transits.length > 0
                        ? ` · ${lang === 'hi' ? 'द्वि-गोचर:' : 'DT:'} ${payload.timing_strip.double_transits.map((h) => (lang === 'hi' ? `भा${h}` : `H${h}`)).join(', ')}`
                        : ''}
                    </div>
                  </button>

                  {/* 4. Varshaphal (15%) */}
                  <button
                    type="button"
                    data-testid="timing-card-varshaphal"
                    onClick={() => setScoreAuditModal('varshaphal')}
                    style={{
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'stretch',
                      justifyContent: 'flex-start',
                      textAlign: 'left',
                      cursor: 'pointer',
                      background: 'var(--surface)',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '8px 10px',
                      color: 'var(--text)',
                      gap: '4px',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '4px' }}>
                      <span style={{ fontSize: '10px', color: 'var(--accent)', fontWeight: 700, textTransform: 'uppercase' }}>
                        {lang === 'hi' ? 'वर्षफल' : 'Varshaphal'} ({payload.timing_strip.varshaphal.target_year})
                      </span>
                      {varP && (
                        <strong className="tabular-nums" style={{ fontSize: '10.5px', color: scoreColor(varP.sub_score) }}>
                          {varP.points}/{varP.weight}
                        </strong>
                      )}
                    </div>
                    {varP && (
                      <div style={{ height: '4px', background: 'var(--surface-2)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${varP.sub_score}%`, height: '100%', background: scoreColor(varP.sub_score) }} />
                      </div>
                    )}
                    <div style={{ fontSize: '11px', fontWeight: 700 }}>
                      {lang === 'hi' ? 'वर्ष लग्न' : 'VL'} {formatRashi(payload.timing_strip.varshaphal.varsha_lagna_name, lang)} ·{' '}
                      {lang === 'hi' ? 'मुंथा' : 'Muntha'} {formatRashi(payload.timing_strip.varshaphal.muntha_name, lang)}{' '}
                      ({lang === 'hi' ? `भाव ${payload.timing_strip.varshaphal.muntha_house}` : `H${payload.timing_strip.varshaphal.muntha_house}`})
                    </div>
                  </button>
                </div>
              );
            })()}
            <div style={{ fontSize: '10px', color: 'var(--text-muted)', textAlign: 'right' }}>
              {lang === 'hi' ? 'विवरण के लिए किसी भी कार्ड पर टैप करें' : 'Tap any card for details'}
            </div>

            {/* Interactive Shani Sade Sati & Dhaiya Timeline */}
            <div
              data-testid="sade-sati-timeline-card"
              style={{
                background: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius-sm)',
                padding: '8px 10px',
                display: 'flex',
                flexDirection: 'column',
                gap: '6px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                  <span style={{ fontSize: '10.5px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.03em', color: 'var(--accent)', whiteSpace: 'nowrap' }}>
                    {lang === 'hi' ? 'साढ़ेसाती / ढैय्या' : 'Sade Sati / Dhaiya'}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <button
                    type="button"
                    data-testid="sade-sati-prev"
                    className="btn-secondary"
                    disabled={sadeSatiIdx <= 0}
                    onClick={() => {
                      setShowSadeSatiDetails(true);
                      setSadeSatiIdx((i) => Math.max(0, i - 1));
                    }}
                    style={{ padding: '2px 6px', fontSize: '10px', display: 'inline-flex', alignItems: 'center', gap: '2px' }}
                    title="Previous Sade Sati / Dhaiya cycle"
                  >
                    <ChevronLeft size={11} /> {lang === 'hi' ? 'पिछला' : 'Prev'}
                  </button>
                  <button
                    type="button"
                    data-testid="sade-sati-active"
                    className="btn-secondary"
                    disabled={!sadeSatiCycles.length}
                    onClick={() => {
                      const defIdx = getDefaultSadeSatiIndex(sadeSatiCycles);
                      setSadeSatiIdx(defIdx);
                      setShowSadeSatiDetails(sadeSatiCycles[defIdx]?.status === 'Active');
                    }}
                    style={{ padding: '2px 6px', fontSize: '10px' }}
                    title="Jump to Active or Next Upcoming cycle"
                  >
                    {lang === 'hi' ? 'सक्रिय' : 'Active'}
                  </button>
                  <button
                    type="button"
                    data-testid="sade-sati-next"
                    className="btn-secondary"
                    disabled={showSadeSatiDetails && sadeSatiIdx >= sadeSatiCycles.length - 1}
                    onClick={() => {
                      if (!showSadeSatiDetails) {
                        setShowSadeSatiDetails(true);
                      } else {
                        setSadeSatiIdx((i) => Math.min(sadeSatiCycles.length - 1, i + 1));
                      }
                    }}
                    style={{ padding: '2px 6px', fontSize: '10px', display: 'inline-flex', alignItems: 'center', gap: '2px' }}
                    title="Next Sade Sati / Dhaiya cycle"
                  >
                    {lang === 'hi' ? 'अगला' : 'Next'} <ChevronRight size={11} />
                  </button>
                </div>
              </div>

              {loadingSadeSati ? (
                <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Computing 90-year Saturn transit cycles...</div>
              ) : sadeSatiCycles[sadeSatiIdx] && (showSadeSatiDetails || sadeSatiCycles[sadeSatiIdx].status === 'Active') ? (
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px', flexWrap: 'wrap', fontSize: '11px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <strong>
                      {sadeSatiCycles[sadeSatiIdx].title.toLowerCase().includes('dhaiya')
                        ? (lang === 'hi' ? 'ढैय्या 2.5 वर्ष' : 'Dhaiya 2.5y')
                        : (lang === 'hi' ? 'साढ़ेसाती 7.5 वर्ष' : 'Sade Sati 7.5y')}
                    </strong>
                    <span
                      className="badge"
                      style={{
                        fontSize: '9.5px',
                        padding: '1px 6px',
                        color:
                          sadeSatiCycles[sadeSatiIdx].status === 'Active'
                            ? 'var(--danger)'
                            : sadeSatiCycles[sadeSatiIdx].status === 'Upcoming'
                              ? 'var(--accent)'
                              : 'var(--text-muted)',
                        borderColor:
                          sadeSatiCycles[sadeSatiIdx].status === 'Active'
                            ? 'var(--danger)'
                            : 'var(--border)',
                      }}
                    >
                      {lang === 'hi'
                        ? (sadeSatiCycles[sadeSatiIdx].status === 'Active'
                            ? 'सक्रिय'
                            : sadeSatiCycles[sadeSatiIdx].status === 'Upcoming'
                              ? 'आगामी'
                              : 'पूर्ण')
                        : sadeSatiCycles[sadeSatiIdx].status}
                    </span>
                  </div>
                  <span className="tabular-nums" style={{ fontSize: '10.5px', color: 'var(--text-muted)', fontWeight: 600 }}>
                    {formatDdMmmYyyy(sadeSatiCycles[sadeSatiIdx].start_date)} → {formatDdMmmYyyy(sadeSatiCycles[sadeSatiIdx].end_date)}
                  </span>
                </div>
              ) : (
                <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{lang === 'hi' ? 'कोई नहीं' : 'None'}</div>
              )}
            </div>
          </div>
        </div>

        {/* Row 2: Compact Two-Column Active Fruits & Cautions */}
        <div data-testid="workbench-alerts-card" className="workbench-alerts-grid">
          {/* Left Column: Favorable Fruits */}
          <div
            data-testid="workbench-fruits-col"
            style={{
              background: 'var(--surface-2)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius-sm)',
              padding: '8px 10px',
              display: 'flex',
              flexDirection: 'column',
              gap: '6px',
              minWidth: 0,
              maxWidth: '100%',
              overflowWrap: 'anywhere',
              wordBreak: 'break-word',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--success)', fontSize: '11.5px', fontWeight: 700 }}>
                <CheckCircle2 size={13} /> {lang === 'hi' ? 'शुभ फल' : 'Favorable Fruits'}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span className="tabular-nums" style={{ fontSize: '10px', color: 'var(--text-muted)', fontWeight: 600 }}>
                  {activeVerdict.favorable_alerts.length} {lang === 'hi' ? 'सक्रिय' : 'active'}
                </span>
                {activeVerdict.favorable_alerts.length > 3 && (
                  <button
                    type="button"
                    data-testid="toggle-fruits-more"
                    className="btn-secondary"
                    onClick={() => setShowAllFruits((v) => !v)}
                    style={{ padding: '1px 6px', fontSize: '10px' }}
                  >
                    {showAllFruits
                      ? (lang === 'hi' ? 'कम दिखाएं' : 'Show less')
                      : `+${activeVerdict.favorable_alerts.length - 3} ${lang === 'hi' ? 'और देखें' : 'more'}`}
                  </button>
                )}
              </div>
            </div>

            {activeVerdict.favorable_alerts.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {(showAllFruits ? activeVerdict.favorable_alerts : activeVerdict.favorable_alerts.slice(0, 3)).map((card, i) => {
                  const text = card.items?.[0] || card.reason;
                  return (
                    <div
                      key={`fav-${i}`}
                      role="button"
                      tabIndex={0}
                      onClick={() =>
                        setSelectedAlertModal({
                          kind: 'favorable',
                          title: localizeAlertTitle(card.house_name, card.scope, lang),
                          text,
                          citation: card.rule_citation || card.dasha_system,
                        })
                      }
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          setSelectedAlertModal({
                            kind: 'favorable',
                            title: localizeAlertTitle(card.house_name, card.scope, lang),
                            text,
                            citation: card.rule_citation || card.dasha_system,
                          });
                        }
                      }}
                      title={card.rule_citation ? `${text} (${card.rule_citation})` : text}
                      style={{
                        cursor: 'pointer',
                        padding: '5px 8px',
                        borderRadius: 'var(--radius-sm)',
                        background: 'var(--success-bg)',
                        border: '1px solid var(--border)',
                        fontSize: '11px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                      }}
                    >
                      <strong style={{ color: 'var(--success)', fontSize: '11px', whiteSpace: 'nowrap', flexShrink: 0 }}>
                        {localizeAlertTitle(card.house_name, card.scope, lang)}
                      </strong>
                      <span
                        style={{
                          color: 'var(--text)',
                          flex: '1 1 auto',
                          minWidth: 0,
                          whiteSpace: 'normal',
                          lineHeight: 1.35,
                        }}
                      >
                        {text}
                      </span>
                      {(card.dasha_system || card.rule_citation) && (
                        <span
                          className="badge"
                          title={card.rule_citation || ''}
                          style={{ fontSize: '9.5px', padding: '1px 5px', whiteSpace: 'nowrap', flexShrink: 0, color: 'var(--text-muted)' }}
                        >
                          {card.dasha_system || 'BPHS'}
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            ) : (
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.35 }}>
                No elevated favorable Dasha trigger currently mapped to this Bhava; baseline <em>BPHS</em> significations apply:{' '}
                {activeVerdict.bphs_significations.join(' · ')}.
              </div>
            )}
          </div>

          {/* Right Column: Caution / Risk Alerts */}
          <div
            data-testid="workbench-cautions-col"
            style={{
              background: 'var(--surface-2)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius-sm)',
              padding: '8px 10px',
              display: 'flex',
              flexDirection: 'column',
              gap: '6px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--danger)', fontSize: '11.5px', fontWeight: 700 }}>
                <AlertTriangle size={13} /> {lang === 'hi' ? 'सावधानी / जोखिम संकेत' : 'Caution / Risk Alerts'}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span className="tabular-nums" style={{ fontSize: '10px', color: 'var(--text-muted)', fontWeight: 600 }}>
                  {activeVerdict.caution_alerts.length} {lang === 'hi' ? 'सक्रिय' : 'active'}
                </span>
                {activeVerdict.caution_alerts.length > 3 && (
                  <button
                    type="button"
                    data-testid="toggle-cautions-more"
                    className="btn-secondary"
                    onClick={() => setShowAllCautions((v) => !v)}
                    style={{ padding: '1px 6px', fontSize: '10px' }}
                  >
                    {showAllCautions
                      ? (lang === 'hi' ? 'कम दिखाएं' : 'Show less')
                      : `+${activeVerdict.caution_alerts.length - 3} ${lang === 'hi' ? 'और देखें' : 'more'}`}
                  </button>
                )}
              </div>
            </div>

            {activeVerdict.caution_alerts.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {(showAllCautions ? activeVerdict.caution_alerts : activeVerdict.caution_alerts.slice(0, 3)).map((card, i) => {
                  const text = card.items?.[0] || card.reason;
                  return (
                    <div
                      key={`warn-${i}`}
                      role="button"
                      tabIndex={0}
                      onClick={() =>
                        setSelectedAlertModal({
                          kind: 'caution',
                          title: localizeAlertTitle(card.house_name, card.scope, lang),
                          text,
                          citation: card.rule_citation || card.dasha_system,
                        })
                      }
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          setSelectedAlertModal({
                            kind: 'caution',
                            title: localizeAlertTitle(card.house_name, card.scope, lang),
                            text,
                            citation: card.rule_citation || card.dasha_system,
                          });
                        }
                      }}
                      title={card.rule_citation ? `${text} (${card.rule_citation})` : text}
                      style={{
                        cursor: 'pointer',
                        padding: '5px 8px',
                        borderRadius: 'var(--radius-sm)',
                        background: 'var(--danger-bg)',
                        border: '1px solid var(--border)',
                        fontSize: '11px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                      }}
                    >
                      <strong style={{ color: 'var(--danger)', fontSize: '11px', whiteSpace: 'nowrap', flexShrink: 0 }}>
                        {localizeAlertTitle(card.house_name, card.scope, lang)}
                      </strong>
                      <span
                        style={{
                          color: 'var(--text)',
                          flex: '1 1 auto',
                          minWidth: 0,
                          whiteSpace: 'normal',
                          lineHeight: 1.35,
                        }}
                      >
                        {text}
                      </span>
                      {(card.dasha_system || card.rule_citation) && (
                        <span
                          className="badge"
                          title={card.rule_citation || ''}
                          style={{ fontSize: '9.5px', padding: '1px 5px', whiteSpace: 'nowrap', flexShrink: 0, color: 'var(--text-muted)' }}
                        >
                          {card.dasha_system || 'BPHS'}
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            ) : (
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.35 }}>
                No active Dasha affliction or elevated Gochar risk currently flagged for this Bhava.
              </div>
            )}
          </div>

          <div
            data-testid="chart-b-symbols-legend"
            style={{ display: 'flex', justifyContent: 'center', gap: '8px', fontSize: '10.5px', color: 'var(--text-muted)', flexWrap: 'wrap' }}
          >
            {lang === 'hi'
              ? '↑ उच्च · ↓ नीच · (व) वक्री · (अ) अस्त · (V) वर्गोत्तम'
              : '↑ Exalt · ↓ Debil · (R) Retro · (C) Combust · (V) Vargottama'}
          </div>
        </div>
      </section>

      {/* ZONE 3: Full-Width Master 9-Graha + Lagna Falit Crux Table */}
      <section
        aria-label="Master Graha Falit Crux Table"
        data-testid="master-graha-section"
        style={{
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
          padding: '12px',
          display: 'flex',
          flexDirection: 'column',
          gap: '10px',
          flexShrink: 0,
        }}
      >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
            <div>
              <strong style={{ fontSize: '14px' }}>
                {lang === 'hi' ? 'मुख्य ९-ग्रह एवं लग्न फलित सार' : 'Master 9-Graha + Lagna Falit Crux'}
              </strong>
              <div style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                {lang === 'hi'
                  ? 'संकेत: ↑ उच्च · ↓ नीच · NB नीचभंग · R वक्री · C अस्त · V वर्गोत्तम · वर्ग (D2–D60) विवरण हेतु किसी ग्रह पंक्ति पर क्लिक करें'
                  : 'Badges: ↑ Exalted · ↓ Debil · NB Neecha Bhanga · R Retro · C Combust · V Vargottama · Click a Graha row for Varga D2–D60 breakdown'}
              </div>
            </div>
            {grahaSortKey !== 'default' && (
              <button
                type="button"
                className="secondary-btn"
                onClick={() => setGrahaSortKey('default')}
                style={{ fontSize: '11px', padding: '3px 8px' }}
              >
                {lang === 'hi' ? 'क्रम रीसेट' : 'Reset Order'}
              </button>
            )}
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table
              data-testid="master-graha-table"
              style={{
                width: '100%',
                borderCollapse: 'collapse',
                fontSize: '12px',
              }}
            >
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface-2)', textAlign: 'left' }}>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'ग्रह एवं स्थिति' : 'Graha & State'}</th>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'राशि एवं अंश' : 'Sign & Deg'}</th>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleGrahaSort('house')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      {lang === 'hi' ? 'D1→चलित' : 'D1→Chalit'} <ArrowDownUp size={11} />
                    </span>
                  </th>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'स्थिति / मैत्री / अवस्था' : 'Dignity / Maitri / Avastha'}</th>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'नक्षत्र एवं स्वामी स्थिति' : 'Nakshatra & Lord Condition'}</th>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleGrahaSort('strength')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      {lang === 'hi' ? 'बल / इष्ट:कष्ट' : 'Strength / I:K'} <ArrowDownUp size={11} />
                    </span>
                  </th>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleGrahaSort('bav')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      BAV <ArrowDownUp size={11} />
                    </span>
                  </th>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleGrahaSort('vargas')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      {lang === 'hi' ? 'वर्ग' : 'Vargas'} <ArrowDownUp size={11} />
                    </span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {sortedGrahaRows.map((row) => {
                  const isHighlighted = focusHighlights.planets.has(row.id);
                  const isExpanded = expandedVargaPlanet === row.id;
                  const nlc = row.nakshatra_lord_condition;
                  return (
                    <React.Fragment key={row.id}>
                      <tr
                        data-testid={`graha-row-${row.id}`}
                        onClick={() => setExpandedVargaPlanet(isExpanded ? null : row.id)}
                        style={{
                          borderBottom: '1px solid var(--border)',
                          background: isHighlighted ? 'var(--accent-subtle)' : 'transparent',
                          cursor: 'pointer',
                        }}
                      >
                        <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexWrap: 'wrap' }}>
                            <strong>{formatGraha(row.name, lang)}</strong>
                            {row.karaka && (
                              <span className="badge" style={{ fontSize: '10px', padding: '1px 5px' }}>
                                {row.karaka}
                              </span>
                            )}
                            {row.badges.map((b) => (
                              <span
                                key={b}
                                className="badge"
                                style={{
                                  fontSize: '10px',
                                  padding: '1px 4px',
                                  color: b === '↑' || b === 'NB' || b === 'V' ? 'var(--success)' : b === '↓' || b === 'C' ? 'var(--danger)' : 'var(--accent)',
                                }}
                              >
                                {b}
                              </span>
                            ))}
                          </div>
                          {!row.is_lagna && row.owned_houses.length > 0 && (
                            <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                              {lang === 'hi' ? 'स्वामी:' : 'Lords:'} {row.owned_houses.map((x) => (lang === 'hi' ? `भा${x}` : `H${x}`)).join(', ')}
                            </div>
                          )}
                        </td>

                        <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                          <div>{formatRashi(row.rashi_name, lang)}</div>
                          <div className="tabular-nums" style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                            {row.deg_dms}
                          </div>
                          {row.speed !== null && row.speed !== undefined && (
                            <div
                              className="tabular-nums"
                              data-testid={`graha-speed-${row.id}`}
                              style={{ fontSize: '10px', color: row.speed < 0 ? 'var(--warning, #d97706)' : 'var(--text-muted)' }}
                              title="Daily planetary motion (degrees per day)"
                            >
                              {row.speed >= 0 ? '+' : ''}
                              {row.speed.toFixed(2)}°/d
                            </div>
                          )}
                        </td>

                        <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                          <span className="tabular-nums" style={{ fontWeight: 700 }}>
                            {lang === 'hi' ? `भा${row.d1_house}` : `H${row.d1_house}`}
                            {row.chalit_shifted ? (lang === 'hi' ? ` → भा${row.chalit_house}` : ` → H${row.chalit_house}`) : ''}
                          </span>
                          {row.chalit_shifted && (
                            <div style={{ fontSize: '10px', color: 'var(--accent)' }}>
                              {lang === 'hi' ? 'चलित परिवर्तन' : 'Chalit Shift'}
                            </div>
                          )}
                        </td>

                        <td style={{ padding: '7px 8px' }}>
                          <div style={{ fontWeight: 600 }}>{formatDignity(row.dignity_label, lang)}</div>
                          <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                            {formatDignity(row.panchadha_maitri, lang)} · {formatAvastha(row.baladi_avastha, lang)} · {formatAvastha(row.jagradadi_avastha, lang)}
                          </div>
                        </td>

                        <td style={{ padding: '7px 8px' }}>
                          <div style={{ fontWeight: 600 }}>
                            {formatNakshatra(row.nakshatra, row.nakshatra_pada, lang)}
                          </div>
                          <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                            {lang === 'hi' ? 'स्वामी:' : 'Lord:'} <strong>{formatGraha(titleCase(nlc.lord), lang)}</strong> ·{' '}
                            {lang === 'hi' ? `भा${nlc.house}` : `H${nlc.house}`} · {formatDignity(nlc.dignity_tag, lang)} ·{' '}
                            <span style={{ color: grahaStrengthColor(nlc.lord, nlc.shadbala_pct), fontWeight: 700 }}>
                              {nlc.shadbala_pct}%
                            </span>
                          </div>
                        </td>

                        <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                          <strong
                            className="tabular-nums"
                            style={{ color: grahaStrengthColor(row.id, row.strength_pct) }}
                            title={
                              row.id === 'rahu' || row.id === 'ketu'
                                ? 'Chaya Graha Composite Strength (0–100 scale, Strong ≥ 65%)'
                                : row.is_lagna
                                  ? 'Bhava Bala Relative %'
                                  : 'Shadbala % vs BPHS 100% minimum requirement'
                            }
                          >
                            {row.id === 'rahu' || row.id === 'ketu'
                              ? `${row.strength_pct}% / 100`
                              : `${row.strength_pct}%`}
                          </strong>
                          {row.id !== 'rahu' && row.id !== 'ketu' && !row.is_lagna && row.strength_pct < 100 && (
                            <span style={{ fontSize: '10px', color: 'var(--danger)', marginLeft: '4px' }}>
                              (&lt;100%)
                            </span>
                          )}
                          {row.id === 'rahu' || row.id === 'ketu' ? (
                            <div
                              style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}
                              title="Chaya Grahas do not have BPHS Ch. 28 Virupa Ishta/Kashta; judged via Dispositor"
                            >
                              I/K: —
                            </div>
                          ) : (
                            row.ishta_phala !== null && row.kashta_phala !== null && (
                              <div className="tabular-nums" style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                                I:{row.ishta_phala} / K:{row.kashta_phala}
                              </div>
                            )
                          )}
                        </td>

                        <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }} className="tabular-nums">
                          {row.natal_bav !== null ? (row.is_lagna ? `${row.natal_bav} SAV` : `${row.natal_bav}/8`) : '—'}
                        </td>

                        <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                          <span className="badge" style={{ fontSize: '10.5px' }}>
                            {row.is_lagna ? 'D2–D60' : `${row.strong_vargas_count}/15 Strong`}
                          </span>
                        </td>
                      </tr>

                      {isExpanded && (
                        <tr style={{ background: 'var(--surface-2)', borderBottom: '1px solid var(--border)' }}>
                          <td colSpan={8} style={{ padding: '8px 10px' }}>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '5px', alignItems: 'center' }}>
                              <strong style={{ fontSize: '11px', marginRight: '4px' }}>
                                {row.name} Varga Dignities:
                              </strong>
                              {Object.entries(row.varga_rollup).map(([vk, tag]) => (
                                <span key={vk} className="badge" style={{ fontSize: '10.5px' }}>
                                  {vk}: {tag}
                                </span>
                              ))}
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
      </section>

      {/* ZONE 4: 12-Bhava Falit Crux Matrix */}
      <section
        aria-label="12 Bhava Crux Matrix"
        style={{
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
          flexShrink: 0,
        }}
      >
        {/* 12-Bhava Crux Table */}
        <div
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            padding: '12px',
            overflow: 'hidden',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px', flexWrap: 'wrap', gap: '8px' }}>
            <div>
              <strong style={{ fontSize: '14px' }}>
                {lang === 'hi' ? 'द्वादश भाव फलित सारणी' : '12-Bhava Falit Crux Matrix'}
              </strong>
              <div style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                {lang === 'hi'
                  ? 'भाव, भावेश, स्थिर कारक और भावत्-भावम् प्रतिबिम्ब देखने हेतु किसी भाव पंक्ति पर क्लिक करें'
                  : 'Click any house row to focus Zone 1 & highlight its Bhavat Bhavam mirror, Bhavesha, and Sthira Karakas'}
              </div>
            </div>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table
              data-testid="bhava-crux-table"
              style={{
                width: '100%',
                borderCollapse: 'collapse',
                fontSize: '12px',
              }}
            >
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface-2)', textAlign: 'left' }}>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleBhavaSort('house')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      {lang === 'hi' ? 'भाव' : 'House'} <ArrowDownUp size={11} />
                    </span>
                  </th>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleBhavaSort('lord_str')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      {lang === 'hi' ? 'राशि एवं भावेश' : 'Rashi & Ruler'} <ArrowDownUp size={11} />
                    </span>
                  </th>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'स्थित ग्रह (D1 / चलित)' : 'Occupants (D1 / Chalit)'}</th>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleBhavaSort('rank')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      {lang === 'hi' ? 'भाव बल' : 'Bhava Bala'} <ArrowDownUp size={11} />
                    </span>
                  </th>
                  <th style={{ padding: '7px 8px', cursor: 'pointer' }} onClick={() => toggleBhavaSort('sav')}>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
                      SAV <ArrowDownUp size={11} />
                    </span>
                  </th>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'द्वि-गोचर' : 'Double Transit'}</th>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'ग्रह एवं राशि दृष्टि' : 'Graha & Rashi Drishti'}</th>
                  <th style={{ padding: '7px 8px' }}>{lang === 'hi' ? 'आरूढ़ एवं विशेष लग्न' : 'Arudha & Special Lagnas'}</th>
                </tr>
              </thead>
              <tbody>
                {sortedBhavaRows.map((row) => {
                  const isFocus = selectedHouse === row.house;
                  const isMirror = selectedHouse !== 0 && activeVerdict.bhavat_bhavam_house === row.house;
                  return (
                    <tr
                      key={row.house}
                      data-testid={`bhava-row-${row.house}`}
                      onClick={() => handleSelectLifeArea(row.house)}
                      style={{
                        borderBottom: '1px solid var(--border)',
                        background: isFocus
                          ? 'var(--accent-subtle)'
                          : isMirror
                            ? 'var(--surface-2)'
                            : 'transparent',
                        cursor: 'pointer',
                      }}
                    >
                      <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                        <strong>{lang === 'hi' ? `भाव ${row.house}` : `H${row.house}`}</strong>{' '}
                        <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                          {lang === 'hi'
                            ? formatHouseShort(row.house, 'hi').replace(/^भाव \d+\s*/, '')
                            : row.label_short.replace(/^H\d+\s*/, '')}
                        </span>
                      </td>

                      <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                        <div>{formatRashi(titleCase(row.rashi_name), lang)}</div>
                        <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                          {formatGraha(titleCase(row.lord), lang)} ({lang === 'hi' ? `भा${row.lord_house}` : `H${row.lord_house}`} ·{' '}
                          <span style={{ color: grahaStrengthColor(row.lord, row.lord_shadbala_pct), fontWeight: 700 }}>
                            {row.lord_shadbala_pct}%
                          </span>
                          )
                        </div>
                      </td>

                      <td style={{ padding: '7px 8px' }}>
                        {row.d1_occupants.length > 0 ? row.d1_occupants.map((o) => formatGraha(titleCase(o), lang)).join(', ') : '—'}
                        {row.chalit_occupants.join(',') !== row.d1_occupants.join(',') && (
                          <div style={{ fontSize: '10.5px', color: 'var(--accent)' }}>
                            {lang === 'hi' ? 'चलित:' : 'Chalit:'}{' '}
                            {row.chalit_occupants.map((o) => formatGraha(titleCase(o), lang)).join(', ') || (lang === 'hi' ? 'रिक्त' : 'Empty')}
                          </div>
                        )}
                      </td>

                      <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }} className="tabular-nums">
                        <strong>#{row.bhava_rank}</strong> · {row.bhava_rel_pct}%
                      </td>

                      <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }} className="tabular-nums">
                        <span
                          className="badge"
                          style={{
                            color: row.sav_bindus >= 30 ? 'var(--success)' : row.sav_bindus < 25 ? 'var(--danger)' : 'var(--text)',
                          }}
                        >
                          {row.sav_bindus}v
                        </span>
                      </td>

                      <td style={{ padding: '7px 8px', whiteSpace: 'nowrap' }}>
                        {row.double_transit.active ? (
                          <span className="badge" style={{ color: 'var(--success)', background: 'var(--success-bg)', fontSize: '10.5px' }}>
                            {lang === 'hi' ? 'गुरु+शनि सक्रिय' : 'Ju+Sa Active'}
                          </span>
                        ) : (
                          <span style={{ color: 'var(--text-muted)' }}>—</span>
                        )}
                      </td>

                      <td style={{ padding: '7px 8px' }}>
                        <div style={{ fontSize: '11px' }}>
                          G: {row.graha_drishti.map((d) => PLANET_SHORT[d.planet] || d.planet).join(', ') || '—'}
                        </div>
                        <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                          Rashi: {row.rashi_drishti.map((d) => PLANET_SHORT[d.planet] || d.planet).join(', ') || '—'}
                        </div>
                      </td>

                      <td style={{ padding: '7px 8px' }}>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '3px' }}>
                          {row.arudhas.map((a) => (
                            <span key={a} className="badge" style={{ fontSize: '10px', padding: '1px 4px' }}>
                              {a}
                            </span>
                          ))}
                          {row.special_lagnas.map((sl) => (
                            <span key={sl} className="badge" style={{ fontSize: '10px', padding: '1px 4px', color: 'var(--accent)' }}>
                              {sl}
                            </span>
                          ))}
                          {row.arudhas.length === 0 && row.special_lagnas.length === 0 && '—'}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div
            data-testid="chart-b-symbols-legend"
            style={{ display: 'flex', justifyContent: 'center', gap: '8px', fontSize: '10.5px', color: 'var(--text-muted)', flexWrap: 'wrap' }}
          >
            {lang === 'hi'
              ? '↑ उच्च · ↓ नीच · (व) वक्री · (अ) अस्त · (V) वर्गोत्तम'
              : '↑ Exalt · ↓ Debil · (R) Retro · (C) Combust · (V) Vargottama'}
          </div>
        </div>
      </section>
        </div>
      </div>

      {/* Unified Analysis Location Modal */}
      {isLocationModalOpen && (
        <div
          data-testid="workbench-location-modal"
          role="dialog"
          aria-modal="true"
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15, 23, 42, 0.55)',
            zIndex: 95,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '16px',
          }}
          onClick={() => setIsLocationModalOpen(false)}
        >
          <div
            style={{
              width: 'min(480px, 95vw)',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              padding: '16px',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <MapPin size={16} color="var(--accent)" />
                <strong style={{ fontSize: '14px' }}>{lang === 'hi' ? 'विश्लेषण स्थान चुनें' : 'Select Analysis Location'}</strong>
              </div>
              <button
                type="button"
                aria-label="Close location modal"
                className="icon-btn"
                onClick={() => setIsLocationModalOpen(false)}
              >
                <X size={16} />
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '12px' }}>
              <div style={{ position: 'relative', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <span style={{ fontWeight: 600 }}>{lang === 'hi' ? 'शहर / स्थान खोजें' : 'Search City / Location'}</span>
                <input
                  type="text"
                  data-testid="modal-location-city-search"
                  placeholder="Type city name (e.g., Mumbai, New York)..."
                  value={transitPlaceQuery}
                  onChange={(e) => setTransitPlaceQuery(e.target.value)}
                  style={{
                    padding: '6px 8px',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border)',
                    background: 'var(--surface-2)',
                    color: 'var(--text)',
                  }}
                />
                {transitPlaceResults.length > 0 && (
                  <div
                    style={{
                      position: 'absolute',
                      top: '100%',
                      left: 0,
                      right: 0,
                      zIndex: 100,
                      background: 'var(--surface)',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-sm)',
                      maxHeight: '160px',
                      overflowY: 'auto',
                      marginTop: '2px',
                    }}
                  >
                    {transitPlaceResults.map((pl, idx) => {
                      const pLat = pl.latitude ?? pl.lat ?? 0;
                      const pLon = pl.longitude ?? pl.lon ?? 0;
                      return (
                        <button
                          key={`${pl.name}-${idx}`}
                          type="button"
                          data-testid={`location-option-${idx}`}
                          onMouseDown={(e) => {
                            e.preventDefault();
                            skipTransitPlaceSearchRef.current = true;
                            setTransitLat(String(pLat));
                            setTransitLon(String(pLon));
                            if (pl.timezone) setTransitTz(pl.timezone);
                            setTransitCityLabel(pl.name);
                            setTransitPlaceQuery(pl.display_name || pl.name);
                            setTransitPlaceResults([]);
                          }}
                          style={{
                            width: '100%',
                            justifyContent: 'flex-start',
                            textAlign: 'left',
                            padding: '6px 8px',
                            border: 'none',
                            borderBottom: '1px solid var(--border)',
                            borderRadius: 0,
                            fontSize: '11.5px',
                          }}
                        >
                          {pl.display_name || `${pl.name}${pl.country_code ? `, ${pl.country_code}` : ''}`} ({pLat.toFixed(2)}, {pLon.toFixed(2)})
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: '8px' }}>
                <label style={{ display: 'flex', flexDirection: 'column', gap: '3px', minWidth: 0 }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>{lang === 'hi' ? 'अक्षांश' : 'Latitude'}</span>
                  <input
                    type="number"
                    step="0.01"
                    placeholder={kundali.lat !== undefined ? String(kundali.lat) : 'Birth Lat'}
                    value={transitLat}
                    onChange={(e) => setTransitLat(e.target.value)}
                    style={{ width: '100%', minWidth: 0, boxSizing: 'border-box', padding: '5px 7px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', background: 'var(--surface-2)', color: 'var(--text)' }}
                  />
                </label>
                <label style={{ display: 'flex', flexDirection: 'column', gap: '3px', minWidth: 0 }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>{lang === 'hi' ? 'देशांतर' : 'Longitude'}</span>
                  <input
                    type="number"
                    step="0.01"
                    placeholder={kundali.lon !== undefined ? String(kundali.lon) : 'Birth Lon'}
                    value={transitLon}
                    onChange={(e) => setTransitLon(e.target.value)}
                    style={{ width: '100%', minWidth: 0, boxSizing: 'border-box', padding: '5px 7px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', background: 'var(--surface-2)', color: 'var(--text)' }}
                  />
                </label>
                <label style={{ display: 'flex', flexDirection: 'column', gap: '3px', minWidth: 0 }}>
                  <span style={{ color: 'var(--text-muted)', fontSize: '11px' }}>{lang === 'hi' ? 'समय क्षेत्र' : 'Timezone'}</span>
                  <input
                    type="text"
                    value={transitTz}
                    onChange={(e) => setTransitTz(e.target.value)}
                    style={{ width: '100%', minWidth: 0, boxSizing: 'border-box', padding: '5px 7px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)', background: 'var(--surface-2)', color: 'var(--text)' }}
                  />
                </label>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
              <button
                type="button"
                className="secondary-btn"
                data-testid="btn-reset-birth-location"
                onClick={() => {
                  setTransitLat('');
                  setTransitLon('');
                  setTransitTz(defaultTz);
                  setTransitCityLabel(defaultCityLabel);
                  setTransitPlaceQuery('');
                  setTransitPlaceResults([]);
                  setIsLocationModalOpen(false);
                  const isoDt = targetDatetimeInput ? new Date(targetDatetimeInput).toISOString() : undefined;
                  fetchWorkbench(isoDt);
                }}
              >
                {lang === 'hi' ? 'जन्म स्थान पर रीसेट' : 'Reset to Birth Location'}
              </button>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => setIsLocationModalOpen(false)}
                >
                  {lang === 'hi' ? 'रद्द करें' : 'Cancel'}
                </button>
                <button
                  type="button"
                  className="primary"
                  data-testid="btn-apply-location-modal"
                  onClick={() => {
                    const isoDt = targetDatetimeInput ? new Date(targetDatetimeInput).toISOString() : undefined;
                    setIsLocationModalOpen(false);
                    fetchWorkbench(
                      isoDt,
                      transitLat && transitLon ? { lat: transitLat, lon: transitLon, tz: transitTz } : undefined,
                    );
                  }}
                >
                  {lang === 'hi' ? 'स्थान लागू करें' : 'Apply Location'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Dasha Insights Modal (triggered from Active Timing & Varshaphal Strip) */}
      {dashaModalSystem && modalInsights && (
        <div
          data-testid="workbench-dasha-modal"
          role="dialog"
          aria-modal="true"
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15, 23, 42, 0.55)',
            zIndex: 90,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '16px',
          }}
          onClick={() => setDashaModalSystem(null)}
        >
          <div
            style={{
              width: 'min(980px, 96vw)',
              height: 'min(82vh, 720px)',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden',
              padding: '14px',
              gap: '10px',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexShrink: 0 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ShieldAlert size={16} color="var(--accent)" />
                <strong style={{ fontSize: '15px' }}>
                  {lang === 'hi'
                    ? `${dashaModalSystem === 'vimshottari' ? 'विंशोत्तरी' : dashaModalSystem === 'chara' ? 'चर' : 'योगिनी'} दशा फल एवं सावधानियाँ`
                    : `${titleCase(dashaModalSystem)} Dasha Fruits & Caution Warnings`}
                </strong>
              </div>
              <button
                type="button"
                aria-label="Close modal"
                className="icon-btn"
                onClick={() => setDashaModalSystem(null)}
              >
                <X size={16} />
              </button>
            </div>
            <div style={{ flex: '1 1 0', minHeight: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
              <DashaInsightsView insights={modalInsights} fillHeight />
            </div>
          </div>
        </div>
      )}

      {/* Gochar & Varshaphal Score Audit Modals */}
      {scoreAuditModal && (() => {
        const isGochar = scoreAuditModal === 'gochar';
        const pillar = isGochar
          ? activeVerdict.timing_breakdown.gochar_transit_bav
          : activeVerdict.timing_breakdown.varshaphal_alignment;
        const items = pillar?.audit_items || [];
        const loc = payload.timing_strip.transit_location;
        return (
          <div
            data-testid={isGochar ? 'workbench-gochar-modal' : 'workbench-varshaphal-modal'}
            role="dialog"
            aria-modal="true"
            style={{
              position: 'fixed',
              inset: 0,
              background: 'rgba(15, 23, 42, 0.55)',
              zIndex: 90,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '16px',
            }}
            onClick={() => setScoreAuditModal(null)}
          >
            <div
              style={{
                width: 'min(680px, 96vw)',
                maxHeight: '82vh',
                background: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                display: 'flex',
                flexDirection: 'column',
                overflow: 'hidden',
                padding: '16px',
                gap: '12px',
              }}
              onClick={(e) => e.stopPropagation()}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Activity size={16} color="var(--accent)" />
                  <strong style={{ fontSize: '15px' }}>
                    {isGochar
                      ? (lang === 'hi' ? 'गोचर एवं BAV अंक विवरण' : 'Gochar & Transit BAV Score Audit')
                      : (lang === 'hi'
                          ? `वर्षफल (${payload.timing_strip.varshaphal.target_year}) अंक विवरण`
                          : `Varshaphal (${payload.timing_strip.varshaphal.target_year}) Score Audit`)}
                  </strong>
                  {pillar && (
                    <span
                      className="badge tabular-nums"
                      style={{
                        fontSize: '12px',
                        fontWeight: 700,
                        padding: '2px 8px',
                        color: scoreColor(pillar.sub_score),
                        background: scoreBg(pillar.sub_score),
                      }}
                    >
                      {pillar.points} / {pillar.weight} pts
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  aria-label="Close modal"
                  className="icon-btn"
                  onClick={() => setScoreAuditModal(null)}
                >
                  <X size={16} />
                </button>
              </div>

              <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', background: 'var(--surface-2)', padding: '8px 10px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                {isGochar ? (
                  <span>
                    <strong>Transit Timestamp:</strong>{' '}
                    {new Date(payload.target_datetime).toLocaleString('en-IN', {
                      timeZone: loc?.tz || defaultTz,
                      year: 'numeric',
                      month: '2-digit',
                      day: '2-digit',
                      hour: '2-digit',
                      minute: '2-digit',
                      hour12: false,
                      timeZoneName: 'short',
                    })}
                    {loc ? ` · ${loc.tz} (${Number(loc.lat).toFixed(2)}°, ${Number(loc.lon).toFixed(2)}°)` : ''}
                  </span>
                ) : (
                  <span>
                    <strong>Varsha Lagna:</strong> {payload.timing_strip.varshaphal.varsha_lagna_name} ·{' '}
                    <strong>Muntha:</strong> {payload.timing_strip.varshaphal.muntha_name} (H{payload.timing_strip.varshaphal.muntha_house}) ·{' '}
                    <strong>Varsheshwara:</strong> {titleCase(payload.timing_strip.varshaphal.varsheshwara)}
                    {payload.timing_strip.varshaphal.active_mudda_lord
                      ? ` · Mudda: ${titleCase(payload.timing_strip.varshaphal.active_mudda_lord)}`
                      : ''}
                  </span>
                )}
              </div>

              <div className="workbench-scroll" style={{ overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border)', textAlign: 'left', color: 'var(--text-muted)', fontSize: '11px' }}>
                      <th style={{ padding: '6px 8px' }}>Factor</th>
                      <th style={{ padding: '6px 8px' }}>Astrological Condition</th>
                      <th style={{ padding: '6px 8px', textAlign: 'right' }}>Points</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((item, idx) => (
                      <tr key={idx} style={{ borderBottom: '1px solid var(--border)' }}>
                        <td style={{ padding: '7px 8px', fontWeight: 600 }}>{item.label}</td>
                        <td style={{ padding: '7px 8px', color: 'var(--text-muted)' }}>{item.detail}</td>
                        <td
                          className="tabular-nums"
                          style={{
                            padding: '7px 8px',
                            textAlign: 'right',
                            fontWeight: 700,
                            color: item.delta > 0 ? 'var(--success)' : item.delta < 0 ? 'var(--danger)' : 'var(--text-muted)',
                            whiteSpace: 'nowrap',
                          }}
                        >
                          {idx === 0 ? `${item.delta.toFixed(2)}` : `${item.delta > 0 ? '+' : ''}${item.delta.toFixed(2)}`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        );
      })()}
      {/* Alert Detail Modal (Favorable Fruits / Caution Alerts) */}
      {selectedAlertModal && (
        <div
          className="responsive-sheet-backdrop"
          data-testid="alert-detail-modal-backdrop"
          onClick={() => setSelectedAlertModal(null)}
        >
          <div
            className="responsive-sheet-panel"
            data-testid="alert-detail-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
              <strong
                style={{
                  fontSize: '14px',
                  color: selectedAlertModal.kind === 'favorable' ? 'var(--success)' : 'var(--danger)',
                }}
              >
                {selectedAlertModal.title}
              </strong>
              <button
                type="button"
                className="icon-btn touch-target"
                aria-label="Close alert details"
                onClick={() => setSelectedAlertModal(null)}
                style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}
              >
                <X size={16} />
              </button>
            </div>
            <p style={{ margin: 0, fontSize: '13px', lineHeight: 1.5, color: 'var(--text)' }}>
              {selectedAlertModal.text}
            </p>
            {selectedAlertModal.citation && (
              <div style={{ marginTop: '10px', fontSize: '11px', color: 'var(--text-muted)' }}>
                Source: {selectedAlertModal.citation}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
