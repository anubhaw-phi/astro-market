import React, { useState, useEffect, useMemo } from 'react';
import { Shield, BarChart3, Info, HelpCircle, Layers, ArrowUpDown, ArrowUp, ArrowDown } from 'lucide-react';
import { API_BASE } from '../services/api';
import { ScrollableTabBar } from './ScrollableTabBar';
import { formatGraha, formatRashi, formatNakshatra, formatDignity, formatStrengthTier } from '../i18n/jyotishaGlossary';

const NODE_PILLAR_HI: Record<string, string> = {
  'Dispositor Shadbala & Dignity': 'राशिस्वामी षड्बल एवं स्थिति',
  'D1 Sign Dignity': 'D1 राशि स्थिति',
  'House Placement & SAV Potency': 'भाव स्थिति एवं SAV क्षमता',
  'D9 Navamsha Dignity & Graha Drishti': 'D9 नवांश एवं ग्रह दृष्टि',
};

const NODE_TENDENCY_HI: Record<string, string> = {
  'Disciplined / Effort-Driven': 'अनुशासित / परिश्रम-प्रधान',
  'Balanced / Mixed': 'संतुलित / मिश्रित',
  'Naturally Supportive': 'सहज सहायक / शुभ',
  'Karmic / Challenging': 'कर्म-प्रधान / संघर्षपूर्ण',
};

interface StrengthTabProps {
  kundali: any;
  lang?: string;
  activeTz?: string;
}

const PLANET_ORDER = ['sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn'] as const;

const PLANET_META: Record<string, { en: string; hi: string; glyph: string }> = {
  sun: { en: 'Sun', hi: 'सूर्य', glyph: '☉' },
  moon: { en: 'Moon', hi: 'चन्द्र', glyph: '☽' },
  mars: { en: 'Mars', hi: 'मंगल', glyph: '♂' },
  mercury: { en: 'Mercury', hi: 'बुध', glyph: '☿' },
  jupiter: { en: 'Jupiter', hi: 'गुरु', glyph: '♃' },
  venus: { en: 'Venus', hi: 'शुक्र', glyph: '♀' },
  saturn: { en: 'Saturn', hi: 'शनि', glyph: '♄' },
  rahu: { en: 'Rahu', hi: 'राहु', glyph: '☊' },
  ketu: { en: 'Ketu', hi: 'केतु', glyph: '☋' },
};

const getPlanetLabel = (p: string, lang: string) => {
  const m = PLANET_META[p.toLowerCase()];
  if (!m) return p;
  return lang === 'hi' ? m.hi : m.en;
};

type PlanetSortKey = 'default' | 'rank' | 'strength_pct' | 'ishta' | 'kashta';
type BhavaSortKey = 'bhava' | 'rank' | 'total' | 'drishti';
type SortDir = 'asc' | 'desc';

interface SortHeaderProps {
  label: string;
  active: boolean;
  dir: SortDir;
  onClick: () => void;
  align?: 'left' | 'right' | 'center';
  title?: string;
}

const SortHeaderBtn: React.FC<SortHeaderProps> = ({
  label,
  active,
  dir,
  onClick,
  align = 'right',
  title,
}) => (
  <button
    type="button"
    onClick={onClick}
    title={title}
    style={{
      border: 'none',
      background: 'transparent',
      padding: '0',
      margin: 0,
      width: '100%',
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: align === 'left' ? 'flex-start' : align === 'center' ? 'center' : 'flex-end',
      gap: '4px',
      fontSize: 'inherit',
      fontWeight: active ? 700 : 600,
      color: active ? 'var(--accent)' : 'inherit',
      cursor: 'pointer',
    }}
  >
    <span>{label}</span>
    {active ? (
      dir === 'asc' ? <ArrowUp size={11} /> : <ArrowDown size={11} />
    ) : (
      <ArrowUpDown size={11} style={{ opacity: 0.45 }} />
    )}
  </button>
);

interface ComparativeBarRowProps {
  testId?: string;
  left: React.ReactNode;
  right: React.ReactNode;
  barPct: number;
  barColor: string;
  thresholdLeftPct?: number;
  thresholdTitle?: string;
}

const ComparativeBarRow: React.FC<ComparativeBarRowProps> = ({
  testId,
  left,
  right,
  barPct,
  barColor,
  thresholdLeftPct,
  thresholdTitle,
}) => (
  <div data-testid={testId} style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: '8px', fontSize: '12px', flexWrap: 'wrap' }}>
      <span style={{ fontWeight: 600 }}>{left}</span>
      <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text)' }}>{right}</span>
    </div>
    <div
      style={{
        position: 'relative',
        height: '12px',
        background: 'var(--surface-2)',
        border: '1px solid var(--border)',
        borderRadius: 'var(--radius-sm)',
        overflow: 'hidden',
      }}
    >
      {thresholdLeftPct !== undefined && (
        <div
          style={{
            position: 'absolute',
            top: 0,
            bottom: 0,
            left: `${thresholdLeftPct}%`,
            width: '2px',
            background: 'var(--text)',
            opacity: 0.45,
            zIndex: 2,
          }}
          title={thresholdTitle}
        />
      )}
      <div
        style={{
          height: '100%',
          width: `${Math.min(100, Math.max(0, barPct))}%`,
          background: barColor,
          borderRadius: 'var(--radius-sm)',
          transition: 'width 0.3s ease',
        }}
      />
    </div>
  </div>
);

export const StrengthTab: React.FC<StrengthTabProps> = ({ kundali, lang = 'en' }) => {
  const [data, setData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [activeSubTab, setActiveSubTab] = useState<'overview' | 'planets' | 'bhavas'>('overview');
  const [showInfo, setShowInfo] = useState<boolean>(false);
  const [showNodalMethodology, setShowNodalMethodology] = useState<boolean>(false);

  const [planetSort, setPlanetSort] = useState<{ key: PlanetSortKey; dir: SortDir }>({
    key: 'default',
    dir: 'asc',
  });
  const [bhavaSort, setBhavaSort] = useState<{ key: BhavaSortKey; dir: SortDir }>({
    key: 'bhava',
    dir: 'asc',
  });
  const [overviewBhavaOrder, setOverviewBhavaOrder] = useState<'rank' | 'house'>('rank');

  useEffect(() => {
    if (!kundali?.id) return;
    setIsLoading(true);
    setError(null);

    fetch(`${API_BASE}/kundalis/${kundali.id}/shadbala?lang=${encodeURIComponent(lang || 'en')}`)
      .then(async (res) => {
        if (!res.ok) {
          const errJson = await res.json().catch(() => null);
          throw new Error(errJson?.detail || `Server error (${res.status}): Failed to load strength data`);
        }
        return res.json();
      })
      .then((resData) => setData(resData))
      .catch((err) => setError(err.message || 'Error loading strength data'))
      .finally(() => setIsLoading(false));
  }, [kundali, lang]);

  const getStrengthPct = (p: any): number =>
    typeof p?.strength_pct === 'number' ? p.strength_pct : Math.round((p?.ratio ?? 0) * 1000) / 10;

  const sortedPlanets = useMemo(() => {
    if (!data?.planets) return [];
    const list = PLANET_ORDER.map((pName) => data.planets[pName]).filter(Boolean);
    if (planetSort.key === 'default') return list;

    return [...list].sort((a, b) => {
      let diff = 0;
      if (planetSort.key === 'rank') {
        diff = a.relative_rank - b.relative_rank;
      } else if (planetSort.key === 'strength_pct') {
        diff = getStrengthPct(a) - getStrengthPct(b);
      } else if (planetSort.key === 'ishta') {
        diff = a.ishta_phala - b.ishta_phala;
      } else if (planetSort.key === 'kashta') {
        diff = a.kashta_phala - b.kashta_phala;
      }
      return planetSort.dir === 'asc' ? diff : -diff;
    });
  }, [data, planetSort]);

  const sortedBhavas = useMemo(() => {
    if (!data?.bhavas) return [];
    return [...data.bhavas].sort((a: any, b: any) => {
      let diff = 0;
      if (bhavaSort.key === 'bhava') {
        diff = a.bhava - b.bhava;
      } else if (bhavaSort.key === 'rank') {
        diff = a.relative_rank - b.relative_rank;
      } else if (bhavaSort.key === 'total') {
        diff = a.total_bhava_bala - b.total_bhava_bala;
      } else if (bhavaSort.key === 'drishti') {
        diff = a.bhavdrishti_bala - b.bhavdrishti_bala;
      }
      return bhavaSort.dir === 'asc' ? diff : -diff;
    });
  }, [data, bhavaSort]);

  const togglePlanetSort = (key: PlanetSortKey, defaultDir: SortDir) => {
    if (key === 'default') {
      setPlanetSort({ key: 'default', dir: 'asc' });
      return;
    }
    setPlanetSort((prev) =>
      prev.key === key
        ? { key, dir: prev.dir === 'asc' ? 'desc' : 'asc' }
        : { key, dir: defaultDir }
    );
  };

  const toggleBhavaSort = (key: BhavaSortKey, defaultDir: SortDir) => {
    setBhavaSort((prev) =>
      prev.key === key
        ? { key, dir: prev.dir === 'asc' ? 'desc' : 'asc' }
        : { key, dir: defaultDir }
    );
  };

  if (isLoading) {
    return (
      <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)' }}>
        {lang === 'hi' ? 'ग्रह बल (षड्बल एवं भाव बल) की गणना हो रही है...' : 'Loading planetary strength (Shadbala & Bhava Bala)...'}
      </div>
    );
  }

  if (error || !data) {
    return (
      <div style={{ padding: 'var(--space-4)', color: 'var(--danger)', textAlign: 'center' }}>
        {error || (lang === 'hi' ? 'बल विवरण उपलब्ध नहीं है' : 'No strength data available')}
      </div>
    );
  }

  const planetsList = PLANET_ORDER.map((p) => data.planets[p]).filter(Boolean);
  // Max % for visual bar scaling (typically ~160%)
  const maxPct = Math.max(...planetsList.map((p) => getStrengthPct(p)), 160);
  const maxHouseVirupas = Math.max(...data.bhavas.map((b: any) => b.total_bhava_bala), 1);

  return (
    <div
      data-testid="strength-tab-root"
      style={{
        flex: '1 1 0',
        minHeight: 0,
        display: 'flex',
        flexDirection: 'column',
        gap: 'var(--space-3)',
        overflow: 'hidden',
      }}
    >
      {/* Fixed Header: Title + Subtabs + Info Banner + 4 KPI Cards */}
      <div
        data-testid="strength-fixed-header"
        style={{
          flexShrink: 0,
          display: 'flex',
          flexDirection: 'column',
          gap: 'var(--space-2)',
        }}
      >
        {/* Top Header & Unified Tablist */}
        <div className="panel">
          <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Shield size={15} color="var(--accent)" />
              <span style={{ fontWeight: 700, fontSize: '13px' }}>
                {lang === 'hi' ? 'षड्बल एवं भाव बल विश्लेषण' : 'Planetary & House Strength (Shadbala & Bhava Bala)'}
              </span>
            </div>

            <button
              type="button"
              onClick={() => setShowInfo(!showInfo)}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11.5px', padding: '3px 8px', background: showInfo ? 'var(--accent-subtle)' : 'var(--surface)' }}
            >
              <Info size={13} />
              <span>{lang === 'hi' ? 'षड्बल निर्देशिका' : 'Strength Guide'}</span>
            </button>
          </div>

          <ScrollableTabBar className="workbench-tablist" role="tablist" aria-label="Strength Sections">
            <button
              type="button"
              role="tab"
              aria-selected={activeSubTab === 'overview'}
              className="workbench-tab"
              onClick={() => setActiveSubTab('overview')}
            >
              {lang === 'hi' ? 'षड्बल तुलना (अवलोकन)' : 'Comparative Strength'}
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeSubTab === 'planets'}
              className="workbench-tab"
              onClick={() => setActiveSubTab('planets')}
            >
              {lang === 'hi' ? 'षड्बल घटक (६ बल)' : 'Planet Components'}
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeSubTab === 'bhavas'}
              className="workbench-tab"
              onClick={() => setActiveSubTab('bhavas')}
            >
              {lang === 'hi' ? 'भाव बल (१२ भाव)' : 'Bhava Bala (12 Houses)'}
            </button>
          </ScrollableTabBar>
        </div>

        {/* Info Panel (EN / HI) */}
        {showInfo && (
          <div className="info-banner-note" style={{ maxHeight: '24vh', overflowY: 'auto' }}>
            <div style={{ fontWeight: 700, marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <HelpCircle size={14} />
              <span>{lang === 'hi' ? 'षड्बल एवं भाव बल शास्त्रीय आधार' : 'Classical Shadbala & Bhava Bala Guide'}</span>
            </div>
            {lang === 'hi' ? (
              <div>
                षड्बल महर्षि पाराशर (बृहत्पाराशर होराशास्त्र, अध्याय २७-२९) द्वारा प्रतिपादित ग्रहों के ६ प्रकार के बलों (स्थान, दिग्, काल, चेष्टा, नैसर्गिक, दृग्) का योग है।
                प्रत्येक ग्रह की न्यूनतम आवश्यकता (रूप में: सूर्य ६.५, चन्द्र ६.०, मंगल ५.०, बुध ७.०, गुरु ६.५, शुक्र ५.५, शनि ५.०) निर्धारित है; सामर्थ्य % = (रूप / न्यूनतम आवश्यकता) × १००। १००% या अधिक होने पर ग्रह पूर्ण बली माना जाता है। सूर्य एवं चन्द्र का चेष्टा बल उनके द्विगुणित अयन व पक्ष बल में समाहित रहता है।
                भाव बल (अध्याय ३०) भावाधिपति बल, भाव दिग्बल एवं भाव दृष्टि बल का योग है।
              </div>
            ) : (
              <div>
                Shadbala represents the 6-fold source of planetary strength codified in Brihat Parashara Hora Shastra (BPHS Ch. 27–29): Sthana, Dig, Kaala, Chesta, Naisargika, and Drik.
                Strength % = (Rupas / Minimum Requirement) × 100 (≥ 100% indicates adequate strength; BPHS Ch. 27 minimums: Sun 6.5, Moon 6.0, Mars 5.0, Mercury 7.0, Jupiter 6.5, Venus 5.5, Saturn 5.0 Rupas). Per BPHS Ch. 27 v. 18, Sun and Moon Cheshta Bala are already folded into doubled Ayana and Paksha Bala inside Kaala Bala. Bhava Bala (BPHS Ch. 30) sums Bhavadhipati, Bhavdig, and Bhavdrishti Bala.
              </div>
            )}
          </div>
        )}

        {/* Chart Facts Bar (omitted in Comparative Strength where all bars are already ranked) */}
        {activeSubTab !== 'overview' && (
          <div className="kpi-grid-4">
            <div className="kpi-card">
              <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{lang === 'hi' ? 'सर्वाधिक बली ग्रह' : 'Strongest Planet'}</div>
              <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--accent)', textTransform: 'capitalize' }}>
                {getPlanetLabel(data.strongest_planet, lang)} ({getStrengthPct(data.planets[data.strongest_planet]).toFixed(0)}%)
              </div>
            </div>
            <div className="kpi-card">
              <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{lang === 'hi' ? 'न्यूनतम बली ग्रह' : 'Weakest Planet'}</div>
              <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'capitalize' }}>
                {getPlanetLabel(data.weakest_planet, lang)} ({getStrengthPct(data.planets[data.weakest_planet]).toFixed(0)}%)
              </div>
            </div>
            <div className="kpi-card">
              <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{lang === 'hi' ? 'सर्वाधिक बली भाव' : 'Strongest House'}</div>
              <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--accent)' }}>
                {lang === 'hi' ? `भाव ${data.strongest_bhava}` : `House ${data.strongest_bhava}`} ({data.bhavas.find((b: any) => b.bhava === data.strongest_bhava)?.total_bhava_bala} v)
              </div>
            </div>
            <div className="kpi-card">
              <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{lang === 'hi' ? 'न्यूनतम बली भाव' : 'Weakest House'}</div>
              <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--text-muted)' }}>
                {lang === 'hi' ? `भाव ${data.weakest_bhava}` : `House ${data.weakest_bhava}`} ({data.bhavas.find((b: any) => b.bhava === data.weakest_bhava)?.total_bhava_bala} v)
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Scrollable Body: Only Charts & Tables Scroll */}
      <div
        data-testid="strength-scroll-body"
        style={{
          flex: '1 1 0',
          minHeight: 0,
          overflowY: 'auto',
          width: '100%',
        }}
      >
        <div className="workbench-section-stack" style={{ paddingBottom: 'var(--space-2)', width: '100%' }}>
      {/* SUBTAB 1: COMPARATIVE BARS (Row 1: 7 Grahas + Rahu/Ketu | Row 2: 12 Bhavas) */}
      {activeSubTab === 'overview' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', width: '100%' }}>
          {/* Row 1: Responsive 2-Column Layout (Col 1: 7 Planets, Col 2: Rahu & Ketu) */}
          <div
            data-testid="overview-row-1-grid"
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 440px), 1fr))',
              gap: 'var(--space-3)',
              alignItems: 'stretch',
            }}
          >
            {/* Col 1: 7 Classical Planets Shadbala % */}
            <div className="panel" data-testid="overview-planets-bars" style={{ minWidth: 0, display: 'flex', flexDirection: 'column' }}>
              <div className="panel-header">
                <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <BarChart3 size={15} color="var(--accent)" />
                  {lang === 'hi' ? 'ग्रह षड्बल सामर्थ्य % (न्यूनतम आवश्यकता के सापेक्ष)' : 'Planetary Shadbala Strength % (vs Minimum Req)'}
                </span>
                <span className="badge">
                  {lang === 'hi' ? 'सीमा = 100%' : 'Threshold = 100%'}
                </span>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', padding: 'var(--space-3)' }}>
                {[...planetsList]
                  .sort((a, b) => getStrengthPct(b) - getStrengthPct(a))
                  .map((p) => {
                    const sPct = getStrengthPct(p);
                    const pct = Math.min(100, Math.round((sPct / maxPct) * 100));
                    const thresholdPct = Math.round((100.0 / maxPct) * 100);
                    const isAdequate = sPct >= 100.0;

                    return (
                      <ComparativeBarRow
                        key={p.planet}
                        left={
                          <span style={{ textTransform: 'capitalize' }}>
                            {lang === 'hi'
                              ? `क्रमांक ${p.relative_rank} — ${getPlanetLabel(p.planet, lang)}`
                              : `Rank #${p.relative_rank} — ${getPlanetLabel(p.planet, lang)}`}
                          </span>
                        }
                        right={`${sPct.toFixed(0)}% (${p.shadbala_rupas.toFixed(2)} / ${p.minimum_requirement.toFixed(1)} ${lang === 'hi' ? 'रूप' : 'Rupas'})`}
                        barPct={pct}
                        barColor={isAdequate ? 'var(--accent)' : 'var(--text-muted)'}
                        thresholdLeftPct={thresholdPct}
                        thresholdTitle={lang === 'hi' ? '100% न्यूनतम आवश्यकता' : '100% Minimum Requirement'}
                      />
                    );
                  })}
              </div>
            </div>

            {/* Col 2: Rahu & Ketu (Chaya Grahas) on 100% Full Bar Scale */}
            {data.nodal_strengths && (data.nodal_strengths.rahu || data.nodal_strengths.ketu) && (
              <div className="panel" data-testid="overview-nodal-bars" style={{ minWidth: 0, display: 'flex', flexDirection: 'column' }}>
                <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
                  <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <BarChart3 size={15} color="var(--accent)" />
                    {lang === 'hi'
                      ? 'छाया ग्रह सामर्थ्य % (राहु एवं केतु — १००% पैमाना)'
                      : 'Chaya Graha Strength % (Rahu & Ketu — 100% Scale)'}
                  </span>
                  <span className="badge">
                    {lang === 'hi' ? 'पूर्ण बार = 100% · सबल ≥ 65%' : 'Full Bar = 100% · Strong ≥ 65%'}
                  </span>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: 'var(--space-3)', flex: 1, justifyContent: 'space-between' }}>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    {(['rahu', 'ketu'] as const)
                      .map((k) => data.nodal_strengths[k])
                      .filter(Boolean)
                      .sort((a: any, b: any) => (b.composite_pct ?? 0) - (a.composite_pct ?? 0))
                      .map((ns: any, idx: number) => {
                        const pct = Math.min(100, Math.max(0, Number(ns.composite_pct ?? 0)));
                        const nodeKey = String(ns.planet).toLowerCase();
                        const meta = PLANET_META[nodeKey];
                        const barColor =
                          pct >= 65
                            ? 'var(--success)'
                            : pct >= 45
                            ? 'var(--accent)'
                            : 'var(--danger)';

                        return (
                          <div key={nodeKey} style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                            <ComparativeBarRow
                              testId={`overview-nodal-row-${nodeKey}`}
                              left={
                                <>
                                  {meta?.glyph || ''} {lang === 'hi' ? `क्रम #${idx + 1}` : `Rank #${idx + 1}`} — {getPlanetLabel(nodeKey, lang)}
                                  <span style={{ color: 'var(--text-muted)', fontWeight: 400, fontSize: '11px', marginLeft: '6px' }}>
                                    ({formatRashi(ns.d1_sign, lang)} · {lang === 'hi' ? `भा${ns.house_num}` : `H${ns.house_num}`})
                                  </span>
                                </>
                              }
                              right={`${pct.toFixed(0)}% / 100% (${formatStrengthTier(ns.tier, lang)})`}
                              barPct={pct}
                              barColor={barColor}
                              thresholdLeftPct={65}
                              thresholdTitle={lang === 'hi' ? '65% सबल सीमा' : '65% Strong Threshold'}
                            />
                            <div
                              style={{
                                fontSize: '11px',
                                color: 'var(--text-muted)',
                                background: 'var(--surface-2)',
                                border: '1px solid var(--border)',
                                borderRadius: 'var(--radius-sm)',
                                padding: '5px 8px',
                                display: 'flex',
                                flexWrap: 'wrap',
                                gap: '8px',
                              }}
                            >
                              <span>
                                <strong>{lang === 'hi' ? 'राशिस्वामी:' : 'Dispositor:'}</strong>{' '}
                                {getPlanetLabel(ns.dispositor_name, lang)} ({ns.dispositor_strength_pct?.toFixed(0)}%, H{ns.dispositor_house})
                              </span>
                              {ns.result_tendency && (
                                <span>
                                  <strong>{lang === 'hi' ? 'प्रवृत्ति:' : 'Tendency:'}</strong>{' '}
                                  {lang === 'hi' ? (NODE_TENDENCY_HI[ns.result_tendency] || ns.result_tendency) : ns.result_tendency}
                                </span>
                              )}
                            </div>
                          </div>
                        );
                      })}
                  </div>

                  <div style={{ fontSize: '11px', color: 'var(--text-muted)', borderTop: '1px solid var(--border)', paddingTop: '8px' }}>
                    {lang === 'hi'
                      ? 'राहु-केतु का मूल्यांकन ४ पाराशरी स्तंभों (राशिस्वामी 45%, D1 20%, भाव/SAV 20%, D9/दृष्टि 15%) पर १००% पैमाने पर आधारित है।'
                      : 'Evaluated on a 0–100% 4-pillar index (Dispositor 45%, D1 20%, House/SAV 20%, D9/Drishti 15%). View full breakdown in Planet Components.'}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Row 2: 12 Houses Bhava Bala with Separate Serial Rank & Clean House Box */}
          {Array.isArray(data.bhavas) && data.bhavas.length > 0 && (
            <div className="panel" data-testid="overview-bhava-bars" style={{ width: '100%' }}>
              <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
                <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Shield size={15} color="var(--accent)" />
                  {lang === 'hi'
                    ? 'द्वादश भाव बल सामर्थ्य % (१००% = सर्वाधिक बली भाव)'
                    : 'Twelve House Strength % (Bhava Bala — 100% Relative Scale)'}
                </span>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                  <div className="segmented-group" role="group" aria-label="Overview House Order">
                    <button
                      type="button"
                      className="segmented-btn"
                      aria-pressed={overviewBhavaOrder === 'rank'}
                      onClick={() => setOverviewBhavaOrder('rank')}
                    >
                      {lang === 'hi' ? 'रैंक #1–#12' : 'Rank #1–#12'}
                    </button>
                    <button
                      type="button"
                      className="segmented-btn"
                      aria-pressed={overviewBhavaOrder === 'house'}
                      onClick={() => setOverviewBhavaOrder('house')}
                    >
                      {lang === 'hi' ? 'भाव 1–12' : 'House 1–12'}
                    </button>
                  </div>
                  <span className="badge">
                    {lang === 'hi' ? 'पूर्ण बार = 100% (शीर्ष भाव)' : 'Full Bar = 100% (Rank #1 House)'}
                  </span>
                </div>
              </div>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 360px), 1fr))',
                  gap: '10px 16px',
                  padding: 'var(--space-3)',
                }}
              >
                {[...data.bhavas]
                  .sort((a: any, b: any) =>
                    overviewBhavaOrder === 'rank'
                      ? a.relative_rank - b.relative_rank
                      : a.bhava - b.bhava
                  )
                  .map((b: any) => {
                    const relPct = Math.min(100, Math.max(0, (b.total_bhava_bala / maxHouseVirupas) * 100));
                    const isTop3 = b.relative_rank <= 3;
                    const barColor =
                      isTop3
                        ? 'var(--success)'
                        : relPct >= 75
                        ? 'var(--accent)'
                        : 'var(--text-muted)';

                    return (
                      <div
                        key={b.bhava}
                        data-testid={`overview-bhava-row-${b.bhava}`}
                        style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 }}
                      >
                        {/* Separate Serial Rank Badge */}
                        <span
                          data-testid={`overview-bhava-rank-${b.bhava}`}
                          style={{
                            minWidth: '34px',
                            textAlign: 'right',
                            fontFamily: 'var(--font-mono)',
                            fontSize: '12.5px',
                            fontWeight: 800,
                            color: b.relative_rank === 1 ? 'var(--accent)' : isTop3 ? 'var(--success)' : 'var(--text-muted)',
                            flexShrink: 0,
                          }}
                        >
                          #{b.relative_rank}.
                        </span>

                        {/* Clean House Card Box */}
                        <div
                          style={{
                            flex: 1,
                            minWidth: 0,
                            background: 'var(--surface-2)',
                            border: `1px solid ${isTop3 ? 'var(--border)' : 'var(--border)'}`,
                            borderRadius: 'var(--radius-sm)',
                            padding: '7px 10px',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '5px',
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: '8px', fontSize: '12px', flexWrap: 'wrap' }}>
                            <span style={{ fontWeight: 700, color: 'var(--text)' }}>
                              {lang === 'hi' ? `भाव ${b.bhava}` : `House ${b.bhava}`}
                              <span style={{ fontWeight: 500, fontSize: '11px', color: 'var(--text-muted)', marginLeft: '6px' }}>
                                ({getPlanetLabel(b.ruler, lang)})
                              </span>
                            </span>
                            <span style={{ fontFamily: 'var(--font-mono)', fontSize: '11.5px', color: 'var(--text)' }}>
                              <strong>{relPct.toFixed(0)}%</strong>{' '}
                              <span style={{ color: 'var(--text-muted)', fontSize: '10.5px' }}>
                                ({b.total_bhava_bala.toFixed(1)} v · {b.bhava_rupas.toFixed(2)} {lang === 'hi' ? 'रूप' : 'R'})
                              </span>
                            </span>
                          </div>

                          <div
                            style={{
                              height: '9px',
                              background: 'var(--surface)',
                              border: '1px solid var(--border)',
                              borderRadius: '4px',
                              overflow: 'hidden',
                            }}
                          >
                            <div
                              style={{
                                height: '100%',
                                width: `${relPct}%`,
                                background: barColor,
                                borderRadius: '4px',
                                transition: 'width 0.3s ease',
                              }}
                            />
                          </div>
                        </div>
                      </div>
                    );
                  })}
              </div>
            </div>
          )}
        </div>
      )}

      {/* SUBTAB 2: PLANETARY COMPONENTS BREAKDOWN */}
      {activeSubTab === 'planets' && (
        <div className="panel">
          <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
            <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Layers size={15} color="var(--accent)" />
              {lang === 'hi' ? 'षड्बल घटक विवरण (विरूपा एवं रूप)' : 'Shadbala Component Details (Virupas & Rupas)'}
            </span>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'ग्रह क्रम चुनें' : 'Planet Sort Order'}>
                <button
                  type="button"
                  className="segmented-btn"
                  aria-pressed={planetSort.key === 'default'}
                  onClick={() => togglePlanetSort('default', 'asc')}
                >
                  {lang === 'hi' ? 'सूर्य → शनि' : 'Sun → Saturn'}
                </button>
                <button
                  type="button"
                  className="segmented-btn"
                  aria-pressed={planetSort.key === 'rank'}
                  onClick={() => togglePlanetSort('rank', 'asc')}
                >
                  {lang === 'hi' ? 'रैंक #1–#7' : 'Rank #1–#7'}
                </button>
              </div>
              <span
                style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: 'var(--text-muted)' }}
                title={
                  lang === 'hi'
                    ? 'बृहत्पाराशर होराशास्त्र अ. 28: इष्ट फल = √(उच्च × चेष्टा) [शुभता/सुगमता]; कष्ट फल = √((60−उच्च) × (60−चेष्टा)) [श्रम/संघर्ष]।'
                    : 'BPHS Ch. 28: Ishta Phala = √(Ochcha × Cheshta) reflects grace/ease; Kashta Phala = √((60−Ochcha) × (60−Cheshta)) reflects friction/effort.'
                }
              >
                <Info size={12} />
                <span>{lang === 'hi' ? 'इष्ट = सुगमता · कष्ट = संघर्ष (BPHS 28)' : 'Ishta = Grace · Kashta = Friction (BPHS Ch. 28)'}</span>
              </span>
            </div>
          </div>

          <div className="data-table-scroll">
            <table className="tabular-nums" style={{ fontSize: '11.5px', textAlign: 'right' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left' }}>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'ग्रह' : 'Planet'}
                      active={planetSort.key === 'default'}
                      dir="asc"
                      align="left"
                      onClick={() => togglePlanetSort('default', 'asc')}
                      title={lang === 'hi' ? 'सूर्य से शनि क्रम में रीसेट करें' : 'Reset to classical Sun → Saturn order'}
                    />
                  </th>
                  <th>{lang === 'hi' ? 'स्थान' : 'Sthana'}</th>
                  <th>{lang === 'hi' ? 'दिग्' : 'Dig'}</th>
                  <th>{lang === 'hi' ? 'काल' : 'Kaala'}</th>
                  <th title={lang === 'hi' ? 'सूर्य/चन्द्र चेष्टा उनके द्विगुणित अयन/पक्ष बल में समाहित है' : 'Sun & Moon Cheshta are folded into doubled Ayana/Paksha in Kaala Bala'}>
                    {lang === 'hi' ? 'चेष्टा' : 'Chesta'}
                  </th>
                  <th>{lang === 'hi' ? 'नैसर्गिक' : 'Naisargika'}</th>
                  <th>{lang === 'hi' ? 'दृग्' : 'Drik'}</th>
                  <th>{lang === 'hi' ? 'कुल (v)' : 'Total (v)'}</th>
                  <th>{lang === 'hi' ? 'रूप' : 'Rupas'}</th>
                  <th>{lang === 'hi' ? 'अपेक्षित' : 'Req'}</th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'सामर्थ्य %' : 'Strength %'}
                      active={planetSort.key === 'strength_pct'}
                      dir={planetSort.dir}
                      onClick={() => togglePlanetSort('strength_pct', 'desc')}
                      title={lang === 'hi' ? 'सामर्थ्य % के अनुसार क्रमबद्ध करें' : 'Sort by Strength %'}
                    />
                  </th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'क्रमांक' : 'Rank'}
                      active={planetSort.key === 'rank'}
                      dir={planetSort.dir}
                      onClick={() => togglePlanetSort('rank', 'asc')}
                      title={lang === 'hi' ? 'क्रमांक के अनुसार क्रमबद्ध करें' : 'Sort by Rank'}
                    />
                  </th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'इष्ट' : 'Ishta'}
                      active={planetSort.key === 'ishta'}
                      dir={planetSort.dir}
                      onClick={() => togglePlanetSort('ishta', 'desc')}
                      title={lang === 'hi' ? 'इष्ट फल (शुभता/सुगमता) से क्रमबद्ध करें' : 'Sort by Ishta Phala (Grace / Ease)'}
                    />
                  </th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'कष्ट' : 'Kashta'}
                      active={planetSort.key === 'kashta'}
                      dir={planetSort.dir}
                      onClick={() => togglePlanetSort('kashta', 'desc')}
                      title={lang === 'hi' ? 'कष्ट फल (संघर्ष/कठिनाई) से क्रमबद्ध करें' : 'Sort by Kashta Phala (Friction / Hardship)'}
                    />
                  </th>
                  <th
                    style={{ textAlign: 'left', minWidth: '132px' }}
                    title={lang === 'hi' ? 'BPHS अ. 28: इष्ट बनाम कष्ट फल संतुलन' : 'BPHS Ch. 28: Ishta (Grace) vs. Kashta (Friction) Phala balance'}
                  >
                    {lang === 'hi' ? 'इष्ट बनाम कष्ट' : 'Ishta vs. Kashta'}
                  </th>
                </tr>
              </thead>
              <tbody>
                {sortedPlanets.map((p: any) => {
                  const pName = p.planet;
                  const meta = PLANET_META[pName] || { en: pName, hi: pName, glyph: '' };
                  const sPct = getStrengthPct(p);
                  const isStrong = sPct >= 100;
                  const ikTotal = Math.max(p.ishta_phala + p.kashta_phala, 0.01);
                  const ishtaShare = Math.round((p.ishta_phala / ikTotal) * 100);
                  const isBeneficDom = p.ishta_phala >= p.kashta_phala + 3.0;
                  const isStruggleDom = p.kashta_phala >= p.ishta_phala + 3.0;
                  const ikLabel = isBeneficDom
                    ? (lang === 'hi' ? 'शुभप्रद' : 'Benefic')
                    : isStruggleDom
                    ? (lang === 'hi' ? 'संघर्षशील' : 'Struggle')
                    : (lang === 'hi' ? 'संतुलित' : 'Balanced');

                  return (
                    <tr key={pName}>
                      <td style={{ textAlign: 'left', fontWeight: 600 }}>
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
                          <span style={{ color: 'var(--accent)', fontSize: '12.5px' }}>{meta.glyph}</span>
                          <span>{lang === 'hi' ? meta.hi : meta.en}</span>
                        </span>
                      </td>
                      <td>{p.sthana_bala.total_sthana_bala.toFixed(2)}</td>
                      <td>{p.dig_bala.toFixed(2)}</td>
                      <td>{p.kaala_bala.total_kaala_bala.toFixed(2)}</td>
                      <td style={{ color: pName === 'sun' || pName === 'moon' ? 'var(--text-muted)' : undefined }}>
                        {pName === 'sun' || pName === 'moon' ? '—' : p.chesta_bala.toFixed(2)}
                      </td>
                      <td>{p.naisargika_bala.toFixed(2)}</td>
                      <td style={{ color: p.drik_bala < 0 ? 'var(--danger)' : undefined }}>
                        {p.drik_bala.toFixed(2)}
                      </td>
                      <td style={{ fontWeight: 700, color: 'var(--accent)' }}>{p.total_shadbala.toFixed(2)}</td>
                      <td style={{ fontWeight: 700 }}>{p.shadbala_rupas.toFixed(2)}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{p.minimum_requirement.toFixed(1)}</td>
                      <td>
                        <span
                          style={{
                            display: 'inline-block',
                            padding: '1px 7px',
                            borderRadius: '10px',
                            fontSize: '11px',
                            fontWeight: 700,
                            background: isStrong ? 'var(--success-bg)' : 'var(--danger-bg)',
                            color: isStrong ? 'var(--success)' : 'var(--danger)',
                            border: `1px solid ${isStrong ? 'var(--success)' : 'var(--danger)'}`,
                          }}
                          title={
                            isStrong
                              ? (lang === 'hi' ? 'न्यूनतम आवश्यकता पूर्ण (≥ 100%)' : 'Meets BPHS minimum requirement (≥ 100%)')
                              : (lang === 'hi' ? 'न्यूनतम आवश्यकता से कम (< 100%)' : 'Below BPHS minimum requirement (< 100%)')
                          }
                        >
                          {sPct.toFixed(0)}%
                        </span>
                      </td>
                      <td style={{ fontWeight: 600 }}>#{p.relative_rank}</td>
                      <td style={{ color: 'var(--success)', fontWeight: 600 }}>{p.ishta_phala.toFixed(2)}</td>
                      <td style={{ color: 'var(--danger)', fontWeight: 600 }}>{p.kashta_phala.toFixed(2)}</td>
                      <td style={{ textAlign: 'left' }}>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '3px', minWidth: '124px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '10px' }}>
                            <span
                              style={{
                                fontWeight: 700,
                                color: isBeneficDom
                                  ? 'var(--success)'
                                  : isStruggleDom
                                  ? 'var(--warning)'
                                  : 'var(--text-muted)',
                              }}
                            >
                              {ikLabel}
                            </span>
                            <span style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                              {p.ishta_phala.toFixed(1)}/{p.kashta_phala.toFixed(1)}
                            </span>
                          </div>
                          <div
                            style={{
                              display: 'flex',
                              height: '6px',
                              width: '100%',
                              borderRadius: '3px',
                              overflow: 'hidden',
                              background: 'var(--surface-2)',
                              border: '1px solid var(--border)',
                            }}
                            title={`Ishta ${p.ishta_phala.toFixed(2)} (${ishtaShare}%) vs Kashta ${p.kashta_phala.toFixed(2)} (${100 - ishtaShare}%)`}
                          >
                            <div style={{ width: `${ishtaShare}%`, background: 'var(--success)' }} />
                            <div style={{ width: `${100 - ishtaShare}%`, background: 'var(--danger)', opacity: 0.85 }} />
                          </div>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* CHAYA GRAHA (RAHU & KETU) NODAL STRENGTH ASSESSMENT */}
      {activeSubTab === 'planets' && data.nodal_strengths && (data.nodal_strengths.rahu || data.nodal_strengths.ketu) && (
        <div className="panel" data-testid="chaya-graha-section">
          <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
            <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Shield size={15} color="var(--accent)" />
              {lang === 'hi'
                ? 'छाया ग्रह (राहु एवं केतु) बल मूल्यांकन'
                : 'Chaya Graha (Nodal) Strength Assessment'}
            </span>
            <span className="badge">
              {lang === 'hi' ? '4-स्तंभ सूचकांक (0–100%)' : '4-Pillar Composite Index (0–100%)'}
            </span>
          </div>

          <div style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {/* Side-by-side Rahu & Ketu cards */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))',
                gap: 'var(--space-3)',
              }}
            >
              {(['rahu', 'ketu'] as const).map((nodeKey) => {
                const ns = data.nodal_strengths?.[nodeKey];
                if (!ns) return null;

                const isRahu = nodeKey === 'rahu';
                const nodeGlyph = isRahu ? '☊' : '☋';
                const nodeLabel = isRahu ? (lang === 'hi' ? 'राहु (Rahu)' : 'Rahu') : (lang === 'hi' ? 'केतु (Ketu)' : 'Ketu');
                const tierColor =
                  ns.composite_pct >= 80
                    ? { bg: 'var(--success-bg)', fg: 'var(--success)', bd: 'var(--success)' }
                    : ns.composite_pct >= 65
                    ? { bg: 'var(--accent-subtle)', fg: 'var(--accent)', bd: 'var(--accent)' }
                    : ns.composite_pct >= 45
                    ? { bg: 'var(--warning-bg)', fg: 'var(--warning)', bd: 'var(--warning-border)' }
                    : { bg: 'var(--danger-bg)', fg: 'var(--danger)', bd: 'var(--danger)' };

                const ptsSumFormula = (ns.pillars || [])
                  .map((pl: any) => pl.weighted_points.toFixed(1))
                  .join(' + ');

                return (
                  <div
                    key={nodeKey}
                    data-testid={`nodal-card-${nodeKey}`}
                    style={{
                      background: 'var(--surface-2)',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius-md)',
                      padding: 'var(--space-3)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '10px',
                    }}
                  >
                    {/* Card Header */}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px', borderBottom: '1px solid var(--border)', paddingBottom: '8px' }}>
                      <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '14px', fontWeight: 700 }}>
                          <span style={{ color: 'var(--accent)', fontSize: '15px' }}>{nodeGlyph}</span>
                          <span>{nodeLabel}</span>
                        </div>
                        <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', marginTop: '2px' }}>
                          {formatRashi(ns.d1_sign, lang)} · {lang === 'hi' ? `भा${ns.house_num}` : `H${ns.house_num}`} · {formatNakshatra(ns.nakshatra_name, ns.pada, lang)}
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                        <span
                          style={{
                            fontFamily: 'var(--font-mono)',
                            fontSize: '15px',
                            fontWeight: 800,
                            padding: '2px 9px',
                            borderRadius: 'var(--radius)',
                            background: tierColor.bg,
                            color: tierColor.fg,
                            border: `1px solid ${tierColor.bd}`,
                          }}
                        >
                          {ns.composite_pct}%
                        </span>
                        <span
                          style={{
                            fontSize: '10.5px',
                            fontWeight: 700,
                            padding: '2px 7px',
                            borderRadius: '10px',
                            background: tierColor.bg,
                            color: tierColor.fg,
                            border: `1px solid ${tierColor.bd}`,
                          }}
                        >
                          {formatStrengthTier(ns.tier, lang)}
                        </span>
                      </div>
                    </div>

                    {/* Transparent 4-Pillar Breakdown Bars */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {(ns.pillars || []).map((pl: any) => {
                        const barColor =
                          pl.raw_score >= 70
                            ? 'var(--success)'
                            : pl.raw_score >= 50
                            ? 'var(--accent)'
                            : 'var(--danger)';
                        return (
                          <div key={pl.key} style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: '6px', fontSize: '11.5px' }}>
                              <span style={{ fontWeight: 600 }} title={pl.citation}>
                                {lang === 'hi' ? (NODE_PILLAR_HI[pl.name] || pl.name) : pl.name}{' '}
                                <span style={{ color: 'var(--text-muted)', fontWeight: 500 }}>({pl.weight_pct}%)</span>
                              </span>
                              <span style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', whiteSpace: 'nowrap' }}>
                                {pl.raw_score.toFixed(0)}/100 → <strong style={{ color: 'var(--accent)' }}>+{pl.weighted_points.toFixed(1)} pts</strong>
                              </span>
                            </div>
                            <div
                              style={{
                                height: '7px',
                                background: 'var(--surface)',
                                border: '1px solid var(--border)',
                                borderRadius: '4px',
                                overflow: 'hidden',
                              }}
                            >
                              <div
                                style={{
                                  width: `${Math.min(100, Math.max(0, pl.raw_score))}%`,
                                  height: '100%',
                                  background: barColor,
                                }}
                              />
                            </div>
                            <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                              {pl.summary} <span style={{ opacity: 0.75 }}>({pl.citation})</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>

                    {/* Audit Sum Line */}
                    <div
                      style={{
                        fontSize: '10.5px',
                        fontFamily: 'var(--font-mono)',
                        color: 'var(--text-muted)',
                        background: 'var(--surface)',
                        border: '1px solid var(--border)',
                        borderRadius: 'var(--radius-sm)',
                        padding: '4px 8px',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <span>{lang === 'hi' ? 'सूत्र योग:' : 'Weighted Sum:'}</span>
                      <strong style={{ color: 'var(--text)' }}>{ptsSumFormula} = {ns.composite_pct}%</strong>
                    </div>

                    {/* Key Factual Pills */}
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', fontSize: '11px' }}>
                      <span className="badge" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
                        {lang === 'hi' ? 'राशिस्वामी:' : 'Dispositor:'} {formatGraha(getPlanetLabel(ns.dispositor_name, lang), lang)} ({ns.dispositor_strength_pct.toFixed(0)}%, {lang === 'hi' ? `भा${ns.dispositor_house}` : `H${ns.dispositor_house}`}
                        {ns.dispositor_neecha_bhanga ? (lang === 'hi' ? ', नीचभंग' : ', Neecha Bhanga') : ''}
                        {ns.dispositor_combust ? (lang === 'hi' ? ', अस्त' : ', Combust') : ''})
                      </span>
                      <span className="badge" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
                        D1: {formatDignity(ns.d1_sign_dignity, lang)}
                      </span>
                      <span className="badge" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
                        {lang === 'hi' ? 'भाव SAV:' : 'House SAV:'} {ns.house_sav}/337
                      </span>
                      <span className="badge" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
                        D9: {formatRashi(ns.d9_sign, lang)} ({formatDignity(ns.d9_dignity, lang)})
                      </span>
                      <span className="badge" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
                        {lang === 'hi' ? 'दृष्टि/युति:' : 'Drishti/Conj:'}{' '}
                        {ns.aspects_and_conjunctions?.length
                          ? ns.aspects_and_conjunctions.join(', ')
                          : (lang === 'hi' ? 'कोई नहीं' : 'None')}
                      </span>
                    </div>

                    {/* Practitioner Insights Block */}
                    {(() => {
                      const tendency = ns.result_tendency || 'Balanced / Mixed';
                      const tendencyStyle =
                        tendency === 'Grace / Benefic-Aligned'
                          ? { bg: 'var(--success-bg)', fg: 'var(--success)', bd: 'var(--success)' }
                          : tendency === 'Disciplined / Effort-Driven'
                          ? { bg: 'var(--accent-subtle)', fg: 'var(--accent)', bd: 'var(--accent)' }
                          : tendency === 'Turbulent / Friction-Prone'
                          ? { bg: 'var(--danger-bg)', fg: 'var(--danger)', bd: 'var(--danger)' }
                          : { bg: 'var(--warning-bg)', fg: 'var(--warning)', bd: 'var(--warning-border)' };
                      const links: string[] = ns.arudha_and_special_links || [];

                      return (
                        <div
                          data-testid={`nodal-insights-${nodeKey}`}
                          style={{
                            background: 'var(--surface)',
                            border: '1px solid var(--border)',
                            borderRadius: 'var(--radius-sm)',
                            padding: '8px 10px',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '6px',
                            fontSize: '11px',
                            lineHeight: 1.45,
                          }}
                        >
                          <div
                            style={{
                              fontWeight: 700,
                              fontSize: '10.5px',
                              textTransform: 'uppercase',
                              letterSpacing: '0.04em',
                              color: 'var(--text-muted)',
                            }}
                          >
                            {lang === 'hi' ? 'ज्योतिषीय फल विश्लेषण' : 'Practitioner Insights'}
                          </div>

                          <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '6px' }}>
                              <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>
                                {lang === 'hi' ? 'फल प्रवृत्ति:' : 'Result Tendency:'}
                              </span>
                              <span
                                style={{
                                  fontSize: '10.5px',
                                  fontWeight: 700,
                                  padding: '1px 7px',
                                  borderRadius: '10px',
                                  background: tendencyStyle.bg,
                                  color: tendencyStyle.fg,
                                  border: `1px solid ${tendencyStyle.bd}`,
                                }}
                              >
                                {tendency}
                              </span>
                            </div>
                            {ns.tendency_reason && (
                              <div style={{ color: 'var(--text-muted)', fontSize: '10.5px' }}>
                                {ns.tendency_reason}
                              </div>
                            )}
                          </div>

                          <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                            <div>
                              <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>
                                {lang === 'hi' ? 'कार्यात्मक भूमिका:' : 'Functional Role:'}{' '}
                              </span>
                              <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                                {ns.functional_role || '—'}
                              </span>
                            </div>
                            <div>
                              <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>
                                {lang === 'hi' ? 'नक्षत्र स्वामी:' : 'Nakshatra Dispositor:'}{' '}
                              </span>
                              <span style={{ fontWeight: 600, color: 'var(--text)' }}>
                                {ns.nakshatra_lord_summary || '—'}
                              </span>
                            </div>
                          </div>

                          <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '5px' }}>
                            <span style={{ color: 'var(--text-muted)', fontWeight: 600 }}>
                              {lang === 'hi' ? 'आरूढ़ एवं विशेष लग्न संबंध:' : 'Arudha & Special Lagna Links:'}
                            </span>
                            {links.length > 0 ? (
                              links.map((lnk) => (
                                <span
                                  key={lnk}
                                  className="badge"
                                  style={{
                                    fontSize: '10px',
                                    borderColor: 'var(--accent)',
                                    background: 'var(--accent-subtle)',
                                    color: 'var(--accent)',
                                    fontWeight: 600,
                                  }}
                                >
                                  {lnk}
                                </span>
                              ))
                            ) : (
                              <span style={{ color: 'var(--text-muted)' }}>None</span>
                            )}
                          </div>
                        </div>
                      );
                    })()}
                  </div>
                );
              })}
            </div>

            {/* Collapsible Classical Basis & Formula Transparency Accordion */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div>
                <button
                  type="button"
                  data-testid="chaya-graha-methodology-toggle"
                  aria-expanded={showNodalMethodology}
                  onClick={() => setShowNodalMethodology((prev) => !prev)}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '6px 12px',
                    fontSize: '11.5px',
                    fontWeight: 600,
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border)',
                    background: 'var(--surface-2)',
                    color: 'var(--text)',
                    cursor: 'pointer',
                  }}
                >
                  <HelpCircle size={13} color="var(--accent)" />
                  <span>
                    {showNodalMethodology
                      ? lang === 'hi'
                        ? 'संदर्भ छुपाएँ ▴'
                        : 'Hide Reference ▴'
                      : lang === 'hi'
                      ? 'सूत्र एवं शास्त्रीय संदर्भ देखें ▾'
                      : 'Show Formula & Classical Audit Reference ▾'}
                  </span>
                </button>
              </div>

              {showNodalMethodology && (
                <div
                  data-testid="chaya-graha-methodology-box"
                  className="info-banner-note"
                  style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '11.5px', lineHeight: 1.5 }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700 }}>
                    <HelpCircle size={14} color="var(--accent)" />
                    <span>
                      {lang === 'hi'
                        ? 'शास्त्रीय स्पष्टीकरण एवं गणना पारदर्शिता (BPHS सूत्र)'
                        : 'Classical Basis & Formula Transparency (Independent Audit Reference)'}
                    </span>
                  </div>
                  <div>
                    <strong>1. {lang === 'hi' ? 'राहु-केतु षड्बल से पृथक क्यों हैं:' : 'Why Nodes Are Separate From Shadbala:'}</strong>{' '}
                    {lang === 'hi'
                      ? 'बृहत्पाराशर होराशास्त्र (अध्याय 27) के अनुसार राहु एवं केतु भौतिक पिण्ड नहीं अपितु गणितीय छाया बिन्दु (Chaya Grahas) हैं, अतः पारंपरिक विरूपा षड्बल केवल ७ ग्रहों (सूर्य–शनि) पर लागू होता है।'
                      : 'Per Brihat Parashara Hora Shastra (BPHS Ch. 27), Rahu and Ketu are mathematical shadow points (Chaya Grahas) without physical mass or declination, so classical Virupa Shadbala applies strictly to the 7 Grahas (Sun–Saturn).'}
                  </div>
                  <div>
                    <strong>2. {lang === 'hi' ? 'गणना सूत्र (4 भारित स्तंभ):' : 'How This Score Is Calculated (Exact Formula):'}</strong>{' '}
                    {lang === 'hi'
                      ? 'राशिस्वामी षड्बल 45% (BPHS 34.16) + D1 राशि स्थिति 20% (BPHS 47.34–36) + भाव व SAV क्षमता 20% (BPHS 34.17, 47.73) + D9 नवमांश व ग्रह दृष्टि 15% (BPHS 47.38)। जन्म समय की सूक्ष्म संवेदनशीलता और Mean/True नोड अंतर के कारण D60 एवं उच्च वर्गों को इस सूचकांक से बाहर रखा गया है (इनका मूल्यांकन विंशोपक बल में पृथक रूप से किया जाता है)।'
                      : 'Dispositor Shadbala & Dignity 45% (BPHS Ch. 34 v. 16) + D1 Sign Dignity 20% (BPHS Ch. 47 vv. 34–36) + House Placement & SAV Capacity 20% (BPHS Ch. 34 v. 17 & Ch. 47 v. 73) + D9 Navamsha & Graha Drishti 15% (BPHS Ch. 47 v. 38). Higher Vargas like D60 are intentionally excluded from this index due to sub-degree birth-time and mean/true node sensitivity (evaluated separately in Vimshopaka Bala).'}
                  </div>
                  <div>
                    <strong>3. {lang === 'hi' ? 'ज्योतिषीय मार्गदर्शन:' : 'Practitioner Guidance:'}</strong>{' '}
                    {lang === 'hi'
                      ? 'राहु/केतु दशाकाल में इस समग्र सूचकांक का उपयोग उनके राशिस्वामी के षड्बल तथा इष्ट/कष्ट फल के साथ एक व्यवस्थित सहायक मानदंड के रूप में करें।'
                      : "Treat this composite score as a structured decision aid alongside the Dispositor's own Shadbala and Ishta/Kashta Phala during Rahu/Ketu Dasha periods."}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* SUBTAB 3: BHAVA BALA */}
      {activeSubTab === 'bhavas' && (
        <div className="panel">
          <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
            <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Shield size={15} color="var(--accent)" />
              {lang === 'hi' ? 'द्वादश भाव बल विवरण (१२ भाव)' : 'Twelve House Potency (Bhava Bala)'}
            </span>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
              <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'भाव क्रम चुनें' : 'House Sort Order'}>
                <button
                  type="button"
                  className="segmented-btn"
                  aria-pressed={bhavaSort.key === 'bhava' && bhavaSort.dir === 'asc'}
                  onClick={() => setBhavaSort({ key: 'bhava', dir: 'asc' })}
                >
                  {lang === 'hi' ? 'क्रम: भाव 1–12' : 'Order: House 1–12'}
                </button>
                <button
                  type="button"
                  className="segmented-btn"
                  aria-pressed={bhavaSort.key === 'rank' && bhavaSort.dir === 'asc'}
                  onClick={() => setBhavaSort({ key: 'rank', dir: 'asc' })}
                >
                  {lang === 'hi' ? 'क्रम: रैंक #1–#12' : 'Order: Rank #1–#12'}
                </button>
              </div>
              <span
                style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: 'var(--text-muted)' }}
                title={
                  lang === 'hi'
                    ? 'सापेक्ष सामर्थ्य % कुण्डली के सर्वाधिक बली भाव (100%) की तुलना में है; BPHS में भाव बल की कोई निश्चित न्यूनतम सीमा नहीं है।'
                    : 'Rel. Strength % is normalized against the strongest house in this chart (100%); BPHS Ch. 27 does not define fixed minimum Rupas for houses.'
                }
              >
                <Info size={12} />
                <span>{lang === 'hi' ? 'सापेक्ष % = शीर्ष भाव के सापेक्ष' : 'Rel. % = vs. Strongest House'}</span>
              </span>
            </div>
          </div>

          <div className="data-table-scroll">
            <table className="tabular-nums" style={{ fontSize: '11.5px', textAlign: 'right' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left' }}>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'भाव' : 'House'}
                      active={bhavaSort.key === 'bhava'}
                      dir={bhavaSort.dir}
                      align="left"
                      onClick={() => toggleBhavaSort('bhava', 'asc')}
                      title={lang === 'hi' ? 'भाव संख्या के अनुसार क्रमबद्ध करें' : 'Sort by House number (1–12)'}
                    />
                  </th>
                  <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'भावेश' : 'Ruler'}</th>
                  <th>{lang === 'hi' ? 'भावाधिपति (v)' : 'Bhavadhipati (v)'}</th>
                  <th>{lang === 'hi' ? 'भावदिग् (v)' : 'Bhavdig (v)'}</th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'भावदृष्टि (v)' : 'Bhavdrishti (v)'}
                      active={bhavaSort.key === 'drishti'}
                      dir={bhavaSort.dir}
                      onClick={() => toggleBhavaSort('drishti', 'desc')}
                      title={lang === 'hi' ? 'भावदृष्टि बल से क्रमबद्ध करें (ऋणात्मक = अशुभ दृष्टि दबाव)' : 'Sort by Bhavdrishti (negative = malefic aspect pressure)'}
                    />
                  </th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'कुल भाव बल (v)' : 'Total Bhava Bala (v)'}
                      active={bhavaSort.key === 'total'}
                      dir={bhavaSort.dir}
                      onClick={() => toggleBhavaSort('total', 'desc')}
                      title={lang === 'hi' ? 'कुल भाव बल से क्रमबद्ध करें' : 'Sort by Total Bhava Bala'}
                    />
                  </th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'रूप' : 'Rupas'}
                      active={bhavaSort.key === 'total'}
                      dir={bhavaSort.dir}
                      onClick={() => toggleBhavaSort('total', 'desc')}
                      title={lang === 'hi' ? 'भाव बल (रूप) से क्रमबद्ध करें' : 'Sort by Bhava Rupas'}
                    />
                  </th>
                  <th
                    style={{ textAlign: 'left', minWidth: '126px' }}
                    title={
                      lang === 'hi'
                        ? 'चार्ट के सर्वाधिक बली भाव (100%) की तुलना में सापेक्ष शक्ति। BPHS में भावों हेतु कोई स्थिर न्यूनतम रूप सीमा नहीं है।'
                        : 'Normalized relative to the strongest house in this chart (100%). BPHS Ch. 27 defines no fixed Rupa minimums for Bhavas.'
                    }
                  >
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'सापेक्ष सामर्थ्य %' : 'Rel. Strength %'}
                      active={bhavaSort.key === 'total'}
                      dir={bhavaSort.dir}
                      align="left"
                      onClick={() => toggleBhavaSort('total', 'desc')}
                    />
                  </th>
                  <th>
                    <SortHeaderBtn
                      label={lang === 'hi' ? 'सापेक्ष क्रमांक' : 'Relative Rank'}
                      active={bhavaSort.key === 'rank'}
                      dir={bhavaSort.dir}
                      onClick={() => toggleBhavaSort('rank', 'asc')}
                      title={lang === 'hi' ? 'सापेक्ष क्रमांक से क्रमबद्ध करें' : 'Sort by Relative Rank (#1–#12)'}
                    />
                  </th>
                </tr>
              </thead>
              <tbody>
                {sortedBhavas.map((b: any) => {
                  const relPct = Math.max(0, Math.round((b.total_bhava_bala / maxHouseVirupas) * 100));
                  const isTop1 = b.relative_rank === 1;
                  const isTop3 = b.relative_rank <= 3;
                  const isNegativeDrishti = b.bhavdrishti_bala < 0;
                  const rulerKey = b.ruler.toLowerCase();
                  const rulerMeta = PLANET_META[rulerKey];

                  return (
                    <tr key={b.bhava}>
                      <td style={{ textAlign: 'left', fontWeight: 700 }}>
                        {lang === 'hi' ? `भाव ${b.bhava}` : `House ${b.bhava}`}
                      </td>
                      <td style={{ textAlign: 'left' }}>
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                          {rulerMeta && <span style={{ color: 'var(--text-muted)' }}>{rulerMeta.glyph}</span>}
                          <span>{getPlanetLabel(rulerKey, lang)}</span>
                        </span>
                      </td>
                      <td>{b.bhavadhipati_bala.toFixed(2)}</td>
                      <td>{b.bhavdig_bala.toFixed(2)}</td>
                      <td>
                        <span
                          style={{
                            fontWeight: isNegativeDrishti ? 700 : 400,
                            color: isNegativeDrishti ? 'var(--danger)' : undefined,
                            background: isNegativeDrishti ? 'var(--danger-bg)' : undefined,
                            padding: isNegativeDrishti ? '1px 5px' : undefined,
                            borderRadius: isNegativeDrishti ? '4px' : undefined,
                          }}
                          title={
                            isNegativeDrishti
                              ? (lang === 'hi' ? 'ऋणात्मक भावदृष्टि: अशुभ ग्रहों की दृष्टि का दबाव' : 'Negative Bhavdrishti: net malefic aspect pressure on this house')
                              : undefined
                          }
                        >
                          {b.bhavdrishti_bala.toFixed(2)}
                        </span>
                      </td>
                      <td style={{ fontWeight: 700, color: 'var(--accent)' }}>{b.total_bhava_bala.toFixed(2)}</td>
                      <td style={{ fontWeight: 600 }}>{b.bhava_rupas.toFixed(2)}</td>
                      <td style={{ textAlign: 'left' }}>
                        <div
                          style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
                          title={`${relPct}% of strongest house (${maxHouseVirupas.toFixed(2)} v)`}
                        >
                          <div
                            style={{
                              flex: 1,
                              height: '7px',
                              background: 'var(--surface-2)',
                              border: '1px solid var(--border)',
                              borderRadius: '4px',
                              overflow: 'hidden',
                            }}
                          >
                            <div
                              style={{
                                width: `${Math.min(100, relPct)}%`,
                                height: '100%',
                                background: isTop3 ? 'var(--accent)' : 'var(--text-muted)',
                              }}
                            />
                          </div>
                          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', minWidth: '34px', textAlign: 'right', fontWeight: isTop3 ? 700 : 500 }}>
                            {relPct}%
                          </span>
                        </div>
                      </td>
                      <td>
                        {isTop3 ? (
                          <span
                            style={{
                              display: 'inline-block',
                              padding: '1px 7px',
                              borderRadius: '10px',
                              fontSize: '11px',
                              fontWeight: 700,
                              background: isTop1 ? 'var(--accent-subtle)' : 'var(--success-bg)',
                              color: isTop1 ? 'var(--accent)' : 'var(--success)',
                              border: `1px solid ${isTop1 ? 'var(--accent)' : 'var(--success)'}`,
                            }}
                          >
                            #{b.relative_rank}
                          </span>
                        ) : (
                          <span style={{ fontWeight: 600, color: 'var(--text-muted)' }}>#{b.relative_rank}</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
        </div>
      </div>
    </div>
  );
};
