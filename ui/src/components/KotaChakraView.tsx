import React, { useState, useEffect } from 'react';
import { Shield, Info, ChevronDown, ChevronUp } from 'lucide-react';
import { DateTimeDDMMYYYYInput } from './DateInputs';

interface Props {
  activeKundali?: any;
  lang: 'en' | 'hi';
  activeTz: string;
}

export const KotaChakraView: React.FC<Props> = ({
  activeKundali,
  lang,
  activeTz,
}) => {
  const [targetDateStr, setTargetDateStr] = useState<string>(() => {
    return new Date().toISOString().slice(0, 16);
  });
  const [state, setState] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [showCitation, setShowCitation] = useState<boolean>(false);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const dt = new Date(targetDateStr).toISOString();
      const kundaliParam = activeKundali?.id ? `&kundali_id=${activeKundali.id}` : '';
      const res = await fetch(
        `/api/v1/chakra/kota?datetime_str=${encodeURIComponent(dt)}${kundaliParam}&tz_str=${encodeURIComponent(activeTz)}`
      );
      if (!res.ok) {
        const errJson = await res.json().catch(() => null);
        throw new Error(errJson?.detail || `Server error (${res.status}: ${res.statusText})`);
      }
      const data = await res.json();
      setState(data);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch Kota Chakra');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetDateStr, activeKundali?.id]);

  const layers = [
    { key: 'stambha', titleEn: 'Stambha (Central Pillar / Fort Heart)', titleHi: 'स्तम्भ (केन्द्र / दुर्ग हृदय)', starsCount: 4 },
    { key: 'durgantara', titleEn: 'Durgantara (Inner Valley)', titleHi: 'दुर्गांतर (आंतरिक घाटी)', starsCount: 8 },
    { key: 'prakaara', titleEn: 'Prakaara (Fort Wall / Rampart)', titleHi: 'प्राकार (प्राचीर / परकोटा)', starsCount: 8 },
    { key: 'baahya', titleEn: 'Baahya (Exterior / Outskirts)', titleHi: 'बाह्य (बाहरी क्षेत्र)', starsCount: 8 },
  ];

  return (
    <div className="workbench-section-stack">
      {/* Header & Controls */}
      <div className="toolbar-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <Shield size={15} color="var(--accent)" />
          <h3 style={{ fontSize: '14px', fontWeight: 600, margin: 0 }}>
            {lang === 'hi' ? 'कोटा चक्र (दुर्ग रक्षा एवं गोचर)' : 'Kota Chakra (Fortress Transits)'}
          </h3>
          <span className="badge">Mansagari Ch. 5</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <DateTimeDDMMYYYYInput
            value={targetDateStr}
            onChange={(val) => setTargetDateStr(val)}
            style={{ fontSize: '11.5px' }}
          />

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
            {lang === 'hi' ? 'शास्त्रीय संदर्भ व कोटा चक्र नियम' : 'Classical Citations & Kota Rules'}:
          </div>
          <div>• <strong>Mansagari Adhyaya 5</strong> (Kota Chakra & Durgadhipati Phala) [?]</div>
          <div>• <strong>4 Concentric Quadrangles</strong>: Stambha (4 stars), Durgantara (8 stars), Prakaara (8 stars), Baahya (8 stars).</div>
          <div>• <strong>Kota Lord</strong>: Janma Rashi lord · <strong>Kota Paala</strong>: Janma Nakshatra Pada ruler.</div>
          <div>• <strong>Pravesha vs Nirgamana</strong>: Direct planets enter; retrogrades exit.</div>
        </div>
      )}

      {loading && (
        <div className="panel" style={{ padding: 'var(--space-3)', color: 'var(--text-muted)', textAlign: 'center', fontSize: '12px' }}>
          {lang === 'hi' ? 'कोटा चक्र की गणना हो रही है...' : 'Calculating Kota Chakra...'}
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}

      {/* Summary Cards */}
      <div className="kpi-grid-4">
        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            {lang === 'hi' ? 'जन्म नक्षत्र' : 'Janma Nakshatra'}
          </div>
          <div style={{ fontSize: '14px', fontWeight: 700 }}>
            {state?.janma_nakshatra_name || '—'} (ID: {state?.janma_nakshatra_id || '—'})
          </div>
        </div>

        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            {lang === 'hi' ? 'कोटाधिपति (दुर्ग स्वामी)' : 'Kota Lord (Durgadhipati)'}
          </div>
          <div style={{ fontSize: '14px', fontWeight: 700, textTransform: 'capitalize' }}>
            {state?.kota_lord || '—'}
          </div>
        </div>

        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            {lang === 'hi' ? 'कोटापाल (दुर्ग रक्षक)' : 'Kota Paala (Durgapaala)'}
          </div>
          <div style={{ fontSize: '14px', fontWeight: 700, textTransform: 'capitalize' }}>
            {state?.kota_paala || '—'}
          </div>
        </div>

        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            {lang === 'hi' ? 'दुर्ग स्थिति' : 'Fortress Status'}
          </div>
          <div style={{ fontSize: '14px', fontWeight: 700, textTransform: 'capitalize' }}>
            {state?.siege_status || '—'} [?]
          </div>
        </div>
      </div>

      {/* 4 Concentric Layers Breakdown (2x2 Compact Grid) */}
      <div className="kota-layers-grid">
        {layers.map((l) => {
          const starsInLayer = state?.layers?.[l.key] || [];
          const planetsInLayer = (state?.planets || []).filter((p: any) => p.layer === l.key);

          return (
            <div key={l.key} className="panel" style={{ padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px', borderBottom: '1px solid var(--border)', paddingBottom: '6px' }}>
                <div style={{ fontWeight: 600, fontSize: '12.5px' }}>
                  {lang === 'hi' ? l.titleHi : l.titleEn}
                </div>
                <span className="badge">
                  {starsInLayer.length} {lang === 'hi' ? 'नक्षत्र' : 'Stars'}
                </span>
              </div>

              {/* Occupying transiting planets */}
              <div style={{ marginBottom: '8px', display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '4px' }}>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  {lang === 'hi' ? 'गोचर ग्रह:' : 'Transiting:'}
                </span>
                {planetsInLayer.length > 0 ? (
                  planetsInLayer.map((p: any, idx: number) => (
                    <span key={idx} className="badge" style={{ color: 'var(--accent)', fontWeight: 600 }}>
                      {p.planet.toUpperCase()} {p.retrograde ? '(R)' : ''} · {p.nakshatra_name}
                    </span>
                  ))
                ) : (
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    {lang === 'hi' ? 'कोई नहीं' : 'None'}
                  </span>
                )}
              </div>

              {/* Stars in this quadrangle */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                {starsInLayer.map((st: any) => {
                  const isJanma = st.nakshatra_id === state?.janma_nakshatra_id;
                  return (
                    <span
                      key={st.nakshatra_id}
                      style={{
                        fontSize: '11px',
                        padding: '2px 6px',
                        border: isJanma ? '1px solid var(--accent)' : '1px solid var(--border)',
                        borderRadius: 'var(--radius-sm)',
                        background: isJanma ? 'var(--accent-subtle)' : 'var(--surface-2)',
                        fontWeight: isJanma ? 600 : 400,
                      }}
                    >
                      {lang === 'hi' ? st.name_hi : st.name} (#{st.nakshatra_id})
                      {isJanma ? ' ★' : ''}
                    </span>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
