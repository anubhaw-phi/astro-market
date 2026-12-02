import React, { useState, useEffect } from 'react';
import { Download, X, AlertTriangle, CheckSquare, Square } from 'lucide-react';
import type { ChartResponse } from '../types/astro';
import { API_BASE } from '../services/api';
import { DateDDMMYYYYInput } from './DateInputs';

interface PrintKundaliModalProps {
  kundali: any;
  chartData: ChartResponse | null;
  activeTz?: string;
  lang: 'en' | 'hi';
  onClose: () => void;
}

export const PrintKundaliModal: React.FC<PrintKundaliModalProps> = ({
  kundali,
  activeTz = 'Asia/Kolkata',
  lang: initialLang,
  onClose,
}) => {
  const [lang, setLang] = useState<'en' | 'hi'>(initialLang);
  const [preset, setPreset] = useState<'basic' | 'custom' | 'all'>('basic');
  const [chartStyle, setChartStyle] = useState<'north_indian' | 'south_indian'>('north_indian');

  // CUSTOM Options
  const [customSections, setCustomSections] = useState({
    charts: true,
    planet_table: true,
    chalit: true,
    special_lagnas: false,
    dashas: true,
    ashtakavarga: true,
    strength: true,
    yogas_doshas: true,
    chakras: false,
    transits: false,
    avakhada: true,
    matching: false,
  });

  const [dashaSystem, setDashaSystem] = useState<string>('vimshottari');
  const [dashaDepth, setDashaDepth] = useState<number>(2);
  const [dashaFrom, setDashaFrom] = useState<string>(() => (kundali?.local_datetime ? kundali.local_datetime.slice(0, 10) : ''));
  const [dashaTo, setDashaTo] = useState<string>(() => {
    if (kundali?.local_datetime) {
      const bYear = parseInt(kundali.local_datetime.slice(0, 4), 10);
      return `${bYear + 120}-12-31`;
    }
    return '';
  });
  const [dashaYearLength, setDashaYearLength] = useState<number>(365.25);
  const [selectedVargas, setSelectedVargas] = useState<string[]>(['D1', 'D9']);

  const [isGeneratingPdf, setIsGeneratingPdf] = useState<boolean>(false);

  // Load remembered preferences per kundali
  useEffect(() => {
    if (!kundali?.id) return;
    try {
      const saved = localStorage.getItem(`astro_export_prefs_${kundali.id}`);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed.preset) setPreset(parsed.preset);
        if (parsed.chartStyle) setChartStyle(parsed.chartStyle);
        if (parsed.customSections) setCustomSections(parsed.customSections);
        if (parsed.dashaSystem) setDashaSystem(parsed.dashaSystem);
        if (parsed.dashaDepth) setDashaDepth(parsed.dashaDepth);
        if (parsed.selectedVargas) setSelectedVargas(parsed.selectedVargas);
      }
    } catch (e) {
      console.error(e);
    }
  }, [kundali?.id]);

  // Save preferences per kundali on changes
  const savePrefs = (updates: any) => {
    if (!kundali?.id) return;
    try {
      const current = {
        preset,
        chartStyle,
        customSections,
        dashaSystem,
        dashaDepth,
        selectedVargas,
        ...updates,
      };
      localStorage.setItem(`astro_export_prefs_${kundali.id}`, JSON.stringify(current));
    } catch (e) {
      console.error(e);
    }
  };

  // Estimate Dasha rows
  const getEstimatedDashaRows = (): number => {
    let spanFraction = 1.0;
    if (dashaFrom && dashaTo) {
      const s = Date.parse(dashaFrom);
      const e = Date.parse(dashaTo);
      if (!isNaN(s) && !isNaN(e) && e > s) {
        const spanDays = (e - s) / 86400000.0;
        spanFraction = Math.min(1.0, spanDays / (120.0 * 365.25));
      }
    }
    const base = dashaSystem === 'vimshottari' ? 9 : (dashaSystem === 'chara' ? 12 : 8);
    const rawTotal = Math.pow(base, Math.min(dashaDepth, 6));
    return Math.max(1, Math.round(rawTotal * spanFraction));
  };

  const estimatedRows = getEstimatedDashaRows();
  const isRowLimitExceeded = preset === 'custom' && customSections.dashas && estimatedRows > 5000;

  // Estimated page count
  const estimatedPages = preset === 'basic' ? '~5-7 pages' : (preset === 'all' ? '~7-12 pages' : '~4-8 pages');

  const toggleSection = (key: keyof typeof customSections) => {
    const updated = { ...customSections, [key]: !customSections[key] };
    setCustomSections(updated);
    savePrefs({ customSections: updated });
  };

  const handlePresetSelect = (newPreset: 'basic' | 'custom' | 'all') => {
    setPreset(newPreset);
    savePrefs({ preset: newPreset });
  };

  const handleDownloadPdf = async () => {
    if (isRowLimitExceeded) return;
    setIsGeneratingPdf(true);
    try {
      const activeSecs = preset === 'custom'
        ? Object.entries(customSections).filter(([_, v]) => v).map(([k]) => k)
        : null;

      const res = await fetch(`${API_BASE}/export/pdf`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          kundali_id: kundali.id,
          preset,
          sections: activeSecs,
          chart_style: chartStyle,
          lang,
          tz: activeTz,
          dasha_system: dashaSystem,
          dasha_depth: dashaDepth,
          vargas: selectedVargas,
        }),
      });
      if (!res.ok) throw new Error('PDF generation failed');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `kundali_${kundali.name.replace(/\s+/g, '_')}_${preset}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      alert(`Export error: ${err.message}`);
    } finally {
      setIsGeneratingPdf(false);
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        background: 'rgba(0, 0, 0, 0.65)',
        backdropFilter: 'blur(3px)',
        zIndex: 1000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '16px',
      }}
    >
      <div
        style={{
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
          width: '100%',
          maxWidth: '680px',
          maxHeight: '90vh',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: '0 8px 30px rgba(0, 0, 0, 0.3)',
          overflow: 'hidden',
        }}
      >
        {/* Modal Header */}
        <div
          style={{
            padding: '14px 18px',
            borderBottom: '1px solid var(--border)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: 'var(--surface-2)',
          }}
        >
          <div>
            <div style={{ fontWeight: 800, fontSize: '15px' }}>
              {lang === 'hi' ? 'कुण्डली निर्यात एवं प्रिन्ट (A4 PDF Export)' : 'Export & Print Kundali (A4 PDF)'}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Native: <strong>{kundali?.name}</strong> | Timezone: <strong>{activeTz}</strong>
            </div>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              color: 'var(--text-muted)',
              padding: '4px',
            }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Modal Body */}
        <div style={{ padding: '16px 18px', overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {/* Preset Selector */}
          <div>
            <div style={{ fontSize: '11.5px', fontWeight: 700, marginBottom: '6px', color: 'var(--text)' }}>
              Select Export Preset:
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px' }}>
              {[
                { id: 'basic', label: 'BASIC (Core Summary)', desc: 'D1, D9, Planets, Panchang, Yogas & Doshas, Ashtakavarga, Shadbala, Dashas L1-L4 (~5-7 pages)' },
                { id: 'custom', label: 'CUSTOM (Modular)', desc: 'Select specific charts, vargas, tables, and dashas' },
                { id: 'all', label: 'ALL (Exhaustive)', desc: 'Exhaustive report with all classical systems & vargas' },
              ].map((p) => (
                <div
                  key={p.id}
                  onClick={() => handlePresetSelect(p.id as any)}
                  style={{
                    padding: '10px',
                    borderRadius: 'var(--radius)',
                    border: preset === p.id ? '2px solid var(--accent)' : '1px solid var(--border)',
                    background: preset === p.id ? 'var(--surface-2)' : 'transparent',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ fontWeight: 700, fontSize: '12px', color: preset === p.id ? 'var(--accent)' : 'var(--text)' }}>
                    {p.label}
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: '2px', lineHeight: 1.3 }}>
                    {p.desc}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Format & Style Settings */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', alignItems: 'center', padding: '10px', background: 'var(--surface-2)', borderRadius: 'var(--radius)' }}>
            <div>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', marginRight: '6px' }}>Chart Style:</span>
              <select
                value={chartStyle}
                onChange={(e) => {
                  setChartStyle(e.target.value as any);
                  savePrefs({ chartStyle: e.target.value });
                }}
                style={{ padding: '4px 8px', fontSize: '11.5px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
              >
                <option value="north_indian">North Indian (Diamond)</option>
                <option value="south_indian">South Indian (Square)</option>
              </select>
            </div>

            <div>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', marginRight: '6px' }}>Language:</span>
              <button
                onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
                style={{ padding: '4px 10px', fontSize: '11px', fontWeight: 600, background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)', cursor: 'pointer' }}
              >
                {lang === 'en' ? 'English (EN)' : 'हिंदी (HI)'}
              </button>
            </div>

            <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginLeft: 'auto' }}>
              Estimated Output: <strong>{estimatedPages}</strong>
            </div>
          </div>

          {/* CUSTOM Options Checklist */}
          {preset === 'custom' && (
            <div style={{ border: '1px solid var(--border)', borderRadius: 'var(--radius)', padding: '12px' }}>
              <div style={{ fontWeight: 700, fontSize: '12px', marginBottom: '8px' }}>
                Custom Sections Checklist:
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '11.5px' }}>
                {[
                  { key: 'charts', label: 'Charts' },
                  { key: 'planet_table', label: 'Planetary Positions & Dignities' },
                  { key: 'chalit', label: 'Bhava Chalit & Cusps' },
                  { key: 'special_lagnas', label: 'Special Lagnas & Upagrahas' },
                  { key: 'dashas', label: 'Dashas (Vimshottari/Yogini/Chara)' },
                  { key: 'ashtakavarga', label: 'Ashtakavarga (SAV, BAV)' },
                  { key: 'strength', label: 'Strengths (Shadbala, Bhava Bala)' },
                  { key: 'yogas_doshas', label: 'Yogas & Doshas (Source Quotes)' },
                  { key: 'chakras', label: 'Sarvatobhadra & Kota Chakra' },
                  { key: 'transits', label: 'Transits & Sade Sati' },
                  { key: 'avakhada', label: 'Avakhada Chakra' },
                ].map((sec) => (
                  <div
                    key={sec.key}
                    onClick={() => toggleSection(sec.key as any)}
                    style={{ display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}
                  >
                    {customSections[sec.key as keyof typeof customSections] ? (
                      <CheckSquare size={15} color="var(--accent)" />
                    ) : (
                      <Square size={15} color="var(--text-muted)" />
                    )}
                    <span>{sec.label}</span>
                  </div>
                ))}
              </div>

              {/* Vargas selector if charts selected */}
              {customSections.charts && (
                <div style={{ marginTop: '12px', paddingTop: '10px', borderTop: '1px dashed var(--border)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 600 }}>Select Vargas:</span>
                    <button
                      type="button"
                      onClick={() => {
                        const all16 = ['D1', 'D2', 'D3', 'D4', 'D7', 'D9', 'D10', 'D12', 'D16', 'D20', 'D24', 'D27', 'D30', 'D40', 'D45', 'D60'];
                        const next = selectedVargas.length === 16 ? ['D1', 'D9'] : all16;
                        setSelectedVargas(next);
                        savePrefs({ selectedVargas: next });
                      }}
                      style={{ fontSize: '10px', padding: '1px 6px' }}
                    >
                      {selectedVargas.length === 16 ? 'Reset to D1+D9' : 'Select All 16'}
                    </button>
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                    {['D1', 'D2', 'D3', 'D4', 'D7', 'D9', 'D10', 'D12', 'D16', 'D20', 'D24', 'D27', 'D30', 'D40', 'D45', 'D60'].map((vc) => {
                      const isSel = selectedVargas.includes(vc);
                      return (
                        <button
                          key={vc}
                          type="button"
                          onClick={() => {
                            const next = isSel ? selectedVargas.filter(v => v !== vc) : [...selectedVargas, vc];
                            setSelectedVargas(next);
                            savePrefs({ selectedVargas: next });
                          }}
                          style={{
                            fontSize: '10px',
                            padding: '2px 6px',
                            background: isSel ? 'var(--accent)' : 'var(--surface-2)',
                            color: isSel ? 'var(--accent-text, #fff)' : 'var(--text)',
                            border: '1px solid var(--border)',
                            borderRadius: '3px',
                          }}
                        >
                          {vc}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Dasha sub-options if dashas selected */}
              {customSections.dashas && (
                <div style={{ marginTop: '12px', paddingTop: '10px', borderTop: '1px dashed var(--border)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                    <div>
                      <label style={{ fontSize: '10.5px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>Dasha System:</label>
                      <select
                        value={dashaSystem}
                        onChange={(e) => {
                          setDashaSystem(e.target.value);
                          savePrefs({ dashaSystem: e.target.value });
                        }}
                        style={{ width: '100%', padding: '3px 6px', fontSize: '11px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
                      >
                        <option value="vimshottari">Vimshottari (120y)</option>
                        <option value="yogini">Yogini (36y)</option>
                        <option value="chara">Jaimini Chara</option>
                        <option value="ashtottari">Ashtottari (108y)</option>
                      </select>
                    </div>

                    <div>
                      <label style={{ fontSize: '10.5px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>Deepest Level (1..6):</label>
                      <select
                        value={dashaDepth}
                        onChange={(e) => {
                          const d = parseInt(e.target.value);
                          setDashaDepth(d);
                          savePrefs({ dashaDepth: d });
                        }}
                        style={{ width: '100%', padding: '3px 6px', fontSize: '11px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
                      >
                        <option value={1}>Level 1 (Mahadasha)</option>
                        <option value={2}>Level 2 (Antardasha)</option>
                        <option value={3}>Level 3 (Pratyantardasha)</option>
                        <option value={4}>Level 4 (Sookshma)</option>
                        <option value={5}>Level 5 (Prana)</option>
                        <option value={6}>Level 6 (Deha)</option>
                      </select>
                    </div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                    <div>
                      <label style={{ fontSize: '10.5px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>From Date:</label>
                      <DateDDMMYYYYInput
                        value={dashaFrom}
                        onChange={(val) => setDashaFrom(val)}
                        style={{ width: '100%', fontSize: '11px' }}
                      />
                    </div>
                    <div>
                      <label style={{ fontSize: '10.5px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>To Date:</label>
                      <DateDDMMYYYYInput
                        value={dashaTo}
                        onChange={(val) => setDashaTo(val)}
                        style={{ width: '100%', fontSize: '11px' }}
                      />
                    </div>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>Year Length:</span>
                      <select
                        value={dashaYearLength}
                        onChange={(e) => setDashaYearLength(parseFloat(e.target.value))}
                        style={{ padding: '2px 6px', fontSize: '10.5px', background: 'var(--surface-2)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', color: 'var(--text)' }}
                      >
                        <option value={365.25}>365.25d (Solar)</option>
                        <option value={360.0}>360.00d (Savana)</option>
                      </select>
                    </div>

                    <span style={{ fontSize: '10.5px', color: isRowLimitExceeded ? '#ef4444' : 'var(--text-muted)' }}>
                      Estimated rows: <strong>{estimatedRows.toLocaleString()}</strong>
                    </span>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Row limit warning notice and CSV fallback */}
          {isRowLimitExceeded && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', padding: '10px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: 'var(--radius)', fontSize: '11px', color: '#ef4444' }}>
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <AlertTriangle size={16} />
                <strong>Dasha export exceeds 5,000 row PDF limit ({estimatedRows.toLocaleString()} rows).</strong>
              </div>
              <div style={{ color: 'var(--text-muted)', fontSize: '10.5px' }}>
                PDF generation is refused to prevent memory and page-budget exhaustion. Please reduce depth or export as CSV.
              </div>
              <div>
                <button
                  type="button"
                  onClick={() => {
                    const q = new URLSearchParams({
                      format: 'csv',
                      level: String(dashaDepth),
                      year_length: String(dashaYearLength),
                    });
                    if (dashaFrom) q.set('from', dashaFrom);
                    if (dashaTo) q.set('to', dashaTo);
                    window.open(`${API_BASE}/kundalis/${kundali.id}/dashas/export?${q.toString()}`, '_blank');
                  }}
                  style={{ fontSize: '11px', padding: '4px 10px', background: 'var(--accent)', color: 'var(--accent-text)', border: 'none', borderRadius: 'var(--radius)' }}
                >
                  Download Dasha CSV ({estimatedRows.toLocaleString()} rows)
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Modal Footer / Actions */}
        <div
          style={{
            padding: '12px 18px',
            borderTop: '1px solid var(--border)',
            display: 'flex',
            justifyContent: 'flex-end',
            alignItems: 'center',
            background: 'var(--surface-2)',
            flexWrap: 'wrap',
            gap: '8px',
          }}
        >
          <button
            onClick={handleDownloadPdf}
            disabled={isGeneratingPdf || isRowLimitExceeded}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 14px',
              fontSize: '12px',
              fontWeight: 700,
              background: isRowLimitExceeded ? 'var(--surface-3)' : 'var(--accent)',
              color: isRowLimitExceeded ? 'var(--text-muted)' : 'var(--accent-text)',
              border: 'none',
              borderRadius: 'var(--radius)',
              cursor: (isGeneratingPdf || isRowLimitExceeded) ? 'not-allowed' : 'pointer',
            }}
          >
            <Download size={13} />
            <span>{isGeneratingPdf ? 'Rendering PDF...' : 'Download PDF (Playwright A4)'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
