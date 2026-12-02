import React, { useState, useEffect, useMemo } from 'react';
import { API_BASE, fetchChart } from '../services/api';
import { formatDateTimeDDMMYYYY } from '../utils/timezone';
import type { AstroState } from '../types/astro';
import { NorthIndianChart } from './NorthIndianChart';
import { SouthIndianChart } from './SouthIndianChart';
import { AshtakavargaChart } from './AshtakavargaChart';
import {
  Users,
  Compass,
  Eye,
  Info,
  RefreshCw,
  ArrowLeftRight,
  Columns,
  Copy,
  Download,
  Check,
  Search,
  Calendar,
  Grid,
  Award,
  FileText,
} from 'lucide-react';

export interface KundaliItem {
  id: string;
  name: string;
  local_datetime: string;
  timezone: string;
  lat: number;
  lon: number;
  place_name?: string;
  ayanamsa_id?: string;
  node_calc?: string;
  [key: string]: any;
}

interface Props {
  activeKundali: KundaliItem;
  allKundalis: KundaliItem[];
  lang: 'en' | 'hi';
  chartStyle?: 'north' | 'south';
}

interface ChartSummaryItem {
  label: string;
  lagna_rashi: number;
  lagna_rashi_name: string;
  lagna_rashi_name_hi: string;
  lagna_degree: number;
  lagna_deg_dms: string;
  lagna_lon: number;
  moon_rashi: number;
  moon_rashi_name: string;
  moon_rashi_name_hi: string;
  moon_degree: number;
  moon_deg_dms: string;
  moon_lon: number;
  moon_nakshatra?: string;
  moon_pada?: number;
  moon_house_from_lagna?: number;
  picker_context?: string;
}

interface MutualHousePlacementItem {
  planet: string;
  planet_hi: string;
  chart_a_rashi: number;
  chart_a_rashi_name: string;
  chart_a_deg_dms: string;
  chart_a_lon: number;
  chart_b_rashi: number;
  chart_b_rashi_name: string;
  chart_b_deg_dms: string;
  chart_b_lon: number;
  house_a_own: number;
  house_b_own: number;
  house_b_from_a_lagna: number;
  house_b_from_a_moon: number;
  house_b_from_a_planet: number;
  house_a_from_b_lagna: number;
  house_a_from_b_moon: number;
  house_a_from_b_planet: number;
  mutual_relationship: string;
  mutual_relationship_hi: string;
  classical_category: string;
  angular_separation_deg: number;
}

interface InterChartAspectItem {
  source_chart: string;
  aspecting_graha: string;
  aspecting_graha_hi: string;
  aspecting_rashi: number;
  aspecting_deg_dms: string;
  target_chart: string;
  target_type: string;
  target_name: string;
  target_name_hi: string;
  target_rashi: number;
  target_deg_dms: string;
  house_offset: number;
  aspect_rule: string;
  angular_separation_deg: number;
  degree_aspect?: string;
  orb_deg: number;
  source_citation: string;
}

export interface CompareDashaLevel {
  level: string;
  lord: string;
  lord_hi?: string;
  start_utc: string;
  end_utc: string;
  start_local: string;
  end_local: string;
  offset: string;
}

export interface CompareNextMD {
  lord: string;
  lord_hi?: string;
  start_utc: string;
  end_utc: string;
  start_local: string;
  end_local: string;
  offset: string;
}

export interface ChartDashaInfo {
  as_of_local: string;
  offset: string;
  lineage_str: string;
  levels: CompareDashaLevel[];
  next_mds: CompareNextMD[];
}

export interface CompareDashaInfo {
  as_of_utc: string;
  chart_a: ChartDashaInfo;
  chart_b: ChartDashaInfo;
}

export interface CompareAVHouseRow {
  house: number;
  sign_a: number;
  sign_a_name: string;
  bindus_a: number;
  sign_b: number;
  sign_b_name: string;
  bindus_b: number;
  diff: number;
  diff_str: string;
}

export interface CompareAVItem {
  item: string;
  item_label: string;
  item_label_hi: string;
  chart_a_bindus_by_sign: number[];
  chart_a_bindus_by_house: number[];
  chart_a_total: number;
  chart_b_bindus_by_sign: number[];
  chart_b_bindus_by_house: number[];
  chart_b_total: number;
  house_rows: CompareAVHouseRow[];
  total_diff: number;
  total_diff_str: string;
}

export interface CompareAshtakavargaInfo {
  chart_a_lagna_rashi: number;
  chart_b_lagna_rashi: number;
  items: Record<string, CompareAVItem>;
}

export interface ComparePlanetStrength {
  planet: string;
  planet_label: string;
  planet_label_hi: string;
  val_a_rupas: number;
  val_a_virupas: number;
  val_a_req_rupas: number;
  val_a_ratio: number;
  val_a_pct?: number;
  val_a_rank: number;
  val_b_rupas: number;
  val_b_virupas: number;
  val_b_req_rupas: number;
  val_b_ratio: number;
  val_b_pct?: number;
  val_b_rank: number;
  diff_rupas: number;
  diff_virupas: number;
}

export interface CompareBhavaStrength {
  house: number;
  house_label: string;
  house_label_hi: string;
  ruler_a: string;
  val_a_rupas: number;
  val_a_virupas: number;
  val_a_rank: number;
  ruler_b: string;
  val_b_rupas: number;
  val_b_virupas: number;
  val_b_rank: number;
  diff_rupas: number;
  diff_virupas: number;
}

export interface CompareStrengthInfo {
  planets: ComparePlanetStrength[];
  bhavas: CompareBhavaStrength[];
  disclaimer: string;
}

interface ChartCompareResult {
  chart_a_summary: ChartSummaryItem;
  chart_b_summary: ChartSummaryItem;
  planet_mutual_placements: MutualHousePlacementItem[];
  inter_chart_aspects: InterChartAspectItem[];
  chart_facts: string[];
  info_panel: { [key: string]: string };
  dasha_comparison?: CompareDashaInfo;
  ashtakavarga_comparison?: CompareAshtakavargaInfo;
  strength_comparison?: CompareStrengthInfo;
  markdown_full?: string;
  markdown_share?: string;
  markdown_reading?: string;
  markdown_reading_share?: string;
}

const NAKSHATRAS_EN = [
  'Ashwini', 'Bharani', 'Krittika', 'Rohini', 'Mrigashira', 'Ardra',
  'Punarvasu', 'Pushya', 'Ashlesha', 'Magha', 'Purva Phalguni', 'Uttara Phalguni',
  'Hasta', 'Chitra', 'Swati', 'Vishakha', 'Anuradha', 'Jyeshtha',
  'Mula', 'Purva Ashadha', 'Uttara Ashadha', 'Shravana', 'Dhanishta', 'Shatabhisha',
  'Purva Bhadrapada', 'Uttara Bhadrapada', 'Revati'
];

const NAKSHATRAS_HI = [
  'अश्विनी', 'भरणी', 'कृत्तिका', 'रोहिणी', 'मृगशिरा', 'आर्द्रा',
  'पुनर्वसु', 'पुष्य', 'अश्लेषा', 'मघा', 'पूर्वा फाल्गुनी', 'उत्तरा फाल्गुनी',
  'हस्त', 'चित्रा', 'स्वाती', 'विशाखा', 'अनुराधा', 'ज्येष्ठा',
  'मूल', 'पूर्वाषाढ़ा', 'उत्तराषाढ़ा', 'श्रवण', 'धनिष्ठा', 'शतभिषा',
  'पूर्वा भाद्रपद', 'उत्तरा भाद्रपद', 'रेवती'
];

const VARGA_OPTIONS = [
  { code: 'D1', label: 'D1 (Rashi)' },
  { code: 'D2', label: 'D2 (Hora)' },
  { code: 'D3', label: 'D3 (Drekkana)' },
  { code: 'D4', label: 'D4 (Chaturthamsha)' },
  { code: 'D7', label: 'D7 (Saptamamsha)' },
  { code: 'D9', label: 'D9 (Navamsha)' },
  { code: 'D10', label: 'D10 (Dashamamsha)' },
  { code: 'D12', label: 'D12 (Dwadashamsha)' },
  { code: 'D16', label: 'D16 (Shodashamsha)' },
  { code: 'D20', label: 'D20 (Vimshamsha)' },
  { code: 'D24', label: 'D24 (Chaturvimshamsha)' },
  { code: 'D27', label: 'D27 (Saptavimshamsha)' },
  { code: 'D30', label: 'D30 (Trimshamsha)' },
  { code: 'D40', label: 'D40 (Khavedamsha)' },
  { code: 'D45', label: 'D45 (Akshavedamsha)' },
  { code: 'D60', label: 'D60 (Shashtiamsha)' },
];

const COMPARE_EXPORT_GROUPS = [
  { id: 'placements', labelEn: 'Placements & Houses', labelHi: 'ग्रह व भाव स्थिति' },
  { id: 'aspects', labelEn: 'Aspects & Drishti', labelHi: 'दृष्टि व संबंध' },
  { id: 'dashas', labelEn: 'Dashas & Timelines', labelHi: 'दशा व समय' },
  { id: 'vargas', labelEn: '16 Vargas', labelHi: '१६ वर्ग कुण्डली' },
  { id: 'ashtakavarga', labelEn: 'Ashtakavarga (SAV/BAV)', labelHi: 'अष्टकवर्ग' },
  { id: 'strength', labelEn: 'Strength (Shadbala/Bhava)', labelHi: 'बल (षड्बल/भावबल)' },
  { id: 'yogas', labelEn: 'Yogas & Doshas', labelHi: 'योग व दोष' },
  { id: 'panchanga', labelEn: 'Panchanga & Lagnas', labelHi: 'पञ्चाङ्ग व विशेष लग्न' },
  { id: 'transits', labelEn: 'Transits & Sade Sati', labelHi: 'गोचर व साढ़ेसाती' },
  { id: 'varshaphal', labelEn: 'Varshaphal', labelHi: 'वर्षफल' },
  { id: 'sarvatobhadra', labelEn: 'Sarvatobhadra & Kota', labelHi: 'सर्वतोभद्र व कोटा' },
];

export const CompareTab: React.FC<Props> = ({ activeKundali, allKundalis, lang, chartStyle = 'north' }) => {
  // 1. Initial State from URL or activeKundali
  const [chartAId, setChartAId] = useState<string>(() => {
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      const a = url.searchParams.get('kundali_a');
      if (a && allKundalis.some((k) => k.id === a)) return a;
    }
    return activeKundali.id;
  });

  const [chartBId, setChartBId] = useState<string>(() => {
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      const b = url.searchParams.get('kundali_b');
      if (b && allKundalis.some((k) => k.id === b)) return b;
    }
    const other = allKundalis.find((k) => k.id !== activeKundali.id);
    return other ? other.id : '';
  });

  // Six Clean Views: "charts" | "placements" | "aspects" | "dashas" | "ashtakavarga" | "strength"
  const [activeView, setActiveView] = useState<'charts' | 'placements' | 'aspects' | 'dashas' | 'ashtakavarga' | 'strength'>('charts');
  const [selectedVarga, setSelectedVarga] = useState<string>('D1');
  const [selectedAvKey, setSelectedAvKey] = useState<string>('sav');
  const [showAvDiffs, setShowAvDiffs] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [compareData, setCompareData] = useState<ChartCompareResult | null>(null);

  // States for native chart rendering
  const [stateA, setStateA] = useState<AstroState | null>(null);
  const [stateB, setStateB] = useState<AstroState | null>(null);
  const [vargasA, setVargasA] = useState<any | null>(null);
  const [vargasB, setVargasB] = useState<any | null>(null);

  // Hover highlighting state (bidirectional hover)
  const [hoveredPlanet, setHoveredPlanet] = useState<string | null>(null);
  const [hoveredHouse, setHoveredHouse] = useState<number | null>(null);

  // Filter & Search for Aspects view
  const [aspectSearch, setAspectSearch] = useState<string>('');
  const [aspectSourceFilter, setAspectSourceFilter] = useState<'all' | 'A' | 'B'>('all');

  // Mobile stacked tabs (when under 900px width)
  const [mobileTab, setMobileTab] = useState<'A' | 'B'>('A');

  // Markdown export profiles & SHARE state
  const [exportProfile, setExportProfile] = useState<'reading' | 'full' | 'custom'>('reading');
  const [customGroups, setCustomGroups] = useState<string[]>(['placements', 'aspects', 'dashas']);
  const [shareProfile, setShareProfile] = useState<boolean>(false);
  const [copiedMd, setCopiedMd] = useState<boolean>(false);
  const [downloadingPdf, setDownloadingPdf] = useState<boolean>(false);

  const filterCustomMarkdown = (fullMd: string, groups: string[]) => {
    const secs = fullMd.split('\n## ');
    const out = [secs[0]];
    for (let i = 1; i < secs.length; i++) {
      const s = secs[i];
      const t = s.split('\n')[0];
      if (t.startsWith('1. Chart Metadata')) {
        out.push(s);
        continue;
      }
      if (groups.includes('placements') && (t.includes('2. Side-by-Side Planet Positions') || t.includes('3. Mutual House Placements'))) {
        out.push(s);
        continue;
      }
      if (groups.includes('aspects') && t.includes('4. Inter-Chart Parashari Aspects')) {
        out.push(s);
        continue;
      }
      if (t.startsWith('5. Comparative Parameter Matrix')) {
        const lines = s.split('\n');
        const matrixLines = [lines[0]];
        let keepGrp = false;
        for (let j = 1; j < lines.length; j++) {
          const l = lines[j];
          if (l.startsWith('### ')) {
            const gn = l.replace('### ', '').toLowerCase();
            keepGrp = false;
            if (groups.includes('placements') && (gn.includes('planet positions') || gn.includes('houses'))) keepGrp = true;
            else if (groups.includes('aspects') && gn.includes('synastry')) keepGrp = true;
            else if (groups.includes('dashas') && gn.includes('dasha')) keepGrp = true;
            else if (groups.includes('vargas') && gn.includes('varga')) keepGrp = true;
            else if (groups.includes('ashtakavarga') && gn.includes('ashtakavarga')) keepGrp = true;
            else if (groups.includes('strength') && gn.includes('shadbala')) keepGrp = true;
            else if (groups.includes('yogas') && gn.includes('yoga')) keepGrp = true;
            else if (groups.includes('panchanga') && gn.includes('panchanga')) keepGrp = true;
            else if (groups.includes('transits') && gn.includes('transit')) keepGrp = true;
            else if (groups.includes('varshaphal') && gn.includes('varshaphal')) keepGrp = true;
            else if (groups.includes('sarvatobhadra') && (gn.includes('sarvatobhadra') || gn.includes('kota'))) keepGrp = true;

            if (keepGrp) {
              matrixLines.push(l);
              matrixLines.push('| Feature | Context | Chart A | Chart B | Difference |');
              matrixLines.push('|---|---|---|---|---|');
            }
            continue;
          }
          if (keepGrp && l.startsWith('| ') && !l.startsWith('| Feature') && !l.startsWith('|---')) {
            matrixLines.push(l);
          }
        }
        if (matrixLines.length > 1) {
          out.push(matrixLines.join('\n'));
        }
        continue;
      }
      let keepChartSec = false;
      if (groups.includes('placements') && (t.includes('2. Natal Planetary Positions') || t.includes('3. Bhavas') || t.includes('7. House Lordships'))) keepChartSec = true;
      else if (groups.includes('aspects') && (t.includes('5. Graha Drishti & Aspects') || t.includes('8. Aspects Received'))) keepChartSec = true;
      else if (groups.includes('dashas') && (t.includes('21. Natal Dasha Balances') || t.includes('22. Active Dasha Systems'))) keepChartSec = true;
      else if (groups.includes('vargas') && (t.includes('16. All 16 Divisional Charts') || t.includes('17. Varga-by-Planet Summary Matrix'))) keepChartSec = true;
      else if (groups.includes('ashtakavarga') && (t.includes('31. Sarvashtakavarga') || t.includes('32. Bhinna Ashtakavarga') || t.includes('33. Prastarashtakavarga') || t.includes('34. Trikona') || t.includes('35. Shodhya Pindas'))) keepChartSec = true;
      else if (groups.includes('strength') && t.includes('18. Planetary & House Strength')) keepChartSec = true;
      else if (groups.includes('yogas') && t.includes('19. Classical Yogas & Doshas')) keepChartSec = true;
      else if (groups.includes('panchanga') && (t.includes('1. Natal Ascendant') || t.includes('12. Jaimini Chara Karakas') || t.includes('13. Special Lagnas') || t.includes('14. Classical Upagrahas') || t.includes('15. Classical Arudha Padas') || t.includes('20. Avakhada Chakra') || t.includes('23. As-Of Vedic Panchanga'))) keepChartSec = true;
      else if (groups.includes('transits') && (t.includes('24. Transits') || t.includes('25. Sade Sati') || t.includes('26. Double Transit') || t.includes('27. Transit Planets'))) keepChartSec = true;
      else if (groups.includes('varshaphal') && t.includes('30. Varshaphal')) keepChartSec = true;
      else if (groups.includes('sarvatobhadra') && (t.includes('28. Sarvatobhadra Chakra') || t.includes('29. Kota Chakra'))) keepChartSec = true;

      if (keepChartSec) {
        out.push(s);
      }
    }
    return out.join('\n## ');
  };

  const getActiveMarkdown = () => {
    if (!compareData) return '';
    if (exportProfile === 'reading') {
      return shareProfile ? (compareData.markdown_reading_share || '') : (compareData.markdown_reading || '');
    }
    if (exportProfile === 'custom') {
      const base = shareProfile ? (compareData.markdown_share || '') : (compareData.markdown_full || '');
      return filterCustomMarkdown(base, customGroups);
    }
    return shareProfile ? (compareData.markdown_share || '') : (compareData.markdown_full || '');
  };

  const handleCopyMarkdown = async () => {
    const md = getActiveMarkdown();
    if (!md) return;
    try {
      await navigator.clipboard.writeText(md);
      setCopiedMd(true);
      setTimeout(() => setCopiedMd(false), 2000);
    } catch (err) {
      console.error('Failed to copy markdown to clipboard:', err);
    }
  };

  const handleDownloadMarkdown = () => {
    const md = getActiveMarkdown();
    if (!md) return;
    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const prefix = shareProfile ? 'compare_share' : 'compare_full';
    a.download = `${prefix}_${exportProfile}_${chartAId}_${chartBId}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleDownloadPdf = async () => {
    if (!chartAId || !chartBId) return;
    setDownloadingPdf(true);
    try {
      const params = new URLSearchParams({
        kundali_a: chartAId,
        kundali_b: chartBId,
        share: shareProfile ? 'true' : 'false',
        profile: exportProfile,
        varga: 'D1',
        lang,
      });
      if (exportProfile === 'custom' && customGroups.length > 0) {
        params.set('groups', customGroups.join(','));
      }
      const res = await fetch(`${API_BASE}/kundalis/compare/pdf?${params.toString()}`);
      if (!res.ok) throw new Error('Failed to generate PDF');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      const prefix = shareProfile ? 'compare_share' : 'compare_full';
      a.download = `${prefix}_${exportProfile}_${chartAId}_${chartBId}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      console.error('Failed to download PDF:', err);
      alert(err?.message || 'Error generating PDF');
    } finally {
      setDownloadingPdf(false);
    }
  };

  // Sync state if activeKundali changes and URL doesn't specify kundali_a
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      if (!url.searchParams.get('kundali_a')) {
        setChartAId(activeKundali.id);
      }
    }
  }, [activeKundali.id]);

  const updateUrlState = (idA: string, idB: string) => {
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      if (idA) url.searchParams.set('kundali_a', idA);
      if (idB) url.searchParams.set('kundali_b', idB);
      window.history.replaceState({}, '', url.toString());
    }
  };

  const handleSwapCharts = () => {
    const nextA = chartBId;
    const nextB = chartAId;
    setChartAId(nextA);
    setChartBId(nextB);
    updateUrlState(nextA, nextB);
  };

  const handleSelectChartA = (newId: string) => {
    setChartAId(newId);
    updateUrlState(newId, chartBId);
  };

  const handleSelectChartB = (newId: string) => {
    setChartBId(newId);
    updateUrlState(chartAId, newId);
  };

  // Fetch full comparative data from API
  const fetchComparison = async () => {
    if (!chartAId || !chartBId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(
        `${API_BASE}/kundalis/compare?kundali_a=${chartAId}&kundali_b=${chartBId}&rahu_ketu_drishti=false&orb=3.2`
      );
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || 'Failed to compare charts');
      }
      const data: ChartCompareResult = await res.json();
      setCompareData(data);
    } catch (err: any) {
      setError(err.message || 'Error calculating chart comparison');
    } finally {
      setLoading(false);
    }
  };

  const chartAObj = allKundalis.find((k) => k.id === chartAId);
  const chartBObj = allKundalis.find((k) => k.id === chartBId);

  useEffect(() => {
    fetchComparison();
  }, [chartAId, chartBId, chartAObj, chartBObj]);

  useEffect(() => {
    if (chartAObj) {
      fetchChart({
        datetime_str: chartAObj.local_datetime,
        latitude: chartAObj.lat,
        longitude: chartAObj.lon,
        timezone: chartAObj.timezone,
        ayanamsa_id: chartAObj.ayanamsa_id,
        node_calc: chartAObj.node_calc,
      })
        .then((r) => setStateA(r.state))
        .catch(() => {});

      fetch(`${API_BASE}/kundalis/${chartAObj.id}/vargas`)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => setVargasA(data?.charts || null))
        .catch(() => {});
    }
  }, [chartAId, chartAObj]);

  useEffect(() => {
    if (chartBObj) {
      fetchChart({
        datetime_str: chartBObj.local_datetime,
        latitude: chartBObj.lat,
        longitude: chartBObj.lon,
        timezone: chartBObj.timezone,
        ayanamsa_id: chartBObj.ayanamsa_id,
        node_calc: chartBObj.node_calc,
      })
        .then((r) => setStateB(r.state))
        .catch(() => {});

      fetch(`${API_BASE}/kundalis/${chartBObj.id}/vargas`)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => setVargasB(data?.charts || null))
        .catch(() => {});
    }
  }, [chartBId, chartBObj]);

  // Dynamic varga state for North/South wheel rendering
  const activeWheelStateA = useMemo<AstroState | null>(() => {
    if (!stateA) return null;
    if (selectedVarga === 'D1') return stateA;
    if (!vargasA || !vargasA[selectedVarga]) return stateA;
    const v = vargasA[selectedVarga];
    return {
      ...stateA,
      ascendant_rashi: v.ascendant_rashi,
      ascendant_degree: v.ascendant_deg_in_varga || 0,
      ascendant_deg_dms: v.ascendant_deg_dms || '—',
      grahas: Object.fromEntries(
        Object.entries(v.planets || {}).map(([p, pos]: [string, any]) => [
          p,
          {
            ...(stateA.grahas?.[p] || {}),
            planet: p,
            rashi: pos.rashi,
            degree: pos.deg_in_varga || 0,
            deg_dms: pos.deg_dms || '—',
            retrograde: stateA.grahas?.[p]?.retrograde || false,
            combust: stateA.grahas?.[p]?.combust || false,
          },
        ])
      ),
    } as AstroState;
  }, [selectedVarga, stateA, vargasA]);

  const activeWheelStateB = useMemo<AstroState | null>(() => {
    if (!stateB) return null;
    if (selectedVarga === 'D1') return stateB;
    if (!vargasB || !vargasB[selectedVarga]) return stateB;
    const v = vargasB[selectedVarga];
    return {
      ...stateB,
      ascendant_rashi: v.ascendant_rashi,
      ascendant_degree: v.ascendant_deg_in_varga || 0,
      ascendant_deg_dms: v.ascendant_deg_dms || '—',
      grahas: Object.fromEntries(
        Object.entries(v.planets || {}).map(([p, pos]: [string, any]) => [
          p,
          {
            ...(stateB.grahas?.[p] || {}),
            planet: p,
            rashi: pos.rashi,
            degree: pos.deg_in_varga || 0,
            deg_dms: pos.deg_dms || '—',
            retrograde: stateB.grahas?.[p]?.retrograde || false,
            combust: stateB.grahas?.[p]?.combust || false,
          },
        ])
      ),
    } as AstroState;
  }, [selectedVarga, stateB, vargasB]);

  // Helper for nakshatra display
  const getNakshatraName = (nakIdx: number) => {
    if (nakIdx < 1 || nakIdx > 27) return '—';
    return lang === 'hi' ? NAKSHATRAS_HI[nakIdx - 1] : NAKSHATRAS_EN[nakIdx - 1];
  };

  // Helper for dignity label
  const formatDignity = (d: string | undefined) => {
    if (!d || d === 'neutral') return lang === 'hi' ? 'सम' : 'Neutral';
    const c = d.toLowerCase();
    if (c === 'own' || c === 'own_sign') return lang === 'hi' ? 'स्वक्षेत्र' : 'Own';
    if (c === 'exalted') return lang === 'hi' ? 'उच्च ↑' : 'Exalted';
    if (c === 'debilitated') return lang === 'hi' ? 'नीच ↓' : 'Debilitated';
    if (c === 'moolatrikona') return lang === 'hi' ? 'मूलत्रिकोण' : 'Moolatrikona';
    if (c === 'great_friend') return lang === 'hi' ? 'अधिमित्र' : 'Great Friend';
    if (c === 'friend') return lang === 'hi' ? 'मित्र' : 'Friend';
    if (c === 'enemy') return lang === 'hi' ? 'शत्रु' : 'Enemy';
    if (c === 'great_enemy') return lang === 'hi' ? 'अधिशत्रु' : 'Great Enemy';
    return d.charAt(0).toUpperCase() + d.slice(1);
  };

  // Filtered aspects
  const filteredAspects = (compareData?.inter_chart_aspects || []).filter((asp) => {
    if (aspectSourceFilter === 'A' && asp.source_chart !== 'A') return false;
    if (aspectSourceFilter === 'B' && asp.source_chart !== 'B') return false;
    if (aspectSearch.trim()) {
      const q = aspectSearch.toLowerCase();
      const matchGraha = asp.aspecting_graha.toLowerCase().includes(q) || asp.target_name.toLowerCase().includes(q);
      const matchRule = asp.aspect_rule.toLowerCase().includes(q);
      if (!matchGraha && !matchRule) return false;
    }
    return true;
  });

  return (
    <div className="workbench-section-stack">
      {/* 1. Header & Controls Bar */}
      <div className="panel" style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '12px', borderBottom: '1px solid var(--border)', paddingBottom: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Users size={20} style={{ color: 'var(--accent)' }} />
            <div>
              <h3 style={{ fontSize: '15px', fontWeight: 600, color: 'var(--text)', margin: 0 }}>
                {lang === 'hi' ? 'कुण्डली तुलना (Descriptive Compare)' : 'Chart Comparison (Descriptive Synastry)'}
              </h3>
              <p style={{ fontSize: '11px', color: 'var(--text-muted)', margin: 0 }}>
                {lang === 'hi'
                  ? 'वस्तुपरक शास्त्रीय तुलना (शून्य अनुकूलता अंक, शून्य भविष्यवाणी)'
                  : 'Descriptive comparison; no compatibility score'}
              </p>
            </div>
          </div>

          {/* 6 Clean Views Switcher */}
          <div className="compare-view-switcher">
            <button
              type="button"
              className={`compare-view-btn ${activeView === 'charts' ? 'active' : ''}`}
              onClick={() => setActiveView('charts')}
            >
              <Columns size={13} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              {lang === 'hi' ? 'चक्र (Charts)' : 'Charts'}
            </button>
            <button
              type="button"
              className={`compare-view-btn ${activeView === 'placements' ? 'active' : ''}`}
              onClick={() => setActiveView('placements')}
            >
              <ArrowLeftRight size={13} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              {lang === 'hi' ? 'भाव स्थिति (Placements)' : 'Placements'}
            </button>
            <button
              type="button"
              className={`compare-view-btn ${activeView === 'aspects' ? 'active' : ''}`}
              onClick={() => setActiveView('aspects')}
            >
              <Eye size={13} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              {lang === 'hi' ? 'दृष्टि (Aspects)' : 'Aspects'}
            </button>
            <button
              type="button"
              className={`compare-view-btn ${activeView === 'dashas' ? 'active' : ''}`}
              onClick={() => setActiveView('dashas')}
            >
              <Compass size={13} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              {lang === 'hi' ? 'दशाएँ (Dashas)' : 'Dashas'}
            </button>
            <button
              type="button"
              className={`compare-view-btn ${activeView === 'ashtakavarga' ? 'active' : ''}`}
              onClick={() => setActiveView('ashtakavarga')}
            >
              <Grid size={13} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              {lang === 'hi' ? 'अष्टकवर्ग (Ashtakavarga)' : 'Ashtakavarga'}
            </button>
            <button
              type="button"
              className={`compare-view-btn ${activeView === 'strength' ? 'active' : ''}`}
              onClick={() => setActiveView('strength')}
            >
              <Award size={13} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              {lang === 'hi' ? 'षड्बल (Strength)' : 'Strength'}
            </button>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              type="button"
              onClick={handleSwapCharts}
              style={{
                fontSize: '12px',
                padding: '4px 10px',
                background: 'var(--surface-2)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
              }}
              title="Swap Chart A and Chart B"
            >
              <ArrowLeftRight size={13} style={{ color: 'var(--accent)' }} />
              <span>{lang === 'hi' ? 'क ↔ ख बदलें' : 'Swap A ↔ B'}</span>
            </button>

            <button
              type="button"
              onClick={fetchComparison}
              disabled={loading}
              className="primary"
              style={{ fontSize: '12px', padding: '4px 10px' }}
            >
              <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
              <span>{lang === 'hi' ? 'पुनर्गणना' : 'Refresh'}</span>
            </button>
          </div>
        </div>

        {/* 2. Styled Pickers with Clean Spacing (Date/Place/Lagna never run together) */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px' }}>
          {/* Chart A Picker Card */}
          <div className="compare-picker-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border)', paddingBottom: '6px' }}>
              <span style={{ fontWeight: 600, fontSize: '12px', color: 'var(--text)' }}>
                {lang === 'hi' ? 'कुण्डली क (Chart A - सन्दर्भ):' : 'Chart A (Reference Base):'}
              </span>
              {compareData?.chart_a_summary?.picker_context && (
                <span className="badge" style={{ background: 'var(--surface-2)', borderColor: 'var(--accent)', color: 'var(--accent)' }}>
                  {compareData.chart_a_summary.picker_context}
                </span>
              )}
            </div>

            <select
              value={chartAId}
              onChange={(e) => handleSelectChartA(e.target.value)}
              style={{ width: '100%', padding: '6px 8px', fontSize: '12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}
            >
              {allKundalis.map((k) => (
                <option key={k.id} value={k.id}>
                  {k.name} ({k.place_name || k.timezone})
                </option>
              ))}
            </select>

            {chartAObj && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '5px', marginTop: '4px' }}>
                <div className="picker-field-item">
                  <span className="picker-field-label">{lang === 'hi' ? 'जन्म समय:' : 'Date & Time:'}</span>
                  <span className="picker-field-value">{formatDateTimeDDMMYYYY(chartAObj.local_datetime)} ({chartAObj.utc_offset_used || chartAObj.timezone})</span>
                </div>
                <div className="picker-field-item">
                  <span className="picker-field-label">{lang === 'hi' ? 'स्थान:' : 'Place:'}</span>
                  <span className="picker-field-value">{chartAObj.place_name || chartAObj.timezone} ({chartAObj.lat.toFixed(2)}°, {chartAObj.lon.toFixed(2)}°)</span>
                </div>
                {compareData?.chart_a_summary && (
                  <>
                    <div className="picker-field-item">
                      <span className="picker-field-label">{lang === 'hi' ? 'लग्न:' : 'Lagna:'}</span>
                      <span className="picker-field-value">{compareData.chart_a_summary.lagna_rashi_name} ({compareData.chart_a_summary.lagna_deg_dms})</span>
                    </div>
                    <div className="picker-field-item">
                      <span className="picker-field-label">{lang === 'hi' ? 'चन्द्रमा:' : 'Moon:'}</span>
                      <span className="picker-field-value">
                        {compareData.chart_a_summary.moon_rashi_name} ({compareData.chart_a_summary.moon_deg_dms})
                        {compareData.chart_a_summary.moon_nakshatra && ` • ${compareData.chart_a_summary.moon_nakshatra} (P${compareData.chart_a_summary.moon_pada})`}
                      </span>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>

          {/* Chart B Picker Card */}
          <div className="compare-picker-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border)', paddingBottom: '6px' }}>
              <span style={{ fontWeight: 600, fontSize: '12px', color: 'var(--text)' }}>
                {lang === 'hi' ? 'कुण्डली ख (Chart B - लक्ष्य):' : 'Chart B (Comparison Target):'}
              </span>
              {compareData?.chart_b_summary?.picker_context && (
                <span className="badge" style={{ background: 'var(--surface-2)', borderColor: 'var(--accent)', color: 'var(--accent)' }}>
                  {compareData.chart_b_summary.picker_context}
                </span>
              )}
            </div>

            <select
              value={chartBId}
              onChange={(e) => handleSelectChartB(e.target.value)}
              style={{ width: '100%', padding: '6px 8px', fontSize: '12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}
            >
              {allKundalis.map((k) => (
                <option key={k.id} value={k.id}>
                  {k.name} ({k.place_name || k.timezone})
                </option>
              ))}
            </select>

            {chartBObj && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '5px', marginTop: '4px' }}>
                <div className="picker-field-item">
                  <span className="picker-field-label">{lang === 'hi' ? 'जन्म समय:' : 'Date & Time:'}</span>
                  <span className="picker-field-value">{formatDateTimeDDMMYYYY(chartBObj.local_datetime)} ({chartBObj.utc_offset_used || chartBObj.timezone})</span>
                </div>
                <div className="picker-field-item">
                  <span className="picker-field-label">{lang === 'hi' ? 'स्थान:' : 'Place:'}</span>
                  <span className="picker-field-value">{chartBObj.place_name || chartBObj.timezone} ({chartBObj.lat.toFixed(2)}°, {chartBObj.lon.toFixed(2)}°)</span>
                </div>
                {compareData?.chart_b_summary && (
                  <>
                    <div className="picker-field-item">
                      <span className="picker-field-label">{lang === 'hi' ? 'लग्न:' : 'Lagna:'}</span>
                      <span className="picker-field-value">{compareData.chart_b_summary.lagna_rashi_name} ({compareData.chart_b_summary.lagna_deg_dms})</span>
                    </div>
                    <div className="picker-field-item">
                      <span className="picker-field-label">{lang === 'hi' ? 'चन्द्रमा:' : 'Moon:'}</span>
                      <span className="picker-field-value">
                        {compareData.chart_b_summary.moon_rashi_name} ({compareData.chart_b_summary.moon_deg_dms})
                        {compareData.chart_b_summary.moon_nakshatra && ` • ${compareData.chart_b_summary.moon_nakshatra} (P${compareData.chart_b_summary.moon_pada})`}
                      </span>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Markdown Export & Privacy Section */}
        {compareData && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', borderTop: '1px solid var(--border)', paddingTop: '12px' }}>
            {/* Profile Selection & SHARE toggle */}
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)' }}>
                  {lang === 'hi' ? 'निर्यात प्रोफ़ाइल:' : 'Export Profile:'}
                </span>

                <div style={{ display: 'inline-flex', background: 'var(--surface-2)', padding: '2px', borderRadius: '6px', border: '1px solid var(--border)' }}>
                  <button
                    type="button"
                    onClick={() => setExportProfile('reading')}
                    style={{
                      padding: '4px 10px',
                      fontSize: '11px',
                      fontWeight: exportProfile === 'reading' ? 600 : 400,
                      background: exportProfile === 'reading' ? 'var(--surface)' : 'transparent',
                      color: exportProfile === 'reading' ? 'var(--text)' : 'var(--text-muted)',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      boxShadow: exportProfile === 'reading' ? '0 1px 2px rgba(0,0,0,0.05)' : 'none'
                    }}
                  >
                    {lang === 'hi' ? 'रीडिंग (६०-८० हज़ार वर्ण)' : 'Reading (60-80k chars)'}
                  </button>

                  <button
                    type="button"
                    onClick={() => setExportProfile('full')}
                    style={{
                      padding: '4px 10px',
                      fontSize: '11px',
                      fontWeight: exportProfile === 'full' ? 600 : 400,
                      background: exportProfile === 'full' ? 'var(--surface)' : 'transparent',
                      color: exportProfile === 'full' ? 'var(--text)' : 'var(--text-muted)',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      boxShadow: exportProfile === 'full' ? '0 1px 2px rgba(0,0,0,0.05)' : 'none'
                    }}
                  >
                    {lang === 'hi' ? 'पूर्ण (~३०० हज़ार वर्ण)' : 'Full (~300k chars)'}
                  </button>

                  <button
                    type="button"
                    onClick={() => setExportProfile('custom')}
                    style={{
                      padding: '4px 10px',
                      fontSize: '11px',
                      fontWeight: exportProfile === 'custom' ? 600 : 400,
                      background: exportProfile === 'custom' ? 'var(--surface)' : 'transparent',
                      color: exportProfile === 'custom' ? 'var(--text)' : 'var(--text-muted)',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      boxShadow: exportProfile === 'custom' ? '0 1px 2px rgba(0,0,0,0.05)' : 'none'
                    }}
                  >
                    {lang === 'hi' ? 'कस्टम (समूह चुनें)' : 'Custom (pick groups)'}
                  </button>
                </div>

                <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', cursor: 'pointer', userSelect: 'none', marginLeft: '6px' }}>
                  <input
                    type="checkbox"
                    id="share-profile-toggle"
                    checked={shareProfile}
                    onChange={(e) => setShareProfile(e.target.checked)}
                    style={{ accentColor: 'var(--accent)' }}
                  />
                  <span style={{ fontWeight: 500, color: 'var(--text)' }}>
                    {lang === 'hi' ? 'शेयर प्रोफ़ाइल (नाम व स्थान गुप्त)' : 'SHARE profile (no names, rounded coords, no places)'}
                  </span>
                </label>
              </div>

              <div style={{ fontSize: '11px', color: 'var(--warning)', display: 'flex', alignItems: 'center', gap: '5px' }}>
                <span>⚠️</span>
                <span>
                  {lang === 'hi'
                    ? 'जन्म विवरण सम्मिलित है; क्लाउड टूल्स में तब तक पेस्ट न करें जब तक स्वीकार न हो।'
                    : 'Contains birth data; do not paste into cloud tools unless you accept that.'}
                </span>
              </div>
            </div>

            {/* Custom Groups Checklist (only when exportProfile === 'custom') */}
            {exportProfile === 'custom' && (
              <div style={{ padding: '8px 12px', background: 'var(--surface-2)', borderRadius: '6px', border: '1px solid var(--border)' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                  <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi' ? 'निर्यात हेतु समूह चुनें:' : 'Select groups for custom export:'}
                  </span>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      type="button"
                      onClick={() => setCustomGroups(COMPARE_EXPORT_GROUPS.map((g) => g.id))}
                      style={{ background: 'none', border: 'none', color: 'var(--accent)', fontSize: '11px', cursor: 'pointer', padding: 0 }}
                    >
                      {lang === 'hi' ? 'सभी चुनें' : 'Select all'}
                    </button>
                    <span style={{ color: 'var(--border)' }}>|</span>
                    <button
                      type="button"
                      onClick={() => setCustomGroups([])}
                      style={{ background: 'none', border: 'none', color: 'var(--accent)', fontSize: '11px', cursor: 'pointer', padding: 0 }}
                    >
                      {lang === 'hi' ? 'सभी हटाएं' : 'Clear all'}
                    </button>
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '6px' }}>
                  {COMPARE_EXPORT_GROUPS.map((grp) => {
                    const isChecked = customGroups.includes(grp.id);
                    return (
                      <label key={grp.id} style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', cursor: 'pointer', userSelect: 'none' }}>
                        <input
                          type="checkbox"
                          checked={isChecked}
                          onChange={(e) => {
                            if (e.target.checked) {
                              setCustomGroups([...customGroups, grp.id]);
                            } else {
                              setCustomGroups(customGroups.filter((g) => g !== grp.id));
                            }
                          }}
                          style={{ accentColor: 'var(--accent)' }}
                        />
                        <span style={{ color: isChecked ? 'var(--text)' : 'var(--text-muted)' }}>
                          {lang === 'hi' ? grp.labelHi : grp.labelEn}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Action Buttons & Size Preview */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  id="copy-markdown-btn"
                  onClick={handleCopyMarkdown}
                  className="primary"
                  style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', padding: '5px 12px' }}
                >
                  {copiedMd ? <Check size={14} /> : <Copy size={14} />}
                  {copiedMd
                    ? (lang === 'hi' ? 'कॉपी हो गया!' : 'Copied!')
                    : (lang === 'hi' ? 'मार्कडाउन कॉपी करें' : 'Copy as Markdown')}
                </button>

                <button
                  type="button"
                  id="download-markdown-btn"
                  onClick={handleDownloadMarkdown}
                  style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', padding: '5px 12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}
                >
                  <Download size={14} />
                  {lang === 'hi' ? '.md डाउनलोड करें' : 'Download .md'}
                </button>

                <button
                  type="button"
                  id="download-compare-pdf-btn"
                  onClick={handleDownloadPdf}
                  disabled={downloadingPdf}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontSize: '12px',
                    padding: '5px 12px',
                    background: 'var(--surface-2)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    cursor: downloadingPdf ? 'wait' : 'pointer',
                  }}
                  title={lang === 'hi' ? 'पीडीएफ डाउनलोड करें' : 'Download PDF'}
                >
                  <FileText size={14} />
                  {downloadingPdf
                    ? (lang === 'hi' ? 'पीडीएफ तैयार हो रहा है...' : 'Generating PDF...')
                    : (lang === 'hi' ? 'पीडीएफ डाउनलोड करें' : 'Download PDF')}
                </button>

                {getActiveMarkdown() && (
                  <span style={{ fontSize: '12px', color: 'var(--text)', fontWeight: 500, fontFamily: 'var(--font-mono)', background: 'var(--surface-2)', padding: '4px 8px', borderRadius: '4px', border: '1px solid var(--border)' }}>
                    {getActiveMarkdown().length.toLocaleString()} chars • ~{Math.ceil(getActiveMarkdown().length / 4).toLocaleString()} tokens ({(new Blob([getActiveMarkdown()]).size / 1024).toFixed(1)} KB)
                  </span>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {error && (
        <div style={{ padding: '12px', background: 'var(--surface)', border: '1px solid var(--danger)', color: 'var(--danger)', borderRadius: 'var(--radius-md)', fontSize: '12px' }}>
          {error}
        </div>
      )}

      {loading && !compareData && (
        <div style={{ padding: '48px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '13px' }}>
          {lang === 'hi' ? 'कुण्डली तुलना की गणना हो रही है...' : 'Calculating comparative astro positions across 12 groups...'}
        </div>
      )}

      {compareData && (
        <>
          {/* =========================================================================
              VIEW 1: CHARTS (Dual Wheels + Planet Tables with Varga Selector)
              ========================================================================= */}
          {activeView === 'charts' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* Controls: Varga Selector (follows global North/South toggle) */}
              <div className="toolbar-bar">
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi' ? 'वर्ग चक्र (Divisional Varga):' : 'Varga Division:'}
                  </span>
                  <select
                    value={selectedVarga}
                    onChange={(e) => setSelectedVarga(e.target.value)}
                    style={{ padding: '4px 8px', fontSize: '12px', background: 'var(--surface-2)' }}
                  >
                    {VARGA_OPTIONS.map((v) => (
                      <option key={v.code} value={v.code}>{v.label}</option>
                    ))}
                  </select>
                </div>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  {chartStyle === 'north'
                    ? (lang === 'hi' ? 'शैली: उत्तर भारतीय' : 'Style: North Indian')
                    : (lang === 'hi' ? 'शैली: दक्षिण भारतीय' : 'Style: South Indian')}
                </span>
              </div>

              {/* Responsive Narrow Screen A/B Switcher (<900px) */}
              <div className="compare-mobile-ab-tabs" style={{ display: 'none', gap: '8px', marginBottom: '8px' }}>
                <button
                  type="button"
                  className={mobileTab === 'A' ? 'primary' : ''}
                  onClick={() => setMobileTab('A')}
                  style={{ flex: 1, padding: '6px', fontSize: '12px' }}
                >
                  {compareData.chart_a_summary.label} (Chart A)
                </button>
                <button
                  type="button"
                  className={mobileTab === 'B' ? 'primary' : ''}
                  onClick={() => setMobileTab('B')}
                  style={{ flex: 1, padding: '6px', fontSize: '12px' }}
                >
                  {compareData.chart_b_summary.label} (Chart B)
                </button>
              </div>

              {/* Two Equal Columns Container (+-2px, stacks at 800px) */}
              <div className="compare-columns-container">
                {/* Column A (Left) */}
                <div id="compare-col-a" className="compare-column">
                  <div id="compare-card-header-a" className="compare-chart-card-header">
                    <div className="card-title-row">
                      <span className="card-badge">A</span>
                      <span id="compare-title-a" className="card-title">
                        {compareData.chart_a_summary.label} ({selectedVarga})
                      </span>
                    </div>
                    <div className="card-lagna-row">
                      <span id="compare-lagna-a" className="card-lagna-tag">
                        Lagna: {activeWheelStateA?.ascendant_rashi ? compareData.chart_a_summary.lagna_rashi_name : '—'}
                      </span>
                    </div>
                  </div>

                  {/* Wheel Element A (max-width 340px) */}
                  <div className="compare-chart-element">
                    {activeWheelStateA && (
                      <div style={{ width: '100%', maxWidth: '340px' }}>
                        {chartStyle === 'north' ? (
                          <NorthIndianChart state={activeWheelStateA} lang={lang} showDegrees compact id="wheel-a" />
                        ) : (
                          <SouthIndianChart state={activeWheelStateA} lang={lang} showDegrees compact id="wheel-a" />
                        )}
                      </div>
                    )}
                  </div>

                  {/* Planet Table Under Wheel A */}
                  <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', overflow: 'hidden' }}>
                    <table style={{ width: '100%', fontSize: '11px' }}>
                      <thead>
                        <tr>
                          <th>{lang === 'hi' ? 'ग्रह' : 'Graha'}</th>
                          <th>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                          <th>{lang === 'hi' ? 'अंश' : 'Degree'}</th>
                          <th>{lang === 'hi' ? 'नक्षत्र' : 'Nakshatra'}</th>
                          <th>{lang === 'hi' ? 'भाव (स्वयं)' : 'House (own chart)'}</th>
                          <th>{lang === 'hi' ? 'गरिमा' : 'Dignity'}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {compareData.planet_mutual_placements.map((p) => {
                          const pKey = p.planet.toLowerCase();
                          const vPlanet = vargasA?.[selectedVarga]?.planets?.[pKey];
                          const gState = stateA?.grahas?.[pKey];
                          const signName = selectedVarga === 'D1' ? p.chart_a_rashi_name : (vPlanet?.rashi_name || p.chart_a_rashi_name);
                          const degStr = selectedVarga === 'D1' ? p.chart_a_deg_dms : (vPlanet?.deg_dms || p.chart_a_deg_dms);
                          const ownH = selectedVarga === 'D1' ? p.house_a_own : (vPlanet?.house_from_lagna ?? p.house_a_own);
                          const nakStr = gState ? `${getNakshatraName(gState.nakshatra)} (P${gState.pada})` : '—';
                          const dignity = formatDignity(vPlanet?.dignity);

                          return (
                            <tr
                              key={p.planet}
                              onMouseEnter={() => setHoveredPlanet(p.planet)}
                              onMouseLeave={() => setHoveredPlanet(null)}
                              className={hoveredPlanet === p.planet ? 'compare-hover-active' : ''}
                              style={{ cursor: 'pointer' }}
                            >
                              <td style={{ fontWeight: 600 }}>
                                {lang === 'hi' ? p.planet_hi : p.planet.charAt(0).toUpperCase() + p.planet.slice(1).toLowerCase()}
                              </td>
                              <td>{signName}</td>
                              <td style={{ fontFamily: 'var(--font-mono)' }}>{degStr}</td>
                              <td>{nakStr}</td>
                              <td
                                onMouseEnter={(e) => { e.stopPropagation(); setHoveredHouse(ownH); }}
                                onMouseLeave={(e) => { e.stopPropagation(); setHoveredHouse(null); }}
                                className={hoveredHouse === ownH ? 'compare-hover-active' : ''}
                                style={{ fontWeight: 600 }}
                              >
                                H{ownH}
                              </td>
                              <td style={{ color: 'var(--text-muted)' }}>{dignity}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Column B (Right) */}
                <div id="compare-col-b" className="compare-column">
                  <div id="compare-card-header-b" className="compare-chart-card-header">
                    <div className="card-title-row">
                      <span className="card-badge">B</span>
                      <span id="compare-title-b" className="card-title">
                        {compareData.chart_b_summary.label} ({selectedVarga})
                      </span>
                    </div>
                    <div className="card-lagna-row">
                      <span id="compare-lagna-b" className="card-lagna-tag">
                        Lagna: {activeWheelStateB?.ascendant_rashi ? compareData.chart_b_summary.lagna_rashi_name : '—'}
                      </span>
                    </div>
                  </div>

                  {/* Wheel Element B (max-width 340px) */}
                  <div className="compare-chart-element">
                    {activeWheelStateB && (
                      <div style={{ width: '100%', maxWidth: '340px' }}>
                        {chartStyle === 'north' ? (
                          <NorthIndianChart state={activeWheelStateB} lang={lang} showDegrees compact id="wheel-b" />
                        ) : (
                          <SouthIndianChart state={activeWheelStateB} lang={lang} showDegrees compact id="wheel-b" />
                        )}
                      </div>
                    )}
                  </div>

                  {/* Planet Table Under Wheel B */}
                  <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', overflow: 'hidden' }}>
                    <table style={{ width: '100%', fontSize: '11px' }}>
                      <thead>
                        <tr>
                          <th>{lang === 'hi' ? 'ग्रह' : 'Graha'}</th>
                          <th>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                          <th>{lang === 'hi' ? 'अंश' : 'Degree'}</th>
                          <th>{lang === 'hi' ? 'नक्षत्र' : 'Nakshatra'}</th>
                          <th>{lang === 'hi' ? 'भाव (स्वयं)' : 'House (own chart)'}</th>
                          <th>{lang === 'hi' ? 'गरिमा' : 'Dignity'}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {compareData.planet_mutual_placements.map((p) => {
                          const pKey = p.planet.toLowerCase();
                          const vPlanet = vargasB?.[selectedVarga]?.planets?.[pKey];
                          const gState = stateB?.grahas?.[pKey];
                          const signName = selectedVarga === 'D1' ? p.chart_b_rashi_name : (vPlanet?.rashi_name || p.chart_b_rashi_name);
                          const degStr = selectedVarga === 'D1' ? p.chart_b_deg_dms : (vPlanet?.deg_dms || p.chart_b_deg_dms);
                          const ownH = selectedVarga === 'D1' ? p.house_b_own : (vPlanet?.house_from_lagna ?? p.house_b_own);
                          const nakStr = gState ? `${getNakshatraName(gState.nakshatra)} (P${gState.pada})` : '—';
                          const dignity = formatDignity(vPlanet?.dignity);

                          return (
                            <tr
                              key={p.planet}
                              onMouseEnter={() => setHoveredPlanet(p.planet)}
                              onMouseLeave={() => setHoveredPlanet(null)}
                              className={hoveredPlanet === p.planet ? 'compare-hover-active' : ''}
                              style={{ cursor: 'pointer' }}
                            >
                              <td style={{ fontWeight: 600 }}>
                                {lang === 'hi' ? p.planet_hi : p.planet.charAt(0).toUpperCase() + p.planet.slice(1).toLowerCase()}
                              </td>
                              <td>{signName}</td>
                              <td style={{ fontFamily: 'var(--font-mono)' }}>{degStr}</td>
                              <td>{nakStr}</td>
                              <td
                                onMouseEnter={(e) => { e.stopPropagation(); setHoveredHouse(ownH); }}
                                onMouseLeave={(e) => { e.stopPropagation(); setHoveredHouse(null); }}
                                className={hoveredHouse === ownH ? 'compare-hover-active' : ''}
                                style={{ fontWeight: 600 }}
                              >
                                H{ownH}
                              </td>
                              <td style={{ color: 'var(--text-muted)' }}>{dignity}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              {/* Legend */}
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                <strong>{lang === 'hi' ? 'संकेत (Legend):' : 'Legend:'}</strong>{' '}
                {lang === 'hi'
                  ? 'भाव (स्वयं) = जन्म लग्न से गणना। कर्सर रखने से दोनों कुण्डलियों में समकक्ष ग्रह एवं भाव हाइलाइट होते हैं।'
                  : 'House (own chart) = placement counted from natal Lagna. Hovering any planet or house highlights its counterpart across both charts.'}
              </div>
            </div>
          )}

          {/* =========================================================================
              VIEW 2: PLACEMENTS (B in A's Houses and A in B's Houses)
              ========================================================================= */}
          {activeView === 'placements' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {/* Table 1: B's Planets in A's Houses */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                <div style={{ borderBottom: '1px solid var(--border)', paddingBottom: '8px', marginBottom: '12px' }}>
                  <h4 style={{ margin: 0, fontSize: '13px', fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi'
                      ? `क के भावों में ख के ग्रह (${compareData.chart_a_summary.label} लग्न से)`
                      : `B's Planets in A's Houses (from ${compareData.chart_a_summary.label} Lagna)`}
                  </h4>
                  <p style={{ margin: '2px 0 0 0', fontSize: '11px', color: 'var(--text-muted)' }}>
                    {lang === 'hi'
                      ? `चार्ट ख (${compareData.chart_b_summary.label}) के ग्रहों की स्थिति चार्ट क (${compareData.chart_a_summary.label}) के लग्न के सापेक्ष`
                      : `Positions of Chart B's (${compareData.chart_b_summary.label}) grahas viewed from Chart A's (${compareData.chart_a_summary.label}) Lagna.`}
                  </p>
                </div>

                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', fontSize: '11.5px' }}>
                    <thead>
                      <tr>
                        <th>{lang === 'hi' ? 'ग्रह' : 'Planet'}</th>
                        <th>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                        <th>{lang === 'hi' ? 'अंश' : 'Degree'}</th>
                        <th>{lang === 'hi' ? `क में भाव (${compareData.chart_a_summary.label} लग्न से)` : `In A's houses (from ${compareData.chart_a_summary.label} Lagna)`}</th>
                        <th>{lang === 'hi' ? `ख में भाव (स्वयं)` : `House in B (own chart)`}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {compareData.planet_mutual_placements.map((p) => (
                        <tr
                          key={p.planet}
                          onMouseEnter={() => setHoveredPlanet(p.planet)}
                          onMouseLeave={() => setHoveredPlanet(null)}
                          className={hoveredPlanet === p.planet ? 'compare-hover-active' : ''}
                          style={{ cursor: 'pointer' }}
                        >
                          <td style={{ fontWeight: 600 }}>
                            {lang === 'hi' ? p.planet_hi : p.planet.charAt(0).toUpperCase() + p.planet.slice(1).toLowerCase()}
                          </td>
                          <td>{p.chart_b_rashi_name}</td>
                          <td style={{ fontFamily: 'var(--font-mono)' }}>{p.chart_b_deg_dms}</td>
                          <td
                            onMouseEnter={(e) => { e.stopPropagation(); setHoveredHouse(p.house_b_from_a_lagna); }}
                            onMouseLeave={(e) => { e.stopPropagation(); setHoveredHouse(null); }}
                            className={hoveredHouse === p.house_b_from_a_lagna ? 'compare-hover-active' : ''}
                            style={{ color: 'var(--accent)', fontWeight: 600 }}
                          >
                            H{p.house_b_from_a_lagna}
                          </td>
                          <td style={{ fontWeight: 600 }}>H{p.house_b_own}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Table 2: A's Planets in B's Houses */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                <div style={{ borderBottom: '1px solid var(--border)', paddingBottom: '8px', marginBottom: '12px' }}>
                  <h4 style={{ margin: 0, fontSize: '13px', fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi'
                      ? `ख के भावों में क के ग्रह (${compareData.chart_b_summary.label} लग्न से)`
                      : `A's Planets in B's Houses (from ${compareData.chart_b_summary.label} Lagna)`}
                  </h4>
                  <p style={{ margin: '2px 0 0 0', fontSize: '11px', color: 'var(--text-muted)' }}>
                    {lang === 'hi'
                      ? `चार्ट क (${compareData.chart_a_summary.label}) के ग्रहों की स्थिति चार्ट ख (${compareData.chart_b_summary.label}) के लग्न के सापेक्ष`
                      : `Positions of Chart A's (${compareData.chart_a_summary.label}) grahas viewed from Chart B's (${compareData.chart_b_summary.label}) Lagna.`}
                  </p>
                </div>

                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', fontSize: '11.5px' }}>
                    <thead>
                      <tr>
                        <th>{lang === 'hi' ? 'ग्रह' : 'Planet'}</th>
                        <th>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                        <th>{lang === 'hi' ? 'अंश' : 'Degree'}</th>
                        <th>{lang === 'hi' ? `ख में भाव (${compareData.chart_b_summary.label} लग्न से)` : `In B's houses (from ${compareData.chart_b_summary.label} Lagna)`}</th>
                        <th>{lang === 'hi' ? `क में भाव (स्वयं)` : `House in A (own chart)`}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {compareData.planet_mutual_placements.map((p) => (
                        <tr
                          key={p.planet}
                          onMouseEnter={() => setHoveredPlanet(p.planet)}
                          onMouseLeave={() => setHoveredPlanet(null)}
                          className={hoveredPlanet === p.planet ? 'compare-hover-active' : ''}
                          style={{ cursor: 'pointer' }}
                        >
                          <td style={{ fontWeight: 600 }}>
                            {lang === 'hi' ? p.planet_hi : p.planet.charAt(0).toUpperCase() + p.planet.slice(1).toLowerCase()}
                          </td>
                          <td>{p.chart_a_rashi_name}</td>
                          <td style={{ fontFamily: 'var(--font-mono)' }}>{p.chart_a_deg_dms}</td>
                          <td
                            onMouseEnter={(e) => { e.stopPropagation(); setHoveredHouse(p.house_a_from_b_lagna); }}
                            onMouseLeave={(e) => { e.stopPropagation(); setHoveredHouse(null); }}
                            className={hoveredHouse === p.house_a_from_b_lagna ? 'compare-hover-active' : ''}
                            style={{ color: 'var(--accent)', fontWeight: 600 }}
                          >
                            H{p.house_a_from_b_lagna}
                          </td>
                          <td style={{ fontWeight: 600 }}>H{p.house_a_own}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Placements Legend */}
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                <strong>{lang === 'hi' ? 'संकेत:' : 'Note:'}</strong>{' '}
                {lang === 'hi'
                  ? 'तालिकाएँ स्पष्ट रूप से सन्दर्भ कुण्डली के लग्न से भाव गणना दर्शाती हैं। किसी भी bare "House" शीर्षक का उपयोग नहीं किया गया है।'
                  : "All columns explicitly state the reference Lagna used for counting houses. No bare 'House' header is used."}
              </div>
            </div>
          )}

          {/* =========================================================================
              VIEW 3: ASPECTS (Inter-Chart Parashari Drishti + Mutual Houses)
              ========================================================================= */}
          {activeView === 'aspects' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {/* Inter-Chart Aspects Table (Graha Drishti) */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '10px', borderBottom: '1px solid var(--border)', paddingBottom: '10px', marginBottom: '12px' }}>
                  <h4 style={{ margin: 0, fontSize: '13px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Eye size={15} style={{ color: 'var(--accent)' }} />
                    {lang === 'hi' ? 'अन्तर्कुण्डली पराशरी दृष्टि (Inter-Chart Parashari Graha Drishti)' : 'Inter-Chart Parashari Graha Drishti'}
                  </h4>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '4px', background: 'var(--surface-2)', padding: '2px 8px', borderRadius: 'var(--radius)', border: '1px solid var(--border)' }}>
                      <Search size={12} style={{ color: 'var(--text-muted)' }} />
                      <input
                        type="text"
                        placeholder={lang === 'hi' ? 'ग्रह खोजें...' : 'Filter graha...'}
                        value={aspectSearch}
                        onChange={(e) => setAspectSearch(e.target.value)}
                        style={{ border: 'none', background: 'transparent', fontSize: '11.5px', outline: 'none', width: '110px' }}
                      />
                    </div>

                    <select
                      value={aspectSourceFilter}
                      onChange={(e) => setAspectSourceFilter(e.target.value as any)}
                      style={{ padding: '3px 8px', fontSize: '11.5px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}
                    >
                      <option value="all">{lang === 'hi' ? 'सभी स्रोत (All)' : 'All Sources'}</option>
                      <option value="A">Chart A Source</option>
                      <option value="B">Chart B Source</option>
                    </select>
                  </div>
                </div>

                <div style={{ overflowX: 'auto', maxHeight: '360px', overflowY: 'auto' }}>
                  <table style={{ width: '100%', fontSize: '11.5px' }}>
                    <thead>
                      <tr style={{ position: 'sticky', top: 0, zIndex: 1 }}>
                        <th>{lang === 'hi' ? 'दृष्टिकर्ता (Source)' : 'Source Graha'}</th>
                        <th>{lang === 'hi' ? 'लक्ष्य (Target)' : 'Target Body'}</th>
                        <th>{lang === 'hi' ? 'भाव अंतर' : 'Offset'}</th>
                        <th>{lang === 'hi' ? 'दृष्टि नियम' : 'Drishti Rule'}</th>
                        <th>{lang === 'hi' ? 'सूक्ष्म दृष्टि (Orb)' : 'Degree Aspect'}</th>
                        <th>{lang === 'hi' ? 'प्रमाण' : 'Citation'}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredAspects.map((asp, idx) => (
                        <tr key={idx}>
                          <td style={{ fontWeight: 600 }}>
                            Chart {asp.source_chart}: {lang === 'hi' ? asp.aspecting_graha_hi : asp.aspecting_graha.charAt(0).toUpperCase() + asp.aspecting_graha.slice(1).toLowerCase()}
                          </td>
                          <td style={{ color: 'var(--accent)', fontWeight: 600 }}>
                            Chart {asp.target_chart}: {asp.target_name.charAt(0).toUpperCase() + asp.target_name.slice(1).toLowerCase()}
                          </td>
                          <td style={{ fontFamily: 'var(--font-mono)' }}>H{asp.house_offset}</td>
                          <td>{asp.aspect_rule}</td>
                          <td>
                            {asp.degree_aspect ? (
                              <span style={{ color: 'var(--accent)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                                {asp.degree_aspect} (orb {asp.orb_deg.toFixed(2)}°)
                              </span>
                            ) : (
                              <span style={{ color: 'var(--text-muted)' }}>{asp.angular_separation_deg.toFixed(1)}°</span>
                            )}
                          </td>
                          <td style={{ color: 'var(--text-muted)', fontSize: '11px' }}>{asp.source_citation}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Plain-language caption under Inter-Chart Drishti */}
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '8px', lineHeight: 1.4 }}>
                  {lang === 'hi'
                    ? 'वर्णन: अन्तर्कुण्डली पराशरी दृष्टि एक चार्ट के ग्रहों द्वारा दूसरे चार्ट की स्थिति पर पूर्ण दृष्टि दर्शाती है। भाव अंतर = पूर्ण राशि भाव संख्या; दृष्टि नियम = शास्त्रीय पराशरी नियम (सभी 7वां; मंगल 4/8; गुरु 5/9; शनि 3/10); सूक्ष्म दृष्टि / Orb = सटीक दृष्टि से कोणीय अंतर।'
                    : 'Caption: Inter-Chart Parashari Graha Drishti shows full aspects cast across charts. Offset indicates whole-sign house count; Aspect Rule cites classical Parashari rules (all cast 7th; Mars 4th/8th; Jupiter 5th/9th; Saturn 3rd/10th); Degree / Orb indicates exact angular separation from precise aspect.'}
                </div>
              </div>

              {/* Mutual House Placements Table (kept below aspects) */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '13px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px', borderBottom: '1px solid var(--border)', paddingBottom: '8px' }}>
                  <ArrowLeftRight size={15} style={{ color: 'var(--accent)' }} />
                  {lang === 'hi' ? 'परस्पर भाव स्थिति एवं सम्बन्ध (Mutual House Placements)' : 'Mutual House Placements & Relationship'}
                </h4>
                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', fontSize: '11.5px' }}>
                    <thead>
                      <tr>
                        <th>{lang === 'hi' ? 'ग्रह' : 'Graha'}</th>
                        <th>{lang === 'hi' ? 'चार्ट क स्थिति' : 'Chart A Pos'}</th>
                        <th>{lang === 'hi' ? 'क भाव (स्वयं)' : 'A House (own chart)'}</th>
                        <th>{lang === 'hi' ? 'चार्ट ख स्थिति' : 'Chart B Pos'}</th>
                        <th>{lang === 'hi' ? 'ख भाव (स्वयं)' : 'B House (own chart)'}</th>
                        <th>{lang === 'hi' ? 'ख से क लग्न' : 'B in A Lagna'}</th>
                        <th>{lang === 'hi' ? 'ख से क चन्द्र' : 'B in A Moon'}</th>
                        <th>{lang === 'hi' ? 'परस्पर सम्बन्ध' : 'Mutual Relationship'}</th>
                        <th style={{ textAlign: 'right' }}>{lang === 'hi' ? 'कोणीय अंतर' : 'Angular Dist'}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {compareData.planet_mutual_placements.map((p) => (
                        <tr
                          key={p.planet}
                          onMouseEnter={() => setHoveredPlanet(p.planet)}
                          onMouseLeave={() => setHoveredPlanet(null)}
                          className={hoveredPlanet === p.planet ? 'compare-hover-active' : ''}
                        >
                          <td style={{ fontWeight: 600 }}>
                            {lang === 'hi' ? p.planet_hi : p.planet.charAt(0).toUpperCase() + p.planet.slice(1).toLowerCase()}
                          </td>
                          <td>{p.chart_a_rashi_name} ({p.chart_a_deg_dms})</td>
                          <td style={{ fontWeight: 600 }}>H{p.house_a_own}</td>
                          <td>{p.chart_b_rashi_name} ({p.chart_b_deg_dms})</td>
                          <td style={{ fontWeight: 600 }}>H{p.house_b_own}</td>
                          <td
                            onMouseEnter={() => setHoveredHouse(p.house_b_from_a_lagna)}
                            onMouseLeave={() => setHoveredHouse(null)}
                            className={hoveredHouse === p.house_b_from_a_lagna ? 'compare-hover-active' : ''}
                            style={{ color: 'var(--accent)', fontWeight: 600 }}
                          >
                            H{p.house_b_from_a_lagna}
                          </td>
                          <td
                            onMouseEnter={() => setHoveredHouse(p.house_b_from_a_moon)}
                            onMouseLeave={() => setHoveredHouse(null)}
                            className={hoveredHouse === p.house_b_from_a_moon ? 'compare-hover-active' : ''}
                            style={{ color: 'var(--accent)', fontWeight: 600 }}
                          >
                            H{p.house_b_from_a_moon}
                          </td>
                          <td>{lang === 'hi' ? p.mutual_relationship_hi : p.mutual_relationship}</td>
                          <td style={{ textAlign: 'right', fontFamily: 'var(--font-mono)' }}>{p.angular_separation_deg.toFixed(2)}°</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Note regarding Lagna and Moon identical placements */}
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '8px' }}>
                  * {lang === 'hi'
                    ? (compareData.chart_a_summary.lagna_rashi === compareData.chart_a_summary.moon_rashi
                        ? `टिप्पणी: 'ख से क लग्न' और 'ख से क चन्द्र' समान हैं क्योंकि चार्ट क का लग्न और चन्द्र दोनों ${compareData.chart_a_summary.lagna_rashi_name_hi} राशि में हैं।`
                        : `'ख से क लग्न' और 'ख से क चन्द्र' समान होते हैं जब चार्ट क का लग्न और चन्द्र एक ही राशि में हों।`)
                    : (compareData.chart_a_summary.lagna_rashi === compareData.chart_a_summary.moon_rashi
                        ? `Note: "B in A Lagna" and "B in A Moon" are identical because Chart A's Lagna and Moon share the same sign (${compareData.chart_a_summary.lagna_rashi_name}).`
                        : `"B in A Lagna" and "B in A Moon" are identical when Chart A's Lagna and Moon share a sign.`)}
                </div>
              </div>
            </div>
          )}

          {/* =========================================================================
              VIEW 4: DASHAS (Vimshottari MD>AD>PD>SD As-Of Lineage & Next 2 MDs)
              ========================================================================= */}
          {activeView === 'dashas' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* As-Of Evaluation Banner with Local Offsets */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '12px 16px', display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '10px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Calendar size={16} style={{ color: 'var(--accent)' }} />
                  <div>
                    <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text)' }}>
                      {lang === 'hi' ? 'दशा मूल्यांकन समय (As-Of Timeline):' : 'Evaluation As-Of:'}
                    </span>{' '}
                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', color: 'var(--accent)' }}>
                      {compareData.dasha_comparison?.as_of_utc ? new Date(compareData.dasha_comparison.as_of_utc).toUTCString() : 'Now'}
                    </span>
                  </div>
                </div>

                <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  A Offset: <span style={{ fontFamily: 'var(--font-mono)' }}>{compareData.dasha_comparison?.chart_a.offset || 'Local'}</span> &nbsp;|&nbsp;
                  B Offset: <span style={{ fontFamily: 'var(--font-mono)' }}>{compareData.dasha_comparison?.chart_b.offset || 'Local'}</span>
                </div>
              </div>

              {/* Side-by-Side Dual Columns */}
              <div className="compare-columns-container">
                {/* Column A Dashas */}
                <div className="compare-column">
                  <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                    <div style={{ borderBottom: '1px solid var(--border)', paddingBottom: '8px' }}>
                      <span style={{ fontWeight: 600, fontSize: '13px', color: 'var(--text)' }}>
                        Chart A: {compareData.chart_a_summary.label}
                      </span>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>
                        Local: {formatDateTimeDDMMYYYY(compareData.dasha_comparison?.chart_a.as_of_local)}
                      </div>
                    </div>

                    {/* Lineage Banner */}
                    <div style={{ background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '10px 12px' }}>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600, marginBottom: '4px' }}>
                        {lang === 'hi' ? 'वर्तमान विंशोत्तरी दशा प्रवाह (MD > AD > PD > SD):' : 'Vimshottari As-Of Lineage (MD > AD > PD > SD):'}
                      </div>
                      <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--accent)', fontFamily: 'var(--font-mono)' }}>
                        {compareData.dasha_comparison?.chart_a.lineage_str || '—'}
                      </div>
                    </div>

                    {/* Detailed 4-Level Table */}
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '6px' }}>
                        {lang === 'hi' ? 'सक्रिय दशा स्तर (Active Levels)' : 'Running Dasha Levels'}
                      </div>
                      <div style={{ overflowX: 'auto' }}>
                        <table style={{ width: '100%', fontSize: '11px' }}>
                          <thead>
                            <tr>
                              <th>{lang === 'hi' ? 'स्तर' : 'Level'}</th>
                              <th>{lang === 'hi' ? 'स्वामी' : 'Lord'}</th>
                              <th>{lang === 'hi' ? 'प्रारम्भ (Start)' : 'Start (with offset)'}</th>
                              <th>{lang === 'hi' ? 'समाप्ति (End)' : 'End (with offset)'}</th>
                            </tr>
                          </thead>
                          <tbody>
                            {(compareData.dasha_comparison?.chart_a.levels || []).map((lvl) => (
                              <tr key={lvl.level}>
                                <td style={{ fontWeight: 600 }}>{lvl.level}</td>
                                <td style={{ color: 'var(--accent)', fontWeight: 600 }}>
                                  {lang === 'hi' && lvl.lord_hi ? lvl.lord_hi : lvl.lord}
                                </td>
                                <td style={{ fontFamily: 'var(--font-mono)' }}>{formatDateTimeDDMMYYYY(lvl.start_local)}</td>
                                <td style={{ fontFamily: 'var(--font-mono)' }}>{formatDateTimeDDMMYYYY(lvl.end_local)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    {/* Next 2 Mahadashas */}
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '6px' }}>
                        {lang === 'hi' ? 'आगामी २ महादशाएँ (Next 2 Mahadashas)' : 'Next 2 Mahadashas'}
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {(compareData.dasha_comparison?.chart_a.next_mds || []).map((m, idx) => (
                          <div key={idx} style={{ padding: '6px 10px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11.5px' }}>
                            <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                              {idx + 1}. {lang === 'hi' && m.lord_hi ? m.lord_hi : m.lord} Mahadasha
                            </span>
                            <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
                              {formatDateTimeDDMMYYYY(m.start_local)} → {formatDateTimeDDMMYYYY(m.end_local)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Column B Dashas */}
                <div className="compare-column">
                  <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                    <div style={{ borderBottom: '1px solid var(--border)', paddingBottom: '8px' }}>
                      <span style={{ fontWeight: 600, fontSize: '13px', color: 'var(--text)' }}>
                        Chart B: {compareData.chart_b_summary.label}
                      </span>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>
                        Local: {formatDateTimeDDMMYYYY(compareData.dasha_comparison?.chart_b.as_of_local)}
                      </div>
                    </div>

                    {/* Lineage Banner */}
                    <div style={{ background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '10px 12px' }}>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600, marginBottom: '4px' }}>
                        {lang === 'hi' ? 'वर्तमान विंशोत्तरी दशा प्रवाह (MD > AD > PD > SD):' : 'Vimshottari As-Of Lineage (MD > AD > PD > SD):'}
                      </div>
                      <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--accent)', fontFamily: 'var(--font-mono)' }}>
                        {compareData.dasha_comparison?.chart_b.lineage_str || '—'}
                      </div>
                    </div>

                    {/* Detailed 4-Level Table */}
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '6px' }}>
                        {lang === 'hi' ? 'सक्रिय दशा स्तर (Active Levels)' : 'Running Dasha Levels'}
                      </div>
                      <div style={{ overflowX: 'auto' }}>
                        <table style={{ width: '100%', fontSize: '11px' }}>
                          <thead>
                            <tr>
                              <th>{lang === 'hi' ? 'स्तर' : 'Level'}</th>
                              <th>{lang === 'hi' ? 'स्वामी' : 'Lord'}</th>
                              <th>{lang === 'hi' ? 'प्रारम्भ (Start)' : 'Start (with offset)'}</th>
                              <th>{lang === 'hi' ? 'समाप्ति (End)' : 'End (with offset)'}</th>
                            </tr>
                          </thead>
                          <tbody>
                            {(compareData.dasha_comparison?.chart_b.levels || []).map((lvl) => (
                              <tr key={lvl.level}>
                                <td style={{ fontWeight: 600 }}>{lvl.level}</td>
                                <td style={{ color: 'var(--accent)', fontWeight: 600 }}>
                                  {lang === 'hi' && lvl.lord_hi ? lvl.lord_hi : lvl.lord}
                                </td>
                                <td style={{ fontFamily: 'var(--font-mono)' }}>{formatDateTimeDDMMYYYY(lvl.start_local)}</td>
                                <td style={{ fontFamily: 'var(--font-mono)' }}>{formatDateTimeDDMMYYYY(lvl.end_local)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    {/* Next 2 Mahadashas */}
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '6px' }}>
                        {lang === 'hi' ? 'आगामी २ महादशाएँ (Next 2 Mahadashas)' : 'Next 2 Mahadashas'}
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {(compareData.dasha_comparison?.chart_b.next_mds || []).map((m, idx) => (
                          <div key={idx} style={{ padding: '6px 10px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11.5px' }}>
                            <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                              {idx + 1}. {lang === 'hi' && m.lord_hi ? m.lord_hi : m.lord} Mahadasha
                            </span>
                            <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
                              {formatDateTimeDDMMYYYY(m.start_local)} → {formatDateTimeDDMMYYYY(m.end_local)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Dasha Legend */}
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                <strong>{lang === 'hi' ? 'संकेत:' : 'Note:'}</strong>{' '}
                {lang === 'hi'
                  ? 'प्रत्येक तिथि अपने स्थानीय समय क्षेत्र व ऑफसेट के साथ अंकित है। विंशोत्तरी दशा चक्र १२० वर्षों का मानक शास्त्रीय कालक्रम है।'
                  : 'Each date is formatted with its own local timezone offset. Lineage matches each chart’s individual Dashas tab at the same as-of timestamp.'}
              </div>
            </div>
          )}

          {/* =========================================================================
              VIEW 5: ASHTAKAVARGA (Side-by-side North Indian Charts + Differences)
              ========================================================================= */}
          {activeView === 'ashtakavarga' && compareData.ashtakavarga_comparison && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* Selector Toolbar */}
              <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '12px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '10px 14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi' ? 'अष्टकवर्ग चयन:' : 'Ashtakavarga Factor:'}
                  </span>
                  <select
                    value={selectedAvKey}
                    onChange={(e) => setSelectedAvKey(e.target.value)}
                    style={{ padding: '4px 8px', fontSize: '12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}
                  >
                    <option value="sav">SAV (Sarvashtakavarga - 337)</option>
                    <option value="sun">Sun BAV (सूर्य)</option>
                    <option value="moon">Moon BAV (चन्द्र)</option>
                    <option value="mars">Mars BAV (मंगल)</option>
                    <option value="mercury">Mercury BAV (बुध)</option>
                    <option value="jupiter">Jupiter BAV (गुरु)</option>
                    <option value="venus">Venus BAV (शुक्र)</option>
                    <option value="saturn">Saturn BAV (शनि)</option>
                    <option value="lagna">Lagna BAV (लग्न)</option>
                  </select>
                </div>

                <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', cursor: 'pointer', userSelect: 'none' }}>
                  <input
                    type="checkbox"
                    id="compare-av-diff-toggle"
                    checked={showAvDiffs}
                    onChange={(e) => setShowAvDiffs(e.target.checked)}
                    style={{ accentColor: 'var(--accent)' }}
                  />
                  <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi' ? 'भाव-वार अंतर (Differences B - A)' : 'Differences (B minus A)'}
                  </span>
                </label>
              </div>

              {/* Side-by-Side Dual Columns */}
              {(() => {
                const avItem = compareData.ashtakavarga_comparison.items[selectedAvKey] || compareData.ashtakavarga_comparison.items['sav'];
                return (
                  <>
                    <div className="compare-columns-container">
                      {/* Column A Ashtakavarga */}
                      <div id="compare-col-a" className="compare-column">
                        <div id="compare-av-card-header-a" className="compare-chart-card-header">
                          <div className="card-title-row">
                            <span className="card-badge">A</span>
                            <span id="compare-av-title-a" className="card-title">
                              {compareData.chart_a_summary.label}
                            </span>
                          </div>
                          <div className="card-lagna-row">
                            <span id="compare-av-lagna-a" className="card-lagna-tag">
                              Lagna: {compareData.chart_a_summary.lagna_rashi_name}
                            </span>
                          </div>
                        </div>

                        <div className="compare-chart-element">
                          <div style={{ width: '100%', maxWidth: '320px' }}>
                            <AshtakavargaChart
                              bindusBySign={avItem.chart_a_bindus_by_sign}
                              ascRashi={compareData.ashtakavarga_comparison.chart_a_lagna_rashi}
                              chartStyle={chartStyle}
                              lang={lang}
                              isSav={selectedAvKey === 'sav'}
                              id="ashtakavarga-chart-a"
                            />
                          </div>
                        </div>

                        {/* Total Under Chart A */}
                        <div style={{ textAlign: 'center', padding: '8px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', fontSize: '12px' }}>
                          <span style={{ color: 'var(--text-muted)' }}>{lang === 'hi' ? 'कुल बिन्दु:' : 'Total Bindus:'}</span>{' '}
                          <strong style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent)', fontSize: '13px' }}>
                            {avItem.chart_a_total}
                          </strong>
                          {selectedAvKey === 'sav' && <span style={{ color: 'var(--text-muted)', fontSize: '11px', marginLeft: '6px' }}>(SAV = 337)</span>}
                        </div>
                      </div>

                      {/* Column B Ashtakavarga */}
                      <div id="compare-col-b" className="compare-column">
                        <div id="compare-av-card-header-b" className="compare-chart-card-header">
                          <div className="card-title-row">
                            <span className="card-badge">B</span>
                            <span id="compare-av-title-b" className="card-title">
                              {compareData.chart_b_summary.label}
                            </span>
                          </div>
                          <div className="card-lagna-row">
                            <span id="compare-av-lagna-b" className="card-lagna-tag">
                              Lagna: {compareData.chart_b_summary.lagna_rashi_name}
                            </span>
                          </div>
                        </div>

                        <div className="compare-chart-element">
                          <div style={{ width: '100%', maxWidth: '320px' }}>
                            <AshtakavargaChart
                              bindusBySign={avItem.chart_b_bindus_by_sign}
                              ascRashi={compareData.ashtakavarga_comparison.chart_b_lagna_rashi}
                              chartStyle={chartStyle}
                              lang={lang}
                              isSav={selectedAvKey === 'sav'}
                              id="ashtakavarga-chart-b"
                            />
                          </div>
                        </div>

                        {/* Total Under Chart B */}
                        <div style={{ textAlign: 'center', padding: '8px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', fontSize: '12px' }}>
                          <span style={{ color: 'var(--text-muted)' }}>{lang === 'hi' ? 'कुल बिन्दु:' : 'Total Bindus:'}</span>{' '}
                          <strong style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent)', fontSize: '13px' }}>
                            {avItem.chart_b_total}
                          </strong>
                          {selectedAvKey === 'sav' && <span style={{ color: 'var(--text-muted)', fontSize: '11px', marginLeft: '6px' }}>(SAV = 337)</span>}
                        </div>
                      </div>
                    </div>

                    {/* Toggle Differences Table: House-by-House B minus A Below the Charts */}
                    {showAvDiffs && (
                      <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                        <div style={{ borderBottom: '1px solid var(--border)', paddingBottom: '8px', marginBottom: '10px' }}>
                          <h4 style={{ margin: 0, fontSize: '13px', fontWeight: 600, color: 'var(--text)' }}>
                            {lang === 'hi' ? 'भाव-वार अष्टकवर्ग अंतर (B - A Differences)' : `House-by-House Bindu Differences (${avItem.item_label})`}
                          </h4>
                          <p style={{ margin: '2px 0 0 0', fontSize: '11px', color: 'var(--text-muted)' }}>
                            {lang === 'hi'
                              ? 'प्रत्येक कुण्डली के अपने लग्न भाव (House 1..12) के अनुसार बिन्दु अंतर (ख - क)'
                              : `House-by-house comparison in each chart's own Lagna frame (House 1..12). Difference = Chart B - Chart A.`}
                          </p>
                        </div>

                        <div style={{ overflowX: 'auto' }}>
                          <table style={{ width: '100%', fontSize: '11.5px' }}>
                            <thead>
                              <tr>
                                <th>{lang === 'hi' ? 'भाव (स्वयं)' : 'House (own chart)'}</th>
                                <th>{compareData.chart_a_summary.label} (A)</th>
                                <th>{compareData.chart_b_summary.label} (B)</th>
                                <th style={{ textAlign: 'right' }}>{lang === 'hi' ? 'अंतर (B - A)' : 'Difference (B - A)'}</th>
                              </tr>
                            </thead>
                            <tbody>
                              {avItem.house_rows.map((r) => (
                                <tr key={r.house}>
                                  <td style={{ fontWeight: 600 }}>House {r.house}</td>
                                  <td>
                                    {r.sign_a_name}: <strong style={{ fontFamily: 'var(--font-mono)' }}>{r.bindus_a}</strong> bindus
                                  </td>
                                  <td>
                                    {r.sign_b_name}: <strong style={{ fontFamily: 'var(--font-mono)' }}>{r.bindus_b}</strong> bindus
                                  </td>
                                  <td style={{ textAlign: 'right', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                                    <span style={{ color: r.diff > 0 ? 'var(--accent)' : r.diff < 0 ? '#ef4444' : 'var(--text-muted)' }}>
                                      {r.diff_str}
                                    </span>
                                  </td>
                                </tr>
                              ))}
                              <tr style={{ borderTop: '2px solid var(--border)', fontWeight: 700 }}>
                                <td>{lang === 'hi' ? 'कुल (Total)' : 'Total'}</td>
                                <td>{avItem.chart_a_total}</td>
                                <td>{avItem.chart_b_total}</td>
                                <td style={{ textAlign: 'right', fontFamily: 'var(--font-mono)' }}>
                                  <span style={{ color: avItem.total_diff > 0 ? 'var(--accent)' : avItem.total_diff < 0 ? '#ef4444' : 'var(--text-muted)' }}>
                                    {avItem.total_diff_str}
                                  </span>
                                </td>
                              </tr>
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                    {/* Legend */}
                    <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                      <strong>{lang === 'hi' ? 'संकेत:' : 'Note:'}</strong>{' '}
                      {lang === 'hi'
                        ? 'चार्ट भाव प्रत्येक कुण्डली के अपने लग्न के अनुसार प्रदर्शित हैं। सर्वाष्टकवर्ग (SAV) का शास्त्रीय कुल योग ३३७ होता है।'
                        : "Chart houses are mapped in each chart's own Lagna frame. Sarvashtakavarga (SAV) total across 12 signs always equals 337."}
                    </div>
                  </>
                );
              })()}
            </div>
          )}

          {/* =========================================================================
              VIEW 6: STRENGTH (Shadbala & Bhava Bala Side by Side)
              ========================================================================= */}
          {activeView === 'strength' && compareData.strength_comparison && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {/* Disclaimer Banner */}
              <div style={{ padding: '8px 12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', fontSize: '11px', color: 'var(--warning)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span>⚠️</span>
                <span style={{ fontWeight: 600 }}>{compareData.strength_comparison.disclaimer}</span>
                <span style={{ color: 'var(--text-muted)' }}>
                  — Classical BPHS formulation; all values calculated directly by engine.
                </span>
              </div>

              {/* Section 1: Planet Shadbala Strengths */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                <div style={{ borderBottom: '1px solid var(--border)', paddingBottom: '8px', marginBottom: '14px' }}>
                  <h4 style={{ margin: 0, fontSize: '13px', fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi' ? 'षड्बल सामर्थ्य (Planetary Shadbala)' : 'Planetary Shadbala (7 Classical Grahas)'}
                  </h4>
                  <p style={{ margin: '2px 0 0 0', fontSize: '11px', color: 'var(--text-muted)' }}>
                    {lang === 'hi'
                      ? 'प्रत्येक ग्रह का रूपा में सामर्थ्य (न्यूनतम आवश्यकता रेखांकित सहित), कुल विरूपा, सामर्थ्य % व पद'
                      : 'Strength in Rupas with minimum requirement marked, plus total virupas, strength %, and rank.'}
                  </p>
                </div>

                <div className="compare-columns-container">
                  {/* Chart A Shadbala */}
                  <div id="compare-col-a" className="compare-column">
                    <div id="compare-strength-card-header-a" className="compare-chart-card-header">
                      <div className="card-title-row">
                        <span className="card-badge">A</span>
                        <span id="compare-strength-title-a" className="card-title">
                          {compareData.chart_a_summary.label}
                        </span>
                      </div>
                      <div className="card-lagna-row">
                        <span id="compare-strength-lagna-a" className="card-lagna-tag">
                          Lagna: {compareData.chart_a_summary.lagna_rashi_name}
                        </span>
                      </div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {compareData.strength_comparison.planets.map((p) => {
                        const pct = Math.min(100, Math.max(0, (p.val_a_rupas / 10) * 100));
                        const reqPct = Math.min(100, Math.max(0, (p.val_a_req_rupas / 10) * 100));
                        const isMet = p.val_a_rupas >= p.val_a_req_rupas;

                        return (
                          <div key={p.planet} style={{ padding: '6px 8px', background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11.5px', marginBottom: '4px' }}>
                              <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                                {lang === 'hi' ? p.planet_label_hi : p.planet_label}
                              </span>
                              <div style={{ display: 'flex', gap: '8px', fontSize: '11px' }}>
                                <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                                  {p.val_a_rupas} rupas
                                </span>
                                <span style={{ color: 'var(--text-muted)' }}>({p.val_a_virupas} virupas)</span>
                                <span className="badge" style={{ fontSize: '10px' }}>Rank #{p.val_a_rank}</span>
                              </div>
                            </div>

                            {/* Bar with Minimum Requirement Marker */}
                            <div style={{ position: 'relative', width: '100%', height: '10px', background: 'rgba(150,150,150,0.2)', borderRadius: '5px', overflow: 'hidden' }}>
                              <div style={{ width: `${pct}%`, height: '100%', background: isMet ? 'var(--accent)' : '#ef4444', borderRadius: '5px' }} />
                              <div
                                style={{
                                  position: 'absolute',
                                  left: `${reqPct}%`,
                                  top: 0,
                                  bottom: 0,
                                  width: '2px',
                                  background: 'var(--text)',
                                  zIndex: 2,
                                }}
                                title={`Required: ${p.val_a_req_rupas} rupas`}
                              />
                            </div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>
                              <span>Strength: <strong style={{ color: isMet ? 'var(--accent)' : '#ef4444' }}>{Math.round(p.val_a_pct ?? p.val_a_ratio * 100)}%</strong></span>
                              <span>Min req: {p.val_a_req_rupas} rupas</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Chart B Shadbala */}
                  <div id="compare-col-b" className="compare-column">
                    <div id="compare-strength-card-header-b" className="compare-chart-card-header">
                      <div className="card-title-row">
                        <span className="card-badge">B</span>
                        <span id="compare-strength-title-b" className="card-title">
                          {compareData.chart_b_summary.label}
                        </span>
                      </div>
                      <div className="card-lagna-row">
                        <span id="compare-strength-lagna-b" className="card-lagna-tag">
                          Lagna: {compareData.chart_b_summary.lagna_rashi_name}
                        </span>
                      </div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {compareData.strength_comparison.planets.map((p) => {
                        const pct = Math.min(100, Math.max(0, (p.val_b_rupas / 10) * 100));
                        const reqPct = Math.min(100, Math.max(0, (p.val_b_req_rupas / 10) * 100));
                        const isMet = p.val_b_rupas >= p.val_b_req_rupas;

                        return (
                          <div key={p.planet} style={{ padding: '6px 8px', background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11.5px', marginBottom: '4px' }}>
                              <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                                {lang === 'hi' ? p.planet_label_hi : p.planet_label}
                              </span>
                              <div style={{ display: 'flex', gap: '8px', fontSize: '11px' }}>
                                <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                                  {p.val_b_rupas} rupas
                                </span>
                                <span style={{ color: 'var(--text-muted)' }}>({p.val_b_virupas} virupas)</span>
                                <span className="badge" style={{ fontSize: '10px' }}>Rank #{p.val_b_rank}</span>
                              </div>
                            </div>

                            {/* Bar with Minimum Requirement Marker */}
                            <div style={{ position: 'relative', width: '100%', height: '10px', background: 'rgba(150,150,150,0.2)', borderRadius: '5px', overflow: 'hidden' }}>
                              <div style={{ width: `${pct}%`, height: '100%', background: isMet ? 'var(--accent)' : '#ef4444', borderRadius: '5px' }} />
                              <div
                                style={{
                                  position: 'absolute',
                                  left: `${reqPct}%`,
                                  top: 0,
                                  bottom: 0,
                                  width: '2px',
                                  background: 'var(--text)',
                                  zIndex: 2,
                                }}
                                title={`Required: ${p.val_b_req_rupas} rupas`}
                              />
                            </div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>
                              <span>Strength: <strong style={{ color: isMet ? 'var(--accent)' : '#ef4444' }}>{Math.round(p.val_b_pct ?? p.val_b_ratio * 100)}%</strong></span>
                              <span>Min req: {p.val_b_req_rupas} rupas</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </div>

              {/* Section 2: Bhava Bala per House */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                <div style={{ borderBottom: '1px solid var(--border)', paddingBottom: '8px', marginBottom: '14px' }}>
                  <h4 style={{ margin: 0, fontSize: '13px', fontWeight: 600, color: 'var(--text)' }}>
                    {lang === 'hi' ? 'भाव बल (Bhava Bala per House)' : 'Bhava Bala (12 Houses)'}
                  </h4>
                  <p style={{ margin: '2px 0 0 0', fontSize: '11px', color: 'var(--text-muted)' }}>
                    {lang === 'hi'
                      ? 'प्रत्येक कुण्डली के अपने भावों (House 1..12) का कुल भाव बल (रूपा एवं विरूपा में)'
                      : 'Combined house strength: Bhavadhipati + Bhavdig + Bhavdrishti bala.'}
                  </p>
                </div>

                <div className="compare-columns-container">
                  {/* Chart A Bhava Bala */}
                  <div className="compare-column">
                    <div className="compare-chart-card-header">
                      <div className="card-title-row">
                        <span className="card-badge">A</span>
                        <span className="card-title">
                          {compareData.chart_a_summary.label}
                        </span>
                      </div>
                      <div className="card-lagna-row">
                        <span className="card-lagna-tag">
                          Lagna: {compareData.chart_a_summary.lagna_rashi_name}
                        </span>
                      </div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {compareData.strength_comparison.bhavas.map((b) => {
                        const pct = Math.min(100, Math.max(0, (b.val_a_rupas / 12) * 100));
                        return (
                          <div key={b.house} style={{ padding: '6px 8px', background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', marginBottom: '3px' }}>
                              <span style={{ fontWeight: 600 }}>{b.house_label}</span>
                              <div style={{ display: 'flex', gap: '6px' }}>
                                <span style={{ color: 'var(--text-muted)' }}>Lord: <strong>{b.ruler_a}</strong></span>
                                <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{b.val_a_rupas} rupas</span>
                                <span className="badge" style={{ fontSize: '9.5px' }}>#{b.val_a_rank}</span>
                              </div>
                            </div>
                            <div style={{ height: '6px', background: 'rgba(150,150,150,0.2)', borderRadius: '3px', overflow: 'hidden' }}>
                              <div style={{ width: `${pct}%`, height: '100%', background: 'var(--accent)' }} />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Chart B Bhava Bala */}
                  <div className="compare-column">
                    <div className="compare-chart-card-header">
                      <div className="card-title-row">
                        <span className="card-badge">B</span>
                        <span className="card-title">
                          {compareData.chart_b_summary.label}
                        </span>
                      </div>
                      <div className="card-lagna-row">
                        <span className="card-lagna-tag">
                          Lagna: {compareData.chart_b_summary.lagna_rashi_name}
                        </span>
                      </div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {compareData.strength_comparison.bhavas.map((b) => {
                        const pct = Math.min(100, Math.max(0, (b.val_b_rupas / 12) * 100));
                        return (
                          <div key={b.house} style={{ padding: '6px 8px', background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', marginBottom: '3px' }}>
                              <span style={{ fontWeight: 600 }}>{b.house_label}</span>
                              <div style={{ display: 'flex', gap: '6px' }}>
                                <span style={{ color: 'var(--text-muted)' }}>Lord: <strong>{b.ruler_b}</strong></span>
                                <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{b.val_b_rupas} rupas</span>
                                <span className="badge" style={{ fontSize: '9.5px' }}>#{b.val_b_rank}</span>
                              </div>
                            </div>
                            <div style={{ height: '6px', background: 'rgba(150,150,150,0.2)', borderRadius: '3px', overflow: 'hidden' }}>
                              <div style={{ width: `${pct}%`, height: '100%', background: 'var(--accent)' }} />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Chart Facts & Bilingual Info Panel */}
          <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
            <h4 style={{ margin: '0 0 10px 0', fontSize: '13px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px', borderBottom: '1px solid var(--border)', paddingBottom: '8px' }}>
              <Info size={15} style={{ color: 'var(--accent)' }} />
              {lang === 'hi' ? 'चार्ट तथ्य (Chart Facts & Placements)' : 'Chart Facts & Classical Placements'}
            </h4>
            <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '12px', color: 'var(--text-muted)', lineHeight: '1.6' }}>
              {compareData.chart_facts.map((fact, idx) => (
                <li key={idx}>{fact}</li>
              ))}
            </ul>
          </div>
        </>
      )}
    </div>
  );
};
