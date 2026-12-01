import React, { useState, useEffect } from 'react';
import { Download, FileText, ArrowLeft, Loader2 } from 'lucide-react';
import { API_BASE } from '../services/api';

interface Props {
  kundaliId: string;
}

export const PrintPageView: React.FC<Props> = ({ kundaliId }) => {
  const [preset, setPreset] = useState<'basic' | 'custom' | 'all'>('basic');
  const [lang, setLang] = useState<'en' | 'hi'>('en');
  const [tz, setTz] = useState<string>('Asia/Kolkata');
  const [chartStyle, setChartStyle] = useState<'north_indian' | 'south_indian'>('north_indian');
  const [htmlContent, setHtmlContent] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isDownloadingPdf, setIsDownloadingPdf] = useState<boolean>(false);

  // Ensure html and body allow normal scrolling in preview
  useEffect(() => {
    document.documentElement.style.height = 'auto';
    document.documentElement.style.overflow = 'auto';
    document.body.style.height = 'auto';
    document.body.style.overflow = 'auto';
    return () => {
      document.documentElement.style.height = '';
      document.documentElement.style.overflow = '';
      document.body.style.height = '';
      document.body.style.overflow = '';
    };
  }, []);

  // Parse initial query params if present
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const pPreset = params.get('preset');
    if (pPreset === 'basic' || pPreset === 'custom' || pPreset === 'all') setPreset(pPreset);
    const pLang = params.get('lang');
    if (pLang === 'en' || pLang === 'hi') setLang(pLang);
    const pTz = params.get('tz');
    if (pTz) setTz(pTz);
    const pStyle = params.get('style');
    if (pStyle === 'north_indian' || pStyle === 'south_indian') setChartStyle(pStyle);
  }, []);

  // Fetch rendered HTML from backend
  useEffect(() => {
    if (!kundaliId) return;
    setIsLoading(true);
    fetch(
      `${API_BASE}/export/render/${kundaliId}?preset=${preset}&lang=${lang}&tz=${encodeURIComponent(tz)}&chart_style=${chartStyle}`
    )
      .then((res) => {
        if (!res.ok) throw new Error('Failed to load document');
        return res.text();
      })
      .then((html) => {
        setHtmlContent(html);
      })
      .catch((err) => {
        console.error(err);
        setHtmlContent(`<div style="padding:20px; color:red;">Failed to load print view: ${err.message}</div>`);
      })
      .finally(() => setIsLoading(false));
  }, [kundaliId, preset, lang, tz, chartStyle]);

  const downloadServerPdf = async () => {
    setIsDownloadingPdf(true);
    try {
      const res = await fetch(`${API_BASE}/export/pdf`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          kundali_id: kundaliId,
          preset,
          lang,
          tz,
          chart_style: chartStyle,
        }),
      });
      if (!res.ok) throw new Error('PDF generation failed');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `kundali_${kundaliId}_${preset}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      alert(`Error generating PDF: ${err.message}`);
    } finally {
      setIsDownloadingPdf(false);
    }
  };

  const downloadHtml = () => {
    if (!htmlContent) return;
    const blob = new Blob([htmlContent], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `kundali_${kundaliId}_${preset}.html`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="print-page-wrapper" style={{ minHeight: '100vh', height: 'auto', background: '#e5e7eb', fontFamily: 'sans-serif', overflowY: 'visible' }}>
      {/* Top Floating Control Toolbar (hidden on print) */}
      <div
        className="no-print"
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 100,
          background: '#111827',
          color: '#ffffff',
          padding: '8px 16px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '10px',
          boxShadow: '0 2px 4px rgba(0,0,0,0.2)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <a
            href="/"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              color: '#9ca3af',
              textDecoration: 'none',
              fontSize: '12px',
              fontWeight: 600,
            }}
          >
            <ArrowLeft size={14} /> Back
          </a>
          <span style={{ fontWeight: 700, fontSize: '13px' }}>
            Dedicated Print View (A4 Flat Paginated)
          </span>
        </div>

        {/* Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          {/* Preset Buttons */}
          <div style={{ display: 'flex', background: '#374151', borderRadius: '4px', padding: '2px' }}>
            {(['basic', 'custom', 'all'] as const).map((p) => (
              <button
                key={p}
                onClick={() => setPreset(p)}
                style={{
                  background: preset === p ? '#2563eb' : 'transparent',
                  color: '#ffffff',
                  border: 'none',
                  padding: '4px 8px',
                  borderRadius: '3px',
                  fontSize: '11px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  textTransform: 'uppercase',
                }}
              >
                {p}
              </button>
            ))}
          </div>

          {/* Lang Toggle */}
          <button
            onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
            style={{
              background: '#374151',
              color: '#ffffff',
              border: 'none',
              padding: '4px 8px',
              borderRadius: '4px',
              fontSize: '11px',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {lang === 'en' ? 'EN' : 'HI'}
          </button>

          {/* Chart Style Toggle */}
          <button
            onClick={() => setChartStyle(chartStyle === 'north_indian' ? 'south_indian' : 'north_indian')}
            style={{
              background: '#374151',
              color: '#ffffff',
              border: 'none',
              padding: '4px 8px',
              borderRadius: '4px',
              fontSize: '11px',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            {chartStyle === 'north_indian' ? 'North Indian' : 'South Indian'}
          </button>

          {/* Download Server PDF (Playwright A4) */}
          <button
            onClick={downloadServerPdf}
            disabled={isDownloadingPdf}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: '#2563eb',
              color: '#ffffff',
              border: 'none',
              padding: '6px 12px',
              borderRadius: '4px',
              fontSize: '11px',
              fontWeight: 700,
              cursor: isDownloadingPdf ? 'not-allowed' : 'pointer',
            }}
          >
            {isDownloadingPdf ? <Loader2 size={13} className="spin" /> : <Download size={13} />}
            <span>{isDownloadingPdf ? 'Generating PDF...' : 'Download PDF (Playwright A4)'}</span>
          </button>

          {/* Download Standalone HTML */}
          <button
            onClick={downloadHtml}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: '#4b5563',
              color: '#ffffff',
              border: 'none',
              padding: '6px 10px',
              borderRadius: '4px',
              fontSize: '11px',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <FileText size={13} />
            <span>Download HTML</span>
          </button>
        </div>
      </div>

      {/* Main Flat Paginated Document Canvas */}
      <div style={{ display: 'flex', justifyContent: 'center', padding: '30px 15px', overflowY: 'visible' }}>
        {isLoading ? (
          <div style={{ padding: '60px', textAlign: 'center', color: '#4b5563' }}>
            <Loader2 size={28} className="spin" style={{ marginBottom: '8px' }} />
            <div>Rendering paginated document...</div>
          </div>
        ) : (
          <div
            style={{
              width: '100%',
              maxWidth: '210mm',
              background: '#ffffff',
              padding: '20mm',
              boxShadow: '0 4px 16px rgba(0,0,0,0.15)',
              boxSizing: 'border-box',
              minHeight: '297mm',
              height: 'auto',
              overflow: 'visible',
            }}
            dangerouslySetInnerHTML={{ __html: htmlContent }}
          />
        )}
      </div>
    </div>
  );
};

