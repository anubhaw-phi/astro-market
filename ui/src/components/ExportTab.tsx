import React, { useState, useEffect } from 'react';
import { Copy, Check, FileText, Code2, Printer } from 'lucide-react';
import { API_BASE } from '../services/api';
import { PrintKundaliModal } from './PrintKundaliModal';

interface ExportTabProps {
  kundali: any;
  chartData: any;
  lang: string;
  activeTz?: string;
}

export const ExportTab: React.FC<ExportTabProps> = ({ kundali, chartData, lang, activeTz }) => {
  const [markdownContent, setMarkdownContent] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);
  const [isPrintModalOpen, setIsPrintModalOpen] = useState<boolean>(false);
  const [mdPreset, setMdPreset] = useState<'standard' | 'llm_context'>('llm_context');

  // Settings used
  const ayanamsa = kundali?.ayanamsa_id || 'lahiri_chitra_paksha';
  const nodeCalc = kundali?.node_calc || 'true_node';
  const karakaScheme = '7_karakas';
  const gulikaMode = 'middle';
  const horaLagnaMode = 'continuous';

  useEffect(() => {
    if (!kundali) return;

    let isMounted = true;
    setIsLoading(true);
    setError(null);

    const payload = {
      name: kundali.name,
      place_name: kundali.place_name || kundali.city,
      sex: kundali.gender || kundali.sex,
      datetime_str: kundali.local_datetime,
      latitude: kundali.lat,
      longitude: kundali.lon,
      timezone: kundali.timezone,
      display_timezone: activeTz || kundali.timezone,
      ayanamsa_id: ayanamsa,
      node_calc: nodeCalc,
      karaka_scheme: karakaScheme,
      gulika_mandi_mode: gulikaMode,
      hora_lagna_mode: horaLagnaMode,
      lang: lang === 'hi' ? 'hi' : 'en',
      preset: mdPreset,
    };

    fetch(`${API_BASE}/export/markdown`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
      .then((res) => {
        if (!res.ok) throw new Error(`Export failed with HTTP ${res.status}`);
        return res.text();
      })
      .then((text) => {
        if (isMounted) {
          setMarkdownContent(text);
          setIsLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message);
          setIsLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [kundali, lang, ayanamsa, nodeCalc, activeTz, mdPreset]);

  const handleDownloadMarkdown = () => {
    if (!markdownContent) return;
    const blob = new Blob([markdownContent], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const cleanName = (kundali?.name || 'kundali').replace(/[^a-zA-Z0-9_-]/g, '_');
    a.download = `${cleanName}_chart_facts.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  const handleDownloadJson = () => {
    if (!kundali) return;
    const exportData = {
      kundali,
      chart_state: chartData?.state || null,
      core_chart: chartData?.core_chart || null,
      settings: {
        ayanamsa_id: ayanamsa,
        node_calc: nodeCalc,
        karaka_scheme: karakaScheme,
        gulika_mandi_mode: gulikaMode,
        hora_lagna_mode: horaLagnaMode,
        display_timezone: activeTz || kundali.timezone,
        ephemeris_mode: chartData?.state?.ephemeris_mode || 'swieph',
        exported_from: 'kundali_workbench',
      },
    };
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const cleanName = (kundali?.name || 'kundali').replace(/[^a-zA-Z0-9_-]/g, '_');
    a.download = `${cleanName}_facts.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  const handleCopyMarkdown = async () => {
    if (!markdownContent) return;
    try {
      await navigator.clipboard.writeText(markdownContent);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy markdown:', err);
    }
  };

  return (
    <div className="workbench-section-stack">
      {/* Action Toolbar */}
      <div className="toolbar-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
          <button
            type="button"
            className="primary"
            onClick={() => setIsPrintModalOpen(true)}
            disabled={!kundali || !chartData}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '5px 12px', fontSize: '12px' }}
          >
            <Printer size={14} />
            <span>{lang === 'hi' ? 'प्रिंट / PDF कुण्डली' : 'Print / Save as PDF'}</span>
          </button>

          <select
            data-testid="select-md-preset"
            value={mdPreset}
            onChange={(e) => setMdPreset(e.target.value as 'standard' | 'llm_context')}
            style={{
              padding: '4px 8px',
              borderRadius: 'var(--radius)',
              border: '1px solid var(--border)',
              background: 'var(--surface-2)',
              color: 'var(--text)',
              fontSize: '12px',
              fontWeight: 600,
            }}
          >
            <option value="llm_context">LLM Complete Prediction Context (.md)</option>
            <option value="standard">Standard Chart Facts (.md)</option>
          </select>

          <button
            type="button"
            onClick={handleDownloadMarkdown}
            disabled={!markdownContent || isLoading}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '5px 11px', fontSize: '12px', background: 'var(--surface-2)' }}
          >
            <FileText size={14} />
            <span>{lang === 'hi' ? 'चार्ट तथ्य (.md)' : 'Download (.md)'}</span>
          </button>

          <button
            type="button"
            onClick={handleDownloadJson}
            disabled={!kundali || isLoading}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '5px 11px', fontSize: '12px', background: 'var(--surface-2)' }}
          >
            <Code2 size={14} />
            <span>{lang === 'hi' ? 'JSON डाउनलोड करें' : 'Download JSON'}</span>
          </button>

          <button
            type="button"
            onClick={handleCopyMarkdown}
            disabled={!markdownContent || isLoading}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '5px 11px', fontSize: '12px', background: 'var(--surface-2)' }}
          >
            {copied ? <Check size={14} color="var(--accent)" /> : <Copy size={14} />}
            <span>
              {copied
                ? (lang === 'hi' ? 'कॉपी हो गया!' : 'Copied!')
                : (lang === 'hi' ? 'मार्कडाउन कॉपी करें' : 'Copy markdown')}
            </span>
          </button>
        </div>

        <span className="badge">
          {lang === 'hi' ? 'सटीक एवं अपरिवर्तनीय मार्कडाउन रिपोर्ट' : 'Deterministic Facts & Settings'}
        </span>
      </div>

      {/* Settings Used Panel */}
      <div className="kpi-grid-4">
        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Ayanamsa</div>
          <div style={{ fontWeight: 600, fontFamily: 'var(--font-mono)', fontSize: '11.5px' }}>{ayanamsa}</div>
        </div>
        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Node Mode</div>
          <div style={{ fontWeight: 600, fontFamily: 'var(--font-mono)', fontSize: '11.5px' }}>{nodeCalc}</div>
        </div>
        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Chara Karakas</div>
          <div style={{ fontWeight: 600, fontFamily: 'var(--font-mono)', fontSize: '11.5px' }}>{karakaScheme}</div>
        </div>
        <div className="kpi-card">
          <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Gulika / Mandi</div>
          <div style={{ fontWeight: 600, fontFamily: 'var(--font-mono)', fontSize: '11.5px' }}>{gulikaMode}</div>
        </div>
      </div>

      {/* Preview Container */}
      <div className="panel" style={{ display: 'flex', flexDirection: 'column' }}>
        <div className="panel-header">
          <span style={{ fontSize: '12px', fontWeight: 600 }}>
            {lang === 'hi' ? 'मार्कडाउन पूर्वावलोकन' : 'Deterministic Markdown Preview'}
          </span>
          {isLoading && <span className="badge">{lang === 'hi' ? 'लोड हो रहा है...' : 'Generating...'}</span>}
        </div>

        {error && (
          <div style={{ padding: 'var(--space-3)', color: 'var(--danger)', fontSize: '12px' }}>
            {error}
          </div>
        )}

        <textarea
          readOnly
          value={markdownContent}
          style={{
            width: '100%',
            height: '480px',
            padding: 'var(--space-3)',
            fontSize: '11.5px',
            fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
            lineHeight: 1.5,
            border: 'none',
            outline: 'none',
            background: 'var(--bg)',
            color: 'var(--text)',
            resize: 'vertical',
            whiteSpace: 'pre',
          }}
        />
      </div>

      {/* Interactive Print & PDF Kundali Modal */}
      {isPrintModalOpen && (
        <PrintKundaliModal
          kundali={kundali}
          chartData={chartData}
          activeTz={activeTz}
          lang={lang === 'hi' ? 'hi' : 'en'}
          onClose={() => setIsPrintModalOpen(false)}
        />
      )}
    </div>
  );
};
