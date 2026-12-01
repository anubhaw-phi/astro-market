import React, { useState, useEffect } from 'react';
import { Info, Search, ChevronDown, ChevronUp } from 'lucide-react';
import { DateTimeDDMMYYYYInput } from './DateInputs';

interface Props {
  activeKundali?: any;
  lang: 'en' | 'hi';
  activeTz: string;
}

interface CellData {
  r: number;
  c: number;
  type: string;
  code: string | number;
  label?: string;
  label_en: string;
  label_hi?: string;
  occupants?: any[];
  vedhas?: any[];
  has_malefic_vedha?: boolean;
  has_benefic_vedha?: boolean;
}

const SENSITIVE_POINT_NAMES_HI: Record<string, string> = {
  janma: 'जन्म',
  karma: 'कर्म',
  sanghatika: 'सांघातिक',
  samudayika: 'सामुदायिक',
  vainashika: 'वैनाषिक',
  manasa: 'मानस',
  jati: 'जाति',
  desha: 'देश',
  abhisheka: 'अभिषेक',
  abhishekha: 'अभिषेक',
};

const NAKSHATRA_NAMES_HI: Record<string, string> = {
  'Ashwini': 'अश्विनी',
  'Bharani': 'भरणी',
  'Krittika': 'कृत्तिका',
  'Rohini': 'रोहिणी',
  'Mrigashira': 'मृगशिरा',
  'Ardra': 'आर्द्रा',
  'Punarvasu': 'पुनर्वसु',
  'Pushya': 'पुष्य',
  'Ashlesha': 'आश्लेषा',
  'Magha': 'मघा',
  'Purva Phalguni': 'पूर्वाफाल्गुनी',
  'Uttara Phalguni': 'उत्तराफाल्गुनी',
  'Hasta': 'हस्त',
  'Chitra': 'चित्रा',
  'Swati': 'स्वाति',
  'Vishakha': 'विशाखा',
  'Anuradha': 'अनुराधा',
  'Jyeshtha': 'ज्येष्ठा',
  'Moola': 'मूल',
  'Purva Ashadha': 'पूर्वाषाढ़ा',
  'Uttara Ashadha': 'उत्तराषाढ़ा',
  'Abhijit': 'अभिजित',
  'Shravana': 'श्रवण',
  'Dhanishta': 'धनिष्ठा',
  'Shatabhisha': 'शतभिषा',
  'Purva Bhadrapada': 'पूर्वाभाद्रपद',
  'Uttara Bhadrapada': 'उत्तराभाद्रपद',
  'Revati': 'रेवती',
};

export const SarvatobhadraChakra: React.FC<Props> = ({
  activeKundali,
  lang,
  activeTz,
}) => {
  const [calculationMode, setCalculationMode] = useState<'classical_unequal' | 'equal_28'>('classical_unequal');
  const [targetDateStr, setTargetDateStr] = useState<string>(() => {
    return new Date().toISOString().slice(0, 16);
  });
  const [state, setState] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Selected cell for ray tracing
  const [selectedCell, setSelectedCell] = useState<{ r: number; c: number } | null>(null);

  // Name resolver state
  const [searchName, setSearchName] = useState<string>('');
  const [resolvedName, setResolvedName] = useState<any>(null);

  // Info panel collapse
  const [showCitation, setShowCitation] = useState<boolean>(false);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const dt = new Date(targetDateStr).toISOString();
      const kundaliParam = activeKundali?.id ? `&kundali_id=${activeKundali.id}` : '';
      const res = await fetch(
        `/api/v1/chakra/sarvatobhadra?datetime_str=${encodeURIComponent(dt)}${kundaliParam}&calculation_mode=${calculationMode}&tz_str=${encodeURIComponent(activeTz)}`
      );
      if (!res.ok) {
        const errJson = await res.json().catch(() => null);
        throw new Error(errJson?.detail || `Server error (${res.status}: ${res.statusText})`);
      }
      const data = await res.json();
      setState(data);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch Sarvatobhadra state');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetDateStr, calculationMode, activeKundali?.id]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchName.trim()) return;
    try {
      const res = await fetch(`/api/v1/chakra/sarvatobhadra/name-to-nakshatra?name=${encodeURIComponent(searchName.trim())}`);
      if (!res.ok) throw new Error('Name lookup failed');
      const data = await res.json();
      setResolvedName(data);
      if (data.cell_coord) {
        setSelectedCell({ r: data.cell_coord[0], c: data.cell_coord[1] });
      }
    } catch (err) {
      setResolvedName(null);
    }
  };

  // Find rays hitting or originating from selected cell
  const getSelectedRays = () => {
    if (!selectedCell || !state?.active_vedha_rays) return [];
    return state.active_vedha_rays.filter(
      (ray: any) =>
        (ray.source_r === selectedCell.r && ray.source_c === selectedCell.c) ||
        (ray.target_r === selectedCell.r && ray.target_c === selectedCell.c)
    );
  };

  const selectedRays = getSelectedRays();
  const highlightedTargetCoords = new Set(
    selectedRays.map((r: any) => `${r.target_r},${r.target_c}`)
  );

  return (
    <div className="workbench-section-stack">
      {/* Header & Controls Bar */}
      <div className="toolbar-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
          <h3 style={{ fontSize: '14px', fontWeight: 600, margin: 0 }}>
            {lang === 'hi' ? 'सर्वतोभद्र चक्र (81-कोष्ठक)' : 'Sarvatobhadra Chakra (81-Cell Grid)'}
          </h3>
          <span className="badge">
            {state?.calculation_mode === 'classical_unequal' ? (lang === 'hi' ? 'शास्त्रीय अभिजित' : 'Classical Abhijit') : 'Equal 28'}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
          <DateTimeDDMMYYYYInput
            value={targetDateStr}
            onChange={(val) => setTargetDateStr(val)}
            style={{ fontSize: '11.5px' }}
          />

          <select
            value={calculationMode}
            onChange={(e) => setCalculationMode(e.target.value as any)}
            style={{ fontSize: '11.5px', padding: '3px 7px', background: 'var(--surface-2)' }}
          >
            <option value="classical_unequal">Classical Abhijit (276°40' - 280°53')</option>
            <option value="equal_28">Equal 28-Star Division (12°51'25")</option>
          </select>

          <button
            type="button"
            onClick={() => setShowCitation(!showCitation)}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11.5px', padding: '3px 8px', background: 'var(--surface-2)' }}
          >
            <Info size={13} />
            <span>{lang === 'hi' ? 'स्रोत विवरण' : 'Source Citation'}</span>
            {showCitation ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
          </button>
        </div>
      </div>

      {/* Citation Box */}
      {showCitation && (
        <div className="info-banner-note">
          <div style={{ fontWeight: 600, marginBottom: '4px' }}>
            {lang === 'hi' ? 'शास्त्रीय संदर्भ व वेध सूत्र' : 'Classical Citations & Vedha Rules'}:
          </div>
          <div>• <strong>Narapati Jayacharya Swarodaya</strong> (Verses 1–55) & <strong>Mansagari</strong> Adhyaya 5 [?]</div>
          <div>• <strong>Abhijit Boundaries</strong>: 276°40'00" to 280°53'20" (last 1/4 of Uttara Ashadha and first 1/15 of Shravana).</div>
          <div>• <strong>3 Rays (Tri-Rasmi Vedha)</strong>: Sammukha (straight), Vama (left diagonal), and Dakshina (right diagonal).</div>
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}

      {/* Main Layout: Compact 9x9 Grid (fits single screen) + Sensitive Points & Lookup Sidebar */}
      <div className="chakra-split-grid">
        {/* 9x9 Grid */}
        <div
          id="sarvatobhadra-grid-card"
          className="panel"
          style={{
            width: '100%',
            maxWidth: '415px',
            padding: '6px',
            display: 'flex',
            flexDirection: 'column',
            gap: '2px',
          }}
        >
          {state?.grid ? (
            state.grid.map((row: CellData[], rIdx: number) => (
              <div key={`r-${rIdx}`} style={{ display: 'flex', gap: '2px', width: '100%' }}>
                {row.map((cell: CellData, cIdx: number) => {
                  const isSelected = selectedCell?.r === rIdx && selectedCell?.c === cIdx;
                  const isRayTarget = highlightedTargetCoords.has(`${rIdx},${cIdx}`);
                  const hasPlanets = cell.occupants && cell.occupants.length > 0;
                  const isCorner = (rIdx === 0 || rIdx === 8) && (cIdx === 0 || cIdx === 8);
                  const isCenter = rIdx === 4 && cIdx === 4;

                  return (
                    <div
                      key={`cell-${rIdx}-${cIdx}`}
                      onClick={() => setSelectedCell({ r: rIdx, c: cIdx })}
                      style={{
                        flex: 1,
                        minInlineSize: 0,
                        aspectRatio: '1 / 1',
                        overflow: 'hidden',
                        border: isSelected
                          ? '2px solid var(--accent)'
                          : isRayTarget
                          ? '2px dashed var(--accent)'
                          : cell.has_malefic_vedha
                          ? '1px solid var(--text)'
                          : '1px solid var(--border)',
                        background: isSelected
                          ? 'var(--surface-2)'
                          : isCenter
                          ? 'var(--surface-2)'
                          : 'var(--surface)',
                        borderRadius: '2px',
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                        padding: '1px',
                        boxSizing: 'border-box',
                        position: 'relative',
                      }}
                    >
                      {/* Cell label */}
                      <span
                        style={{
                          fontSize: isCorner || isCenter ? '10px' : '9px',
                          fontWeight: cell.type === 'nakshatra' ? 600 : 400,
                          color: isSelected ? 'var(--accent)' : 'var(--text)',
                          textAlign: 'center',
                          lineHeight: 1.1,
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap',
                          maxWidth: '100%',
                        }}
                      >
                        {lang === 'hi'
                          ? (cell.label_hi || cell.label || cell.label_en)
                          : (cell.label_en || cell.label_hi || cell.label)}
                      </span>

                      {/* Planet occupants */}
                      {hasPlanets && (
                        <div
                          style={{
                            display: 'flex',
                            flexWrap: 'wrap',
                            justifyContent: 'center',
                            gap: '2px',
                            marginTop: '2px',
                          }}
                        >
                          {cell.occupants!.map((p: any, idx: number) => (
                            <span
                              key={idx}
                              style={{
                                fontSize: '8px',
                                fontWeight: 700,
                                padding: '1px 2px',
                                border: '1px solid var(--border)',
                                borderRadius: '2px',
                                background: 'var(--surface-2)',
                                color: p.is_malefic ? 'var(--text)' : 'var(--text-muted)',
                              }}
                            >
                              {p.planet.slice(0, 2).toUpperCase()}
                              {p.retrograde ? 'ᴿ' : ''}
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Malefic vedha indicator dot (flat, no color) */}
                      {cell.has_malefic_vedha && (
                        <span
                          style={{
                            position: 'absolute',
                            top: '1px',
                            right: '2px',
                            fontSize: '8px',
                            fontWeight: 700,
                          }}
                        >
                          ✕
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            ))
          ) : (
            <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
              {loading ? 'Calculating Sarvatobhadra Chakra...' : 'No grid data'}
            </div>
          )}
        </div>

        {/* 9 Sensitive Points + Syllable Search Sidebar */}
        <div className="panel" style={{ padding: 'var(--space-3)', fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <form onSubmit={handleSearch} style={{ display: 'flex', alignItems: 'center', gap: '6px', paddingBottom: '8px', borderBottom: '1px solid var(--border)' }}>
            <Search size={13} style={{ color: 'var(--text-muted)', flexShrink: 0 }} />
            <input
              type="text"
              placeholder={lang === 'hi' ? 'नाम / प्रथम अक्षर (उदा. Ramesh)...' : 'Syllable lookup (e.g. Ramesh)...'}
              value={searchName}
              onChange={(e) => setSearchName(e.target.value)}
              style={{ fontSize: '11.5px', padding: '3px 7px', flex: 1, minInlineSize: 0, background: 'var(--surface-2)' }}
            />
            <button type="submit" style={{ fontSize: '11.5px', padding: '3px 9px', background: 'var(--surface-2)' }}>
              {lang === 'hi' ? 'खोजें' : 'Locate'}
            </button>
          </form>

          {resolvedName && (
            <div style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
              {lang === 'hi' ? 'प्राप्त नक्षत्र' : 'Matched'}: <strong>{resolvedName.nakshatra_name}</strong> ({resolvedName.matched_syllable})
            </div>
          )}

          <div>
            <h4 style={{ fontSize: '12.5px', fontWeight: 600, margin: '0 0 3px 0' }}>
              {lang === 'hi' ? '9 विशेष संवेदनशील नक्षत्र (जन्म आदि)' : '9 Sensitive Nakshatras (Sarvatobhadra)'}
            </h4>
            <p style={{ color: 'var(--text-muted)', fontSize: '11px', margin: 0 }}>
              {lang === 'hi'
                ? 'जन्म नक्षत्र से गणना किए गए विशेष बिन्दु और उन पर वेध प्रभाव:'
                : 'Sensitive stars from natal Moon and active vedha status:'}
            </p>
          </div>

          {state?.special_nakshatras && Object.keys(state.special_nakshatras).length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {Object.entries(state.special_nakshatras).map(([key, val]: [string, any]) => (
                <div
                  key={key}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '4px 6px',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    background: val.is_afflicted ? 'var(--surface-2)' : 'transparent',
                  }}
                >
                  <div>
                    <span style={{ fontWeight: 600, textTransform: 'capitalize' }}>
                      {lang === 'hi' ? (SENSITIVE_POINT_NAMES_HI[key.toLowerCase()] || key) : key}
                    </span>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)', marginLeft: '6px' }}>
                      (#{val.offset})
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span>
                      {lang === 'hi' ? (NAKSHATRA_NAMES_HI[val.nakshatra_name] || val.nakshatra_name) : val.nakshatra_name}
                    </span>
                    <span
                      style={{
                        fontSize: '10px',
                        fontWeight: 600,
                        padding: '1px 4px',
                        border: '1px solid var(--border)',
                        borderRadius: '2px',
                      }}
                    >
                      {val.is_afflicted
                        ? (lang === 'hi' ? 'वेध युक्त [?]' : 'Afflicted [?]')
                        : (lang === 'hi' ? 'वेध मुक्त [?]' : 'Clear [?]')}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
              {lang === 'hi' ? 'कुण्डली के जन्म नक्षत्र की आवश्यकता है।' : 'Requires natal Moon longitude.'}
            </div>
          )}

          {/* Vedha Ray Summary for Selected Cell */}
          {selectedCell && (
            <div style={{ marginTop: '4px', borderTop: '1px solid var(--border)', paddingTop: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                <h5 style={{ fontSize: '12px', fontWeight: 600, margin: 0 }}>
                  {lang === 'hi' ? `वेध किरणें (${selectedCell.r},${selectedCell.c})` : `Vedha Rays (${selectedCell.r},${selectedCell.c})`}
                </h5>
                <button type="button" onClick={() => setSelectedCell(null)} style={{ fontSize: '10.5px', padding: '1px 6px' }}>
                  {lang === 'hi' ? 'हटाएं' : 'Clear'}
                </button>
              </div>
              {selectedRays.length > 0 ? (
                <div style={{ maxHeight: '160px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  {selectedRays.map((r: any, idx: number) => (
                    <div
                      key={idx}
                      style={{
                        fontSize: '11px',
                        padding: '3px 6px',
                        border: '1px solid var(--border)',
                        borderRadius: '2px',
                        display: 'flex',
                        justifyContent: 'space-between',
                      }}
                    >
                      <span>
                        {r.ray_type.toUpperCase()}: ({r.source_r},{r.source_c}) → ({r.target_r},{r.target_c})
                      </span>
                      <span style={{ color: r.is_malefic ? 'var(--text)' : 'var(--text-muted)' }}>
                        {r.cell?.label_en}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                  {lang === 'hi' ? 'इस कोष्ठक पर कोई सक्रिय वेध नहीं है।' : 'No active vedha rays striking this cell.'}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
