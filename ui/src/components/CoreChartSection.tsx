import React, { useState } from 'react';
import { ScrollableTabBar } from './ScrollableTabBar';
import type { CoreChartState } from '../types/astro';
import { BookOpen, ChevronDown, ChevronUp } from 'lucide-react';

interface CoreChartSectionProps {
  coreChart: CoreChartState;
  lang?: 'en' | 'hi';
}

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
  1: 'मेष',
  2: 'वृषभ',
  3: 'मिथुन',
  4: 'कर्क',
  5: 'सिंह',
  6: 'कन्या',
  7: 'तुला',
  8: 'वृश्चिक',
  9: 'धनु',
  10: 'मकर',
  11: 'कुंभ',
  12: 'मीन',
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

export const CoreChartSection: React.FC<CoreChartSectionProps> = ({ coreChart, lang = 'en' }) => {
  const [activeTab, setActiveTab] = useState<'bhavas' | 'dignity' | 'karakas' | 'special_points'>('bhavas');
  const [karakaScheme, setKarakaScheme] = useState<'7_karakas' | '8_karakas'>('7_karakas');
  const [showInfo, setShowInfo] = useState<boolean>(false);

  const activeKarakas = karakaScheme === '7_karakas' ? coreChart.karakas_7 : coreChart.karakas_8;

  return (
    <div
      className="panel"
      style={{
        width: '100%',
        background: 'var(--surface)',
        border: '1px solid var(--border)',
        borderRadius: 'var(--radius)',
        overflow: 'hidden',
      }}
    >
      {/* Sub-tab Navigation (matches unified workbench-tablist style) */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--surface-2)',
          borderBottom: '1px solid var(--border)',
          paddingInline: 'var(--space-2)',
          gap: '8px',
        }}
      >
        <ScrollableTabBar
          className="workbench-tablist"
          role="tablist"
          aria-label={lang === 'hi' ? 'कुण्डली विवरण' : 'Chart Details'}
          style={{ paddingInline: 0 }}
        >
          {[
            { id: 'bhavas', elemId: 'tab-btn-bhavas', en: 'Bhavas (Houses 1–12)', hi: 'भाव (१–१२ भाव)' },
            { id: 'dignity', elemId: 'tab-btn-dignity', en: 'Dignity & 5-Fold Maitri', hi: 'दीप्ति एवं पंचधा मैत्री' },
            { id: 'karakas', elemId: 'tab-btn-karakas', en: 'Jaimini Karakas', hi: 'जैमिनी चर कारक' },
            { id: 'special_points', elemId: 'tab-btn-special-points', en: 'Special Lagnas & Upagrahas', hi: 'विशेष लग्न एवं उपग्रह' },
          ].map((tab) => {
            const isSel = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                id={tab.elemId}
                type="button"
                role="tab"
                aria-selected={isSel}
                className="workbench-tab"
                onClick={() => setActiveTab(tab.id as any)}
              >
                {lang === 'hi' ? tab.hi : tab.en}
              </button>
            );
          })}
        </ScrollableTabBar>

        <button
          type="button"
          className="icon-btn"
          onClick={() => setShowInfo(!showInfo)}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '5px',
            fontSize: '11.5px',
            color: 'var(--text-muted)',
            whiteSpace: 'nowrap',
            flexShrink: 0,
          }}
          title={lang === 'hi' ? 'शास्त्रीय संदर्भ देखें' : 'Toggle Classical Citations'}
        >
          <BookOpen size={13} />
          <span>{lang === 'hi' ? 'संदर्भ' : 'Sources'}</span>
          {showInfo ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
        </button>
      </div>

      <div style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>

      {/* Classical Source Info Panel */}
      {showInfo && (
        <div style={{
          padding: '12px',
          background: 'var(--bg-surface)',
          border: '1px solid var(--border-color)',
          borderRadius: '4px',
          fontSize: '12px',
          color: 'var(--text-primary)',
          lineHeight: '1.5',
        }}>
          <strong>{lang === 'hi' ? 'शास्त्रीय संदर्भ उद्धरण:' : 'Classical Reference Citations:'}</strong>
          <ul style={{ margin: '6px 0 0 18px', padding: 0 }}>
            <li><strong>Bhavas & Karakas:</strong> Brihat Parashara Hora Shastra (BPHS) Ch. 11–13 (Bhavas), Ch. 26 (Drishti).</li>
            <li><strong>Planetary Dignity:</strong> BPHS Ch. 3 v. 55–57 (Natural), v. 58–59 (Tatkalika), v. 60–61 (Panchadha Maitri).</li>
            <li><strong>Jaimini Karakas:</strong> Jaimini Upadesha Sutras Adhyaya 1 Pada 1; BPHS Ch. 32. Deterministic tie-breaker by canonical priority.</li>
            <li><strong>Special Lagnas:</strong> BPHS Ch. 5 (HL, GL, SL, IL, BL, PP).</li>
            <li><strong>Upagrahas:</strong> BPHS Ch. 3 v. 62–75; Mandi & Gulika from 8-fold Dinamana/Ratrimana division (mode: {coreChart.gulika_mandi_mode}).</li>
          </ul>
        </div>
      )}

      {/* Tab 1: Detailed Bhavas */}
      {activeTab === 'bhavas' && (() => {
        const allCuspsEqual = coreChart.bhavas.length > 0 && coreChart.bhavas.every((b) => b.cusp_dms === coreChart.bhavas[0].cusp_dms);
        const showCuspDegree = !allCuspsEqual;

        return (
          <div className="table-container" style={{ border: '1px solid var(--border-color)', borderRadius: '4px', overflowX: 'auto' }}>
            <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'var(--bg-surface)', textAlign: 'left', borderBottom: '1px solid var(--border-color)' }}>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'भाव' : 'House'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'राशि' : 'Sign (Rashi)'}</th>
                  {showCuspDegree && (
                    <th id="th-cusp-degree" style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'भाव मध्य अंश' : 'Cusp Degree'}</th>
                  )}
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'भावेश' : 'Lord'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'स्थित ग्रह' : 'Occupants'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'दृष्टिपात (ग्रह दृष्टि)' : 'Aspects Received (Graha Drishti)'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'स्थिर कारक' : 'Significator (Karaka)'}</th>
                </tr>
              </thead>
              <tbody>
                {coreChart.bhavas.map((b) => (
                  <tr key={b.house} style={{ borderBottom: '1px solid var(--border-color)' }}>
                    <td style={{ padding: '8px 12px', fontWeight: 600 }}>
                      {lang === 'hi' ? `भाव ${b.house}` : `House ${b.house}`}
                    </td>
                    <td style={{ padding: '8px 12px', textTransform: 'capitalize' }}>
                      {lang === 'hi' ? `${RASHIS_HI[b.rashi] || b.rashi_name} (${b.rashi})` : `${b.rashi_name} (${b.rashi})`}
                    </td>
                    {showCuspDegree && (
                      <td style={{ padding: '8px 12px', fontFamily: 'monospace' }}>{b.cusp_dms}</td>
                    )}
                    <td style={{ padding: '8px 12px', textTransform: 'capitalize' }}>
                      {lang === 'hi' ? (PLANET_NAMES_HI[b.lord.toLowerCase()] || b.lord) : b.lord}
                    </td>
                  <td style={{ padding: '8px 12px' }}>
                    {b.occupants.length > 0 ? (
                      <span style={{ fontWeight: 500 }}>
                        {b.occupants.map((o) => (lang === 'hi' ? (PLANET_NAMES_HI[o.toLowerCase()] || o.toUpperCase()) : o.toUpperCase())).join(', ')}
                      </span>
                    ) : (
                      <span style={{ color: 'var(--text-muted)' }}>—</span>
                    )}
                  </td>
                  <td style={{ padding: '8px 12px' }}>
                    {b.aspects_received.length > 0 ? (
                      b.aspects_received.map((a) => (lang === 'hi' ? (PLANET_NAMES_HI[a.toLowerCase()] || a.toUpperCase()) : a.toUpperCase())).join(', ')
                    ) : (
                      <span style={{ color: 'var(--text-muted)' }}>—</span>
                    )}
                  </td>
                  <td style={{ padding: '8px 12px', textTransform: 'capitalize', color: 'var(--text-muted)' }}>
                    {b.karakas.map((k) => (lang === 'hi' ? (PLANET_NAMES_HI[k.toLowerCase()] || k) : k)).join(', ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ); })()}

      {/* Tab 2: Dignity & 5-Fold Maitri */}
      {activeTab === 'dignity' && (
        <div className="table-container" style={{ border: '1px solid var(--border-color)', borderRadius: '4px', overflowX: 'auto' }}>
          <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: 'var(--bg-surface)', textAlign: 'left', borderBottom: '1px solid var(--border-color)' }}>
                <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'ग्रह' : 'Planet'}</th>
                <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'राशि' : 'Sign (Rashi)'}</th>
                <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'राशीश' : 'Sign Lord'}</th>
                <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'नैसर्गिक मैत्री' : 'Natural Maitri'}</th>
                <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'तात्कालिक मैत्री' : 'Temporal Maitri'}</th>
                <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'पंचधा सम्बन्ध' : 'Panchadha Relation'}</th>
                <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'अंतिम दीप्ति' : 'Final Dignity'}</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(coreChart.dignities).map(([planet, d]) => (
                <tr key={planet} style={{ borderBottom: '1px solid var(--border-color)' }}>
                  <td style={{ padding: '8px 12px', fontWeight: 600, textTransform: 'capitalize' }}>
                    {lang === 'hi' ? (PLANET_NAMES_HI[planet.toLowerCase()] || planet) : planet}
                  </td>
                  <td style={{ padding: '8px 12px' }}>
                    {lang === 'hi' ? `${RASHIS_HI[d.rashi] || d.rashi} (${d.rashi})` : `Sign ${d.rashi}`}
                  </td>
                  <td style={{ padding: '8px 12px', textTransform: 'capitalize' }}>
                    {lang === 'hi' ? (PLANET_NAMES_HI[d.rashi_lord.toLowerCase()] || d.rashi_lord) : d.rashi_lord}
                  </td>
                  <td style={{ padding: '8px 12px', textTransform: 'capitalize' }}>
                    {lang === 'hi' ? (DIGNITY_HI[d.natural_relationship.toLowerCase()] || d.natural_relationship) : d.natural_relationship}
                  </td>
                  <td style={{ padding: '8px 12px', textTransform: 'capitalize' }}>
                    {lang === 'hi' ? (DIGNITY_HI[d.temporal_relationship.toLowerCase()] || d.temporal_relationship) : d.temporal_relationship}
                  </td>
                  <td style={{ padding: '8px 12px', textTransform: 'capitalize' }}>
                    {lang === 'hi' ? (DIGNITY_HI[d.panchadha_relationship.toLowerCase()] || d.panchadha_relationship.replace('_', ' ')) : d.panchadha_relationship.replace('_', ' ')}
                  </td>
                  <td style={{ padding: '8px 12px' }}>
                    <span
                      style={{
                        padding: '2px 6px',
                        borderRadius: '3px',
                        fontSize: '11px',
                        fontWeight: 600,
                        textTransform: 'uppercase',
                        background: d.dignity === 'exalted' || d.dignity === 'own_sign' || d.dignity === 'moolatrikona'
                          ? 'rgba(34, 197, 94, 0.15)'
                          : d.dignity === 'debilitated' || d.dignity === 'adhi_shatru'
                          ? 'rgba(239, 68, 68, 0.15)'
                          : 'rgba(148, 163, 184, 0.15)',
                        color: d.dignity === 'exalted' || d.dignity === 'own_sign' || d.dignity === 'moolatrikona'
                          ? 'var(--success)'
                          : d.dignity === 'debilitated' || d.dignity === 'adhi_shatru'
                          ? 'var(--danger)'
                          : 'var(--text-muted)',
                      }}
                    >
                      {lang === 'hi' ? (DIGNITY_HI[d.dignity.toLowerCase()] || d.dignity.replace('_', ' ')) : d.dignity.replace('_', ' ')}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Jaimini Chara Karakas */}
      {activeTab === 'karakas' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              {lang === 'hi' ? 'पद्धति: ' : 'Scheme: '}
              <strong>
                {karakaScheme === '7_karakas'
                  ? (lang === 'hi' ? '७ चर कारक (डिफ़ॉल्ट, राहु रहित)' : '7 Karakas (Default, excluding Rahu)')
                  : (lang === 'hi' ? '८ चर कारक (राहु सहित)' : '8 Karakas (Including Rahu)')}
              </strong>
              {activeKarakas.tie_broken && (
                <span style={{ marginLeft: '12px', color: 'var(--warning)' }}>
                  {lang === 'hi' ? '⚠️ समान अंश: शास्त्रीय क्रम से हल किया गया' : '⚠️ Tie explicitly resolved by canonical order'}
                </span>
              )}
            </span>
            <div style={{ display: 'flex', gap: '6px' }}>
              <button
                onClick={() => setKarakaScheme('7_karakas')}
                style={{
                  padding: '4px 8px',
                  fontSize: '12px',
                  borderRadius: '3px',
                  border: '1px solid var(--border-color)',
                  background: karakaScheme === '7_karakas' ? 'var(--accent-color)' : 'var(--bg-surface)',
                  color: karakaScheme === '7_karakas' ? 'var(--accent-text)' : 'var(--text-muted)',
                  cursor: 'pointer',
                }}
              >
                {lang === 'hi' ? '७ कारक' : '7 Karakas'}
              </button>
              <button
                onClick={() => setKarakaScheme('8_karakas')}
                style={{
                  padding: '4px 8px',
                  fontSize: '12px',
                  borderRadius: '3px',
                  border: '1px solid var(--border-color)',
                  background: karakaScheme === '8_karakas' ? 'var(--accent-color)' : 'var(--bg-surface)',
                  color: karakaScheme === '8_karakas' ? 'var(--accent-text)' : 'var(--text-muted)',
                  cursor: 'pointer',
                }}
              >
                {lang === 'hi' ? '८ कारक' : '8 Karakas'}
              </button>
            </div>
          </div>

          <div className="table-container" style={{ border: '1px solid var(--border-color)', borderRadius: '4px', overflowX: 'auto' }}>
            <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'var(--bg-surface)', textAlign: 'left', borderBottom: '1px solid var(--border-color)' }}>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'संकेत' : 'Symbol'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'कारक नाम' : 'Karaka Name'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'कारकत्व' : 'Signification'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'ग्रह' : 'Planet'}</th>
                  <th style={{ padding: '8px 12px' }}>{lang === 'hi' ? 'राशिगत अंश' : 'Degree in Sign'}</th>
                </tr>
              </thead>
              <tbody>
                {activeKarakas.assignments.map((k) => (
                  <tr key={k.symbol} style={{ borderBottom: '1px solid var(--border-color)' }}>
                    <td style={{ padding: '8px 12px', fontWeight: 700, color: 'var(--accent-color)' }}>{k.symbol}</td>
                    <td style={{ padding: '8px 12px', fontWeight: 500 }}>{k.name}</td>
                    <td style={{ padding: '8px 12px', color: 'var(--text-muted)' }}>{k.signification}</td>
                    <td style={{ padding: '8px 12px', textTransform: 'capitalize', fontWeight: 600 }}>
                      {lang === 'hi' ? (PLANET_NAMES_HI[k.planet.toLowerCase()] || k.planet) : k.planet}
                    </td>
                    <td style={{ padding: '8px 12px', fontFamily: 'monospace' }}>{k.deg_dms}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 4: Special Lagnas & Upagrahas */}
      {activeTab === 'special_points' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '16px' }}>
          {/* Special Lagnas Card */}
          <div style={{ border: '1px solid var(--border-color)', borderRadius: '4px', overflow: 'hidden' }}>
            <div style={{ padding: '8px 12px', background: 'var(--bg-surface)', borderBottom: '1px solid var(--border-color)', fontWeight: 600, fontSize: '13px' }}>
              {lang === 'hi' ? 'विशेष लग्न (Vishesha Lagnas)' : 'Special Lagnas (Vishesha Lagnas)'}
            </div>
            <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
              <thead>
                <tr style={{ textAlign: 'left', borderBottom: '1px solid var(--border-color)' }}>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'विशेष लग्न' : 'Lagna'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'संकेत' : 'Symbol'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'अंश (DMS)' : 'Degree (DMS)'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'स्वामी' : 'Lord'}</th>
                </tr>
              </thead>
              <tbody>
                {Object.values(coreChart.special_lagnas.items).map((spl) => (
                  <tr key={spl.symbol} style={{ borderBottom: '1px solid var(--border-color)' }}>
                    <td style={{ padding: '6px 10px', fontWeight: 500 }}>{spl.name}</td>
                    <td style={{ padding: '6px 10px', fontWeight: 600, color: 'var(--accent-color)' }}>{spl.symbol}</td>
                    <td style={{ padding: '6px 10px' }}>
                      {lang === 'hi' ? `${RASHIS_HI[spl.rashi] || spl.rashi} (${spl.rashi})` : `Sign ${spl.rashi}`}
                    </td>
                    <td style={{ padding: '6px 10px', fontFamily: 'monospace' }}>{spl.deg_dms}</td>
                    <td style={{ padding: '6px 10px', textTransform: 'capitalize' }}>
                      {lang === 'hi' ? (PLANET_NAMES_HI[spl.rashi_lord.toLowerCase()] || spl.rashi_lord) : spl.rashi_lord}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Upagrahas Card */}
          <div style={{ border: '1px solid var(--border-color)', borderRadius: '4px', overflow: 'hidden' }}>
            <div style={{ padding: '8px 12px', background: 'var(--bg-surface)', borderBottom: '1px solid var(--border-color)', fontWeight: 600, fontSize: '13px' }}>
              {lang === 'hi' ? 'शास्त्रीय उपग्रह (छाया ग्रह)' : 'Classical Upagrahas (Shadow Planets)'}
            </div>
            <table className="data-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
              <thead>
                <tr style={{ textAlign: 'left', borderBottom: '1px solid var(--border-color)' }}>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'उपग्रह' : 'Upagraha'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'संकेत' : 'Symbol'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'राशि' : 'Sign'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'अंश (DMS)' : 'Degree (DMS)'}</th>
                  <th style={{ padding: '6px 10px' }}>{lang === 'hi' ? 'स्वामी' : 'Lord'}</th>
                </tr>
              </thead>
              <tbody>
                {Object.values(coreChart.upagrahas.items).map((up) => (
                  <tr key={up.symbol} style={{ borderBottom: '1px solid var(--border-color)' }}>
                    <td style={{ padding: '6px 10px', fontWeight: 500 }}>{up.name}</td>
                    <td style={{ padding: '6px 10px', fontWeight: 600, color: 'var(--accent-color)' }}>{up.symbol}</td>
                    <td style={{ padding: '6px 10px' }}>
                      {lang === 'hi' ? `${RASHIS_HI[up.rashi] || up.rashi} (${up.rashi})` : `Sign ${up.rashi}`}
                    </td>
                    <td style={{ padding: '6px 10px', fontFamily: 'monospace' }}>{up.deg_dms}</td>
                    <td style={{ padding: '6px 10px', textTransform: 'capitalize' }}>
                      {lang === 'hi' ? (PLANET_NAMES_HI[up.rashi_lord.toLowerCase()] || up.rashi_lord) : up.rashi_lord}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      </div>
    </div>
  );
};
