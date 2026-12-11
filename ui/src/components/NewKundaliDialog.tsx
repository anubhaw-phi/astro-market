import React, { useState, useEffect, useRef } from 'react';
import { X, Search, AlertCircle, AlertTriangle } from 'lucide-react';
import { API_BASE } from '../services/api';
import { formatDateDDMMYYYY } from '../utils/timezone';
import { DateDDMMYYYYInput, SegmentedTimeInput } from './DateInputs';

interface PlaceItem {
  geonameid: number | null;
  name: string;
  admin1?: string;
  admin2?: string;
  block_name?: string;
  country_code: string;
  latitude: number;
  longitude: number;
  timezone: string;
  display_name: string;
  source?: 'local' | 'online';
}

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onCreated: (kundali: any) => void;
  lang: 'en' | 'hi';
  initialKundali?: any | null;
}

export const NewKundaliDialog: React.FC<Props> = ({
  isOpen,
  onClose,
  onCreated,
  lang,
  initialKundali = null,
}) => {
  const [name, setName] = useState('');
  const [date, setDate] = useState('1990-01-01');
  const [time, setTime] = useState('12:00:00');
  const [placeName, setPlaceName] = useState('');
  const [lat, setLat] = useState<number | ''>('');
  const [lon, setLon] = useState<number | ''>('');
  const [timezone, setTimezone] = useState('Asia/Kolkata');
  const [tzRuleVersion, setTzRuleVersion] = useState('tzdata_2024b_v1');
  const [timeKnown, setTimeKnown] = useState(true);
  const [gender, setGender] = useState('unspecified');
  const [notes, setNotes] = useState('');
  const [placeSearchMode, setPlaceSearchMode] = useState<'auto' | 'local' | 'online'>('auto');
  const [pre1906Setting, setPre1906Setting] = useState('local_mean_time');
  const [timeSource, setTimeSource] = useState('');
  const [ayanamsaId, setAyanamsaId] = useState('lahiri_chitra_paksha');
  const [nodeCalc, setNodeCalc] = useState('true_node');

  // Place autocomplete state
  const [placeQuery, setPlaceQuery] = useState('');
  const [placeResults, setPlaceResults] = useState<PlaceItem[]>([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const skipPlaceSearchRef = useRef<boolean>(false);

  // UTC preview & feedback state
  const [utcPreview, setUtcPreview] = useState<string>('');
  const [errorMessage, setErrorMessage] = useState<string>('');
  const [ambiguityWarning, setAmbiguityWarning] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const resetToEmptyDefaults = () => {
    setName('');
    setDate('1990-01-01');
    setTime('12:00:00');
    setPlaceName('');
    setPlaceQuery('');
    setLat('');
    setLon('');
    setTimezone('Asia/Kolkata');
    setTzRuleVersion('tzdata_2024b_v1');
    setTimeKnown(true);
    setGender('unspecified');
    setNotes('');
    setPre1906Setting('local_mean_time');
    setTimeSource('');
    setAyanamsaId('lahiri_chitra_paksha');
    setNodeCalc('true_node');
    setErrorMessage('');
    setAmbiguityWarning('');
  };

  // Pre-fill or reset form on open/close or target switch
  useEffect(() => {
    if (isOpen) {
      if (initialKundali) {
        setName(initialKundali.name || '');
        const dtParts = (initialKundali.local_datetime || '').replace('T', ' ').split(' ');
        setDate(dtParts[0] || '1990-01-01');
        setTime(dtParts[1] || '12:00:00');
        const pName = initialKundali.place_name || '';
        setPlaceName(pName);
        setPlaceQuery(pName);
        setLat(initialKundali.lat ?? '');
        setLon(initialKundali.lon ?? '');
        setTimezone(initialKundali.timezone || 'Asia/Kolkata');
        setTzRuleVersion(initialKundali.tz_rule_version || 'tzdata_2024b_v1');
        setTimeKnown(initialKundali.time_known !== false);
        setGender(initialKundali.gender || 'unspecified');
        setNotes(initialKundali.notes || '');
        setPre1906Setting(initialKundali.pre_1906_setting || 'local_mean_time');
        setTimeSource(initialKundali.time_source || '');
        setAyanamsaId(initialKundali.ayanamsa_id || 'lahiri_chitra_paksha');
        setNodeCalc(initialKundali.node_calc || 'true_node');
        setErrorMessage('');
      } else {
        resetToEmptyDefaults();
      }
    } else {
      resetToEmptyDefaults();
    }
  }, [isOpen, initialKundali]);

  // Debounced search for places
  useEffect(() => {
    if (skipPlaceSearchRef.current) {
      skipPlaceSearchRef.current = false;
      return;
    }
    if (placeQuery.trim().length < 2) {
      setPlaceResults([]);
      setShowDropdown(false);
      return;
    }

    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`${API_BASE}/places?q=${encodeURIComponent(placeQuery.trim())}&limit=8&mode=${placeSearchMode}`);
        if (res.ok) {
          const data = await res.json();
          setPlaceResults(data);
          setShowDropdown(data.length > 0);
        }
      } catch (err) {
        console.error('Error fetching places:', err);
      }
    }, 350);

    return () => clearTimeout(timer);
  }, [placeQuery, placeSearchMode]);

  // Click outside to close dropdown
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Update UTC preview
  useEffect(() => {
    if (!date || !time || !timezone) {
      setUtcPreview('');
      return;
    }
    try {
      const localStr = `${formatDateDDMMYYYY(date)} ${time}`;
      setUtcPreview(`${localStr} (${timezone})`);
    } catch {
      setUtcPreview('');
    }
  }, [date, time, timezone]);

  // Check ambiguity whenever date, time, timezone, or place changes
  useEffect(() => {
    if (!date || !time || !timezone) {
      setAmbiguityWarning('');
      return;
    }
    let formattedTime = time.trim();
    if (formattedTime.split(':').length === 2) {
      formattedTime += ':00';
    }
    const localDatetime = `${date} ${formattedTime}`;

    const timer = setTimeout(async () => {
      try {
        const query = new URLSearchParams({
          local_datetime: localDatetime,
          timezone: timezone.trim(),
        });
        if (placeName || placeQuery) {
          query.set('place_name', placeName || placeQuery);
        }
        const res = await fetch(`${API_BASE}/time/check-ambiguity?${query.toString()}`);
        if (res.ok) {
          const data = await res.json();
          if (data.is_ambiguous || data.is_non_existent) {
            setAmbiguityWarning(data.warning || 'Ambiguous or non-existent local time in this timezone.');
          } else {
            setAmbiguityWarning('');
          }
        }
      } catch {
        // Ignore network check errors
      }
    }, 200);

    return () => clearTimeout(timer);
  }, [date, time, timezone, placeName, placeQuery]);

  if (!isOpen) return null;

  const handleSelectPlace = (p: PlaceItem) => {
    setPlaceName(p.display_name);
    setLat(p.latitude);
    setLon(p.longitude);
    setTimezone(p.timezone);
    setPlaceQuery(p.display_name);
    setShowDropdown(false);
  };

  const handleClose = () => {
    resetToEmptyDefaults();
    onClose();
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage('');

    if (!name.trim()) {
      setErrorMessage(lang === 'hi' ? 'कृपया नाम प्रविष्ट करें' : 'Name is required');
      return;
    }
    if (lat === '' || lon === '') {
      setErrorMessage(lang === 'hi' ? 'कृपया मान्य स्थान चुनें' : 'Please select a valid place or enter coordinates');
      return;
    }

    // Format time to HH:MM:SS
    let formattedTime = time.trim();
    if (formattedTime.split(':').length === 2) {
      formattedTime += ':00';
    }

    const localDatetime = `${date} ${formattedTime}`;
    setIsSubmitting(true);

    try {
      const isEditing = !!initialKundali?.id;
      const url = isEditing
        ? `${API_BASE}/kundalis/${initialKundali.id}`
        : `${API_BASE}/kundalis`;
      const method = isEditing ? 'PATCH' : 'POST';

      const payload: Record<string, any> = {
        name: name.trim(),
        local_datetime: localDatetime,
        timezone: timezone.trim(),
        lat: Number(lat),
        lon: Number(lon),
        place_name: placeName.trim() || placeQuery.trim() || 'Selected Location',
        time_known: timeKnown,
        gender,
        notes: notes.trim(),
        ayanamsa_id: ayanamsaId,
        node_calc: nodeCalc,
        tz_rule_version: tzRuleVersion,
        pre_1906_setting: pre1906Setting,
        time_source: timeSource.trim() || undefined,
      };

      const res = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server error (${res.status})`);
      }

      const saved = await res.json();
      resetToEmptyDefaults();
      onCreated(saved);
      onClose();
    } catch (err: any) {
      setErrorMessage(err.message || (initialKundali ? 'Failed to update Kundali' : 'Failed to create Kundali'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const isEditing = !!initialKundali?.id;

  return (
    <div className="modal-overlay" role="dialog" aria-modal="true" data-testid="kundali-dialog-overlay">
      <div className="modal-content" style={{ maxWidth: '520px', width: '95%' }}>
        <div className="modal-header">
          <span style={{ fontWeight: 600, fontSize: '14px' }} data-testid="kundali-modal-title">
            {isEditing
              ? (lang === 'hi' ? 'कुण्डली संपादित करें' : 'Edit kundali')
              : (lang === 'hi' ? 'नई कुण्डली बनाएं' : 'New Kundali Profile')}
          </span>
          <button type="button" className="icon-btn" onClick={handleClose} aria-label="Close dialog" data-testid="btn-close-modal">
            <X size={16} />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="modal-body" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {errorMessage && (
              <div
                style={{
                  padding: 'var(--space-2)',
                  background: 'var(--surface-2)',
                  border: '1px solid var(--danger)',
                  borderRadius: 'var(--radius)',
                  color: 'var(--danger)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)',
                  fontSize: '12px',
                }}
              >
                <AlertCircle size={14} />
                <span>{errorMessage}</span>
              </div>
            )}

            {ambiguityWarning && (
              <div
                data-testid="ambiguity-warning-box"
                style={{
                  padding: '8px 10px',
                  background: 'var(--warning-bg)',
                  border: '1px solid var(--warning-border)',
                  borderRadius: 'var(--radius)',
                  fontSize: '11px',
                  color: 'var(--warning)',
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '6px',
                }}
              >
                <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: '1px' }} />
                <span>
                  <strong>Warning:</strong> {ambiguityWarning}
                </span>
              </div>
            )}

            {/* Name */}
            <div>
              <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: 'var(--space-1)' }}>
                {lang === 'hi' ? 'नाम *' : 'Name *'}
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder={lang === 'hi' ? 'उदा. जातक का नाम' : 'e.g. Person or Event Name'}
                required
                style={{ width: '100%' }}
                autoFocus
                data-testid="input-kundali-name"
              />
            </div>

            {/* Date & Time */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'जन्म तिथि *' : 'Date of Birth *'}
                </label>
                <DateDDMMYYYYInput
                  value={date}
                  onChange={(val) => setDate(val)}
                  required
                  style={{ width: '100%' }}
                  data-testid="input-kundali-date"
                />
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'समय (24-घंटे) *' : 'Time (24h) *'}
                </label>
                <SegmentedTimeInput
                  value={time}
                  onChange={(val) => setTime(val)}
                  required
                  data-testid="input-kundali-time"
                />
              </div>
            </div>

            {/* Time known checkbox */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <input
                type="checkbox"
                id="time_known_check"
                checked={timeKnown}
                onChange={(e) => setTimeKnown(e.target.checked)}
                data-testid="check-time-known"
              />
              <label htmlFor="time_known_check" style={{ fontSize: '12px', cursor: 'pointer' }}>
                {lang === 'hi' ? 'जन्म समय ज्ञात है' : 'Exact birth time known'}
              </label>
            </div>

            {/* Place Autocomplete */}
            <div style={{ position: 'relative' }} ref={dropdownRef}>
              <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: 'var(--space-1)' }}>
                {lang === 'hi' ? 'स्थान खोजें (ऑफलाइन GeoNames) *' : 'Place Search (Offline GeoNames) *'}
              </label>
              <div style={{ position: 'relative' }}>
                <input
                  type="text"
                  value={placeQuery}
                  onChange={(e) => setPlaceQuery(e.target.value)}
                  placeholder={lang === 'hi' ? 'उदा. Mumbai, Delhi, London...' : 'e.g. Mumbai, Delhi, London...'}
                  style={{ width: '100%', paddingLeft: '28px' }}
                  data-testid="input-place-search"
                />
                <Search
                  size={14}
                  style={{ position: 'absolute', left: '8px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }}
                />
              </div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px', marginTop: '4px', flexWrap: 'wrap' }}>
                <div style={{ display: 'inline-flex', border: '1px solid var(--border)', borderRadius: '4px', overflow: 'hidden' }}>
                  {([
                    { id: 'auto', label: lang === 'hi' ? 'ऑटो (हाइब्रिड)' : 'Auto (Hybrid)' },
                    { id: 'local', label: lang === 'hi' ? 'ऑफ़लाइन DB' : 'Offline DB' },
                    { id: 'online', label: lang === 'hi' ? 'ऑनलाइन' : 'Online' },
                  ] as const).map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() => setPlaceSearchMode(m.id)}
                      style={{
                        padding: '2px 7px',
                        fontSize: '10px',
                        border: 'none',
                        cursor: 'pointer',
                        background: placeSearchMode === m.id ? 'var(--accent, #d97706)' : 'var(--surface-2)',
                        color: placeSearchMode === m.id ? '#fff' : 'var(--text-muted)',
                        fontWeight: placeSearchMode === m.id ? 600 : 400,
                      }}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>
                <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                  {placeSearchMode === 'auto' && (lang === 'hi' ? 'स्थानीय DB पहले, ज़रूरत पर ऑनलाइन' : 'Uses local DB first, online fallback')}
                  {placeSearchMode === 'local' && (lang === 'hi' ? 'केवल ऑफ़लाइन GeoNames DB' : 'Offline GeoNames DB only')}
                  {placeSearchMode === 'online' && (lang === 'hi' ? 'ऑनलाइन खोज (इंटरनेट आवश्यक)' : 'Online Photon search (internet)')}
                </span>
              </div>

              {/* Autocomplete Dropdown */}
              {showDropdown && placeResults.length > 0 && (
                <div
                  style={{
                    position: 'absolute',
                    top: '100%',
                    left: 0,
                    right: 0,
                    marginTop: '2px',
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    maxHeight: '180px',
                    overflowY: 'auto',
                    zIndex: 100,
                    boxShadow: '0 4px 10px rgba(0,0,0,0.15)',
                  }}
                >
                  {placeResults.map((p, idx) => (
                    <div
                      key={`${p.geonameid ?? idx}-${p.name}-${p.latitude}`}
                      data-testid={`place-option-${p.geonameid ?? idx}`}
                      onMouseDown={(e) => {
                        e.preventDefault();
                        skipPlaceSearchRef.current = true;
                        handleSelectPlace(p);
                      }}
                      style={{
                        padding: 'var(--space-1) var(--space-2)',
                        cursor: 'pointer',
                        fontSize: '12px',
                        borderBottom: '1px solid var(--border)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                      }}
                      onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--surface-2)')}
                      onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
                    >
                      <div>
                        <strong>{p.name}</strong>
                        {p.block_name && <span style={{ color: 'var(--text-muted)' }}>, {p.block_name}</span>}
                        {p.admin2 && p.admin2.toLowerCase() !== (p.block_name || '').toLowerCase() && (
                          <span style={{ color: 'var(--text-muted)' }}>, {p.admin2}</span>
                        )}
                        {p.admin1 && <span style={{ color: 'var(--text-muted)' }}>, {p.admin1}</span>}
                        <span style={{ color: 'var(--text-muted)' }}> ({p.country_code})</span>
                        <span style={{ color: 'var(--text-muted)', fontSize: '10px', marginLeft: '6px' }}>
                          {p.latitude.toFixed(2)}°, {p.longitude.toFixed(2)}°
                        </span>
                      </div>
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: 'var(--text-muted)' }}>
                        <span
                          style={{
                            fontSize: '9px',
                            padding: '1px 4px',
                            borderRadius: '3px',
                            background: p.source === 'online' ? 'rgba(59, 130, 246, 0.15)' : 'rgba(16, 185, 129, 0.15)',
                            color: p.source === 'online' ? '#60a5fa' : '#34d399',
                            fontWeight: 600,
                          }}
                        >
                          {p.source === 'online' ? 'Online' : 'Local'}
                        </span>
                        {p.timezone}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Coordinates & Timezone */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1.5fr', gap: 'var(--space-2)' }}>
              <div>
                <label style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)' }}>
                  {lang === 'hi' ? 'अक्षांश (Lat)' : 'Lat'}
                </label>
                <input
                  type="number"
                  step="any"
                  value={lat}
                  onChange={(e) => setLat(e.target.value === '' ? '' : parseFloat(e.target.value))}
                  required
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="input-lat"
                />
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)' }}>
                  {lang === 'hi' ? 'देशांतर (Lon)' : 'Lon'}
                </label>
                <input
                  type="number"
                  step="any"
                  value={lon}
                  onChange={(e) => setLon(e.target.value === '' ? '' : parseFloat(e.target.value))}
                  required
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="input-lon"
                />
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)' }}>
                  {lang === 'hi' ? 'समय क्षेत्र (Timezone)' : 'Timezone'}
                </label>
                <input
                  type="text"
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                  required
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="input-timezone"
                />
              </div>
            </div>

            {/* Gender (Sex) & Notes */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: 'var(--space-2)' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'लिंग (Sex)' : 'Sex / Gender'}
                </label>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  style={{ width: '100%' }}
                  data-testid="select-gender"
                >
                  <option value="male">{lang === 'hi' ? 'पुरुष (Male)' : 'Male'}</option>
                  <option value="female">{lang === 'hi' ? 'स्त्री (Female)' : 'Female'}</option>
                  <option value="unspecified">{lang === 'hi' ? 'अनिर्दिष्ट (Unspecified)' : 'Unspecified'}</option>
                </select>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'टिप्पणी (Notes)' : 'Notes'}
                </label>
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder={lang === 'hi' ? 'ऐच्छिक विवरण...' : 'Optional biographical facts...'}
                  style={{ width: '100%' }}
                  data-testid="input-notes"
                />
              </div>
            </div>

            {/* Astrological Calculation Settings: Ayanamsa & Node Calc */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
              <div>
                <label style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)', marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'अयनांश (Ayanamsa)' : 'Ayanamsa'}
                </label>
                <select
                  value={ayanamsaId}
                  onChange={(e) => setAyanamsaId(e.target.value)}
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="select-ayanamsa"
                >
                  <option value="lahiri_chitra_paksha">Lahiri (Chitra Paksha) [Default]</option>
                  <option value="raman">B.V. Raman</option>
                  <option value="krishnamurti_kp">KP (Krishnamurti)</option>
                  <option value="sayana">Sayana (Tropical)</option>
                </select>
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)', marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'राहु/केतु गणना (Node Calc)' : 'Node Calculation'}
                </label>
                <select
                  value={nodeCalc}
                  onChange={(e) => setNodeCalc(e.target.value)}
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="select-node-calc"
                >
                  <option value="true_node">True Node (Oscillating) [Default]</option>
                  <option value="mean_node">Mean Node (Strictly Retrograde)</option>
                </select>
              </div>
            </div>

            {/* Timezone Rule Version & Pre-1906 Setting */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', gap: 'var(--space-2)' }}>
              <div>
                <label style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)', marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'समय नियम संस्करण' : 'Timezone Rule Version'}
                </label>
                <input
                  type="text"
                  value={tzRuleVersion}
                  onChange={(e) => setTzRuleVersion(e.target.value)}
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="input-tz-rule-version"
                />
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '11px', color: 'var(--text-muted)', marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? '1906 से पूर्व नियम' : 'Pre-1906 Setting'}
                </label>
                <select
                  value={pre1906Setting}
                  onChange={(e) => setPre1906Setting(e.target.value)}
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="select-pre1906"
                >
                  <option value="local_mean_time">Local Mean Time (lon × 4 min/°)</option>
                  <option value="railway_time">Madras Railway Time (+05:21:00)</option>
                </select>
              </div>
            </div>

            {/* Time Source (especially for pre-1906) */}
            {date && parseInt(date.slice(0, 4)) < 1906 && (
              <div>
                <label style={{ display: 'block', fontSize: '11px', fontWeight: 500, marginBottom: 'var(--space-1)' }}>
                  {lang === 'hi' ? 'समय स्रोत / संदर्भ' : 'Time Source / Citation'}
                </label>
                <input
                  type="text"
                  value={timeSource}
                  onChange={(e) => setTimeSource(e.target.value)}
                  placeholder={lang === 'hi' ? 'उदा. नगर पालिका गजट...' : 'e.g. Municipal Gazette 1889...'}
                  style={{ width: '100%', fontSize: '12px' }}
                  data-testid="input-time-source"
                />
              </div>
            )}

            {/* UTC Preview info box */}
            {utcPreview && (
              <div
                style={{
                  padding: 'var(--space-2)',
                  background: 'var(--surface-2)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  fontSize: '11px',
                  color: 'var(--text-muted)',
                }}
              >
                <strong>{lang === 'hi' ? 'समय ऑफ़सेट पूर्वावलोकन:' : 'Time offset preview:'}</strong> {utcPreview}
              </div>
            )}
          </div>

          <div className="modal-footer">
            <button type="button" onClick={handleClose} disabled={isSubmitting} data-testid="btn-modal-cancel">
              {lang === 'hi' ? 'रद्द करें' : 'Cancel'}
            </button>
            <button type="submit" className="primary" disabled={isSubmitting} data-testid="btn-modal-submit">
              {isSubmitting
                ? (lang === 'hi' ? 'सहेज रहे हैं...' : 'Saving...')
                : isEditing
                ? (lang === 'hi' ? 'सहेजें' : 'Save Changes')
                : (lang === 'hi' ? 'सहेजें और खोलें' : 'Save & Open')}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
