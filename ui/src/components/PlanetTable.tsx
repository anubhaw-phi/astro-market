import React, { useState, useEffect, useRef } from 'react';
import type { AstroState, GrahaDignity } from '../types/astro';
import { SlidersHorizontal } from 'lucide-react';

interface Props {
  state: AstroState;
  t: (key: string) => any;
  lang: 'en' | 'hi';
  dignities?: Record<string, GrahaDignity>;
}

const RASHI_LORDS: Record<number, string> = {
  1: 'mars',
  2: 'venus',
  3: 'mercury',
  4: 'moon',
  5: 'sun',
  6: 'mercury',
  7: 'venus',
  8: 'mars',
  9: 'jupiter',
  10: 'saturn',
  11: 'saturn',
  12: 'jupiter',
};

const VIMSHOTTARI_LORDS = [
  'ketu',
  'venus',
  'sun',
  'moon',
  'mars',
  'rahu',
  'jupiter',
  'saturn',
  'mercury',
];

interface ColumnDef {
  id: string;
  labelEn: string;
  labelHi: string;
  defaultVisible: boolean;
}

const ALL_COLUMNS: ColumnDef[] = [
  { id: 'house', labelEn: 'House', labelHi: 'भाव', defaultVisible: true },
  { id: 'rashi', labelEn: 'Rashi', labelHi: 'राशि', defaultVisible: true },
  { id: 'sign_lord', labelEn: 'Sign Lord', labelHi: 'राशीश', defaultVisible: true },
  { id: 'dignity', labelEn: 'Dignity', labelHi: 'गरिमा', defaultVisible: true },
  { id: 'degree', labelEn: 'Degree (DMS)', labelHi: 'अंश (DMS)', defaultVisible: true },
  { id: 'nakshatra', labelEn: 'Nakshatra', labelHi: 'नक्षत्र', defaultVisible: true },
  { id: 'pada', labelEn: 'Pada', labelHi: 'पाद', defaultVisible: true },
  { id: 'nak_lord', labelEn: 'Nak Lord', labelHi: 'नक्षत्रेश', defaultVisible: true },
  { id: 'speed', labelEn: 'Speed/Day', labelHi: 'गति/दिन', defaultVisible: true },
  { id: 'rcv', labelEn: 'R / C / V', labelHi: 'R / C / V', defaultVisible: true },
  { id: 'declination', labelEn: 'Declination', labelHi: 'क्रांति', defaultVisible: false },
  { id: 'elongation', labelEn: 'Elongation', labelHi: 'सूर्य अंतर', defaultVisible: false },
];

export const PlanetTable: React.FC<Props> = ({ state, t, lang, dignities }) => {
  const planetOrder = ['sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn', 'rahu', 'ketu'];

  // Column visibility state persisted in localStorage
  const [visibleCols, setVisibleCols] = useState<Record<string, boolean>>(() => {
    try {
      const saved = localStorage.getItem('astro_planet_columns');
      if (saved) return JSON.parse(saved);
    } catch {
      // fallback
    }
    const initial: Record<string, boolean> = {};
    ALL_COLUMNS.forEach((col) => {
      initial[col.id] = col.defaultVisible;
    });
    return initial;
  });

  const [showChooser, setShowChooser] = useState(false);
  const chooserRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    localStorage.setItem('astro_planet_columns', JSON.stringify(visibleCols));
  }, [visibleCols]);

  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (chooserRef.current && !chooserRef.current.contains(e.target as Node)) {
        setShowChooser(false);
      }
    };
    if (showChooser) {
      document.addEventListener('mousedown', handleOutsideClick);
    }
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, [showChooser]);

  const toggleColumn = (id: string) => {
    setVisibleCols((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

  const getPlanetDisplayName = (id: string) => {
    return t('planets')[id] || id.charAt(0).toUpperCase() + id.slice(1);
  };

  const getDignityLabel = (planet: string, rashi: number) => {
    const d = dignities?.[planet]?.dignity;
    if (d) {
      if (d === 'exalted') return lang === 'hi' ? 'उच्च ↑' : 'Exalted ↑';
      if (d === 'debilitated') return lang === 'hi' ? 'नीच ↓' : 'Debilitated ↓';
      if (d === 'moolatrikona') return lang === 'hi' ? 'मूलत्रिकोण' : 'Moolatrikona';
      if (d === 'own_sign') return lang === 'hi' ? 'स्वक्षेत्र' : 'Own Sign';
      if (d === 'adhi_mitra') return lang === 'hi' ? 'अधिमित्र' : 'Great Friend';
      if (d === 'mitra') return lang === 'hi' ? 'मित्र' : 'Friend';
      if (d === 'sama') return lang === 'hi' ? 'सम' : 'Neutral';
      if (d === 'shatru') return lang === 'hi' ? 'शत्रु' : 'Enemy';
      if (d === 'adhi_shatru') return lang === 'hi' ? 'अधिशत्रु' : 'Bitter Enemy';
      return d;
    }
    const EXALT_MAP: Record<string, number> = { sun: 1, moon: 2, mars: 10, mercury: 6, jupiter: 4, venus: 12, saturn: 7 };
    const DEBIL_MAP: Record<string, number> = { sun: 7, moon: 8, mars: 4, mercury: 12, jupiter: 10, venus: 6, saturn: 1 };
    if (EXALT_MAP[planet] === rashi) return lang === 'hi' ? 'उच्च ↑' : 'Exalted ↑';
    if (DEBIL_MAP[planet] === rashi) return lang === 'hi' ? 'नीच ↓' : 'Debilitated ↓';
    if (RASHI_LORDS[rashi] === planet) return lang === 'hi' ? 'स्वक्षेत्र' : 'Own Sign';
    return '-';
  };

  // Lagna Data
  const ascRashi = state.ascendant_rashi;
  const ascRashiName = t('rashis')[String(ascRashi)] || String(ascRashi);
  const ascSignLordId = RASHI_LORDS[ascRashi] || 'mars';
  const ascSignLordName = getPlanetDisplayName(ascSignLordId);
  const ascNak = state.ascendant_nakshatra;
  const ascNakName = t('nakshatras')[String(ascNak)] || String(ascNak);
  const ascNakLordId = VIMSHOTTARI_LORDS[(ascNak - 1) % 9];
  const ascNakLordName = getPlanetDisplayName(ascNakLordId);

  return (
    <div
      className="panel"
      id="planet-table-section"
      style={{
        width: '100%',
        background: 'var(--surface)',
        border: '1px solid var(--border)',
        borderRadius: 'var(--radius)',
        overflow: 'hidden',
      }}
    >
      {/* Panel Header */}
      <div
        style={{
          padding: 'var(--space-2) var(--space-3)',
          borderBottom: '1px solid var(--border)',
          background: 'var(--surface-2)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 'var(--space-2)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <span style={{ fontWeight: 600, fontSize: '13px' }}>
            {lang === 'hi' ? 'ग्रह स्थिति एवं भाव' : 'Planetary Positions & State'}
          </span>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
            ({lang === 'hi' ? 'लाहिड़ी अयनांश (निरयण)' : 'Lahiri Ayanamsa (Sidereal)'})
          </span>
        </div>

        {/* Column Chooser Controls */}
        <div style={{ position: 'relative' }} ref={chooserRef}>
          <button
            type="button"
            onClick={() => setShowChooser((v) => !v)}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              padding: '3px 8px',
              fontSize: '11px',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              color: 'var(--text)',
            }}
          >
            <SlidersHorizontal size={12} />
            <span>{lang === 'hi' ? 'कॉलम चुनें' : 'Columns'}</span>
          </button>

          {showChooser && (
            <div
              style={{
                position: 'absolute',
                right: 0,
                top: '100%',
                marginTop: '4px',
                width: '180px',
                background: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                boxShadow: '0 4px 12px rgba(0, 0, 0, 0.1)',
                padding: 'var(--space-2)',
                zIndex: 100,
                display: 'flex',
                flexDirection: 'column',
                gap: '2px',
              }}
            >
              <div
                style={{
                  fontSize: '11px',
                  fontWeight: 600,
                  color: 'var(--text-muted)',
                  paddingBottom: '4px',
                  borderBottom: '1px solid var(--border)',
                  marginBottom: '4px',
                }}
              >
                {lang === 'hi' ? 'कॉलम दिखाएं/छुपाएं' : 'Toggle Columns'}
              </div>
              {ALL_COLUMNS.map((col) => {
                const isChecked = !!visibleCols[col.id];
                return (
                  <label
                    key={col.id}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      fontSize: '11.5px',
                      cursor: 'pointer',
                      padding: '3px 6px',
                      borderRadius: 'var(--radius-sm)',
                      background: isChecked ? 'var(--surface-2)' : 'transparent',
                    }}
                  >
                    <span>{lang === 'hi' ? col.labelHi : col.labelEn}</span>
                    <input
                      type="checkbox"
                      checked={isChecked}
                      onChange={() => toggleColumn(col.id)}
                      style={{ margin: 0, cursor: 'pointer' }}
                    />
                  </label>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Table Container */}
      <div style={{ overflowX: 'auto', width: '100%' }}>
        <table className="tabular-nums" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
          <thead>
            <tr style={{ background: 'var(--surface-2)', borderBottom: '1px solid var(--border)' }}>
              <th style={{ textAlign: 'left', padding: '6px 8px' }}>
                {lang === 'hi' ? 'ग्रह / लग्न' : 'Graha / Point'}
              </th>
              {visibleCols.house && (
                <th style={{ textAlign: 'center', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'भाव' : 'House'}
                </th>
              )}
              {visibleCols.rashi && (
                <th style={{ textAlign: 'left', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'राशि' : 'Rashi'}
                </th>
              )}
              {visibleCols.sign_lord && (
                <th style={{ textAlign: 'left', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'राशीश' : 'Sign Lord'}
                </th>
              )}
              {visibleCols.dignity && (
                <th style={{ textAlign: 'left', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'गरिमा' : 'Dignity'}
                </th>
              )}
              {visibleCols.degree && (
                <th style={{ textAlign: 'left', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'अंश (DMS)' : 'Degree (DMS)'}
                </th>
              )}
              {visibleCols.nakshatra && (
                <th style={{ textAlign: 'left', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'नक्षत्र' : 'Nakshatra'}
                </th>
              )}
              {visibleCols.pada && (
                <th style={{ textAlign: 'center', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'पाद' : 'Pada'}
                </th>
              )}
              {visibleCols.nak_lord && (
                <th style={{ textAlign: 'left', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'नक्षत्रेश' : 'Nak Lord'}
                </th>
              )}
              {visibleCols.speed && (
                <th style={{ textAlign: 'right', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'गति/दिन' : 'Speed/Day'}
                </th>
              )}
              {visibleCols.rcv && (
                <>
                  <th style={{ textAlign: 'center', padding: '6px 6px', width: '28px' }}>R</th>
                  <th style={{ textAlign: 'center', padding: '6px 6px', width: '28px' }}>C</th>
                  <th style={{ textAlign: 'center', padding: '6px 6px', width: '28px' }}>V</th>
                </>
              )}
              {visibleCols.declination && (
                <th style={{ textAlign: 'right', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'क्रांति' : 'Declination'}
                </th>
              )}
              {visibleCols.elongation && (
                <th style={{ textAlign: 'right', padding: '6px 8px' }}>
                  {lang === 'hi' ? 'सूर्य अंतर' : 'Elongation'}
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {/* 1. Lagna (Ascendant) as the FIRST row */}
            <tr style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface-2)', fontWeight: 600 }}>
              <td style={{ padding: '6px 8px', color: 'var(--accent)' }}>
                {lang === 'hi' ? 'लग्न (Lagna)' : 'Lagna (Ascendant)'}
              </td>
              {visibleCols.house && (
                <td style={{ textAlign: 'center', padding: '6px 8px' }}>1</td>
              )}
              {visibleCols.rashi && (
                <td style={{ padding: '6px 8px' }}>
                  {ascRashiName} ({ascRashi})
                </td>
              )}
              {visibleCols.sign_lord && (
                <td style={{ padding: '6px 8px' }}>{ascSignLordName}</td>
              )}
              {visibleCols.dignity && (
                <td style={{ padding: '6px 8px', color: 'var(--text-muted)' }}>-</td>
              )}
              {visibleCols.degree && (
                <td style={{ padding: '6px 8px' }}>
                  {state.ascendant_deg_dms} <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>({state.ascendant_degree.toFixed(2)}°)</span>
                </td>
              )}
              {visibleCols.nakshatra && (
                <td style={{ padding: '6px 8px' }}>{ascNakName}</td>
              )}
              {visibleCols.pada && (
                <td style={{ textAlign: 'center', padding: '6px 8px' }}>{state.ascendant_pada}</td>
              )}
              {visibleCols.nak_lord && (
                <td style={{ padding: '6px 8px' }}>{ascNakLordName}</td>
              )}
              {visibleCols.speed && (
                <td style={{ textAlign: 'right', padding: '6px 8px', color: 'var(--text-muted)' }}>-</td>
              )}
              {visibleCols.rcv && (
                <>
                  <td style={{ textAlign: 'center', padding: '6px 6px', color: 'var(--text-muted)' }}>-</td>
                  <td style={{ textAlign: 'center', padding: '6px 6px', color: 'var(--text-muted)' }}>-</td>
                  <td style={{ textAlign: 'center', padding: '6px 6px', color: 'var(--text-muted)' }}>-</td>
                </>
              )}
              {visibleCols.declination && (
                <td style={{ textAlign: 'right', padding: '6px 8px', color: 'var(--text-muted)' }}>-</td>
              )}
              {visibleCols.elongation && (
                <td style={{ textAlign: 'right', padding: '6px 8px', color: 'var(--text-muted)' }}>-</td>
              )}
            </tr>

            {/* 2. Grahas (Sun..Ketu) */}
            {planetOrder.map((planet) => {
              const g = state.grahas[planet];
              if (!g) return null;

              const planetName = getPlanetDisplayName(planet);
              const rashiName = t('rashis')[String(g.rashi)] || String(g.rashi);
              const signLordId = RASHI_LORDS[g.rashi] || g.rashi_lord || '';
              const signLordName = getPlanetDisplayName(signLordId);

              const nakName = t('nakshatras')[String(g.nakshatra)] || String(g.nakshatra);
              const nakLordId = VIMSHOTTARI_LORDS[(g.nakshatra - 1) % 9] || g.nakshatra_lord || '';
              const nakLordName = getPlanetDisplayName(nakLordId);

              return (
                <tr key={planet} style={{ borderBottom: '1px solid var(--border)' }}>
                  <td style={{ padding: '6px 8px', fontWeight: 600 }}>
                    {planetName}
                  </td>
                  {visibleCols.house && (
                    <td style={{ textAlign: 'center', padding: '6px 8px' }}>
                      {g.house}
                    </td>
                  )}
                  {visibleCols.rashi && (
                    <td style={{ padding: '6px 8px' }}>
                      {rashiName} ({g.rashi})
                    </td>
                  )}
                  {visibleCols.sign_lord && (
                    <td style={{ padding: '6px 8px' }}>
                      {signLordName}
                    </td>
                  )}
                  {visibleCols.dignity && (
                    <td style={{ padding: '6px 8px', fontWeight: (dignities?.[planet]?.dignity === 'exalted' || dignities?.[planet]?.dignity === 'debilitated') ? 600 : 400 }}>
                      {getDignityLabel(planet, g.rashi)}
                    </td>
                  )}
                  {visibleCols.degree && (
                    <td style={{ padding: '6px 8px' }}>
                      {g.deg_dms} <span style={{ color: 'var(--text-muted)' }}>({g.sidereal_lon.toFixed(2)}°)</span>
                    </td>
                  )}
                  {visibleCols.nakshatra && (
                    <td style={{ padding: '6px 8px' }}>{nakName}</td>
                  )}
                  {visibleCols.pada && (
                    <td style={{ textAlign: 'center', padding: '6px 8px' }}>{g.pada}</td>
                  )}
                  {visibleCols.nak_lord && (
                    <td style={{ padding: '6px 8px' }}>{nakLordName}</td>
                  )}
                  {visibleCols.speed && (
                    <td style={{ textAlign: 'right', padding: '6px 8px' }}>
                      {g.speed > 0 ? `+${g.speed.toFixed(3)}` : g.speed.toFixed(3)}°
                    </td>
                  )}
                  {visibleCols.rcv && (
                    <>
                      <td style={{ textAlign: 'center', padding: '6px 6px' }}>
                        {g.retrograde ? (
                          <span className="badge badge-retro" title="Retrograde (Vakri)">R</span>
                        ) : (
                          <span style={{ color: 'var(--text-muted)' }}>-</span>
                        )}
                      </td>
                      <td style={{ textAlign: 'center', padding: '6px 6px' }}>
                        {g.combust ? (
                          <span className="badge badge-combust" title="Combust (Asta)">C</span>
                        ) : (
                          <span style={{ color: 'var(--text-muted)' }}>-</span>
                        )}
                      </td>
                      <td style={{ textAlign: 'center', padding: '6px 6px' }}>
                        {g.vargottama ? (
                          <span className="badge badge-vargottama" title="Vargottama">V</span>
                        ) : (
                          <span style={{ color: 'var(--text-muted)' }}>-</span>
                        )}
                      </td>
                    </>
                  )}
                  {visibleCols.declination && (
                    <td style={{ textAlign: 'right', padding: '6px 8px' }}>
                      {g.declination > 0 ? `+${g.declination.toFixed(2)}` : g.declination.toFixed(2)}°
                    </td>
                  )}
                  {visibleCols.elongation && (
                    <td style={{ textAlign: 'right', padding: '6px 8px' }}>
                      {g.sun_elongation.toFixed(2)}°
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
