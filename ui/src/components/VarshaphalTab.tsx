import React, { useState, useEffect } from 'react';
import { API_BASE } from '../services/api';
import { Calendar, Compass, Shield, Award, Sparkles, Info, RefreshCw } from 'lucide-react';
import { formatDateTimeDDMMYYYY } from '../utils/timezone';

export interface KundaliItem {
  id: string;
  name: string;
  local_datetime: string;
  timezone: string;
  lat: number;
  lon: number;
  [key: string]: any;
}

interface MuddaDashaPeriod {
  lord: string;
  start_utc: string;
  end_utc: string;
  duration_days: number;
  start_local_str: string;
  end_local_str: string;
}

interface TajikaYogaResult {
  yoga_name: string;
  yoga_name_hi: string;
  category: string;
  planet1: string;
  planet2: string;
  aspect_type: string;
  orb_limit_deg: number;
  actual_diff_deg: number;
  source_citation: string;
  rule_condition: string;
  explanation: string;
}

interface PanchadhikariItem {
  role: string;
  role_hi: string;
  candidate_planet: string;
  selection_basis: string;
}

interface VarshaphalHeaderCard {
  id: string;
  title: string;
  title_hi: string;
  value: string;
  subtext: string;
}

interface VarshaphalReport {
  target_year: number;
  age_years: number;
  return_datetime_utc: string;
  return_datetime_local_str: string;
  timezone: string;
  return_ayanamsa_deg_dms: string;
  return_ayanamsa_float: number;
  varsha_lagna_rashi: number;
  varsha_lagna_name: string;
  varsha_lagna_deg_dms: string;
  varsha_moon_rashi: number;
  varsha_moon_name: string;
  varsha_moon_nakshatra: string;
  varsha_moon_nakshatra_pada: number;
  muntha_rashi: number;
  muntha_name: string;
  muntha_house_from_varsha_lagna: number;
  panchadhikaris: PanchadhikariItem[];
  varsheshwara: string;
  mudda_dashas: MuddaDashaPeriod[];
  tajika_yogas: TajikaYogaResult[];
  named_settings_used: Record<string, string>;
  header_cards?: VarshaphalHeaderCard[];
}

interface VarshaphalTabProps {
  kundali: KundaliItem;
  lang?: 'en' | 'hi';
}

export const VarshaphalTab: React.FC<VarshaphalTabProps> = ({ kundali, lang = 'en' }) => {
  const currentYear = new Date().getFullYear();
  const [targetYear, setTargetYear] = useState<number>(currentYear);
  const [method, setMethod] = useState<string>('tropical_return');
  const [report, setReport] = useState<VarshaphalReport | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!kundali.id) return;
    setLoading(true);
    setError(null);

    fetch(`${API_BASE}/kundalis/${kundali.id}/varshaphal?year=${targetYear}&method=${method}`)
      .then(async (res) => {
        if (!res.ok) {
          const errJson = await res.json().catch(() => null);
          throw new Error(errJson?.detail || `Server error (${res.status}): Failed to calculate Varshaphal`);
        }
        return res.json();
      })
      .then((data: VarshaphalReport) => {
        setReport(data);
      })
      .catch((err: any) => {
        setError(err.message || 'Error loading Varshaphal');
      })
      .finally(() => setLoading(false));
  }, [kundali.id, targetYear, method]);

  return (
    <div className="workbench-section-stack">
      {/* Top Controls: Year Selection & Method */}
      <div className="toolbar-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Calendar size={15} color="var(--accent)" />
          <label style={{ fontSize: '12.5px', fontWeight: 600 }}>
            {lang === 'hi' ? 'वर्ष चुनें (Return Year):' : 'Solar Return Year:'}
          </label>
          <input
            type="number"
            min={1900}
            max={2100}
            value={targetYear}
            onChange={(e) => setTargetYear(parseInt(e.target.value) || currentYear)}
            style={{ width: '88px', fontSize: '12.5px', fontFamily: 'var(--font-mono)', background: 'var(--surface-2)' }}
          />
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Compass size={15} color="var(--accent)" />
          <label style={{ fontSize: '12.5px', fontWeight: 600 }}>
            {lang === 'hi' ? 'गणना विधि:' : 'Method:'}
          </label>
          <select
            value={method}
            onChange={(e) => setMethod(e.target.value)}
            style={{ fontSize: '12px', background: 'var(--surface-2)' }}
          >
            <option value="tropical_return">Tropical Sun Return (Matches AstroSage 14:51)</option>
            <option value="sidereal_return">Sidereal Sun Longitude Return (15:11)</option>
          </select>
        </div>
      </div>

      {loading && (
        <div className="panel" style={{ padding: 'var(--space-5)', textAlign: 'center', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', fontSize: '12.5px' }}>
          <RefreshCw size={15} />
          <span>{lang === 'hi' ? 'वर्षफल गणना प्रगति पर है...' : 'Calculating Varshaphal solar return...'}</span>
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}

      {report && !loading && (
        <>
          {/* Header Strip: Year, Method, Return Epoch with Offset */}
          <div className="varshaphal-strip" style={{ marginBottom: 0 }}>
            <div className="varshaphal-strip-item">
              <span className="varshaphal-strip-label">{lang === 'hi' ? 'वर्ष एवं आयु' : 'Return Year & Age'}</span>
              <span className="varshaphal-strip-val">{report.target_year} (Age {report.age_years})</span>
            </div>
            <div className="varshaphal-strip-item">
              <span className="varshaphal-strip-label">{lang === 'hi' ? 'गणना पद्धति' : 'Solar Method'}</span>
              <span className="varshaphal-strip-val">
                {method === 'tropical_return' ? 'Tropical Sun Return' : 'Sidereal Sun Return'}
              </span>
            </div>
            <div className="varshaphal-strip-item">
              <span className="varshaphal-strip-label">{lang === 'hi' ? 'वर्ष प्रवेश समय (स्थानीय)' : 'Return Epoch (Local)'}</span>
              <span className="varshaphal-strip-val">
                {formatDateTimeDDMMYYYY(report.return_datetime_local_str)} ({kundali.utc_offset_used || report.timezone || '+05:30'})
              </span>
            </div>
          </div>

          {/* 5-Card Responsive Grid */}
          <div className="varshaphal-card-grid" style={{ marginTop: 0, marginBottom: 0 }}>
            <div className="varshaphal-card">
              <div className="varshaphal-card-label">{lang === 'hi' ? 'वर्ष लग्न' : 'Varsha Lagna'}</div>
              <div className="varshaphal-card-value">
                {report.varsha_lagna_name} <span style={{ fontSize: '13px', fontWeight: 500, color: 'var(--text-muted)' }}>({report.varsha_lagna_deg_dms})</span>
              </div>
              <div className="varshaphal-card-detail">Sign {report.varsha_lagna_rashi} • House 1</div>
            </div>

            <div className="varshaphal-card">
              <div className="varshaphal-card-label">{lang === 'hi' ? 'वर्ष चन्द्र' : 'Varsha Moon'}</div>
              <div className="varshaphal-card-value">{report.varsha_moon_name}</div>
              <div className="varshaphal-card-detail">
                {report.varsha_moon_nakshatra.charAt(0).toUpperCase() + report.varsha_moon_nakshatra.slice(1).toLowerCase()} (Pada {report.varsha_moon_nakshatra_pada})
              </div>
            </div>

            <div className="varshaphal-card">
              <div className="varshaphal-card-label">{lang === 'hi' ? 'मुन्था' : 'Muntha'}</div>
              <div className="varshaphal-card-value">{report.muntha_name} (H{report.muntha_house_from_varsha_lagna})</div>
              <div className="varshaphal-card-detail">House {report.muntha_house_from_varsha_lagna} from Varsha Lagna</div>
            </div>

            <div className="varshaphal-card">
              <div className="varshaphal-card-label">{lang === 'hi' ? 'वर्षेश (वर्ष स्वामी)' : 'Varsheshwara'}</div>
              <div className="varshaphal-card-value">
                {report.varsheshwara.charAt(0).toUpperCase() + report.varsheshwara.slice(1).toLowerCase()}
              </div>
              <div className="varshaphal-card-detail">Annual chart ruler</div>
            </div>

            <div className="varshaphal-card">
              <div className="varshaphal-card-label">{lang === 'hi' ? 'अयनांश' : 'Ayanamsa'}</div>
              <div className="varshaphal-card-value" style={{ fontSize: '15px' }}>Lahiri {report.return_ayanamsa_deg_dms}</div>
              <div className="varshaphal-card-detail">{report.return_ayanamsa_float.toFixed(4)}°</div>
            </div>
          </div>

          {/* Panchadhikaris & Varsheshwara */}
          <div className="panel">
            <div className="panel-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Shield size={15} color="var(--accent)" />
                <span style={{ fontWeight: 600, fontSize: '13px' }}>
                  {lang === 'hi' ? 'पञ्चाधिकारी एवं वर्षेश' : 'Panchadhikaris & Varsheshwara (Year Lord)'}
                </span>
              </div>
              <span className="badge" style={{ background: 'var(--accent-subtle)', color: 'var(--accent)' }}>
                Varsheshwara: {report.varsheshwara.charAt(0).toUpperCase() + report.varsheshwara.slice(1).toLowerCase()}
              </span>
            </div>

            <div className="data-table-scroll">
              <table className="tabular-nums" style={{ fontSize: '12px' }}>
                <thead>
                  <tr>
                    <th>{lang === 'hi' ? 'पद (Role)' : 'Role'}</th>
                    <th>{lang === 'hi' ? 'उम्मीदवार ग्रह' : 'Candidate Planet'}</th>
                    <th>{lang === 'hi' ? 'आधार' : 'Selection Basis'}</th>
                  </tr>
                </thead>
                <tbody>
                  {report.panchadhikaris.map((p, idx) => {
                    const candCap = p.candidate_planet.charAt(0).toUpperCase() + p.candidate_planet.slice(1).toLowerCase();
                    const varCap = report.varsheshwara.charAt(0).toUpperCase() + report.varsheshwara.slice(1).toLowerCase();
                    const isVarsheshwara = candCap.toLowerCase() === varCap.toLowerCase();
                    return (
                      <tr key={idx} style={{ background: isVarsheshwara ? 'var(--accent-subtle)' : undefined }}>
                        <td style={{ fontWeight: 600 }}>{lang === 'hi' ? p.role_hi : p.role}</td>
                        <td style={{ fontWeight: 700, color: isVarsheshwara ? 'var(--accent)' : 'var(--text)' }}>
                          {candCap}
                          {isVarsheshwara && ' ★ (Varsheshwara)'}
                        </td>
                        <td style={{ color: 'var(--text-muted)' }}>{p.selection_basis}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Mudda Dasha Periods (Annual Vimshottari) */}
          <div className="panel">
            <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Award size={15} color="var(--accent)" />
                <span style={{ fontWeight: 600, fontSize: '13px' }}>
                  {lang === 'hi' ? 'मुद्दा दशा (वार्षिक विंशोत्तरी)' : 'Mudda Dasha (Annual Vimshottari Period List)'}
                </span>
              </div>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                365.25d scale • Varsha Moon Nakshatra: {report.varsha_moon_nakshatra} ({report.mudda_dashas[0]?.lord.toUpperCase()})
              </span>
            </div>

            <div className="data-table-scroll">
              <table className="tabular-nums" style={{ fontSize: '12px' }}>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>{lang === 'hi' ? 'दशा स्वामी' : 'Dasha Lord'}</th>
                    <th>{lang === 'hi' ? 'आरंभ' : 'Start Date'}</th>
                    <th>{lang === 'hi' ? 'समाप्ति' : 'End Date'}</th>
                    <th>{lang === 'hi' ? 'अवधि (दिन)' : 'Duration (Days)'}</th>
                  </tr>
                </thead>
                <tbody>
                  {report.mudda_dashas.map((d, idx) => (
                    <tr key={idx}>
                      <td style={{ color: 'var(--text-muted)' }}>{idx + 1}</td>
                      <td style={{ fontWeight: 700, textTransform: 'uppercase' }}>{d.lord}</td>
                      <td style={{ fontFamily: 'var(--font-mono)' }}>{formatDateTimeDDMMYYYY(d.start_local_str)}</td>
                      <td style={{ fontFamily: 'var(--font-mono)' }}>{formatDateTimeDDMMYYYY(d.end_local_str)}</td>
                      <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>{d.duration_days.toFixed(2)} d</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Tajika Yogas Table */}
          <div className="panel">
            <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Sparkles size={15} color="var(--accent)" />
                <span style={{ fontWeight: 600, fontSize: '13px' }}>
                  {lang === 'hi' ? 'ताजिक योग' : 'Tajika Yogas (Formal Named Conditions)'}
                </span>
              </div>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                Deeptamsha orbs (Ithasala, Ishrafa, Nakta, Yamaya, Kamboola)
              </span>
            </div>

            {report.tajika_yogas.length === 0 ? (
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', padding: 'var(--space-4)', textAlign: 'center' }}>
                {lang === 'hi' ? 'कोई सक्रिय ताजिक योग नहीं मिला।' : 'No active Tajika yogas formed within orbs.'}
              </div>
            ) : (
              <div className="data-table-scroll">
                <table className="tabular-nums" style={{ fontSize: '12px' }}>
                  <thead>
                    <tr>
                      <th>{lang === 'hi' ? 'योग का नाम' : 'Yoga Name'}</th>
                      <th>{lang === 'hi' ? 'ग्रह' : 'Planets'}</th>
                      <th>{lang === 'hi' ? 'दृष्टि प्रकार' : 'Aspect Type'}</th>
                      <th>{lang === 'hi' ? 'दूरी / सीमा' : 'Diff / Orb Limit'}</th>
                      <th>{lang === 'hi' ? 'संदर्भ' : 'Citation'}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.tajika_yogas.map((y, idx) => (
                      <tr key={idx}>
                        <td>
                          <div style={{ fontWeight: 600 }}>{lang === 'hi' ? y.yoga_name_hi : y.yoga_name}</div>
                          <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>{y.category}</div>
                        </td>
                        <td style={{ fontWeight: 600 }}>{y.planet1} &amp; {y.planet2}</td>
                        <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>{y.aspect_type}</td>
                        <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
                          {y.actual_diff_deg.toFixed(2)}° / {y.orb_limit_deg.toFixed(1)}°
                        </td>
                        <td style={{ color: 'var(--text-muted)', fontSize: '11px' }}>{y.source_citation}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Chart Facts & Classical Citations */}
          <div className="panel" style={{ padding: 'var(--space-3)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', borderBottom: '1px solid var(--border)', paddingBottom: '8px', marginBottom: '8px' }}>
              <Info size={14} color="var(--accent)" />
              <h4 style={{ margin: 0, fontWeight: 600, fontSize: '13px' }}>
                {lang === 'hi' ? 'चार्ट तथ्य एवं शास्त्रीय संदर्भ' : 'Chart Facts & Classical Citations'}
              </h4>
            </div>
            <ul style={{ fontSize: '12px', color: 'var(--text-muted)', margin: 0, paddingLeft: '18px', display: 'flex', flexDirection: 'column', gap: '4px', lineHeight: 1.5 }}>
              <li><strong style={{ color: 'var(--text)' }}>Solar Return Epoch:</strong> Sidereal year progression (365.256363004d/yr).</li>
              <li><strong style={{ color: 'var(--text)' }}>Muntha Computation:</strong> Advances 1 sign per completed solar year from natal Lagna (<em>Tajika Neelakanthi</em>, Varsha Tantra v. 1–3).</li>
              <li><strong style={{ color: 'var(--text)' }}>Panchadhikaris:</strong> Muntha Lord, Janma Lagna Lord, Varsha Lagna Lord, Tri-Rashi Lord, Dina-Ratri Lord (<em>Tajika Neelakanthi</em>, Samjna Tantra v. 28–31).</li>
              <li><strong style={{ color: 'var(--text)' }}>Mudda Dasha:</strong> 365.25 days scaled from 120-year Vimshottari starting from Varsha Moon Nakshatra Lord (<em>BPHS</em> Ch. 82).</li>
              <li><strong style={{ color: 'var(--text)' }}>Tajika Aspects &amp; Orbs:</strong> 3/5/9/11 friendly, 1/4/7/10 inimical; planetary orbs (Sun 15°, Moon 12°, Mars 8°, Mercury 7°, Jupiter 9°, Venus 7°, Saturn 9°).</li>
            </ul>
          </div>

          {/* Bilingual Info Panel */}
          <div className="info-banner-note">
            <div style={{ fontWeight: 600, color: 'var(--accent)', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '4px' }}>
              <Info size={14} />
              <span>{lang === 'hi' ? 'वर्षफल परिचय (Information Panel)' : 'Varshaphal Reference Information'}</span>
            </div>
            {lang === 'hi' ? (
              <p style={{ margin: 0, color: 'var(--text-muted)', lineHeight: 1.5 }}>
                वर्षफल (सौर वापसी चक्र) जातक के जन्म के समय सूर्य के सूक्ष्म भोगांश पर पुनः लौटने का क्षण है।
                ताजिक पद्धति में मुन्था प्रत्येक वर्ष एक राशि आगे बढ़ती है। पञ्चाधिकारियों में से सर्वाधिक बलवान ग्रह को वर्षेश चुना जाता है।
                वार्षिक दशा हेतु मुद्दा दशा का प्रयोग किया जाता है जिसकी कुल अवधि ३६५.२५ दिन होती है।
              </p>
            ) : (
              <p style={{ margin: 0, color: 'var(--text-muted)', lineHeight: 1.5 }}>
                Varshaphal (Annual Horoscopy) marks the precise moment the sidereal Sun returns to its exact natal position.
                In the Tajika system, the Muntha advances by one sign per completed year from the natal ascendant.
                Among the five office-bearers (Panchadhikaris), the most qualified planet is designated Varsheshwara (Lord of the Year),
                paired with Mudda Dasha spanning 365.25 days.
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
};
