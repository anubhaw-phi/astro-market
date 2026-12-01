import React, { useState, useEffect } from 'react';
import type { AstroState, ChartResponse } from '../types/astro';
import { NorthIndianChart } from './NorthIndianChart';
import { SouthIndianChart } from './SouthIndianChart';
import { AshtakavargaWorkbench } from './AshtakavargaWorkbench';
import { BhavaChalitSection } from './BhavaChalitSection';
import { PlanetTable } from './PlanetTable';
import { CoreChartSection } from './CoreChartSection';
import { fetchChart, API_BASE } from '../services/api';
import { Clock, Calendar, ShieldAlert, MapPin, Navigation, Search } from 'lucide-react';
import { formatInSelectedZone, getTimezoneOffsetAndAbbr, formatDateDDMMYYYY } from '../utils/timezone';
import { DateTimeDDMMYYYYInput } from './DateInputs';

interface Props {
  kundali: any;
  chartData: ChartResponse | null;
  chartStyle: 'north' | 'south';
  lang: 'en' | 'hi';
  showDegrees: boolean;
  rahuKetuExaltation?: string;
  onNavigateToTab?: (tab: string) => void;
  activeTz?: string;
  t: (key: string) => any;
}

const RASHIS_EN = [
  'Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo',
  'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'
];

const RASHIS_HI = [
  'मेष', 'वृषभ', 'मिथुन', 'कर्क', 'सिंह', 'कन्या',
  'तुला', 'वृश्चिक', 'धनु', 'मकर', 'कुंभ', 'मीन'
];

const SHODASHAVARGA_LIST = [
  { code: 'D1', nameEn: 'D1 Rashi (Birth)', nameHi: 'D1 लग्न कुण्डली' },
  { code: 'D2', nameEn: 'D2 Hora (Wealth)', nameHi: 'D2 होरा (धन)' },
  { code: 'D3', nameEn: 'D3 Drekkana (Siblings)', nameHi: 'D3 द्रेष्काण' },
  { code: 'D4', nameEn: 'D4 Chaturthamsha (Assets)', nameHi: 'D4 चतुर्थांश' },
  { code: 'D7', nameEn: 'D7 Saptamamsha (Progeny)', nameHi: 'D7 सप्तमांश' },
  { code: 'D9', nameEn: 'D9 Navamsha (Destiny)', nameHi: 'D9 नवांश' },
  { code: 'D10', nameEn: 'D10 Dashamamsha (Career)', nameHi: 'D10 दशमांश' },
  { code: 'D12', nameEn: 'D12 Dwadashamsha (Parents)', nameHi: 'D12 द्वादशांश' },
  { code: 'D16', nameEn: 'D16 Shodashamsha (Comfort)', nameHi: 'D16 षोडशांश' },
  { code: 'D20', nameEn: 'D20 Vimshamsha (Spiritual)', nameHi: 'D20 विंशांश' },
  { code: 'D24', nameEn: 'D24 Chaturvimshamsha (Learning)', nameHi: 'D24 चतुर्विंशांश' },
  { code: 'D27', nameEn: 'D27 Saptavimshamsha (Strength)', nameHi: 'D27 सप्तविंशांश' },
  { code: 'D30', nameEn: 'D30 Trimshamsha (Arishta)', nameHi: 'D30 त्रिंशांश' },
  { code: 'D40', nameEn: 'D40 Khavedamsha (Auspicious)', nameHi: 'D40 खवेदांश' },
  { code: 'D45', nameEn: 'D45 Akshavedamsha (Well-being)', nameHi: 'D45 अक्षवेदांश' },
  { code: 'D60', nameEn: 'D60 Shashtiamsha (All Matters)', nameHi: 'D60 षष्ट्यंश' },
];

interface VargaPlotData {
  state: AstroState;
  rashi: number;
  dms: string;
}

function buildVargaPlotData(
  vargaCode: string,
  allVargaCharts: Record<string, any> | null,
  baseState?: AstroState | null
): VargaPlotData | null {
  if (!baseState) return null;
  if (vargaCode === 'D1') {
    return {
      state: baseState,
      rashi: baseState.ascendant_rashi,
      dms: baseState.ascendant_deg_dms,
    };
  }
  const chartObj = allVargaCharts?.[vargaCode];
  if (!chartObj) return null;

  const syntheticGrahas: Record<string, any> = {};
  Object.entries(chartObj.planets || {}).forEach(([p, pos]: [string, any]) => {
    const natalG = baseState.grahas[p];
    syntheticGrahas[p] = {
      planet: p,
      rashi: pos.rashi,
      degree: pos.deg_in_varga,
      deg_dms: pos.deg_dms,
      speed: natalG?.speed || 0,
      retrograde: natalG?.retrograde || false,
      combust: natalG?.combust || false,
      vargottama: pos.is_vargottama || false,
      house: pos.house_from_lagna,
    };
  });

  return {
    state: {
      ...baseState,
      ascendant_rashi: chartObj.ascendant_rashi,
      ascendant_degree: chartObj.ascendant_deg_in_varga ?? 0,
      ascendant_deg_dms: chartObj.ascendant_deg_dms,
      grahas: syntheticGrahas,
    },
    rashi: chartObj.ascendant_rashi,
    dms: chartObj.ascendant_deg_dms,
  };
}

export const HomeDashboard: React.FC<Props> = ({
  kundali,
  chartData,
  chartStyle,
  lang,
  showDegrees,
  rahuKetuExaltation = 'none',
  onNavigateToTab,
  activeTz = 'UTC',
  t,
}) => {
  // 1. Varga Slots 1 & 2 (Col 1 defaults to D1, Col 2 defaults to D9)
  const [slot1Varga, setSlot1Varga] = useState<string>(() => localStorage.getItem('dashboard_slot1_varga') || 'D1');
  const [slot2Varga, setSlot2Varga] = useState<string>(() => localStorage.getItem('dashboard_selected_varga') || 'D9');
  const [allVargaCharts, setAllVargaCharts] = useState<Record<string, any> | null>(null);
  const [isLoadingVargas, setIsLoadingVargas] = useState(false);
  const [vargaError, setVargaError] = useState<string | null>(null);

  // Col 3 Mode: Gochar (Transit) vs Chalit (Bhava Chalit)
  const [col3Mode, setCol3Mode] = useState<'gochar' | 'chalit'>('gochar');

  // 2. Transit (Gochar) State (In Selected Timezone)
  const getNowInTz = (tz?: string) => {
    try {
      const targetTz = tz || activeTz || 'Asia/Kolkata';
      const formatter = new Intl.DateTimeFormat('en-CA', {
        timeZone: targetTz,
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false,
      });
      const parts = formatter.formatToParts(new Date());
      const getP = (type: string) => parts.find((p) => p.type === type)?.value || '00';
      return `${getP('year')}-${getP('month')}-${getP('day')}T${getP('hour')}:${getP('minute')}:${getP('second')}`;
    } catch {
      return new Date().toISOString().slice(0, 19);
    }
  };

  const [transitDateTime, setTransitDateTime] = useState<string>(() => getNowInTz(activeTz));
  const [transitState, setTransitState] = useState<AstroState | null>(null);
  const [isLoadingTransit, setIsLoadingTransit] = useState(false);
  const [transitError, setTransitError] = useState<string | null>(null);
  const [transitReference, setTransitReference] = useState<'lagna' | 'moon'>('lagna');

  // Place Picker State
  const [transitPlace, setTransitPlace] = useState<{ name: string; lat: number; lon: number; timezone: string }>(() => {
    try {
      const saved = localStorage.getItem('dashboard_transit_place');
      if (saved) return JSON.parse(saved);
    } catch {}
    if (kundali) {
      return {
        name: kundali.place_name,
        lat: kundali.lat,
        lon: kundali.lon,
        timezone: kundali.timezone || 'Asia/Kolkata',
      };
    }
    return { name: 'New Delhi', lat: 28.6139, lon: 77.209, timezone: 'Asia/Kolkata' };
  });

  const [placeSearchQuery, setPlaceSearchQuery] = useState('');
  const [placeSearchResults, setPlaceSearchResults] = useState<any[]>([]);
  const [isSearchingPlace, setIsSearchingPlace] = useState(false);
  const [showPlacePicker, setShowPlacePicker] = useState(false);
  const [isLocating, setIsLocating] = useState(false);

  // 3. Dasha As-Of State (Defaults to Now)
  const nowIso = new Date().toISOString().slice(0, 19);
  const [dashaAsOfDateTime, setDashaAsOfDateTime] = useState<string>(nowIso);
  const [runningDasha, setRunningDasha] = useState<any>(null);
  const [isLoadingDasha, setIsLoadingDasha] = useState<boolean>(false);
  const [dashaError, setDashaError] = useState<string | null>(null);

  // 4. S5 Comprehensive Panchanga State
  const [panchangaData, setPanchangaData] = useState<any>(null);
  const [isLoadingPanchanga, setIsLoadingPanchanga] = useState(false);
  const [panchangaError, setPanchangaError] = useState<string | null>(null);

  // 5. Ashtakavarga State & Selector
  const [ashtakavargaData, setAshtakavargaData] = useState<any>(null);
  const [isLoadingAv, setIsLoadingAv] = useState(false);
  const [avError, setAvError] = useState<string | null>(null);

  // --- Fetch all 16 Vargas once per kundali ---
  const loadAllVargas = () => {
    if (!kundali) return;
    setIsLoadingVargas(true);
    setVargaError(null);
    fetch(`${API_BASE}/kundalis/${kundali.id}/vargas`)
      .then((res) => {
        if (!res.ok) throw new Error(`Vargas endpoint returned ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setAllVargaCharts(data?.charts || null);
      })
      .catch((err) => {
        console.error('Failed to load varga charts:', err);
        setVargaError(err.message || 'Error loading varga charts');
      })
      .finally(() => {
        setIsLoadingVargas(false);
      });
  };

  useEffect(() => {
    loadAllVargas();
  }, [kundali?.id, kundali?.local_datetime, kundali?.lat, kundali?.lon]);

  // --- Fetch Transit Sky ---
  const fetchTransitSky = async (dtStr: string, placeToUse?: { name: string; lat: number; lon: number; timezone: string }) => {
    if (!kundali) return;
    const pl = placeToUse || transitPlace;
    setIsLoadingTransit(true);
    setTransitError(null);
    try {
      const res = await fetchChart({
        datetime_str: dtStr.replace('T', ' '),
        latitude: pl.lat,
        longitude: pl.lon,
        timezone: pl.timezone || activeTz || 'Asia/Kolkata',
        ayanamsa_id: kundali.ayanamsa_id || 'lahiri_chitra_paksha',
        node_calc: kundali.node_calc || 'mean_node',
      });
      setTransitState(res.state);
    } catch (err: any) {
      console.error('Failed to fetch transit sky:', err);
      setTransitError(err.message || 'Failed to load transit data');
      setTransitState(null);
    } finally {
      setIsLoadingTransit(false);
    }
  };

  useEffect(() => {
    fetchTransitSky(transitDateTime, transitPlace);
  }, [kundali?.id]);

  const handleSetTransitNow = () => {
    const curNow = getNowInTz(activeTz);
    setTransitDateTime(curNow);
    fetchTransitSky(curNow, transitPlace);
  };

  // Debounced GeoNames place search
  useEffect(() => {
    if (!placeSearchQuery || placeSearchQuery.length < 2) {
      setPlaceSearchResults([]);
      return;
    }
    const timer = setTimeout(() => {
      setIsSearchingPlace(true);
      fetch(`${API_BASE}/places?q=${encodeURIComponent(placeSearchQuery)}&limit=6`)
        .then((res) => (res.ok ? res.json() : []))
        .then((results) => setPlaceSearchResults(results))
        .catch(() => setPlaceSearchResults([]))
        .finally(() => setIsSearchingPlace(false));
    }, 250);
    return () => clearTimeout(timer);
  }, [placeSearchQuery]);

  const handleSelectPlace = (pl: { name: string; lat: number; lon: number; timezone: string }) => {
    setTransitPlace(pl);
    localStorage.setItem('dashboard_transit_place', JSON.stringify(pl));
    setShowPlacePicker(false);
    setPlaceSearchQuery('');
    setPlaceSearchResults([]);
    fetchTransitSky(transitDateTime, pl);
  };

  const handleUseMyLocation = () => {
    if (!navigator.geolocation) {
      alert('Geolocation is not supported by your browser');
      return;
    }
    setIsLocating(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = pos.coords.latitude;
        const lon = pos.coords.longitude;
        try {
          const tzRes = await fetch(`${API_BASE}/places/timezone?lat=${lat}&lon=${lon}`);
          const tzData = await tzRes.json();
          handleSelectPlace({
            name: `${lat.toFixed(2)}°N, ${lon.toFixed(2)}°E`,
            lat,
            lon,
            timezone: tzData.timezone || activeTz || 'Asia/Kolkata',
          });
        } catch {
          handleSelectPlace({
            name: `${lat.toFixed(2)}°N, ${lon.toFixed(2)}°E`,
            lat,
            lon,
            timezone: activeTz || 'Asia/Kolkata',
          });
        } finally {
          setIsLocating(false);
        }
      },
      (err) => {
        setIsLocating(false);
        console.warn('Geolocation error:', err.message);
      },
      { timeout: 10000 }
    );
  };

  // --- Fetch Running Dasha As-Of ---
  const fetchDashaAsOf = async (asOfStr: string) => {
    if (!kundali) return;
    setIsLoadingDasha(true);
    setDashaError(null);
    try {
      const res = await fetch(`${API_BASE}/kundalis/${kundali.id}/dashas?system=vimshottari&as_of=${encodeURIComponent(asOfStr)}&tz=${encodeURIComponent(activeTz)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setRunningDasha(data.running_dasha);
    } catch (err: any) {
      console.error('Failed to fetch running dasha:', err);
      setDashaError(err.message || 'Failed to load dasha data');
      setRunningDasha(null);
    } finally {
      setIsLoadingDasha(false);
    }
  };

  useEffect(() => {
    fetchDashaAsOf(dashaAsOfDateTime);
  }, [kundali?.id, activeTz]);

  const handleSetDashaNow = () => {
    const curNow = new Date().toISOString().slice(0, 19);
    setDashaAsOfDateTime(curNow);
    fetchDashaAsOf(curNow);
  };

  // --- Fetch Panchanga & Ashtakavarga ---
  const loadPanchanga = (dtStr: string) => {
    if (!kundali) return;
    setIsLoadingPanchanga(true);
    setPanchangaError(null);
    fetch(`${API_BASE}/kundalis/${kundali.id}/panchanga?datetime_str=${encodeURIComponent(dtStr)}`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setPanchangaData(data || null);
      })
      .catch((err: any) => {
        console.error('Panchanga fetch error:', err);
        setPanchangaError(err.message || 'Failed to load Panchang');
        setPanchangaData(null);
      })
      .finally(() => setIsLoadingPanchanga(false));
  };

  const loadAshtakavarga = () => {
    if (!kundali) return;
    setIsLoadingAv(true);
    setAvError(null);
    fetch(`${API_BASE}/kundalis/${kundali.id}/ashtakavarga`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setAshtakavargaData(data?.ashtakavarga || null);
      })
      .catch((err: any) => {
        console.error('Ashtakavarga fetch error:', err);
        setAvError(err.message || 'Failed to load Ashtakavarga data');
        setAshtakavargaData(null);
      })
      .finally(() => setIsLoadingAv(false));
  };

  useEffect(() => {
    loadPanchanga(transitDateTime);
  }, [kundali?.id, transitDateTime]);

  useEffect(() => {
    loadAshtakavarga();
  }, [kundali?.id]);

  const getPlottedTransitState = (): AstroState | null => {
    if (!transitState || !chartData?.state) return null;
    const baseAscRashi =
      transitReference === 'moon'
        ? chartData.state.grahas.moon.rashi
        : chartData.state.ascendant_rashi;

    const plottedGrahas: Record<string, any> = {};
    Object.entries(transitState.grahas).forEach(([p, g]) => {
      const h = ((g.rashi - baseAscRashi + 12) % 12) + 1;
      plottedGrahas[p] = { ...g, house: h };
    });

    return {
      ...transitState,
      ascendant_rashi: baseAscRashi,
      grahas: plottedGrahas,
    };
  };

  const getSadeSatiInfo = () => {
    if (isLoadingTransit) {
      return { status: lang === 'hi' ? 'साढ़े साती गणना हो रही है...' : 'Calculating Sade Sati...', phase: '', badgeColor: 'var(--text-muted)' };
    }
    if (transitError) {
      return { status: lang === 'hi' ? 'गोचर डेटा अनुपलब्ध' : 'Transit Data Unavailable', phase: transitError, badgeColor: 'var(--danger)' };
    }
    if (!chartData?.state || !transitState) {
      return { status: lang === 'hi' ? 'साढ़े साती डेटा उपलब्ध नहीं' : 'No Sade Sati Data Available', phase: lang === 'hi' ? 'गोचर गणना उपलब्ध नहीं है' : 'Transit sky unavailable', badgeColor: 'var(--text-muted)' };
    }
    const natalMoonRashi = chartData.state.grahas.moon.rashi;
    const transSaturnRashi = transitState.grahas.saturn.rashi;
    const diff = (transSaturnRashi - natalMoonRashi + 12) % 12;
    const saturnSignName = lang === 'hi' ? RASHIS_HI[transSaturnRashi - 1] : RASHIS_EN[transSaturnRashi - 1];

    if (diff === 11) return { status: lang === 'hi' ? 'साढ़े साती: प्रथम चरण' : 'Sade Sati: Rising (12th from Moon)', phase: `Saturn in ${saturnSignName}`, badgeColor: 'var(--danger)' };
    if (diff === 0) return { status: lang === 'hi' ? 'साढ़े साती: शिखर चरण' : 'Sade Sati: Peak (Janma Shani)', phase: `Saturn on natal Moon (${saturnSignName})`, badgeColor: 'var(--danger)' };
    if (diff === 1) return { status: lang === 'hi' ? 'साढ़े साती: तृतीय चरण' : 'Sade Sati: Setting (2nd from Moon)', phase: `Saturn in ${saturnSignName}`, badgeColor: 'var(--danger)' };
    if (diff === 3) return { status: lang === 'hi' ? 'ढैया (चतुर्थ भाव)' : 'Kantaka Shani / Dhaiya (4th)', phase: `Saturn in ${saturnSignName}`, badgeColor: 'var(--accent)' };
    if (diff === 7) return { status: lang === 'hi' ? 'अष्टम ढैया' : 'Ashtama Shani / Dhaiya (8th)', phase: `Saturn in ${saturnSignName}`, badgeColor: 'var(--accent)' };
    return {
      status: lang === 'hi' ? 'साढ़े साती सक्रिय नहीं' : 'No Active Sade Sati / Dhaiya',
      phase: lang === 'hi' ? `शनि चंद्र से ${diff + 1}वें भाव (${saturnSignName})` : `Saturn ${diff + 1}th from Moon (${saturnSignName})`,
      badgeColor: 'var(--text-muted)',
    };
  };

  const plottedTransit = getPlottedTransitState();
  const sadeSati = getSadeSatiInfo();
  const dasha = runningDasha || chartData?.running_dasha;

  const slot1Plot = buildVargaPlotData(slot1Varga, allVargaCharts, chartData?.state);
  const slot2Plot = buildVargaPlotData(slot2Varga, allVargaCharts, chartData?.state);

  const renderVargaSlotCard = (
    slotId: string,
    selectedCode: string,
    onChangeCode: (code: string) => void,
    plot: VargaPlotData | null
  ) => (
    <div className="overview-chart-card">
      <div className="overview-chart-card-head">
        <select
          id={`${slotId}-varga-select`}
          className="overview-varga-select"
          value={selectedCode}
          onChange={(e) => onChangeCode(e.target.value)}
        >
          {SHODASHAVARGA_LIST.map((v) => (
            <option key={v.code} value={v.code}>
              {lang === 'hi' ? v.nameHi : v.nameEn}
            </option>
          ))}
        </select>
        <span className="overview-lagna-tag">
          {lang === 'hi' ? 'लग्न' : 'Lagna'}: {plot ? `${plot.rashi} (${plot.dms})` : '...'}
        </span>
      </div>

      {selectedCode !== 'D1' && isLoadingVargas ? (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '260px', color: 'var(--text-muted)', fontSize: '12px' }}>
          Loading {selectedCode}...
        </div>
      ) : selectedCode !== 'D1' && vargaError ? (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '260px', color: 'var(--danger)', fontSize: '12px', gap: '8px' }}>
          <span>{vargaError}</span>
          <button type="button" onClick={loadAllVargas} style={{ fontSize: '11px' }}>
            Retry
          </button>
        </div>
      ) : plot ? (
        <div style={{ width: '100%', maxWidth: '310px', aspectRatio: '1 / 1' }}>
          {chartStyle === 'north' ? (
            <NorthIndianChart
              id={slotId}
              state={plot.state}
              lang={lang}
              showDegrees={showDegrees}
              rahuKetuExaltation={rahuKetuExaltation}
              compact
            />
          ) : (
            <SouthIndianChart
              id={slotId}
              state={plot.state}
              lang={lang}
              showDegrees={showDegrees}
              rahuKetuExaltation={rahuKetuExaltation}
              centerLabel={selectedCode}
              compact
            />
          )}
        </div>
      ) : (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '260px', color: 'var(--text-muted)', fontSize: '12px' }}>
          No chart data available
        </div>
      )}
    </div>
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', width: '100%', boxSizing: 'border-box' }}>
      {/* =========================================================================
          ROW 1: Status Summary Cards (Dasha | Panchanga | Sade Sati)
          ========================================================================= */}
      <div className="overview-summary-grid">
        {/* Card 1: Active Dasha */}
        <div
          style={{
            padding: 'var(--space-3)',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            display: 'flex',
            flexDirection: 'column',
            gap: '6px',
            minInlineSize: 0,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px' }}>
            <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
              <Clock size={13} /> {lang === 'hi' ? 'सक्रिय विंशोत्तरी दशा' : 'ACTIVE VIMSHOTTARI DASHA'}
            </span>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                {dasha?.year_length_days?.toFixed(2) || '365.25'} d/y
              </span>
              <button
                type="button"
                onClick={handleSetDashaNow}
                style={{ fontSize: '10px', padding: '1px 6px', background: 'var(--surface-2)' }}
              >
                Now
              </button>
              {onNavigateToTab && (
                <button
                  type="button"
                  onClick={() => onNavigateToTab('dashas')}
                  style={{ fontSize: '10px', padding: '1px 6px', color: 'var(--accent)', background: 'var(--accent-subtle)', borderColor: 'transparent' }}
                >
                  {lang === 'hi' ? 'विवरण →' : 'Full →'}
                </button>
              )}
            </div>
          </div>

          <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
            <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>As of:</span>
            <DateTimeDDMMYYYYInput
              value={dashaAsOfDateTime}
              includeSeconds
              onChange={(val) => setDashaAsOfDateTime(val)}
              style={{ fontSize: '10.5px', flex: 1, minWidth: 0 }}
            />
            <button
              type="button"
              className="primary"
              onClick={() => fetchDashaAsOf(dashaAsOfDateTime)}
              style={{ padding: '2px 7px', fontSize: '10.5px' }}
            >
              Apply
            </button>
          </div>

          {isLoadingDasha ? (
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Calculating running dasha...</div>
          ) : dashaError ? (
            <div style={{ fontSize: '12px', color: 'var(--danger)' }}>{dashaError}</div>
          ) : dasha ? (
            <div>
              <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--accent)' }}>
                {dasha.mahadasha_lord.toUpperCase()} - {dasha.antardasha_lord.toUpperCase()} - {dasha.pratyantardasha_lord.toUpperCase()}
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', marginTop: '2px' }}>
                MD: {formatDateDDMMYYYY(dasha.mahadasha_start_local || dasha.mahadasha_start)} → {formatDateDDMMYYYY(dasha.mahadasha_end_local || dasha.mahadasha_end)}
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                AD: {formatDateDDMMYYYY(dasha.antardasha_start_local || dasha.antardasha_start)} → {formatDateDDMMYYYY(dasha.antardasha_end_local || dasha.antardasha_end)}
              </div>
            </div>
          ) : (
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>No dasha data available</div>
          )}
        </div>

        {/* Card 2: Today's Panchanga */}
        <div
          style={{
            padding: 'var(--space-3)',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            display: 'flex',
            flexDirection: 'column',
            gap: '6px',
            minInlineSize: 0,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px' }}>
            <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
              <Calendar size={13} /> {lang === 'hi' ? 'दैनिक पंचांग' : "TODAY'S PANCHANGA"}
            </span>
            <span style={{ fontSize: '10px', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
              {formatInSelectedZone(transitDateTime, activeTz, { dateOnly: true, includeOffset: false })} ({getTimezoneOffsetAndAbbr(new Date(), activeTz).abbr})
            </span>
          </div>

          {isLoadingPanchanga ? (
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Loading Panchang...</div>
          ) : panchangaError ? (
            <div style={{ fontSize: '12px', color: 'var(--danger)' }}>{panchangaError}</div>
          ) : panchangaData ? (
            <div style={{ fontSize: '11.5px', display: 'flex', flexDirection: 'column', gap: '3px' }}>
              <div>
                <strong>{lang === 'hi' ? 'वार: ' : 'Vara: '}</strong>
                {lang === 'hi' ? panchangaData.vara?.name_hi : panchangaData.vara?.name_en}
                {' · '}
                <strong>{lang === 'hi' ? 'तिथि: ' : 'Tithi: '}</strong>
                {lang === 'hi' ? panchangaData.tithi?.name_hi : panchangaData.tithi?.name_en}
              </div>
              <div>
                <strong>{lang === 'hi' ? 'नक्षत्र: ' : 'Nakshatra: '}</strong>
                {lang === 'hi' ? panchangaData.nakshatra?.name_hi : panchangaData.nakshatra?.name_en}
              </div>
              <div>
                <strong>{lang === 'hi' ? 'योग: ' : 'Yoga: '}</strong>
                {lang === 'hi' ? panchangaData.yoga?.name_hi : panchangaData.yoga?.name_en}
                {' · '}
                <strong>{lang === 'hi' ? 'करण: ' : 'Karana: '}</strong>
                {lang === 'hi' ? panchangaData.karana?.name_hi : panchangaData.karana?.name_en}
              </div>
              {panchangaData.solar_times && (
                <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  ↑ {formatInSelectedZone(panchangaData.solar_times.sunrise_utc, activeTz, { showTime: true, includeOffset: false })} · ↓ {formatInSelectedZone(panchangaData.solar_times.sunset_utc, activeTz, { showTime: true, includeOffset: false })}
                </div>
              )}
            </div>
          ) : (
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>No Panchang data available</div>
          )}
        </div>

        {/* Card 3: Sade Sati */}
        <div
          style={{
            padding: 'var(--space-3)',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            display: 'flex',
            flexDirection: 'column',
            gap: '6px',
            minInlineSize: 0,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
              <ShieldAlert size={13} /> {lang === 'hi' ? 'शनि साढ़े साती / ढैया' : 'SHANI SADE SATI / DHAIYA'}
            </span>
            <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Transit Status</span>
          </div>
          <div>
            <div style={{ fontSize: '13px', fontWeight: 700, color: sadeSati.badgeColor }}>
              {sadeSati.status}
            </div>
            <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', marginTop: '3px' }}>
              {sadeSati.phase}
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          ROW 2: 3-Column Visual Charts
          Col 1: D1 (default) + D1..D60 | Col 2: D9 (default) + D1..D60 | Col 3: Gochar / Chalit Tabs
          ========================================================================= */}
      <div className="overview-charts-grid">
        {/* Column 1: D1 Default + Varga Selector */}
        {renderVargaSlotCard(
          'dashboard-slot1-chart',
          slot1Varga,
          (code) => {
            setSlot1Varga(code);
            localStorage.setItem('dashboard_slot1_varga', code);
          },
          slot1Plot
        )}

        {/* Column 2: D9 Default + Varga Selector */}
        {renderVargaSlotCard(
          'dashboard-slot2-chart',
          slot2Varga,
          (code) => {
            setSlot2Varga(code);
            localStorage.setItem('dashboard_selected_varga', code);
          },
          slot2Plot
        )}

        {/* Column 3: Tabbed Gochar (Transit) / Bhava Chalit */}
        <div className="overview-chart-card">
          {/* Card Header: Gochar | Chalit Switch + Mode Quick Actions */}
          <div className="overview-chart-card-head">
            <div className="segmented-group" role="tablist" aria-label={lang === 'hi' ? 'गोचर या चलित' : 'Gochar or Chalit'}>
              <button
                id="col3-tab-gochar"
                type="button"
                role="tab"
                aria-selected={col3Mode === 'gochar'}
                className="segmented-btn"
                aria-pressed={col3Mode === 'gochar'}
                onClick={() => setCol3Mode('gochar')}
                style={{ fontSize: '11px', padding: '2px 8px' }}
              >
                {lang === 'hi' ? 'गोचर' : 'Gochar'}
              </button>
              <button
                id="col3-tab-chalit"
                type="button"
                role="tab"
                aria-selected={col3Mode === 'chalit'}
                className="segmented-btn"
                aria-pressed={col3Mode === 'chalit'}
                onClick={() => setCol3Mode('chalit')}
                style={{ fontSize: '11px', padding: '2px 8px' }}
              >
                {lang === 'hi' ? 'चलित' : 'Chalit'}
              </button>
            </div>

            {col3Mode === 'gochar' && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <button
                  type="button"
                  onClick={() => setTransitReference(transitReference === 'lagna' ? 'moon' : 'lagna')}
                  style={{ fontSize: '10.5px', padding: '2px 6px', background: 'var(--surface-2)', whiteSpace: 'nowrap' }}
                  title="Toggle houses from natal Lagna or natal Moon"
                >
                  {transitReference === 'lagna' ? (lang === 'hi' ? 'लग्न से' : 'From Lagna') : (lang === 'hi' ? 'चन्द्र से' : 'From Moon')}
                </button>
                <button
                  type="button"
                  onClick={handleSetTransitNow}
                  style={{ fontSize: '10.5px', padding: '2px 6px', background: 'var(--surface-2)' }}
                  title={lang === 'hi' ? 'वर्तमान समय' : 'Reset to current time'}
                >
                  {lang === 'hi' ? 'अभी' : 'Now'}
                </button>
              </div>
            )}
          </div>

          {col3Mode === 'gochar' ? (
            <div style={{ width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '6px' }}>
              {/* Single-row Gochar Place + Datetime + Apply Bar */}
              <div
                style={{
                  width: '100%',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  minInlineSize: 0,
                }}
              >
                <button
                  type="button"
                  id="btn-gochar-place-picker"
                  onClick={() => setShowPlacePicker((v) => !v)}
                  title={`${transitPlace.name} (${transitPlace.timezone || activeTz})`}
                  style={{
                    flex: '1 1 90px',
                    minInlineSize: 0,
                    maxInlineSize: '130px',
                    padding: '3px 6px',
                    fontSize: '10.5px',
                    justifyContent: 'flex-start',
                    background: showPlacePicker ? 'var(--accent-subtle)' : 'var(--surface-2)',
                    borderColor: showPlacePicker ? 'var(--accent)' : 'var(--border)',
                  }}
                >
                  <MapPin size={11} style={{ color: 'var(--accent)', flexShrink: 0 }} />
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {transitPlace.name.split(',')[0]}
                  </span>
                </button>

                <DateTimeDDMMYYYYInput
                  value={transitDateTime}
                  includeSeconds
                  onChange={(val) => setTransitDateTime(val)}
                  style={{
                    fontSize: '10.5px',
                    flex: '1 1 130px',
                    minWidth: 0,
                  }}
                />

                <button
                  type="button"
                  className="primary"
                  onClick={() => fetchTransitSky(transitDateTime, transitPlace)}
                  style={{ padding: '3px 7px', fontSize: '10.5px', flexShrink: 0 }}
                >
                  Apply
                </button>
              </div>

              {/* Collapsible Place Picker Dropdown */}
              {showPlacePicker && (
                <div
                  style={{
                    width: '100%',
                    padding: '6px',
                    background: 'var(--surface-2)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius-sm)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                  }}
                >
                  <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flex: 1, background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', padding: '2px 6px' }}>
                      <Search size={11} color="var(--text-muted)" />
                      <input
                        type="text"
                        placeholder="Search city..."
                        value={placeSearchQuery}
                        onChange={(e) => setPlaceSearchQuery(e.target.value)}
                        style={{ border: 'none', background: 'transparent', fontSize: '11px', width: '100%', padding: 0 }}
                      />
                      {isSearchingPlace && <span style={{ fontSize: '9px', color: 'var(--text-muted)' }}>...</span>}
                    </div>
                    <button
                      type="button"
                      onClick={handleUseMyLocation}
                      disabled={isLocating}
                      style={{ fontSize: '10px', padding: '3px 6px', whiteSpace: 'nowrap' }}
                    >
                      <Navigation size={10} />
                      {isLocating ? '...' : (lang === 'hi' ? 'मेरा स्थान' : 'Locate')}
                    </button>
                  </div>
                  {placeSearchResults.length > 0 && (
                    <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', maxHeight: '110px', overflowY: 'auto' }}>
                      {placeSearchResults.map((p) => (
                        <div
                          key={p.geonameid}
                          onClick={() => handleSelectPlace({ name: p.name, lat: p.latitude, lon: p.longitude, timezone: p.timezone })}
                          style={{ padding: '4px 8px', fontSize: '10.5px', borderBottom: '1px solid var(--border)', cursor: 'pointer', display: 'flex', justifyContent: 'space-between' }}
                        >
                          <span style={{ fontWeight: 600 }}>{p.name}, {p.admin1 || p.country_code}</span>
                          <span style={{ color: 'var(--text-muted)', fontSize: '9.5px' }}>{p.timezone}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {plottedTransit ? (
                <div style={{ width: '100%', maxWidth: '310px', aspectRatio: '1 / 1' }}>
                  {chartStyle === 'north' ? (
                    <NorthIndianChart
                      id="dashboard-transit-chart"
                      state={plottedTransit}
                      lang={lang}
                      showDegrees={showDegrees}
                      rahuKetuExaltation={rahuKetuExaltation}
                      compact
                    />
                  ) : (
                    <SouthIndianChart
                      id="dashboard-transit-chart"
                      state={plottedTransit}
                      lang={lang}
                      showDegrees={showDegrees}
                      rahuKetuExaltation={rahuKetuExaltation}
                      centerLabel="GOCHAR"
                      compact
                    />
                  )}
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '240px', color: transitError ? 'var(--danger)' : 'var(--text-muted)', fontSize: '12px', gap: '8px' }}>
                  <span>{isLoadingTransit ? 'Loading transit sky...' : transitError || 'No transit data available'}</span>
                  {transitError && (
                    <button type="button" onClick={() => fetchTransitSky(transitDateTime)} style={{ fontSize: '11px' }}>
                      Retry
                    </button>
                  )}
                </div>
              )}
            </div>
          ) : (
            <BhavaChalitSection
              kundali={kundali}
              baseState={chartData?.state}
              chartStyle={chartStyle}
              lang={lang}
              showDegrees={showDegrees}
              rahuKetuExaltation={rahuKetuExaltation}
            />
          )}
        </div>
      </div>

      {/* =========================================================================
          ROW 3: Planetary Positions & State (Merged from Chart Section)
          ========================================================================= */}
      {chartData?.state && (
        <PlanetTable
          state={chartData.state}
          t={t}
          lang={lang}
          dignities={chartData.core_chart?.dignities}
        />
      )}

      {/* =========================================================================
          ROW 4: Core Chart Sub-Tabs (Bhavas 1-12, Dignity & Maitri, Karakas, Special Lagnas & Upagrahas)
          ========================================================================= */}
      {chartData?.core_chart && (
        <CoreChartSection
          coreChart={chartData.core_chart}
          lang={lang}
        />
      )}

      {/* =========================================================================
          ROW 5: Complete Ashtakavarga System (SAV, BAV, Prastara 8x12, Shodhana & Pindas)
          ========================================================================= */}
      <AshtakavargaWorkbench
        kundali={kundali}
        lang={lang}
        chartStyle={chartStyle}
        ascRashi={chartData?.state.ascendant_rashi || 1}
        preloadedData={ashtakavargaData}
        isLoadingExternal={isLoadingAv}
        externalError={avError}
        onRetry={loadAshtakavarga}
      />
    </div>
  );
};
