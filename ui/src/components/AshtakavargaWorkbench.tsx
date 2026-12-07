import React, { useState, useEffect } from 'react';
import { API_BASE } from '../services/api';
import { AshtakavargaChart } from './AshtakavargaChart';
import { ScrollableTabBar } from './ScrollableTabBar';

interface Props {
  kundali: any;
  lang: 'en' | 'hi';
  chartStyle?: 'north' | 'south';
  ascRashi?: number;
  preloadedData?: any | null;
  isLoadingExternal?: boolean;
  externalError?: string | null;
  onRetry?: () => void;
}

const RASHIS_EN = [
  'Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo',
  'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'
];

const RASHIS_HI = [
  'मेष', 'वृषभ', 'मिथुन', 'कर्क', 'सिंह', 'कन्या',
  'तुला', 'वृश्चिक', 'धनु', 'मकर', 'कुंभ', 'मीन'
];

const PLANETS = ['sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn'];

const PLANET_NAMES_HI: Record<string, string> = {
  sun: 'सूर्य',
  moon: 'चन्द्र',
  mars: 'मंगल',
  mercury: 'बुध',
  jupiter: 'गुरु',
  venus: 'शुक्र',
  saturn: 'शनि',
  lagna: 'लग्न',
  ascendant: 'लग्न',
};

export const AshtakavargaWorkbench: React.FC<Props> = ({
  kundali,
  lang,
  chartStyle = 'north',
  ascRashi,
  preloadedData,
  isLoadingExternal,
  externalError,
  onRetry,
}) => {
  const [fetchedData, setFetchedData] = useState<any | null>(null);
  const [isLoadingLocal, setIsLoadingLocal] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [activeSubTab, setActiveSubTab] = useState<'sav' | 'bav' | 'prastara' | 'shodhana'>('sav');
  const [selectedPlanet, setSelectedPlanet] = useState<string>('sun');
  const [chartMode, setChartMode] = useState<string>('SAV');

  const usesExternal = preloadedData !== undefined || isLoadingExternal !== undefined;

  useEffect(() => {
    if (usesExternal || !kundali?.id) return;
    setIsLoadingLocal(true);
    setLocalError(null);

    fetch(`${API_BASE}/kundalis/${kundali.id}/ashtakavarga`)
      .then((res) => {
        if (!res.ok) throw new Error('Failed to load Ashtakavarga data');
        return res.json();
      })
      .then((resData) => setFetchedData(resData.ashtakavarga))
      .catch((err) => setLocalError(err.message || 'Error'))
      .finally(() => setIsLoadingLocal(false));
  }, [kundali?.id, usesExternal]);

  const data = usesExternal ? preloadedData : fetchedData;
  const isLoading = usesExternal ? Boolean(isLoadingExternal) : isLoadingLocal;
  const error = usesExternal ? externalError : localError;

  const effectiveAscRashi = ascRashi || kundali?.ascendant_rashi || 1;
  const rashiNames = lang === 'hi' ? RASHIS_HI : RASHIS_EN;

  const handleSelectPlanet = (planet: string) => {
    setSelectedPlanet(planet);
    setChartMode(planet);
  };

  if (isLoading) {
    return (
      <div className="panel" style={{ padding: 'var(--space-4)', color: 'var(--text-muted)', fontSize: '12.5px' }}>
        {lang === 'hi' ? 'अष्टकवर्ग गणना लोड हो रही है...' : 'Loading Ashtakavarga calculations...'}
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="panel" style={{ padding: 'var(--space-4)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px', fontSize: '12.5px', color: 'var(--danger)' }}>
        <span>{error || (lang === 'hi' ? 'अष्टकवर्ग विवरण उपलब्ध नहीं है' : 'No Ashtakavarga data available')}</span>
        {onRetry && (
          <button type="button" onClick={onRetry} style={{ fontSize: '11.5px' }}>
            {lang === 'hi' ? 'पुनः प्रयास करें' : 'Retry'}
          </button>
        )}
      </div>
    );
  }

  const prastaraTargets = data.planets?.lagna?.prastara ? [...PLANETS, 'lagna'] : PLANETS;
  const activeChartMode = chartMode;
  const selectedBindus: number[] =
    activeChartMode === 'SAV'
      ? data.sav
      : data.planets?.[activeChartMode.toLowerCase()]?.bav || new Array(12).fill(0);

  return (
    <section id="overview-ashtakavarga-section" className="panel" style={{ width: '100%' }}>
      {/* Panel Header */}
      <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          <span style={{ fontWeight: 700, fontSize: '13px', color: 'var(--text)' }}>
            {lang === 'hi' ? 'अष्टकवर्ग प्रणाली' : 'Ashtakavarga System'}
          </span>
          <span className="badge" style={{ fontFamily: 'var(--font-mono)' }}>
            {lang === 'hi' ? 'कुल SAV:' : 'Total SAV:'} {data.total_sav_bindus} / 337
          </span>
          <span style={{ fontSize: '11.5px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            {lang === 'hi' ? 'औसत:' : 'Avg:'} {data.average_sav_per_sign}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <label style={{ fontSize: '11px', color: 'var(--text-muted)' }} htmlFor="overview-av-chart-select">
            {lang === 'hi' ? 'चक्र:' : 'Chart:'}
          </label>
          <select
            id="overview-av-chart-select"
            value={activeChartMode}
            onChange={(e) => {
              const val = e.target.value;
              setChartMode(val);
              if (val !== 'SAV' && data.planets?.[val]) {
                setSelectedPlanet(val);
              }
            }}
            style={{ fontSize: '11.5px', padding: '3px 8px', background: 'var(--surface)' }}
          >
            <option value="SAV">
              {lang === 'hi' ? `SAV (कुल ${data.total_sav_bindus})` : `SAV (Total ${data.total_sav_bindus})`}
            </option>
            {PLANETS.map((p) => (
              <option key={p} value={p}>
                {lang === 'hi'
                  ? `${PLANET_NAMES_HI[p] || p.toUpperCase()} BAV (${data.planets?.[p]?.total_bindus ?? 0})`
                  : `${p.charAt(0).toUpperCase() + p.slice(1)} BAV (${data.planets?.[p]?.total_bindus ?? 0})`}
              </option>
            ))}
            {data.planets?.lagna && (
              <option value="lagna">
                {lang === 'hi'
                  ? `लग्न BAV (${data.planets.lagna.total_bindus})`
                  : `Lagna BAV (${data.planets.lagna.total_bindus})`}
              </option>
            )}
          </select>
        </div>
      </div>

      {/* Unified Sub-Tab Strip */}
      <ScrollableTabBar
        className="workbench-tablist"
        role="tablist"
        aria-label={lang === 'hi' ? 'अष्टकवर्ग अनुभाग' : 'Ashtakavarga Views'}
        style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface)' }}
      >
        <button
          id="av-tab-btn-sav"
          type="button"
          role="tab"
          aria-selected={activeSubTab === 'sav'}
          className="workbench-tab"
          onClick={() => {
            setActiveSubTab('sav');
            setChartMode('SAV');
          }}
        >
          {lang === 'hi' ? 'समुदाय (SAV)' : 'Samudaya (SAV)'}
        </button>
        <button
          id="av-tab-btn-bav"
          type="button"
          role="tab"
          aria-selected={activeSubTab === 'bav'}
          className="workbench-tab"
          onClick={() => {
            setActiveSubTab('bav');
            if (chartMode === 'SAV') {
              setChartMode(selectedPlanet);
            }
          }}
        >
          {lang === 'hi' ? 'भिन्न (BAV)' : 'Bhinna (BAV)'}
        </button>
        <button
          id="av-tab-btn-prastara"
          type="button"
          role="tab"
          aria-selected={activeSubTab === 'prastara'}
          className="workbench-tab"
          onClick={() => {
            setActiveSubTab('prastara');
            if (chartMode === 'SAV' || (!data.planets?.[chartMode]?.prastara)) {
              setChartMode(selectedPlanet);
            }
          }}
        >
          {lang === 'hi' ? 'प्रस्तार (8×12)' : 'Prastara (8×12)'}
        </button>
        <button
          id="av-tab-btn-shodhana"
          type="button"
          role="tab"
          aria-selected={activeSubTab === 'shodhana'}
          className="workbench-tab"
          onClick={() => setActiveSubTab('shodhana')}
        >
          {lang === 'hi' ? 'शोधन व पिण्ड' : 'Shodhana & Pindas'}
        </button>
      </ScrollableTabBar>

      {/* Content Grid: Chart + Active Data View (Full width on 17-col Shodhana) */}
      <div className={`av-body-grid ${activeSubTab === 'shodhana' ? 'is-wide' : ''}`}>
        {activeSubTab !== 'shodhana' && (
          <div className="av-chart-box">
            <div style={{ width: '100%', maxWidth: '256px', aspectRatio: '1 / 1' }}>
              <AshtakavargaChart
                bindusBySign={selectedBindus}
                ascRashi={effectiveAscRashi}
                chartStyle={chartStyle}
                lang={lang}
                isSav={activeChartMode === 'SAV'}
                id="dashboard-ashtakavarga-chart"
              />
            </div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textAlign: 'center' }}>
              {activeChartMode === 'SAV'
                ? (lang === 'hi' ? '★ ≥ 28 (प्रबल), ▾ < 25 (निर्बल)' : '★ ≥ 28 (Strong), ▾ < 25 (Weak)')
                : (lang === 'hi' ? '▲ ≥ 5 (शुभ), ▼ ≤ 3 (कष्ट)' : '▲ ≥ 5 (Favorable), ▼ ≤ 3 (Challenging)')}
            </div>
          </div>
        )}

        {/* Right / Main Panel */}
        <div style={{ minInlineSize: 0, width: '100%' }}>
          {/* 1. Samudaya (SAV) */}
          {activeSubTab === 'sav' && (
            <div className="data-table-scroll" style={{ border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
              <table className="tabular-nums" style={{ fontSize: '11.5px', textAlign: 'center' }}>
                <thead>
                  <tr>
                    <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                    <th>{lang === 'hi' ? 'राशि #' : 'Sign #'}</th>
                    <th>{lang === 'hi' ? 'भाव' : 'House'}</th>
                    <th>{lang === 'hi' ? 'SAV बिंदु' : 'SAV Bindus'}</th>
                    <th>{lang === 'hi' ? 'सामर्थ्य' : 'Strength'}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.sav.map((bindus: number, idx: number) => {
                    const s = idx + 1;
                    const h = ((s - effectiveAscRashi + 12) % 12) + 1;
                    const isStrong = bindus >= 28;
                    const isWeak = bindus < 25;
                    const tag = isStrong
                      ? (lang === 'hi' ? '★ प्रबल' : '★ Strong')
                      : isWeak
                        ? (lang === 'hi' ? '▾ निर्बल' : '▾ Weak')
                        : (lang === 'hi' ? 'सामान्य' : 'Normal');
                    return (
                      <tr key={s}>
                        <td style={{ textAlign: 'left', fontWeight: 600 }}>{rashiNames[idx]}</td>
                        <td style={{ color: 'var(--text-muted)' }}>{s}</td>
                        <td style={{ color: 'var(--text-muted)' }}>H{h}</td>
                        <td style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', color: isStrong ? 'var(--chart-accent)' : isWeak ? 'var(--danger)' : 'var(--text)' }}>
                          {bindus}
                        </td>
                        <td style={{ fontSize: '11px', color: isStrong ? 'var(--chart-accent)' : isWeak ? 'var(--danger)' : 'var(--text-muted)' }}>
                          {tag}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {/* 2. Bhinna (BAV) */}
          {activeSubTab === 'bav' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                {lang === 'hi'
                  ? 'किसी ग्रह पंक्ति पर क्लिक करके उसका भिन्नाष्टकवर्ग चक्र देखें।'
                  : 'Click any planet row to inspect its Bhinna Ashtakavarga wheel on the left.'}
              </div>
              <div className="data-table-scroll" style={{ border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
                <table className="tabular-nums" style={{ fontSize: '11px', textAlign: 'center' }}>
                  <thead>
                    <tr>
                      <th style={{ textAlign: 'left', padding: '5px 6px' }}>{lang === 'hi' ? 'ग्रह' : 'Graha'}</th>
                      {rashiNames.map((name, idx) => (
                        <th key={idx} title={`${idx + 1}. ${name}`} style={{ padding: '5px 3px' }}>{name.slice(0, 3)}</th>
                      ))}
                      <th style={{ padding: '5px 6px' }}>{lang === 'hi' ? 'कुल' : 'Sum'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {PLANETS.map((p) => {
                      const pData = data.planets[p];
                      const isRowActive = activeChartMode === p;
                      return (
                        <tr
                          key={p}
                          onClick={() => handleSelectPlanet(p)}
                          style={{
                            cursor: 'pointer',
                            background: isRowActive ? 'var(--accent-subtle)' : undefined,
                          }}
                        >
                          <td style={{ textAlign: 'left', padding: '5px 6px', fontWeight: 600, textTransform: 'capitalize', color: isRowActive ? 'var(--accent)' : 'var(--text)' }}>
                            {lang === 'hi' ? (PLANET_NAMES_HI[p] || p) : p}
                          </td>
                          {pData.bav.map((b: number, idx: number) => (
                            <td key={idx} style={{ padding: '5px 3px', fontWeight: b >= 5 ? 700 : 400, color: b >= 5 ? 'var(--chart-accent)' : b <= 3 ? 'var(--text-muted)' : 'var(--text)' }}>
                              {b}
                            </td>
                          ))}
                          <td style={{ padding: '5px 6px', fontWeight: 700, color: 'var(--accent)' }}>{pData.total_bindus}</td>
                        </tr>
                      );
                    })}
                    <tr style={{ background: 'var(--surface-2)', fontWeight: 700 }}>
                      <td style={{ textAlign: 'left', padding: '5px 6px' }}>{lang === 'hi' ? 'SAV योग' : 'SAV'}</td>
                      {data.sav.map((s: number, idx: number) => (
                        <td key={idx} style={{ padding: '5px 3px', color: s >= 28 ? 'var(--chart-accent)' : s < 25 ? 'var(--danger)' : 'var(--text)' }}>
                          {s}
                        </td>
                      ))}
                      <td style={{ padding: '5px 6px', color: 'var(--accent)' }}>{data.total_sav_bindus}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 3. Prastara (8x12) */}
          {activeSubTab === 'prastara' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'प्रस्तार ग्रह चुनें' : 'Select Planet for Prastara'}>
                  {prastaraTargets.map((p) => (
                    <button
                      key={p}
                      type="button"
                      className="segmented-btn"
                      aria-pressed={selectedPlanet === p}
                      onClick={() => handleSelectPlanet(p)}
                      style={{ textTransform: 'capitalize' }}
                    >
                      {lang === 'hi' ? (PLANET_NAMES_HI[p] || p) : p}
                    </button>
                  ))}
                </div>
              </div>

              {data.planets[selectedPlanet] && (
                <div className="data-table-scroll" style={{ border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
                  <table className="tabular-nums" style={{ fontSize: '11.5px', textAlign: 'center' }}>
                    <thead>
                      <tr>
                        <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'योगदानकर्ता' : 'Contributor'}</th>
                        {rashiNames.map((name, idx) => (
                          <th key={idx}>{name.slice(0, 2)}</th>
                        ))}
                        <th>{lang === 'hi' ? 'योग' : 'Sum'}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(data.planets[selectedPlanet].prastara.grid).map(([contributor, row]: [string, any]) => {
                        const rowSum = row.reduce((acc: number, v: number) => acc + v, 0);
                        return (
                          <tr key={contributor}>
                            <td style={{ textAlign: 'left', fontWeight: 600, textTransform: 'capitalize' }}>
                              {lang === 'hi' ? (PLANET_NAMES_HI[contributor.toLowerCase()] || contributor) : contributor}
                            </td>
                            {row.map((val: number, idx: number) => (
                              <td key={idx} style={{ color: val === 1 ? 'var(--accent)' : 'var(--text-muted)', fontWeight: val === 1 ? 700 : 400 }}>
                                {val}
                              </td>
                            ))}
                            <td style={{ fontWeight: 600 }}>{rowSum}</td>
                          </tr>
                        );
                      })}
                      <tr style={{ background: 'var(--surface-2)', fontWeight: 700 }}>
                        <td style={{ textAlign: 'left' }}>{lang === 'hi' ? 'कुल BAV' : 'BAV Total'}</td>
                        {data.planets[selectedPlanet].bav.map((val: number, idx: number) => (
                          <td key={idx} style={{ color: val >= 5 ? 'var(--chart-accent)' : 'var(--text)' }}>{val}</td>
                        ))}
                        <td style={{ color: 'var(--accent)' }}>{data.planets[selectedPlanet].total_bindus}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* 4. Shodhana & Shodhya Pindas */}
          {activeSubTab === 'shodhana' && (
            <div className="data-table-scroll" style={{ border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
              <table className="tabular-nums" style={{ fontSize: '11.5px', textAlign: 'center' }}>
                <thead>
                  <tr>
                    <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'ग्रह' : 'Planet'}</th>
                    <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'चरण' : 'Stage'}</th>
                    {rashiNames.map((name, idx) => (
                      <th key={idx}>{name.slice(0, 3)}</th>
                    ))}
                    <th>{lang === 'hi' ? 'राशि पिण्ड' : 'Rashi Pinda'}</th>
                    <th>{lang === 'hi' ? 'ग्रह पिण्ड' : 'Graha Pinda'}</th>
                    <th style={{ color: 'var(--accent)' }}>{lang === 'hi' ? 'शोध्य पिण्ड' : 'Shodhya Pinda'}</th>
                  </tr>
                </thead>
                <tbody>
                  {PLANETS.map((p) => {
                    const sh = data.planets[p].shodhana;
                    return (
                      <React.Fragment key={p}>
                        <tr>
                          <td rowSpan={2} style={{ textAlign: 'left', fontWeight: 700, textTransform: 'capitalize', verticalAlign: 'middle', borderRight: '1px solid var(--border)' }}>
                            {lang === 'hi' ? (PLANET_NAMES_HI[p] || p) : p}
                          </td>
                          <td style={{ textAlign: 'left', fontSize: '11px', color: 'var(--text-muted)' }}>
                            {lang === 'hi' ? 'त्रिकोण' : 'Trikona'}
                          </td>
                          {sh.trikona_reduced.map((v: number, idx: number) => (
                            <td key={idx}>{v}</td>
                          ))}
                          <td style={{ color: 'var(--text-muted)' }}>—</td>
                          <td style={{ color: 'var(--text-muted)' }}>—</td>
                          <td style={{ color: 'var(--text-muted)' }}>—</td>
                        </tr>
                        <tr style={{ background: 'var(--surface-2)' }}>
                          <td style={{ textAlign: 'left', fontSize: '11px', fontWeight: 600 }}>
                            {lang === 'hi' ? 'एकाधिपत्य' : 'Ekadhipatya'}
                          </td>
                          {sh.ekadhipatya_reduced.map((v: number, idx: number) => (
                            <td key={idx} style={{ fontWeight: 600 }}>{v}</td>
                          ))}
                          <td style={{ fontWeight: 600 }}>{sh.rashi_pinda}</td>
                          <td style={{ fontWeight: 600 }}>{sh.graha_pinda}</td>
                          <td style={{ fontWeight: 700, color: 'var(--accent)' }}>{sh.shodhya_pinda}</td>
                        </tr>
                      </React.Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </section>
  );
};
