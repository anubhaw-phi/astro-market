import React, { useState, useEffect, useRef } from 'react';
import {
  Sun,
  Moon,
  ChevronLeft,
  ChevronRight,
  Download,
  Printer,
  ShieldCheck,
  Info,
  MapPin,
  Heart,
} from 'lucide-react';
import { formatDateDDMMYYYY, formatDateTimeDDMMYYYY } from '../utils/timezone';
import { DateDDMMYYYYInput } from './DateInputs';

const API_BASE = '/api/v1';

interface Props {
  activeTz: string;
  lang: 'en' | 'hi';
  kundalis: any[];
}

export const PanchangPage: React.FC<Props> = ({ activeTz, lang, kundalis }) => {
  const [subTab, setSubTab] = useState<'day' | 'month' | 'muhurta' | 'marriage'>('day');
  
  // Place & Date state
  const [selectedDate, setSelectedDate] = useState<string>(new Date().toISOString().slice(0, 10));
  const [lat, setLat] = useState<number>(() => {
    const saved = localStorage.getItem('astro_last_lat');
    return saved ? parseFloat(saved) : 23.8;
  });
  const [lon, setLon] = useState<number>(() => {
    const saved = localStorage.getItem('astro_last_lon');
    return saved ? parseFloat(saved) : 86.45;
  });
  const [placeName, setPlaceName] = useState<string>(() => {
    return localStorage.getItem('astro_last_place') || 'New Delhi, India';
  });
  const [placeQuery, setPlaceQuery] = useState<string>(() => {
    return localStorage.getItem('astro_last_place') || 'New Delhi, India';
  });
  const [placeResults, setPlaceResults] = useState<any[]>([]);
  const [showPlaceDropdown, setShowPlaceDropdown] = useState(false);
  const skipPlaceSearchRef = useRef(false);

  useEffect(() => {
    if (skipPlaceSearchRef.current) {
      skipPlaceSearchRef.current = false;
      return;
    }
    const q = placeQuery.trim();
    if (q.length < 2 || q === placeName) {
      setPlaceResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`${API_BASE}/places?q=${encodeURIComponent(q)}&limit=8`);
        if (res.ok) {
          const data = await res.json();
          setPlaceResults(Array.isArray(data) ? data : data.results || []);
          setShowPlaceDropdown(true);
        }
      } catch {
        setPlaceResults([]);
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [placeQuery, placeName]);

  // Calendar Month State
  const [calYear, setCalYear] = useState<number>(new Date().getFullYear());
  const [calMonth, setCalMonth] = useState<number>(new Date().getMonth() + 1);

  // Day View State
  const [dayData, setDayData] = useState<any>(null);
  const [isLoadingDay, setIsLoadingDay] = useState<boolean>(false);
  const [dayError, setDayError] = useState<string | null>(null);

  // Month View State
  const [monthData, setMonthData] = useState<any>(null);
  const [isLoadingMonth, setIsLoadingMonth] = useState<boolean>(false);
  const [weekStart, setWeekStart] = useState<'sun' | 'mon'>(() => {
    return (localStorage.getItem('astro_cal_week_start') as 'sun' | 'mon') || 'sun';
  });

  // Muhurta Finder State
  const [activity, setActivity] = useState<string>('buying');
  const [muhurtaFrom, setMuhurtaFrom] = useState<string>(new Date().toISOString().slice(0, 10));
  const [muhurtaTo, setMuhurtaTo] = useState<string>(() => {
    const d = new Date();
    d.setDate(d.getDate() + 14);
    return d.toISOString().slice(0, 10);
  });
  const [selectedPersonId, setSelectedPersonId] = useState<string>('');
  const [treatPreferredAsMandatory, setTreatPreferredAsMandatory] = useState<boolean>(false);
  const [muhurtaResult, setMuhurtaResult] = useState<any>(null);
  const [isLoadingMuhurta, setIsLoadingMuhurta] = useState<boolean>(false);

  // Marriage Muhurta State
  const [groomId, setGroomId] = useState<string>('');
  const [brideId, setBrideId] = useState<string>('');
  const [marriageResult, setMarriageResult] = useState<any>(null);
  const [isLoadingMarriage, setIsLoadingMarriage] = useState<boolean>(false);
  const [vashyaVariant, setVashyaVariant] = useState<string>('muhurta_chintamani');
  const [grahaMaitriVariant, setGrahaMaitriVariant] = useState<string>('benefic_affinity');
  const [showMatchingInfo, setShowMatchingInfo] = useState<boolean>(false);

  // Save place changes
  const handlePlaceChange = (newLat: number, newLon: number, name: string) => {
    if (!Number.isFinite(newLat) || !Number.isFinite(newLon)) return;
    setLat(newLat);
    setLon(newLon);
    setPlaceName(name);
    localStorage.setItem('astro_last_lat', String(newLat));
    localStorage.setItem('astro_last_lon', String(newLon));
    localStorage.setItem('astro_last_place', name);
  };

  // 1. Fetch Day View
  const fetchDayView = async () => {
    setIsLoadingDay(true);
    setDayError(null);
    try {
      const res = await fetch(
        `${API_BASE}/panchang/day?date=${selectedDate}&lat=${lat}&lon=${lon}&tz=${encodeURIComponent(activeTz)}`
      );
      if (!res.ok) throw new Error('Failed to load day panchang data');
      const data = await res.json();
      setDayData(data);
    } catch (err: any) {
      setDayError(err.message || 'Error loading Panchang');
    } finally {
      setIsLoadingDay(false);
    }
  };

  // 2. Fetch Month View
  const fetchMonthView = async () => {
    setIsLoadingMonth(true);
    try {
      const res = await fetch(
        `${API_BASE}/panchang/month?year=${calYear}&month=${calMonth}&lat=${lat}&lon=${lon}&tz=${encodeURIComponent(activeTz)}`
      );
      if (!res.ok) throw new Error('Failed to load month calendar');
      const data = await res.json();
      setMonthData(data);
    } catch (err: any) {
      console.error(err);
    } finally {
      setIsLoadingMonth(false);
    }
  };

  // 3. Find Muhurta
  const runMuhurtaFinder = async () => {
    setIsLoadingMuhurta(true);
    try {
      const res = await fetch(`${API_BASE}/panchang/muhurta`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          activity,
          from_date: muhurtaFrom,
          to_date: muhurtaTo,
          lat,
          lon,
          tz: activeTz,
          kundali_id: selectedPersonId || null,
          treat_preferred_as_mandatory: treatPreferredAsMandatory,
        }),
      });
      if (!res.ok) throw new Error('Muhurta evaluation failed');
      const data = await res.json();
      setMuhurtaResult(data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoadingMuhurta(false);
    }
  };

  // 4. Run Marriage Muhurta & Ashtakoota Matching
  const runMarriageMuhurta = async () => {
    setIsLoadingMarriage(true);
    try {
      const res = await fetch(`${API_BASE}/panchang/marriage-muhurta`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          groom_kundali_id: groomId || null,
          bride_kundali_id: brideId || null,
          from_date: muhurtaFrom || null,
          to_date: muhurtaTo || null,
          lat,
          lon,
          tz: activeTz,
          vashya_variant: vashyaVariant,
          graha_maitri_variant: grahaMaitriVariant,
        }),
      });
      if (!res.ok) throw new Error('Marriage evaluation failed');
      const data = await res.json();
      setMarriageResult(data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoadingMarriage(false);
    }
  };

  useEffect(() => {
    if (subTab === 'day') fetchDayView();
    else if (subTab === 'month') fetchMonthView();
  }, [subTab, selectedDate, calYear, calMonth, lat, lon, activeTz]);

  const pState = dayData?.state;

  return (
    <div className="workbench-section-stack" style={{ padding: 'var(--space-3)' }}>
      {/* Top Header Bar */}
      <div className="panel">
        <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sun size={15} color="var(--accent)" />
            <span style={{ fontWeight: 700, fontSize: '13.5px' }}>
              {lang === 'hi' ? 'पञ्चाङ्ग एवं मुहूर्त' : 'Panchanga & Muhurta'}
            </span>
            {subTab === 'day' && (
              <span className="badge" style={{ fontFamily: 'var(--font-mono)' }}>
                {formatDateDDMMYYYY(selectedDate)}
              </span>
            )}
          </div>

          {/* Place & Date Controls */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
            <div style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11.5px', color: 'var(--text-muted)' }}>
              <MapPin size={13} style={{ flexShrink: 0 }} />
              <input
                type="text"
                data-testid="panchang-place-input"
                aria-label={lang === 'hi' ? 'स्थान खोजें' : 'Search city or location'}
                value={placeQuery}
                onChange={(e) => {
                  setPlaceQuery(e.target.value);
                  setShowPlaceDropdown(true);
                }}
                onFocus={() => {
                  if (placeResults.length > 0) setShowPlaceDropdown(true);
                }}
                onBlur={() => setTimeout(() => setShowPlaceDropdown(false), 150)}
                placeholder={lang === 'hi' ? 'शहर टाइप करें...' : 'Type city...'}
                style={{
                  padding: '4px 8px',
                  fontSize: '11.5px',
                  background: 'var(--surface)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  color: 'var(--text)',
                  width: '185px',
                  maxWidth: '100%',
                }}
              />
              {showPlaceDropdown && placeResults.length > 0 && (
                <div
                  style={{
                    position: 'absolute',
                    top: '100%',
                    left: '18px',
                    zIndex: 50,
                    marginTop: '3px',
                    width: '250px',
                    maxHeight: '210px',
                    overflowY: 'auto',
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    boxShadow: '0 6px 20px rgba(0,0,0,0.25)',
                  }}
                >
                  {placeResults.map((pl: any, idx: number) => {
                    const pLat = Number(pl.lat ?? pl.latitude);
                    const pLon = Number(pl.lon ?? pl.longitude);
                    if (!Number.isFinite(pLat) || !Number.isFinite(pLon)) return null;
                    const label = pl.display_name || `${pl.name}${pl.country_code ? `, ${pl.country_code}` : ''}`;
                    return (
                      <button
                        key={`${label}-${idx}`}
                        type="button"
                        onMouseDown={(e) => {
                          e.preventDefault();
                          skipPlaceSearchRef.current = true;
                          handlePlaceChange(pLat, pLon, label);
                          setPlaceQuery(label);
                          setPlaceResults([]);
                          setShowPlaceDropdown(false);
                        }}
                        style={{
                          width: '100%',
                          justifyContent: 'flex-start',
                          textAlign: 'left',
                          padding: '6px 8px',
                          border: 'none',
                          borderBottom: '1px solid var(--border)',
                          borderRadius: 0,
                          fontSize: '11.5px',
                          background: 'transparent',
                          color: 'var(--text)',
                          cursor: 'pointer',
                        }}
                      >
                        {label} ({pLat.toFixed(2)}, {pLon.toFixed(2)})
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            {subTab === 'day' && (
              <DateDDMMYYYYInput
                id="panchang-day-date-input"
                value={selectedDate}
                onChange={(val) => setSelectedDate(val)}
                style={{ fontSize: '12px', background: 'var(--surface)' }}
              />
            )}

            <button
              type="button"
              onClick={() => window.print()}
              title={lang === 'hi' ? 'प्रिंट करें' : 'Print View'}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11.5px', padding: '3px 8px', background: 'var(--surface)' }}
            >
              <Printer size={13} />
              <span>Print</span>
            </button>

            <a
              href={`${API_BASE}/panchang/export?mode=${subTab === 'month' ? 'month' : 'day'}&date=${selectedDate}&year=${calYear}&month=${calMonth}&lat=${lat}&lon=${lon}&tz=${encodeURIComponent(activeTz)}&format=csv`}
              download
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '11.5px',
                padding: '3px 8px',
                textDecoration: 'none',
                background: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                color: 'var(--text)',
              }}
            >
              <Download size={13} />
              <span>Export CSV</span>
            </a>
          </div>
        </div>

        <div className="workbench-tablist" role="tablist" aria-label="Panchang Subtabs">
          <button type="button" role="tab" aria-selected={subTab === 'day'} className="workbench-tab" onClick={() => setSubTab('day')}>
            {lang === 'hi' ? 'दैनिक पञ्चाङ्ग' : 'Day View'}
          </button>
          <button type="button" role="tab" aria-selected={subTab === 'month'} className="workbench-tab" onClick={() => setSubTab('month')}>
            {lang === 'hi' ? 'मासिक पञ्चाङ्ग' : 'Month Calendar'}
          </button>
          <button type="button" role="tab" aria-selected={subTab === 'muhurta'} className="workbench-tab" onClick={() => setSubTab('muhurta')}>
            {lang === 'hi' ? 'मुहूर्त शोधक' : 'Muhurta Finder'}
          </button>
          <button type="button" role="tab" aria-selected={subTab === 'marriage'} className="workbench-tab" onClick={() => setSubTab('marriage')}>
            {lang === 'hi' ? 'विवाह मुहूर्त व मेल' : 'Marriage Muhurta'}
          </button>
        </div>
      </div>

      {/* SUBTAB 1: DAY VIEW */}
      {subTab === 'day' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          {isLoadingDay && (
            <div style={{ fontSize: '12px', color: 'var(--text-muted)', textAlign: 'center', padding: '6px' }}>
              {lang === 'hi' ? 'पंचांग गणना हो रही है...' : 'Calculating daily panchang in selected timezone...'}
            </div>
          )}
          {dayError && (
            <div style={{ padding: '8px', background: 'var(--surface-2)', color: 'var(--danger)', borderRadius: 'var(--radius)', fontSize: '12px' }}>
              {dayError}
            </div>
          )}
          <div className="panchang-main-grid">
          {/* Left Column: Limbs, Transitions, Horas & Choghadiya */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {/* Primary 5 Limbs Card */}
            {pState && (
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border)', paddingBottom: '8px', marginBottom: '12px' }}>
                  <div style={{ fontWeight: 700, fontSize: '14px' }}>
                    {pState.masa.amanta_name} {pState.masa.paksha} | {pState.samvatsara.name_en} ({pState.samvatsara.samvat_number})
                  </div>
                  <div style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                    {lang === 'hi' ? 'ऋतु:' : 'Ritu:'} <strong>{pState.ritu}</strong> | {lang === 'hi' ? 'अयन:' : 'Ayana:'} <strong>{pState.ayana}</strong>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 'var(--space-2)' }}>
                  <div style={{ padding: '8px', background: 'var(--surface-2)', borderRadius: 'var(--radius)' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Tithi</div>
                    <div style={{ fontWeight: 700, fontSize: '12.5px' }}>{lang === 'hi' ? pState.tithi.name_hi : pState.tithi.name_en}</div>
                    <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Ends: {pState.tithi.end_time_local ? pState.tithi.end_time_local.slice(11, 16) : 'Full Day'}</div>
                  </div>

                  <div style={{ padding: '8px', background: 'var(--surface-2)', borderRadius: 'var(--radius)' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Nakshatra</div>
                    <div style={{ fontWeight: 700, fontSize: '12.5px' }}>{lang === 'hi' ? pState.nakshatra.name_hi : pState.nakshatra.name_en}</div>
                    <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Ends: {pState.nakshatra.end_time_local ? pState.nakshatra.end_time_local.slice(11, 16) : 'Full Day'}</div>
                  </div>

                  <div style={{ padding: '8px', background: 'var(--surface-2)', borderRadius: 'var(--radius)' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Yoga</div>
                    <div style={{ fontWeight: 700, fontSize: '12.5px' }}>{lang === 'hi' ? pState.yoga.name_hi : pState.yoga.name_en}</div>
                    <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Ends: {pState.yoga.end_time_local ? pState.yoga.end_time_local.slice(11, 16) : 'Full Day'}</div>
                  </div>

                  <div style={{ padding: '8px', background: 'var(--surface-2)', borderRadius: 'var(--radius)' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Karana</div>
                    <div style={{ fontWeight: 700, fontSize: '12.5px' }}>{lang === 'hi' ? pState.karana.name_hi : pState.karana.name_en}</div>
                    <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Ends: {pState.karana.end_time_local ? pState.karana.end_time_local.slice(11, 16) : 'Full Day'}</div>
                  </div>

                  <div style={{ padding: '8px', background: 'var(--surface-2)', borderRadius: 'var(--radius)' }}>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Vara</div>
                    <div style={{ fontWeight: 700, fontSize: '12.5px' }}>{lang === 'hi' ? pState.vara.name_hi : pState.vara.name_en}</div>
                    <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Lord: {pState.vara.name_code.toUpperCase()}</div>
                  </div>
                </div>

                {/* Sun & Moon Times */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '12px', padding: '8px 12px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', fontSize: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Sun size={14} color="#eab308" />
                    <span>Sunrise: <strong>{pState.solar_times.sunrise_local.slice(11, 16)}</strong></span>
                    <span style={{ color: 'var(--border)' }}>|</span>
                    <span>Sunset: <strong>{pState.solar_times.sunset_local.slice(11, 16)}</strong></span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Moon size={14} color="#38bdf8" />
                    <span>Moonrise: <strong>{pState.lunar_times.moonrise_local ? pState.lunar_times.moonrise_local.slice(11, 16) : '—'}</strong></span>
                    <span style={{ color: 'var(--border)' }}>|</span>
                    <span>Moonset: <strong>{pState.lunar_times.moonset_local ? pState.lunar_times.moonset_local.slice(11, 16) : '—'}</strong></span>
                  </div>
                </div>
              </div>
            )}

            {/* Transitions Timeline Card */}
            {dayData?.transitions_timeline && dayData.transitions_timeline.length > 0 && (
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                <div style={{ fontWeight: 600, fontSize: '12.5px', marginBottom: '8px' }}>
                  {lang === 'hi' ? 'संक्रमण समय-सीमा (Transitions Timeline)' : 'Transitions Timeline'}
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {dayData.transitions_timeline.map((tr: any, idx: number) => (
                    <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '6px 10px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', fontSize: '11.5px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span style={{ fontWeight: 700, color: 'var(--accent)' }}>{tr.limb}:</span>
                        <span>{tr.current_name} → <strong>{tr.next_name}</strong></span>
                      </div>
                      <span style={{ fontFamily: 'monospace', fontWeight: 600 }}>{tr.end_time_local?.slice(11, 19)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Hora & Choghadiya Grids */}
            {pState && (
              <div className="panchang-two-col">
                {/* 24 Hora Schedule */}
                <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                  <div style={{ fontWeight: 600, fontSize: '12.5px', marginBottom: '8px' }}>
                    {lang === 'hi' ? 'होरा चक्र (24 Horas)' : '24-Hour Hora Table'}
                  </div>
                  <div style={{ maxHeight: '240px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                    {pState.horas.map((h: any, idx: number) => (
                      <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 8px', fontSize: '11px', background: 'var(--surface-2)', borderRadius: '3px' }}>
                        <span>Hora {h.hora_number}: <strong>{h.lord.toUpperCase()}</strong></span>
                        <span style={{ fontFamily: 'monospace', color: 'var(--text-muted)' }}>{h.start_local.slice(11, 16)} - {h.end_local.slice(11, 16)}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Choghadiya Schedule */}
                <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                  <div style={{ fontWeight: 600, fontSize: '12.5px', marginBottom: '8px' }}>
                    {lang === 'hi' ? 'चौघड़िया चक्र' : 'Choghadiya Intervals'}
                  </div>
                  <div style={{ maxHeight: '240px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                    {pState.choghadiyas.map((c: any, idx: number) => (
                      <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 8px', fontSize: '11px', background: 'var(--surface-2)', borderRadius: '3px' }}>
                        <span style={{ fontWeight: c.is_auspicious ? 600 : 400, color: c.is_auspicious ? 'var(--accent)' : 'var(--text)' }}>
                          {c.name} ({c.quality})
                        </span>
                        <span style={{ fontFamily: 'monospace', color: 'var(--text-muted)' }}>{c.start_local.slice(11, 16)} - {c.end_local.slice(11, 16)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Right Column: Auspicious / Inauspicious Muhurtas & Classical Info Panel */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {pState && (
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                <div style={{ fontWeight: 600, fontSize: '13px', marginBottom: '10px' }}>
                  {lang === 'hi' ? 'शुभ व अशुभ काल' : 'Key Muhurta Windows'}
                </div>

                {/* Abhijit Muhurta */}
                <div style={{ padding: '8px', background: 'var(--success-bg)', border: '1px solid var(--success)', borderRadius: 'var(--radius)', marginBottom: '8px' }}>
                  <div style={{ fontWeight: 700, fontSize: '12px', color: 'var(--success)' }}>
                    ✓ Abhijit Muhurta (Auspicious)
                  </div>
                  <div style={{ fontSize: '11.5px', fontFamily: 'monospace', marginTop: '2px' }}>
                    {pState.abhijit_muhurta.start_local.slice(11, 16)} - {pState.abhijit_muhurta.end_local.slice(11, 16)}
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>Source: Narada Samhita</div>
                </div>

                {/* Rahu Kala */}
                <div style={{ padding: '8px', background: 'var(--danger-bg)', border: '1px solid var(--danger)', borderRadius: 'var(--radius)', marginBottom: '8px' }}>
                  <div style={{ fontWeight: 700, fontSize: '12px', color: 'var(--danger)' }}>
                    ✗ Rahu Kala (Inauspicious)
                  </div>
                  <div style={{ fontSize: '11.5px', fontFamily: 'monospace', marginTop: '2px' }}>
                    {pState.rahu_kala.start_local.slice(11, 16)} - {pState.rahu_kala.end_local.slice(11, 16)}
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>Source: Muhurta Chintamani</div>
                </div>

                {/* Yamaganda & Gulika */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                  <div style={{ padding: '6px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', fontSize: '11px' }}>
                    <div style={{ fontWeight: 600, color: 'var(--text-muted)' }}>Yamaganda</div>
                    <div style={{ fontFamily: 'monospace' }}>{pState.yamaganda.start_local.slice(11, 16)} - {pState.yamaganda.end_local.slice(11, 16)}</div>
                  </div>
                  <div style={{ padding: '6px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', fontSize: '11px' }}>
                    <div style={{ fontWeight: 600, color: 'var(--text-muted)' }}>Gulika Kala</div>
                    <div style={{ fontFamily: 'monospace' }}>{pState.gulika_kala.start_local.slice(11, 16)} - {pState.gulika_kala.end_local.slice(11, 16)}</div>
                  </div>
                </div>

                {/* Sankranti Marker */}
                <div style={{ marginTop: '10px', padding: '8px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', fontSize: '11px' }}>
                  <div style={{ fontWeight: 600 }}>Next Surya Sankranti:</div>
                  <div style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>{formatDateTimeDDMMYYYY(pState.sankranti.next_sankranti_local)}</div>
                </div>
              </div>
            )}

            {/* Classical Info Panel (en/hi) */}
            <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, fontSize: '12px', marginBottom: '6px' }}>
                <Info size={14} />
                <span>{lang === 'hi' ? 'शास्त्रीय सन्दर्भ व नियम' : 'Classical Principles & Sources'}</span>
              </div>
              <p style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: '1.5', margin: 0 }}>
                {lang === 'hi'
                  ? 'पञ्चाङ्ग के पाँच अंग (तिथि, वार, नक्षत्र, योग, करण) सौर एवं चान्द्र संवत्सर गति पर आधारित हैं। सभी मुहूर्त नियम शास्त्रीय ग्रंथों (मुहूर्त चिन्तामणि, नारद संहिता, वृहत्संहिता) से उद्धृत हैं।'
                  : 'The 5 limbs of Panchanga (Tithi, Vara, Nakshatra, Yoga, Karana) are derived using Swiss Ephemeris astronomical positions, and electional windows follow cited rules from Muhurta Chintamani and Kalaprakasika.'}
              </p>
            </div>
          </div>
        </div>
      </div>
    )}

      {/* SUBTAB 2: MONTH CALENDAR */}
      {subTab === 'month' && (
        <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
          {isLoadingMonth && (
            <div style={{ fontSize: '12px', color: 'var(--text-muted)', textAlign: 'center', padding: '6px' }}>
              {lang === 'hi' ? 'मासिक पंचांग लोड हो रहा है...' : 'Loading monthly calendar...'}
            </div>
          )}
          {/* Month Toolbar */}
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <button
                type="button"
                className="icon-btn"
                onClick={() => {
                  if (calMonth === 1) {
                    setCalMonth(12);
                    setCalYear((y) => y - 1);
                  } else {
                    setCalMonth((m) => m - 1);
                  }
                }}
              >
                <ChevronLeft size={16} />
              </button>
              <span style={{ fontWeight: 700, fontSize: '14px' }}>
                {monthData?.month_name} {calYear}
              </span>
              <button
                type="button"
                className="icon-btn"
                onClick={() => {
                  if (calMonth === 12) {
                    setCalMonth(1);
                    setCalYear((y) => y + 1);
                  } else {
                    setCalMonth((m) => m + 1);
                  }
                }}
              >
                <ChevronRight size={16} />
              </button>
            </div>

            {/* Week Start Setting */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11.5px' }}>
              <span style={{ color: 'var(--text-muted)' }}>Week start:</span>
              <div className="segmented-group">
                <button
                  type="button"
                  className="segmented-btn"
                  aria-pressed={weekStart === 'sun'}
                  onClick={() => {
                    setWeekStart('sun');
                    localStorage.setItem('astro_cal_week_start', 'sun');
                  }}
                >
                  Sunday
                </button>
                <button
                  type="button"
                  className="segmented-btn"
                  aria-pressed={weekStart === 'mon'}
                  onClick={() => {
                    setWeekStart('mon');
                    localStorage.setItem('astro_cal_week_start', 'mon');
                  }}
                >
                  Monday
                </button>
              </div>
            </div>

            <div style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
              Click any calendar day to switch to full Day View
            </div>
          </div>

          {/* Month Grid with First-Day Weekday Offset Padding */}
          {(() => {
            const weekdayHeaders = weekStart === 'mon'
              ? ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
              : ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
            const padOffset = weekStart === 'mon'
              ? (monthData?.mon_start_offset ?? 0)
              : (monthData?.sun_start_offset ?? 0);

            return (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: '6px' }}>
                {weekdayHeaders.map((d) => (
                  <div key={d} style={{ textAlign: 'center', fontWeight: 700, fontSize: '11.5px', color: 'var(--text-muted)', paddingBottom: '4px' }}>
                    {d}
                  </div>
                ))}
                {/* Empty Offset Padding Cells */}
                {Array.from({ length: padOffset }).map((_, i) => (
                  <div
                    key={`pad-${i}`}
                    style={{
                      minHeight: '75px',
                      background: 'var(--surface)',
                      border: '1px dashed var(--border)',
                      borderRadius: 'var(--radius)',
                    }}
                  />
                ))}
                {/* Calendar Days */}
                {monthData?.days.map((item: any) => (
                  <div
                    key={item.date}
                    onClick={() => {
                      setSelectedDate(item.date);
                      setSubTab('day');
                    }}
                    style={{
                      minHeight: '75px',
                      padding: '6px',
                      background: 'var(--surface-2)',
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius)',
                      cursor: 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      justifyContent: 'space-between',
                      transition: 'border-color 0.15s ease',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 700, fontSize: '12px' }}>{item.day}</span>
                      <span style={{ fontSize: '9.5px', color: 'var(--text-muted)' }}>{item.paksha.slice(0, 1)}</span>
                    </div>
                    <div style={{ fontSize: '10px', fontWeight: 600, color: 'var(--accent)' }}>
                      {item.tithi_name.split(' ')[0]}
                    </div>
                    <div style={{ fontSize: '9.5px', color: 'var(--text-muted)' }}>
                      {item.nakshatra_name.split(' ')[0]}
                    </div>
                    {item.markers.length > 0 && (
                      <div style={{ fontSize: '9px', fontWeight: 700, color: '#eab308' }}>
                        ★ {item.markers[0]}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            );
          })()}
        </div>
      )}

      {/* SUBTAB 3: MUHURTA FINDER */}
      {subTab === 'muhurta' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          {/* Controls */}
          <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
            <div style={{ fontWeight: 700, fontSize: '13px', marginBottom: '10px' }}>
              {lang === 'hi' ? 'शुभ मुहूर्त शोधक (नियम-आधारित पास / फेल)' : 'Classical Muhurta Finder (Rule-Based Pass / Fail Only)'}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)', alignItems: 'center' }}>
              <select
                value={activity}
                onChange={(e) => setActivity(e.target.value)}
                style={{ padding: '6px 10px', fontSize: '12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
              >
                <option value="buying">General Buying / Purchasing</option>
                <option value="new_shop_business">New Shop / Business Opening</option>
                <option value="new_work">New Work / Job Start</option>
                <option value="travel">Travel (Yatra)</option>
                <option value="griha_pravesh">Griha Pravesh (House Warming)</option>
                <option value="marriage">Marriage (Vivah)</option>
                <option value="vehicle_purchase">Vehicle Purchase</option>
              </select>

              <DateDDMMYYYYInput
                value={muhurtaFrom}
                onChange={(val) => setMuhurtaFrom(val)}
                style={{ fontSize: '12px' }}
              />
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>to</span>
              <DateDDMMYYYYInput
                value={muhurtaTo}
                onChange={(val) => setMuhurtaTo(val)}
                style={{ fontSize: '12px' }}
              />

              <select
                value={selectedPersonId}
                onChange={(e) => setSelectedPersonId(e.target.value)}
                style={{ padding: '6px 10px', fontSize: '12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
              >
                <option value="">Personal Chart (Optional for Tarabala/Chandrabala)</option>
                {kundalis.map((k) => (
                  <option key={k.id} value={k.id}>{k.name}</option>
                ))}
              </select>

              <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11.5px', color: 'var(--text)', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={treatPreferredAsMandatory}
                  onChange={(e) => setTreatPreferredAsMandatory(e.target.checked)}
                />
                <span>Treat preferred rules (Tarabala & Chandrabala) as mandatory</span>
              </label>

              <button
                type="button"
                onClick={runMuhurtaFinder}
                disabled={isLoadingMuhurta}
                style={{
                  padding: '6px 14px',
                  fontSize: '12px',
                  fontWeight: 600,
                  background: 'var(--accent)',
                  color: 'var(--accent-text)',
                  border: 'none',
                  borderRadius: 'var(--radius)',
                  cursor: 'pointer',
                }}
              >
                {isLoadingMuhurta ? 'Evaluating Windows...' : 'Find Muhurtas'}
              </button>
            </div>
          </div>

          {/* Two-Tier Elimination Funnel Card */}
          {muhurtaResult?.funnel && (
            <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                <span style={{ fontWeight: 700, fontSize: '13px' }}>
                  Two-Tier Rule Elimination Funnel (30-Minute Windows Evaluated: {muhurtaResult.funnel.total_slots})
                </span>
                <span style={{ fontSize: '11px', color: 'var(--accent)', fontWeight: 600 }}>
                  Approved Merged Windows: {muhurtaResult.passed_windows_count}
                </span>
              </div>

              {/* Tier 1 Table: MANDATORY */}
              <div style={{ marginBottom: '14px' }}>
                <div style={{ fontSize: '11.5px', fontWeight: 700, color: 'var(--accent)', marginBottom: '4px' }}>
                  Tier 1: MANDATORY RULES (Decides Window Pass / Fail)
                </div>
                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', fontSize: '11px', borderCollapse: 'collapse' }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid var(--border)', textAlign: 'left', color: 'var(--text-muted)' }}>
                        <th style={{ padding: '4px 8px' }}>Mandatory Rule Filter Step</th>
                        <th style={{ padding: '4px 8px', textAlign: 'center' }}>Rule Tier</th>
                        <th style={{ padding: '4px 8px', textAlign: 'right' }}>Eliminated (30m Slots)</th>
                        <th style={{ padding: '4px 8px', textAlign: 'right' }}>Remaining Slots</th>
                      </tr>
                    </thead>
                    <tbody>
                      {muhurtaResult.funnel.tier1_mandatory_funnel.map((step: any, idx: number) => (
                        <tr key={idx} style={{ borderBottom: '1px solid var(--border)' }}>
                          <td style={{ padding: '4px 8px', fontWeight: idx === 0 ? 700 : 400 }}>{step.step}</td>
                          <td style={{ padding: '4px 8px', textAlign: 'center', fontSize: '10px', color: 'var(--text-muted)' }}>{step.tier}</td>
                          <td style={{ padding: '4px 8px', textAlign: 'right', color: step.eliminated > 0 ? 'var(--danger)' : 'var(--text-muted)' }}>
                            {step.eliminated > 0 ? `-${step.eliminated}` : '0'}
                          </td>
                          <td style={{ padding: '4px 8px', textAlign: 'right', fontWeight: 700, color: step.remaining === 0 ? 'var(--danger)' : (idx === muhurtaResult.funnel.tier1_mandatory_funnel.length - 1 ? 'var(--success)' : 'var(--text)') }}>
                            {step.remaining}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Tier 2 Table: PREFERRED */}
              {muhurtaResult.funnel.tier2_preferred_funnel.length > 0 && (
                <div>
                  <div style={{ fontSize: '11.5px', fontWeight: 700, color: 'var(--info)', marginBottom: '4px' }}>
                    Tier 2: PREFERRED RULES (Personal Tarabala & Chandrabala — Non-Eliminating Unless Toggled)
                  </div>
                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', fontSize: '11px', borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ borderBottom: '1px solid var(--border)', textAlign: 'left', color: 'var(--text-muted)' }}>
                          <th style={{ padding: '4px 8px' }}>Preferred Rule Filter Step</th>
                          <th style={{ padding: '4px 8px', textAlign: 'center' }}>Rule Tier</th>
                          <th style={{ padding: '4px 8px', textAlign: 'right' }}>Non-Favorable Slots</th>
                          <th style={{ padding: '4px 8px', textAlign: 'right' }}>Fully Favorable Slots</th>
                        </tr>
                      </thead>
                      <tbody>
                        {muhurtaResult.funnel.tier2_preferred_funnel.map((step: any, idx: number) => (
                          <tr key={idx} style={{ borderBottom: '1px solid var(--border)' }}>
                            <td style={{ padding: '4px 8px', fontWeight: idx === 0 ? 700 : 400 }}>{step.step}</td>
                            <td style={{ padding: '4px 8px', textAlign: 'center', fontSize: '10px', color: 'var(--text-muted)' }}>{step.tier}</td>
                            <td style={{ padding: '4px 8px', textAlign: 'right', color: step.eliminated > 0 ? 'var(--warning)' : 'var(--text-muted)' }}>
                              {step.eliminated > 0 ? `-${step.eliminated}` : '0'}
                            </td>
                            <td style={{ padding: '4px 8px', textAlign: 'right', fontWeight: 700, color: step.remaining === 0 ? 'var(--danger)' : 'var(--success)' }}>
                              {step.remaining}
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

          {/* Results: Approved Merged Windows */}
          {muhurtaResult && (
            <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700, fontSize: '13px', color: 'var(--success)' }}>
                  <ShieldCheck size={16} />
                  <span>Approved Time Windows ({muhurtaResult.passed_windows_count} Continuous Windows Found)</span>
                </div>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  Merged from 30-min passing grid intervals
                </span>
              </div>

              {muhurtaResult.windows.length === 0 ? (
                <div style={{ fontSize: '12px', color: 'var(--text-muted)', padding: '12px', textAlign: 'center' }}>
                  No time windows strictly passed the rule criteria in this date range.
                </div>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: '8px' }}>
                  {muhurtaResult.windows.map((win: any, idx: number) => {
                    const taraFav = win.preferred?.tarabala?.is_favorable;
                    const chandraFav = win.preferred?.chandrabala?.is_favorable;

                    return (
                      <div
                        key={idx}
                        style={{
                          padding: '10px',
                          background: 'var(--surface-2)',
                          border: '1px solid var(--border)',
                          borderRadius: 'var(--radius)',
                          fontSize: '11.5px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '4px',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>{formatDateDDMMYYYY(win.date)} ({win.weekday})</span>
                          <span style={{ fontSize: '10.5px', background: 'rgba(34, 197, 94, 0.1)', color: '#22c55e', padding: '1px 6px', borderRadius: 'var(--radius-sm)', fontWeight: 600 }}>
                            {win.duration_minutes} min
                          </span>
                        </div>

                        <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--accent)' }}>
                          🕒 {win.time_window}
                        </div>

                        <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                          <strong>Tithi:</strong> {win.tithi} | <strong>Nak:</strong> {win.nakshatra}
                        </div>

                        <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                          <strong>Panchaka:</strong> {win.panchaka}
                        </div>

                        {/* Preferred Tier Status Badges */}
                        <div style={{ display: 'flex', gap: '6px', marginTop: '4px', flexWrap: 'wrap' }}>
                          {win.preferred?.tarabala?.tara && (
                            <span
                              style={{
                                fontSize: '10px',
                                padding: '1px 6px',
                                borderRadius: 'var(--radius-sm)',
                                background: taraFav ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                                color: taraFav ? '#22c55e' : '#ef4444',
                                border: taraFav ? '1px solid rgba(34, 197, 94, 0.2)' : '1px solid rgba(239, 68, 68, 0.2)',
                              }}
                              title={`Tarabala: ${win.preferred.tarabala.tara} (${win.preferred.tarabala.source})`}
                            >
                              Tarabala: {win.preferred.tarabala.tara} {taraFav ? '✓' : '✗'}
                            </span>
                          )}

                          {win.preferred?.chandrabala?.house !== null && (
                            <span
                              style={{
                                fontSize: '10px',
                                padding: '1px 6px',
                                borderRadius: 'var(--radius-sm)',
                                background: chandraFav ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                                color: chandraFav ? '#22c55e' : '#ef4444',
                                border: chandraFav ? '1px solid rgba(34, 197, 94, 0.2)' : '1px solid rgba(239, 68, 68, 0.2)',
                              }}
                              title={`Chandrabala: ${win.preferred.chandrabala.house}th from Moon (${win.preferred.chandrabala.source})`}
                            >
                              Chandrabala: {win.preferred.chandrabala.house}th {chandraFav ? '✓' : '✗'}
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* SUBTAB 4: MARRIAGE MUHURTA & ASHTAKOOTA */}
      {subTab === 'marriage' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          {/* Chart Selectors & School Settings */}
          <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <div style={{ fontWeight: 700, fontSize: '13px' }}>
                {lang === 'hi' ? 'विवाह मुहूर्त एवं अष्टकूट मिलान (36-Point Compatibility)' : 'Marriage Muhurta & Ashtakoota Matching'}
              </div>
              <button
                type="button"
                onClick={() => setShowMatchingInfo(!showMatchingInfo)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  background: 'none',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  padding: '4px 8px',
                  fontSize: '11px',
                  color: 'var(--text-muted)',
                  cursor: 'pointer',
                }}
              >
                <Info size={13} />
                <span>{showMatchingInfo ? 'Hide Info' : 'Classical Citations & Rules'}</span>
              </button>
            </div>

            {/* Info Panel */}
            {showMatchingInfo && (
              <div style={{ marginBottom: '12px', padding: '10px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', fontSize: '11.5px', lineHeight: 1.5 }}>
                <div style={{ fontWeight: 600, marginBottom: '4px' }}>
                  {lang === 'hi' ? 'शास्त्रीय सन्दर्भ एवं गैर-निर्णय सिद्धान्त' : 'Classical Citations & Non-Verdict Principle'}
                </div>
                <p style={{ margin: '0 0 6px 0', color: 'var(--text-muted)' }}>
                  {lang === 'hi'
                    ? 'अष्टकूट मिलान ३६ गुणों पर आधारित पारम्परिक गणना है (बृहत्पाराशर होराशास्त्र अ. ८१, मुहूर्तचिन्तामणि विवाह प्रकरण श्लोक १-२५, कालप्रकाशिका अ. ११)। यह प्रणाली केवल वस्तुनिष्ठ अंक और ग्रन्थ-उद्धृत अपवाद प्रस्तुत करती है; यह कोई "उत्तम/मध्यम/अधम" निर्णय अथवा विवाह अनुशंसा नहीं देती।'
                    : 'Ashtakoota Melapaka evaluates 8 distinct kootas totaling 36 points based on classical texts (BPHS Ch. 81, Muhurta Chintamani Vivaha Prakarana v. 1–25, Kalaprakasika Ch. 11, Jyotirvidabharana Ch. 11). In adherence to our non-verdict principle, the engine strictly reports numerical points and cited classical cancellation conditions; it never emits subjective "good/bad match" judgments.'}
                </p>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  <strong>Citations:</strong> Tara cancellations cited per MC v. 12, Kalaprakasika 11:23, BPHS 81:20. Bhakoot cancellations cited per MC v. 18-20, Kalaprakasika 11:35, Jyotirvidabharana 11:14. Kuja Dosha mutual cancellation cited per MC v. 16.
                </div>
              </div>
            )}

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)', alignItems: 'center' }}>
              <select
                value={groomId}
                onChange={(e) => setGroomId(e.target.value)}
                style={{ padding: '6px 10px', fontSize: '12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
              >
                <option value="">Select Groom Kundali</option>
                {kundalis.map((k) => (
                  <option key={k.id} value={k.id}>{k.name} (Groom)</option>
                ))}
              </select>

              <select
                value={brideId}
                onChange={(e) => setBrideId(e.target.value)}
                style={{ padding: '6px 10px', fontSize: '12px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
              >
                <option value="">Select Bride Kundali</option>
                {kundalis.map((k) => (
                  <option key={k.id} value={k.id}>{k.name} (Bride)</option>
                ))}
              </select>

              {/* Vashya Variant */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Vashya:</span>
                <select
                  value={vashyaVariant}
                  onChange={(e) => setVashyaVariant(e.target.value)}
                  style={{ padding: '6px 8px', fontSize: '11.5px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
                >
                  <option value="muhurta_chintamani">Muhurta Chintamani (Standard)</option>
                  <option value="bphs">BPHS Ch. 81</option>
                </select>
              </div>

              {/* Graha Maitri Variant */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Graha Maitri:</span>
                <select
                  value={grahaMaitriVariant}
                  onChange={(e) => setGrahaMaitriVariant(e.target.value)}
                  style={{ padding: '6px 8px', fontSize: '11.5px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
                >
                  <option value="benefic_affinity">Natural Benefic Affinity (Soumya Sambandha = 4.0)</option>
                  <option value="muhurta_chintamani_v13">Muhurta Chintamani v. 13 (समे चैकं = 1.0)</option>
                  <option value="bphs">BPHS / Parashari (Sama-Shatru = 0.5)</option>
                </select>
              </div>

              <button
                type="button"
                onClick={runMarriageMuhurta}
                disabled={isLoadingMarriage || (!groomId && !brideId)}
                style={{
                  padding: '6px 14px',
                  fontSize: '12px',
                  fontWeight: 600,
                  background: 'var(--accent)',
                  color: 'var(--accent-text)',
                  border: 'none',
                  borderRadius: 'var(--radius)',
                  cursor: (isLoadingMarriage || (!groomId && !brideId)) ? 'not-allowed' : 'pointer',
                  opacity: (isLoadingMarriage || (!groomId && !brideId)) ? 0.6 : 1,
                }}
              >
                {isLoadingMarriage ? 'Evaluating...' : 'Evaluate Match & Windows'}
              </button>
            </div>
          </div>

          {/* Ashtakoota Match Score Card */}
          {marriageResult?.ashtakoota_matching && !marriageResult.ashtakoota_matching.error && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {/* Summary Bar */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
                  <div style={{ fontWeight: 700, fontSize: '15px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Heart size={18} color="#ec4899" />
                    <span>Ashtakoota 36-Point Compatibility: <strong>{marriageResult.ashtakoota_matching.total_score} / 36.0</strong></span>
                    <span style={{ fontSize: '13px', color: 'var(--text-muted)', fontWeight: 500 }}>
                      ({marriageResult.ashtakoota_matching.percentage.toFixed(1)}%)
                    </span>
                  </div>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    {marriageResult.school}
                  </div>
                </div>

                <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontStyle: 'italic', marginBottom: '10px' }}>
                  Notice: {marriageResult.ashtakoota_matching.protocol_notice}
                </div>

                {/* Score summary grid */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(100px, 1fr))', gap: '6px' }}>
                  {Object.entries(marriageResult.ashtakoota_matching.kootas).map(([kKey, kData]: [string, any]) => (
                    <div key={kKey} style={{ padding: '8px 6px', background: 'var(--surface-2)', borderRadius: 'var(--radius)', textAlign: 'center', border: '1px solid var(--border)' }}>
                      <div style={{ fontSize: '10px', textTransform: 'capitalize', color: 'var(--text-muted)' }}>
                        {lang === 'hi' ? kData.koota_name_hi : kData.koota_name}
                      </div>
                      <div style={{ fontWeight: 700, fontSize: '14px', marginTop: '2px' }}>
                        {kData.points_obtained} <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>/ {kData.max_points}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Manglik Match Cross-Check */}
              {marriageResult.ashtakoota_matching.manglik_cross_check && (
                <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <div style={{ fontWeight: 700, fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <ShieldCheck size={16} color="var(--accent)" />
                      <span>Manglik (Kuja Dosha) Cross-Check</span>
                    </div>
                    <span
                      style={{
                        padding: '2px 8px',
                        fontSize: '11px',
                        fontWeight: 600,
                        borderRadius: '12px',
                        background: marriageResult.ashtakoota_matching.manglik_cross_check.is_cancelled_mutually ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)',
                        color: marriageResult.ashtakoota_matching.manglik_cross_check.is_cancelled_mutually ? '#22c55e' : '#ef4444',
                        border: `1px solid ${marriageResult.ashtakoota_matching.manglik_cross_check.is_cancelled_mutually ? 'rgba(34, 197, 94, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`,
                      }}
                    >
                      {marriageResult.ashtakoota_matching.manglik_cross_check.status_label}
                    </span>
                  </div>
                  <div style={{ display: 'flex', gap: 'var(--space-4)', fontSize: '12px', marginBottom: '6px' }}>
                    <div>Groom Manglik: <strong>{marriageResult.ashtakoota_matching.manglik_cross_check.groom_is_manglik ? 'Yes' : 'No'}</strong></div>
                    <div>Bride Manglik: <strong>{marriageResult.ashtakoota_matching.manglik_cross_check.bride_is_manglik ? 'Yes' : 'No'}</strong></div>
                  </div>
                  <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                    {marriageResult.ashtakoota_matching.manglik_cross_check.explanation}
                    <div style={{ fontSize: '10.5px', marginTop: '2px' }}>
                      <strong>Citation:</strong> {marriageResult.ashtakoota_matching.manglik_cross_check.source_citation}
                    </div>
                  </div>
                </div>
              )}

              {/* Avakhada Comparison Table */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                <div style={{ fontWeight: 700, fontSize: '13px', marginBottom: '8px' }}>
                  {lang === 'hi' ? 'अवकहड़ा चक्र तुलना (Avakhada Chakra Comparison)' : 'Avakhada Chakra Comparison'}
                </div>
                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', fontSize: '11.5px', borderCollapse: 'collapse' }}>
                    <thead>
                      <tr style={{ background: 'var(--surface-2)', borderBottom: '1px solid var(--border)', textAlign: 'left' }}>
                        <th style={{ padding: '6px 8px' }}>Attribute</th>
                        <th style={{ padding: '6px 8px' }}>Groom ({kundalis.find(k => k.id === groomId)?.name || 'Groom'})</th>
                        <th style={{ padding: '6px 8px' }}>Bride ({kundalis.find(k => k.id === brideId)?.name || 'Bride'})</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[
                        { label: 'Varna (वर्ण)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.varna} (${marriageResult.ashtakoota_matching.groom_avakhada.varna_hi})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.varna} (${marriageResult.ashtakoota_matching.bride_avakhada.varna_hi})` },
                        { label: 'Vashya (वश्य)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.vashya} (${marriageResult.ashtakoota_matching.groom_avakhada.vashya_hi})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.vashya} (${marriageResult.ashtakoota_matching.bride_avakhada.vashya_hi})` },
                        { label: 'Yoni (योनि)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.yoni} (${marriageResult.ashtakoota_matching.groom_avakhada.yoni_hi})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.yoni} (${marriageResult.ashtakoota_matching.bride_avakhada.yoni_hi})` },
                        { label: 'Gana (गण)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.gana} (${marriageResult.ashtakoota_matching.groom_avakhada.gana_hi})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.gana} (${marriageResult.ashtakoota_matching.bride_avakhada.gana_hi})` },
                        { label: 'Nadi (नाडी)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.nadi} (${marriageResult.ashtakoota_matching.groom_avakhada.nadi_hi})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.nadi} (${marriageResult.ashtakoota_matching.bride_avakhada.nadi_hi})` },
                        { label: 'Paya (पाया)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.paya} (${marriageResult.ashtakoota_matching.groom_avakhada.paya_hi})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.paya} (${marriageResult.ashtakoota_matching.bride_avakhada.paya_hi})` },
                        { label: 'Moon Rashi (चन्द्र राशि)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.rashi_name} (Lord: ${marriageResult.ashtakoota_matching.groom_avakhada.rashi_lord})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.rashi_name} (Lord: ${marriageResult.ashtakoota_matching.bride_avakhada.rashi_lord})` },
                        { label: 'Moon Nakshatra (चन्द्र नक्षत्र)', g: `${marriageResult.ashtakoota_matching.groom_avakhada.nakshatra_name} (Pada ${marriageResult.ashtakoota_matching.groom_avakhada.nakshatra_pada}, Lord: ${marriageResult.ashtakoota_matching.groom_avakhada.nakshatra_lord})`, b: `${marriageResult.ashtakoota_matching.bride_avakhada.nakshatra_name} (Pada ${marriageResult.ashtakoota_matching.bride_avakhada.nakshatra_pada}, Lord: ${marriageResult.ashtakoota_matching.bride_avakhada.nakshatra_lord})` },
                      ].map((row, idx) => (
                        <tr key={idx} style={{ borderBottom: '1px solid var(--border)' }}>
                          <td style={{ padding: '6px 8px', fontWeight: 600, color: 'var(--text-muted)' }}>{row.label}</td>
                          <td style={{ padding: '6px 8px' }}>{row.g}</td>
                          <td style={{ padding: '6px 8px' }}>{row.b}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* 8 Kootas Detailed Breakdown Table & Cancellation Rules */}
              <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: 'var(--space-3)' }}>
                <div style={{ fontWeight: 700, fontSize: '13px', marginBottom: '8px' }}>
                  {lang === 'hi' ? '८ कूट विस्तृत विवरण एवं शास्त्रीय अपवाद' : '8 Kootas Detailed Breakdown & Cancellation Rules'}
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {Object.entries(marriageResult.ashtakoota_matching.kootas).map(([kKey, kData]: [string, any]) => (
                    <div key={kKey} style={{ background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '8px 10px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                        <div style={{ fontWeight: 700, fontSize: '12.5px' }}>
                          {kData.koota_name} ({kData.koota_name_hi})
                        </div>
                        <div style={{ fontWeight: 700, fontSize: '13px' }}>
                          {kData.points_obtained} / {kData.max_points} pts
                        </div>
                      </div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '4px' }}>
                        Groom: <strong>{kData.groom_attribute}</strong> | Bride: <strong>{kData.bride_attribute}</strong>
                      </div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                        {kData.explanation}
                      </div>
                      <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px' }}>
                        <strong>Citation:</strong> {kData.source_citation} | <strong>Variant:</strong> {kData.school_variant}
                      </div>

                      {/* Per-source cancellation rules list */}
                      {kData.cancellation_rules && kData.cancellation_rules.length > 0 && (
                        <div style={{ marginTop: '6px', paddingTop: '6px', borderTop: '1px dashed var(--border)' }}>
                          <div style={{ fontSize: '10.5px', fontWeight: 600, color: 'var(--text)', marginBottom: '3px' }}>
                            Classical Cancellation Rules (per cited source):
                          </div>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                            {kData.cancellation_rules.map((cr: any, cIdx: number) => (
                              <div key={cIdx} style={{ fontSize: '10.5px', display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
                                <span
                                  style={{
                                    padding: '1px 5px',
                                    borderRadius: '4px',
                                    fontSize: '9.5px',
                                    fontWeight: 600,
                                    background: cr.is_cancelled ? 'rgba(34, 197, 94, 0.15)' : 'rgba(156, 163, 175, 0.15)',
                                    color: cr.is_cancelled ? '#22c55e' : 'var(--text-muted)',
                                    whiteSpace: 'nowrap',
                                  }}
                                >
                                  {cr.is_cancelled ? 'Rule Triggered: Excused' : 'Condition Not Met'}
                                </span>
                                <div>
                                  <strong>{cr.source_citation}</strong>: {cr.rule_name} — <span style={{ color: 'var(--text-muted)' }}>{cr.explanation}</span>
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
