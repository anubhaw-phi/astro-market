import React, { useState, useEffect } from 'react';
import { Shield, BarChart3, Info, HelpCircle, Layers } from 'lucide-react';
import { API_BASE } from '../services/api';

interface StrengthTabProps {
  kundali: any;
  lang?: string;
  activeTz?: string;
}

const PLANET_NAMES_HI: Record<string, string> = {
  sun: 'सूर्य',
  moon: 'चन्द्र',
  mars: 'मंगल',
  mercury: 'बुध',
  jupiter: 'गुरु',
  venus: 'शुक्र',
  saturn: 'शनि',
};

export const StrengthTab: React.FC<StrengthTabProps> = ({ kundali, lang = 'en' }) => {
  const [data, setData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [activeSubTab, setActiveSubTab] = useState<'overview' | 'planets' | 'bhavas'>('overview');
  const [showInfo, setShowInfo] = useState<boolean>(false);

  useEffect(() => {
    if (!kundali?.id) return;
    setIsLoading(true);
    setError(null);

    fetch(`${API_BASE}/kundalis/${kundali.id}/shadbala`)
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
  }, [kundali]);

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

  const planetsList = ['sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn'].map(
    (p) => data.planets[p]
  );
  // Max ratio for bar scaling (typically ~1.6)
  const maxRatio = Math.max(...planetsList.map((p) => p.ratio), 1.6);

  return (
    <div className="workbench-section-stack">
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

        <div className="workbench-tablist" role="tablist" aria-label="Strength Sections">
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
        </div>
      </div>

      {/* Info Panel (EN / HI) */}
      {showInfo && (
        <div className="info-banner-note">
          <div style={{ fontWeight: 700, marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <HelpCircle size={14} />
            <span>{lang === 'hi' ? 'षड्बल एवं भाव बल शास्त्रीय आधार' : 'Classical Shadbala & Bhava Bala Guide'}</span>
          </div>
          {lang === 'hi' ? (
            <div>
              षड्बल महर्षि पाराशर (बृहत्पाराशर होराशास्त्र, अध्याय २७-२९) द्वारा प्रतिपादित ग्रहों के ६ प्रकार के बलों (स्थान, दिग्, काल, चेष्टा, नैसर्गिक, दृग्) का योग है।
              प्रत्येक ग्रह की न्यूनतम आवश्यकता (रूप में) निर्धारित है; अनुपात = रूप / न्यूनतम आवश्यकता। १.० से अधिक अनुपात होने पर ग्रह पूर्ण बली माना जाता है।
              भाव बल (अध्याय ३०) भावाधिपति बल, भाव दिग्बल एवं भाव दृष्टि बल का योग है।
            </div>
          ) : (
            <div>
              Shadbala represents the 6-fold source of planetary strength codified in Brihat Parashara Hora Shastra (BPHS Ch. 27-29): Sthana, Dig, Kaala, Chesta, Naisargika, and Drik.
              Ratio = Rupas / Minimum Requirement (≥ 1.0 indicates adequate strength). Bhava Bala (BPHS Ch. 30) sums Bhavadhipati, Bhavdig, and Bhavdrishti Bala.
            </div>
          )}
        </div>
      )}

      {/* Chart Facts Bar */}
      <div className="kpi-grid-4">
        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{lang === 'hi' ? 'सर्वाधिक बली ग्रह' : 'Strongest Planet'}</div>
          <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--accent)', textTransform: 'capitalize' }}>
            {lang === 'hi' ? (PLANET_NAMES_HI[data.strongest_planet] || data.strongest_planet) : data.strongest_planet} ({data.planets[data.strongest_planet]?.ratio.toFixed(2)}x)
          </div>
        </div>
        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{lang === 'hi' ? 'न्यूनतम बली ग्रह' : 'Weakest Planet'}</div>
          <div style={{ fontSize: '13.5px', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'capitalize' }}>
            {lang === 'hi' ? (PLANET_NAMES_HI[data.weakest_planet] || data.weakest_planet) : data.weakest_planet} ({data.planets[data.weakest_planet]?.ratio.toFixed(2)}x)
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

      {/* SUBTAB 1: COMPARATIVE BARS */}
      {activeSubTab === 'overview' && (
        <div className="panel">
          <div className="panel-header">
            <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <BarChart3 size={15} color="var(--accent)" />
              {lang === 'hi' ? 'ग्रह षड्बल अनुपात (न्यूनतम आवश्यकता के सापेक्ष)' : 'Planetary Shadbala Ratio (vs Minimum Requirement)'}
            </span>
            <span className="badge">
              {lang === 'hi' ? 'सीमा = 1.00' : 'Threshold = 1.00'}
            </span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', padding: 'var(--space-3)' }}>
            {planetsList
              .sort((a, b) => b.ratio - a.ratio)
              .map((p) => {
                const pct = Math.min(100, Math.round((p.ratio / maxRatio) * 100));
                const thresholdPct = Math.round((1.0 / maxRatio) * 100);
                const isAdequate = p.ratio >= 1.0;

                return (
                  <div key={p.planet} style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                      <span style={{ fontWeight: 600, textTransform: 'capitalize' }}>
                        {lang === 'hi'
                          ? `क्रमांक ${p.relative_rank} — ${PLANET_NAMES_HI[p.planet] || p.planet}`
                          : `Rank #${p.relative_rank} — ${p.planet}`}
                      </span>
                      <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text)' }}>
                        {p.ratio.toFixed(2)}x ({p.shadbala_rupas.toFixed(2)} / {p.minimum_requirement.toFixed(1)} {lang === 'hi' ? 'रूप' : 'Rupas'})
                      </span>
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
                      <div
                        style={{
                          position: 'absolute',
                          top: 0,
                          bottom: 0,
                          left: `${thresholdPct}%`,
                          width: '2px',
                          background: 'var(--text)',
                          opacity: 0.45,
                          zIndex: 2,
                        }}
                        title={lang === 'hi' ? '1.0 न्यूनतम आवश्यकता' : '1.0 Minimum Requirement'}
                      />
                      <div
                        style={{
                          height: '100%',
                          width: `${pct}%`,
                          background: isAdequate ? 'var(--accent)' : 'var(--text-muted)',
                          borderRadius: 'var(--radius-sm)',
                          transition: 'width 0.3s ease',
                        }}
                      />
                    </div>
                  </div>
                );
              })}
          </div>
        </div>
      )}

      {/* SUBTAB 2: PLANETARY COMPONENTS BREAKDOWN */}
      {activeSubTab === 'planets' && (
        <div className="panel">
          <div className="panel-header">
            <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Layers size={15} color="var(--accent)" />
              {lang === 'hi' ? 'षड्बल घटक विवरण (विरूपा एवं रूप)' : 'Shadbala Component Details (Virupas & Rupas)'}
            </span>
          </div>

          <div className="data-table-scroll">
            <table className="tabular-nums" style={{ fontSize: '11.5px', textAlign: 'right' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'ग्रह' : 'Planet'}</th>
                  <th>{lang === 'hi' ? 'स्थान' : 'Sthana'}</th>
                  <th>{lang === 'hi' ? 'दिग्' : 'Dig'}</th>
                  <th>{lang === 'hi' ? 'काल' : 'Kaala'}</th>
                  <th>{lang === 'hi' ? 'चेष्टा' : 'Chesta'}</th>
                  <th>{lang === 'hi' ? 'नैसर्गिक' : 'Naisargika'}</th>
                  <th>{lang === 'hi' ? 'दृग्' : 'Drik'}</th>
                  <th>{lang === 'hi' ? 'कुल (v)' : 'Total (v)'}</th>
                  <th>{lang === 'hi' ? 'रूप' : 'Rupas'}</th>
                  <th>{lang === 'hi' ? 'अपेक्षित' : 'Req'}</th>
                  <th>{lang === 'hi' ? 'अनुपात' : 'Ratio'}</th>
                  <th>{lang === 'hi' ? 'क्रमांक' : 'Rank'}</th>
                  <th>{lang === 'hi' ? 'इष्ट' : 'Ishta'}</th>
                  <th>{lang === 'hi' ? 'कष्ट' : 'Kashta'}</th>
                </tr>
              </thead>
              <tbody>
                {['sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn'].map((pName) => {
                  const p = data.planets[pName];
                  return (
                    <tr key={pName}>
                      <td style={{ textAlign: 'left', fontWeight: 600, textTransform: 'capitalize' }}>
                        {lang === 'hi' ? (PLANET_NAMES_HI[p.planet] || p.planet) : p.planet}
                      </td>
                      <td>{p.sthana_bala.total_sthana_bala.toFixed(2)}</td>
                      <td>{p.dig_bala.toFixed(2)}</td>
                      <td>{p.kaala_bala.total_kaala_bala.toFixed(2)}</td>
                      <td>{p.chesta_bala.toFixed(2)}</td>
                      <td>{p.naisargika_bala.toFixed(2)}</td>
                      <td>{p.drik_bala.toFixed(2)}</td>
                      <td style={{ fontWeight: 700, color: 'var(--accent)' }}>{p.total_shadbala.toFixed(2)}</td>
                      <td style={{ fontWeight: 700 }}>{p.shadbala_rupas.toFixed(2)}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{p.minimum_requirement.toFixed(1)}</td>
                      <td style={{ fontWeight: 700, color: p.ratio >= 1.0 ? 'var(--text)' : 'var(--text-muted)' }}>{p.ratio.toFixed(2)}</td>
                      <td style={{ fontWeight: 600 }}>#{p.relative_rank}</td>
                      <td>{p.ishta_phala.toFixed(2)}</td>
                      <td>{p.kashta_phala.toFixed(2)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* SUBTAB 3: BHAVA BALA */}
      {activeSubTab === 'bhavas' && (
        <div className="panel">
          <div className="panel-header">
            <span style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Shield size={15} color="var(--accent)" />
              {lang === 'hi' ? 'द्वादश भाव बल विवरण (१२ भाव)' : 'Twelve House Potency (Bhava Bala)'}
            </span>
          </div>

          <div className="data-table-scroll">
            <table className="tabular-nums" style={{ fontSize: '11.5px', textAlign: 'right' }}>
              <thead>
                <tr>
                  <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'भाव' : 'House'}</th>
                  <th style={{ textAlign: 'left' }}>{lang === 'hi' ? 'भावेश' : 'Ruler'}</th>
                  <th>{lang === 'hi' ? 'भावाधिपति (v)' : 'Bhavadhipati (v)'}</th>
                  <th>{lang === 'hi' ? 'भावदिग् (v)' : 'Bhavdig (v)'}</th>
                  <th>{lang === 'hi' ? 'भावदृष्टि (v)' : 'Bhavdrishti (v)'}</th>
                  <th>{lang === 'hi' ? 'कुल भाव बल (v)' : 'Total Bhava Bala (v)'}</th>
                  <th>{lang === 'hi' ? 'रूप' : 'Rupas'}</th>
                  <th>{lang === 'hi' ? 'सापेक्ष क्रमांक' : 'Relative Rank'}</th>
                </tr>
              </thead>
              <tbody>
                {data.bhavas.map((b: any) => (
                  <tr key={b.bhava}>
                    <td style={{ textAlign: 'left', fontWeight: 700 }}>
                      {lang === 'hi' ? `भाव ${b.bhava}` : `House ${b.bhava}`}
                    </td>
                    <td style={{ textAlign: 'left', textTransform: 'capitalize' }}>
                      {lang === 'hi' ? (PLANET_NAMES_HI[b.ruler.toLowerCase()] || b.ruler) : b.ruler}
                    </td>
                    <td>{b.bhavadhipati_bala.toFixed(2)}</td>
                    <td>{b.bhavdig_bala.toFixed(2)}</td>
                    <td>{b.bhavdrishti_bala.toFixed(2)}</td>
                    <td style={{ fontWeight: 700, color: 'var(--accent)' }}>{b.total_bhava_bala.toFixed(2)}</td>
                    <td style={{ fontWeight: 600 }}>{b.bhava_rupas.toFixed(2)}</td>
                    <td style={{ fontWeight: 700 }}>#{b.relative_rank}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
