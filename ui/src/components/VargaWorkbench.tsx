import React, { useState, useEffect } from 'react';
import { Layers, Grid, Columns, Info, Award } from 'lucide-react';
import { API_BASE } from '../services/api';
import {
  getNorthLayoutCoords,
  getNorthPlanetFontSize,
  getPlanetChartAbbr,
  getSouthCellLayout,
  getSouthPlanetFontSize,
} from '../utils/chartLayout';

interface VargaWorkbenchProps {
  kundali: any;
  lang?: 'en' | 'hi';
  chartStyle?: 'north' | 'south';
}

const VARGA_DESCRIPTIONS: Record<string, { en: string; hi: string; significance: string }> = {
  D1: { en: 'Rashi Chart', hi: 'लग्न कुण्डली (तनु भाव)', significance: 'Physical constitution, general life path, vitality and temperament.' },
  D2: { en: 'Hora', hi: 'होरा कुण्डली (धन व सम्पत्ति)', significance: 'Accumulated wealth, financial assets, resources and prosperity.' },
  D3: { en: 'Drekkana', hi: 'द्रेष्काण कुण्डली (पराक्रम व सहोदर)', significance: 'Siblings, courage, initiative, energy and fine motor skills.' },
  D4: { en: 'Chaturthamsha', hi: 'चतुर्थांश कुण्डली (भाग्य व अचल सम्पत्ति)', significance: 'Fixed assets, home, land, real estate, vehicles and general luck.' },
  D7: { en: 'Saptamamsha', hi: 'सप्तमांश कुण्डली (सन्तान व वंश)', significance: 'Children, progeny, lineage, creative output and grandchildren.' },
  D9: { en: 'Navamsha', hi: 'नवांश कुण्डली (धर्म, भाग्य व जीवनसाथी)', significance: 'Dharma, inner potential, spouse, marital compatibility and fortune.' },
  D10: { en: 'Dashamamsha', hi: 'दशमांश कुण्डली (कर्म व आजीविका)', significance: 'Profession, career status, achievements, authority and public standing.' },
  D12: { en: 'Dwadashamsha', hi: 'द्वादशांश कुण्डली (माता-पिता व पितृ)', significance: 'Parents, ancestors, inherited karma and ancestral heritage.' },
  D16: { en: 'Shodashamsha', hi: 'षोडशांश कुण्डली (सुख व वाहन)', significance: 'Vehicles, luxuries, general comforts, mental happiness and pleasures.' },
  D20: { en: 'Vimshamsha', hi: 'विंशांश कुण्डली (उपासना व भक्ति)', significance: 'Spiritual inclination, religious practices, bhakti and meditation.' },
  D24: { en: 'Chaturvimshamsha', hi: 'चतुर्विंशांश कुण्डली (विद्या व ज्ञान)', significance: 'Higher education, learning, intellectual abilities and skills.' },
  D27: { en: 'Saptavimshamsha', hi: 'सप्तविंशांश कुण्डली (बल व सामर्थ्य)', significance: 'Subconscious strength, inherent endurance and bodily vitality.' },
  D30: { en: 'Trimshamsha', hi: 'त्रिंशांश कुण्डली (अरिष्ट व दुर्भाग्य)', significance: 'Evils, misfortunes, chronic illness, debts and past life debts.' },
  D40: { en: 'Khavedamsha', hi: 'खवेदांश कुण्डली (शुभ-अशुभ फल)', significance: 'General auspicious and inauspicious karmic influences.' },
  D45: { en: 'Akshavedamsha', hi: 'अक्षवेदांश कुण्डली (चारित्रिक शुद्धि)', significance: 'Moral purity, ethical character and all-round well-being.' },
  D60: { en: 'Shashtiamsha', hi: 'षष्ट्यंश कुण्डली (पूर्व जन्म संस्कार)', significance: 'Root past-life karma, subtle causal destiny and finest karmic blueprint.' },
};

const PLANET_NAMES_HI: Record<string, string> = {
  sun: 'सूर्य',
  moon: 'चन्द्र',
  mars: 'मंगल',
  mercury: 'बुध',
  jupiter: 'गुरु',
  venus: 'शुक्र',
  saturn: 'शनि',
  rahu: 'राहु',
  ketu: 'केतु',
};

const RASHIS_HI: Record<number, string> = {
  1: 'मेष', 2: 'वृषभ', 3: 'मिथुन', 4: 'कर्क',
  5: 'सिंह', 6: 'कन्या', 7: 'तुला', 8: 'वृश्चिक',
  9: 'धनु', 10: 'मकर', 11: 'कुंभ', 12: 'मीन',
};

const DIGNITY_HI: Record<string, string> = {
  exalted: 'उच्च ↑',
  debilitated: 'नीच ↓',
  moolatrikona: 'मूलत्रिकोण',
  own_sign: 'स्वक्षेत्र',
  adhi_mitra: 'अधिमित्र',
  great_friend: 'अधिमित्र',
  mitra: 'मित्र',
  friend: 'मित्र',
  sama: 'सम',
  neutral: 'सम',
  shatru: 'शत्रु',
  enemy: 'शत्रु',
  adhi_shatru: 'अधिशत्रु',
  bitter_enemy: 'अधिशत्रु',
};

export const VargaWorkbench: React.FC<VargaWorkbenchProps> = ({ kundali, lang = 'en', chartStyle = 'north' }) => {
  const [selectedVarga, setSelectedVarga] = useState<string>('D9');
  const [compareVarga, setCompareVarga] = useState<string>('D1');
  const [viewMode, setViewMode] = useState<'single' | 'compare'>('single');
  const [d2Method, setD2Method] = useState<string>('parashari');
  const [d3Method, setD3Method] = useState<string>('parashari');
  const [d4School, setD4School] = useState<string>('parashari_kendra');
  const [d7School, setD7School] = useState<string>('parashari_standard');
  const [d30Method, setD30Method] = useState<string>('parashari');
  const [data, setData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!kundali?.id) return;
    setIsLoading(true);
    setError(null);

    const params = new URLSearchParams({
      d2_method: d2Method,
      d3_method: d3Method,
      d4_school: d4School,
      d7_school: d7School,
      d30_method: d30Method,
    });

    fetch(`${API_BASE}/kundalis/${kundali.id}/vargas?${params.toString()}`)
      .then(async (res) => {
        if (!res.ok) {
          const errJson = await res.json().catch(() => null);
          throw new Error(errJson?.detail || `Server error (${res.status}): Failed to load vargas`);
        }
        return res.json();
      })
      .then((resData) => setData(resData))
      .catch((err) => setError(err.message || 'Error loading divisional charts'))
      .finally(() => setIsLoading(false));
  }, [kundali, d2Method, d3Method, d4School, d7School, d30Method]);

  const renderNorthSvg = (chart: any, size = 320) => {
    if (!chart) return null;
    const ascSign = chart.ascendant_rashi;

    return (
      <svg
        viewBox="0 0 400 400"
        style={{
          width: '100%',
          maxWidth: `${size}px`,
          height: 'auto',
          aspectRatio: '1 / 1',
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
        }}
      >
        {/* Outer border & diamond skeleton */}
        <rect x="2" y="2" width="396" height="396" fill="none" stroke="var(--chart-line)" strokeWidth="1.25" />
        <line x1="2" y1="2" x2="398" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="398" x2="398" y2="2" stroke="var(--chart-line)" strokeWidth="1" />
        <polygon
          points="200,2 398,200 200,398 2,200"
          fill="none"
          stroke="var(--chart-line)"
          strokeWidth="1"
        />

        {/* Houses (1..12) */}
        {Array.from({ length: 12 }, (_, hIdx) => {
          const houseNum = hIdx + 1;
          const rashiNum = ((ascSign + houseNum - 2) % 12) + 1;
          const occupants = chart.houses[houseNum] || [];
          const total = occupants.length;
          const layout = getNorthLayoutCoords(houseNum, total);
          const items = occupants.map((p: string) => {
            const abbr = getPlanetChartAbbr(p, lang);
            const pInfo = chart.planets?.[p];
            const degVal = pInfo?.deg_in_varga;
            const degStr = degVal !== undefined && degVal !== null ? ` ${Math.floor(degVal)}°` : '';
            const label = total > 6 ? abbr : `${abbr}${degStr}`;
            const fullLabel = pInfo ? `${p.toUpperCase()}: ${pInfo.deg_dms} in Sign ${pInfo.rashi}` : p;
            return { p, label, fullLabel };
          });
          const fontSize = items.reduce(
            (acc: number, it: { label: string }) => Math.min(acc, getNorthPlanetFontSize(houseNum, total, it.label)),
            14.0
          );

          return (
            <g key={houseNum}>
              {houseNum === 1 && (
                <text
                  x="200"
                  y="32"
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="700"
                  fill="var(--chart-accent)"
                  stroke="var(--surface)"
                  strokeWidth="3"
                  paintOrder="stroke"
                >
                  {lang === 'hi' ? 'लग्न' : 'ASC'}
                </text>
              )}
              {/* Rashi number */}
              <text
                x={layout.rx}
                y={layout.ry}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize="11"
                fontWeight="700"
                fill="var(--text)"
                fillOpacity="0.72"
                fontFamily="var(--font-mono)"
              >
                {rashiNum}
              </text>

              {/* Occupants with side-by-side degree */}
              {items.map((item: { p: string; label: string; fullLabel: string }, pIdx: number) => {
                const pt = layout.pts[pIdx] || { x: 200, y: 200 };

                return (
                  <g key={item.p}>
                    <title>{item.fullLabel}</title>
                    <text
                      x={pt.x}
                      y={pt.y}
                      textAnchor="middle"
                      dominantBaseline="central"
                      fontSize={fontSize}
                      fontWeight="700"
                      fill="var(--chart-text)"
                    >
                      {item.label}
                    </text>
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
    );
  };

  const renderSouthSvg = (chart: any, size = 320) => {
    if (!chart) return null;
    const SIGN_BOXES: Record<number, { col: number; row: number }> = {
      12: { col: 0, row: 0 },
      1:  { col: 1, row: 0 },
      2:  { col: 2, row: 0 },
      3:  { col: 3, row: 0 },
      4:  { col: 3, row: 1 },
      5:  { col: 3, row: 2 },
      6:  { col: 3, row: 3 },
      7:  { col: 2, row: 3 },
      8:  { col: 1, row: 3 },
      9:  { col: 0, row: 3 },
      10: { col: 0, row: 2 },
      11: { col: 0, row: 1 },
    };

    const ascSign = chart.ascendant_rashi;

    // Group occupants by sign
    const signOccupants: Record<number, string[]> = { ...Object.fromEntries(Array.from({ length: 12 }, (_, i) => [i + 1, []])) };
    Object.values(chart.planets).forEach((p: any) => {
      signOccupants[p.rashi].push(p.planet);
    });

    return (
      <svg
        viewBox="0 0 400 400"
        style={{
          width: '100%',
          maxWidth: `${size}px`,
          height: 'auto',
          aspectRatio: '1 / 1',
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
        }}
      >
        {/* Outer border & inner grid */}
        <rect x="2" y="2" width="396" height="396" fill="none" stroke="var(--chart-line)" strokeWidth="1.25" />
        <line x1="100" y1="2" x2="100" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="200" y1="2" x2="200" y2="100" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="200" y1="300" x2="200" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="300" y1="2" x2="300" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="100" x2="398" y2="100" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="200" x2="100" y2="200" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="300" y1="200" x2="398" y2="200" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="300" x2="398" y2="300" stroke="var(--chart-line)" strokeWidth="1" />
        <rect x="100" y="100" width="200" height="200" fill="var(--surface-2)" />

        {/* 12 Sign Boxes */}
        {Object.entries(SIGN_BOXES).map(([signStr, pos]) => {
          const signNum = parseInt(signStr, 10);
          const isLagna = signNum === ascSign;
          const occupants = signOccupants[signNum] || [];
          const total = occupants.length;
          const cellX = pos.col * 100;
          const cellY = pos.row * 100;

          const { coords, baseFontSize } = getSouthCellLayout(cellX, cellY, total);

          return (
            <g key={signNum}>
              {isLagna && (
                <text x={cellX + 6} y={cellY + 14} fontSize="10" fontWeight="700" fill="var(--chart-accent)">
                  {lang === 'hi' ? 'लग्न' : 'ASC'}
                </text>
              )}
              {/* Sign label */}
              <text x={cellX + 94} y={cellY + 14} textAnchor="end" fontSize="10" fontWeight="700" fill="var(--text)" fillOpacity="0.68">
                {signNum}
              </text>
              {/* Occupants */}
              {occupants.map((p, idx) => {
                const pt = coords[idx] || { x: cellX + 50, y: cellY + 50 };
                const abbr = getPlanetChartAbbr(p, lang);
                const pInfo = chart.planets?.[p];
                const degVal = pInfo?.deg_in_varga;
                const degStr = degVal !== undefined && degVal !== null ? ` ${Math.floor(degVal)}°` : '';
                const label = total > 6 ? abbr : `${abbr}${degStr}`;
                const fontSize = getSouthPlanetFontSize(total, baseFontSize, label);
                const fullLabel = pInfo ? `${p.toUpperCase()}: ${pInfo.deg_dms} in Sign ${pInfo.rashi}` : p;

                return (
                  <g key={p}>
                    <title>{fullLabel}</title>
                    <text
                      x={pt.x}
                      y={pt.y}
                      textAnchor="middle"
                      dominantBaseline="central"
                      fontSize={fontSize}
                      fontWeight="700"
                      fill="var(--chart-text)"
                    >
                      {label}
                    </text>
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
    );
  };

  const activeChart = data?.charts?.[selectedVarga];
  const compChart = data?.charts?.[compareVarga];
  const desc = VARGA_DESCRIPTIONS[selectedVarga] || { en: selectedVarga, hi: selectedVarga, significance: '' };

  return (
    <div className="workbench-section-stack">
      {/* Unified Top Toolbar */}
      <div className="toolbar-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Layers size={15} color="var(--accent)" />
            <span style={{ fontWeight: 600, fontSize: '12.5px' }}>
              {lang === 'hi' ? 'वर्ग कुण्डली:' : 'Divisional Chart:'}
            </span>
          </div>

          <select
            value={selectedVarga}
            onChange={(e) => setSelectedVarga(e.target.value)}
            style={{ fontSize: '12px', fontWeight: 600, padding: '3px 8px', background: 'var(--surface-2)' }}
          >
            {Object.keys(VARGA_DESCRIPTIONS).map((code) => {
              const info = VARGA_DESCRIPTIONS[code];
              return (
                <option key={code} value={code}>
                  {code} - {lang === 'hi' ? info.hi : `${info.en} (${info.hi.split(' ')[0]})`}
                </option>
              );
            })}
          </select>

          <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'प्रदर्शन मोड' : 'View Mode'}>
            <button
              type="button"
              className="segmented-btn"
              aria-pressed={viewMode === 'single'}
              onClick={() => setViewMode('single')}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
            >
              <Grid size={12} />
              <span>{lang === 'hi' ? 'एकल' : 'Single'}</span>
            </button>
            <button
              type="button"
              className="segmented-btn"
              aria-pressed={viewMode === 'compare'}
              onClick={() => setViewMode('compare')}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
            >
              <Columns size={12} />
              <span>{lang === 'hi' ? 'तुलना' : 'Compare'}</span>
            </button>
          </div>

          {viewMode === 'compare' && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>vs</span>
              <select
                value={compareVarga}
                onChange={(e) => setCompareVarga(e.target.value)}
                style={{ fontSize: '11.5px', padding: '3px 6px', background: 'var(--surface-2)' }}
              >
                {Object.keys(VARGA_DESCRIPTIONS).map((code) => (
                  <option key={code} value={code}>
                    {code} ({lang === 'hi' ? VARGA_DESCRIPTIONS[code].hi.split(' ')[0] : VARGA_DESCRIPTIONS[code].en})
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        {/* School / Method Variant Selector */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          {selectedVarga === 'D2' && (
            <select value={d2Method} onChange={(e) => setD2Method(e.target.value)} style={{ fontSize: '11.5px', background: 'var(--surface-2)' }}>
              <option value="parashari">{lang === 'hi' ? 'D2: पाराशरी (सूर्य/चंद्र)' : 'D2: Parashari (Sun/Moon)'}</option>
              <option value="parivritti">{lang === 'hi' ? 'D2: परिवृत्ति (१२ राशियां)' : 'D2: Parivritti (12 Signs)'}</option>
            </select>
          )}
          {selectedVarga === 'D3' && (
            <select value={d3Method} onChange={(e) => setD3Method(e.target.value)} style={{ fontSize: '11.5px', background: 'var(--surface-2)' }}>
              <option value="parashari">{lang === 'hi' ? 'D3: पाराशरी (१/५/९)' : 'D3: Parashari (1/5/9)'}</option>
              <option value="somnath">{lang === 'hi' ? 'D3: सोमनाथ (चक्रीय)' : 'D3: Somnath (Cyclic)'}</option>
            </select>
          )}
          {selectedVarga === 'D4' && (
            <select value={d4School} onChange={(e) => setD4School(e.target.value)} style={{ fontSize: '11.5px', background: 'var(--surface-2)' }}>
              <option value="parashari_kendra">{lang === 'hi' ? 'D4: पाराशरी केंद्र (BPHS)' : 'D4: Parashari Kendra (BPHS)'}</option>
              <option value="parivritti_cyclic">{lang === 'hi' ? 'D4: परिवृत्ति (चक्रीय)' : 'D4: Parivritti (Cyclic)'}</option>
              <option value="astrosage">{lang === 'hi' ? 'D4: एस्ट्रोसेज (स्वतंत्र राहु-केतु)' : 'D4: AstroSage (Independent Nodes)'}</option>
            </select>
          )}
          {selectedVarga === 'D7' && (
            <select value={d7School} onChange={(e) => setD7School(e.target.value)} style={{ fontSize: '11.5px', background: 'var(--surface-2)' }}>
              <option value="parashari_standard">{lang === 'hi' ? 'D7: पाराशरी मानक (७वां)' : 'D7: Parashari Standard (7th)'}</option>
              <option value="astrosage">{lang === 'hi' ? 'D7: एस्ट्रोसेज (८वां)' : 'D7: AstroSage (8th)'}</option>
            </select>
          )}
          {selectedVarga === 'D30' && (
            <select value={d30Method} onChange={(e) => setD30Method(e.target.value)} style={{ fontSize: '11.5px', background: 'var(--surface-2)' }}>
              <option value="parashari">{lang === 'hi' ? 'D30: पाराशरी (५ तत्व)' : 'D30: Parashari (5 Elements)'}</option>
              <option value="cyclic">{lang === 'hi' ? 'D30: चक्रीय' : 'D30: Cyclic'}</option>
            </select>
          )}
        </div>
      </div>

      {/* Classical Info Strip */}
      <div className="info-banner-note" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Info size={14} color="var(--accent)" />
          <span>
            <strong>{selectedVarga} — {lang === 'hi' ? desc.hi : desc.en}</strong>: {desc.significance}
          </span>
        </div>
        {activeChart && (
          <div style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-muted)', fontSize: '11.5px' }}>
            {lang === 'hi' ? 'लग्न:' : 'Lagna:'} <strong>{lang === 'hi' ? (RASHIS_HI[activeChart.ascendant_rashi] || activeChart.ascendant_rashi_name) : activeChart.ascendant_rashi_name}</strong> ({activeChart.ascendant_deg_dms})
          </div>
        )}
      </div>

      {isLoading && (
        <div className="panel" style={{ padding: 'var(--space-5)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12.5px' }}>
          {lang === 'hi' ? 'षोडशवर्ग कुण्डली एवं विंशोपक बल गणना...' : 'Computing Shodashavarga charts & Vimshopaka Bala...'}
        </div>
      )}

      {error && (
        <div className="error-banner">{error}</div>
      )}

      {/* Charts + Positions Grid */}
      {data && (
        <div className={viewMode === 'compare' ? 'varga-grid-compare' : 'varga-grid-single'}>
          <div className="panel" style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: '8px', alignItems: 'center' }}>
            <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', fontWeight: 600 }}>
              <span>{selectedVarga} — {lang === 'hi' ? (VARGA_DESCRIPTIONS[selectedVarga]?.hi || activeChart?.name) : activeChart?.name}</span>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                {lang === 'hi' ? 'लग्न:' : 'Lagna:'} {lang === 'hi' ? (RASHIS_HI[activeChart?.ascendant_rashi] || activeChart?.ascendant_rashi_name) : activeChart?.ascendant_rashi_name}
              </span>
            </div>
            {chartStyle === 'north' ? renderNorthSvg(activeChart, 310) : renderSouthSvg(activeChart, 310)}
          </div>

          {viewMode === 'compare' && (
            <div className="panel" style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: '8px', alignItems: 'center' }}>
              <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', fontWeight: 600 }}>
                <span>{compareVarga} — {lang === 'hi' ? (VARGA_DESCRIPTIONS[compareVarga]?.hi || compChart?.name) : compChart?.name}</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  {lang === 'hi' ? 'लग्न:' : 'Lagna:'} {lang === 'hi' ? (RASHIS_HI[compChart?.ascendant_rashi] || compChart?.ascendant_rashi_name) : compChart?.ascendant_rashi_name}
                </span>
              </div>
              {chartStyle === 'north' ? renderNorthSvg(compChart, 310) : renderSouthSvg(compChart, 310)}
            </div>
          )}

          {viewMode === 'single' && activeChart && (
            <div className="panel">
              <div className="panel-header">
                <span style={{ fontWeight: 600, fontSize: '12.5px' }}>
                  {lang === 'hi' ? `${selectedVarga} ग्रह स्थिति` : `${selectedVarga} Planetary Placements`}
                </span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  {Object.keys(activeChart.planets || {}).length} {lang === 'hi' ? 'ग्रह' : 'Grahas'}
                </span>
              </div>
              <div className="data-table-scroll">
                <table className="tabular-nums" style={{ fontSize: '11.5px' }}>
                  <thead>
                    <tr>
                      <th>{lang === 'hi' ? 'ग्रह' : 'Graha'}</th>
                      <th>{lang === 'hi' ? 'राशि' : 'Rashi'}</th>
                      <th>{lang === 'hi' ? 'वर्ग स्पष्ट अंश' : 'Degree in Varga'}</th>
                      <th style={{ textAlign: 'right' }}>{lang === 'hi' ? 'भाव' : 'House'}</th>
                      <th style={{ textAlign: 'right' }}>{lang === 'hi' ? 'दीप्ति/गरिमा' : 'Dignity'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr style={{ background: 'var(--surface-2)' }}>
                      <td style={{ fontWeight: 600 }}>{lang === 'hi' ? 'लग्न (Lagna)' : 'Lagna (Asc)'}</td>
                      <td>{lang === 'hi' ? `${RASHIS_HI[activeChart.ascendant_rashi] || activeChart.ascendant_rashi_name} (${activeChart.ascendant_rashi})` : activeChart.ascendant_rashi_name}</td>
                      <td style={{ fontFamily: 'var(--font-mono)' }}>{activeChart.ascendant_deg_dms}</td>
                      <td style={{ textAlign: 'right' }}>{lang === 'hi' ? 'भाव १' : 'House 1'}</td>
                      <td style={{ textAlign: 'right', color: 'var(--text-muted)' }}>—</td>
                    </tr>
                    {Object.entries(activeChart.planets).map(([p, pos]: [string, any]) => (
                      <tr key={p}>
                        <td style={{ fontWeight: 600 }}>
                          {lang === 'hi' ? (PLANET_NAMES_HI[p.toLowerCase()] || p.toUpperCase()) : p.toUpperCase()}
                          {pos.is_vargottama && (
                            <span className="badge" style={{ marginLeft: '6px' }}>
                              {lang === 'hi' ? 'वर्गोत्तम' : 'Vargottama'}
                            </span>
                          )}
                        </td>
                        <td>{lang === 'hi' ? `${RASHIS_HI[pos.rashi] || pos.rashi_name} (${pos.rashi})` : pos.rashi_name}</td>
                        <td style={{ fontFamily: 'var(--font-mono)' }}>{pos.deg_dms}</td>
                        <td style={{ textAlign: 'right' }}>{lang === 'hi' ? `भाव ${pos.house_from_lagna}` : `House ${pos.house_from_lagna}`}</td>
                        <td style={{ textAlign: 'right', color: 'var(--text-muted)' }}>
                          {lang === 'hi' ? (DIGNITY_HI[pos.dignity.toLowerCase()] || pos.dignity) : pos.dignity}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Vimshopaka Bala Section */}
      {data?.vimshopaka_bala && (
        <div className="panel" style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Award size={15} color="var(--accent)" />
              <span style={{ fontWeight: 600, fontSize: '12.5px' }}>
                {lang === 'hi' ? 'विंशोपक बल — २०-अंक षोडशवर्ग पैमाना (BPHS अध्या. ४५)' : 'Vimshopaka Bala — 20-Point Shodashavarga Scale (BPHS Ch. 45)'}
              </span>
            </div>
            <span className="badge" style={{ fontFamily: 'var(--font-mono)' }}>
              {lang === 'hi' ? 'औसत बल:' : 'Average:'} {data.vimshopaka_bala.average_score} / 20.0
            </span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 'var(--space-2)' }}>
            {Object.entries(data.vimshopaka_bala.planet_scores).map(([p, score]: [string, any]) => (
              <div
                key={p}
                style={{
                  background: 'var(--surface-2)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  padding: '8px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontWeight: 600, fontSize: '11.5px' }}>
                    {lang === 'hi' ? (PLANET_NAMES_HI[p.toLowerCase()] || p.toUpperCase()) : p.toUpperCase()}
                  </span>
                  <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--accent)', fontFamily: 'var(--font-mono)' }}>
                    {score.score} / 20
                  </span>
                </div>
                <div style={{ width: '100%', height: '4px', background: 'var(--border)', borderRadius: '2px', overflow: 'hidden' }}>
                  <div style={{ width: `${score.percentage}%`, height: '100%', background: 'var(--accent)' }} />
                </div>
                <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                  {score.category}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
