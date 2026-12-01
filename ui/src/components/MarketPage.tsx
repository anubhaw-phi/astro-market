import React, { useState } from 'react';
import { TrendingUp, ShieldAlert, Calendar, BarChart2, Info, Compass, Database } from 'lucide-react';
import { TradeJournal } from './TradeJournal';

interface KundaliItem {
  id: string;
  name: string;
}

interface Props {
  lang: 'en' | 'hi';
  kundalis?: KundaliItem[];
}

export const MarketPage: React.FC<Props> = ({ lang, kundalis = [] }) => {
  const [subTab, setSubTab] = useState<'journal' | 'research'>('journal');

  return (
    <div className="workbench-section-stack" style={{ padding: 'var(--space-3)' }}>
      {/* Top Banner: Mode Indicator & Subtabs */}
      <div className="toolbar-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <TrendingUp size={15} color="var(--accent)" />
          <span style={{ fontWeight: 700, fontSize: '13px' }}>
            {lang === 'hi' ? 'बाज़ार अनुसंधान एवं ट्रेड जर्नल' : 'Market Research & Trade Journal'}
          </span>
          <span className="badge">
            5 Pilot Assets: GC=F, SI=F, CL=F, DX-Y.NYB, ^NSEI
          </span>
        </div>

        {/* Subtabs Switcher */}
        <div className="segmented-group" role="tablist" aria-label="Market Subtabs">
          <button
            type="button"
            role="tab"
            aria-selected={subTab === 'journal'}
            className="segmented-btn"
            aria-pressed={subTab === 'journal'}
            onClick={() => setSubTab('journal')}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
          >
            <Database size={12} />
            <span>{lang === 'hi' ? 'ट्रेड जर्नल (लोकल)' : 'Trade Journal (Local)'}</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={subTab === 'research'}
            className="segmented-btn"
            aria-pressed={subTab === 'research'}
            onClick={() => setSubTab('research')}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
          >
            <BarChart2 size={12} />
            <span>{lang === 'hi' ? 'अनुसंधान मॉड्यूल' : 'Research Modules'}</span>
          </button>
        </div>
      </div>

      {/* SUBTAB 1: TRADE JOURNAL */}
      {subTab === 'journal' && <TradeJournal lang={lang} kundalis={kundalis} />}

      {/* SUBTAB 2: RESEARCH MODULES & FDR LEDGER */}
      {subTab === 'research' && (
        <div className="workbench-section-stack">
          {/* Status strip */}
          <div className="toolbar-bar" style={{ fontSize: '11.5px', justifyContent: 'flex-start' }}>
            <span style={{ color: 'var(--text-muted)' }}>FDR Ledger Status:</span>
            <span className="badge" style={{ color: 'var(--danger)', borderColor: 'color-mix(in srgb, var(--danger) 40%, var(--border))' }}>
              3,392 Tested | 0 Validated (FDR q &lt; 0.05)
            </span>
            <span className="badge" style={{ color: 'var(--accent)', background: 'var(--accent-subtle)' }}>
              Explore Mode Active
            </span>
          </div>

          {/* Grid of Planned Modules */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 'var(--space-3)' }}>
            <div className="panel" style={{ padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, fontSize: '12.5px', marginBottom: '6px' }}>
                <BarChart2 size={14} color="var(--accent)" />
                <span>1. Price Chart with Astro Overlays</span>
              </div>
              <p style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: '1.5', margin: 0 }}>
                Interactive candlestick chart across 5 pilot assets with toggleable astro events: Moon phase markers, Tithi, Nakshatra, Retrograde transitions, Planetary ingresses, and Solar/Lunar eclipses.
              </p>
            </div>

            <div className="panel" style={{ padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, fontSize: '12.5px', marginBottom: '6px' }}>
                <Calendar size={14} color="var(--accent)" />
                <span>2. Forward Astro Calendar</span>
              </div>
              <p style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: '1.5', margin: 0 }}>
                Precalculated forward schedule of exact ingress timestamps, stationary retrograde stations, combustion windows, and major aspects with calendar export.
              </p>
            </div>

            <div className="panel" style={{ padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, fontSize: '12.5px', marginBottom: '6px' }}>
                <Compass size={14} color="var(--accent)" />
                <span>3. Sarvatobhadra Chakra by Date</span>
              </div>
              <p style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: '1.5', margin: 0 }}>
                Classical 9x9 grid mapping 28 nakshatras (including Abhijit), vowels, consonants, rashis, and tithis with directional vedha lines (front, left, right, rear) cast for market dates.
              </p>
            </div>

            <div className="panel" style={{ padding: 'var(--space-3)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, fontSize: '12.5px', marginBottom: '6px' }}>
                <ShieldAlert size={14} color="var(--accent)" />
                <span>4. Hypothesis Lab &amp; FDR Ledger</span>
              </div>
              <p style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: '1.5', margin: 0 }}>
                Preregistration interface, volatility-matched backtester, effective sample size counter, and cumulative Benjamini-Hochberg FDR ledger. Technical indicators (SAR, Elliott, JNSAR) integrate here.
              </p>
            </div>
          </div>

          {/* Classical Info Panel (en/hi) */}
          <div className="info-banner-note">
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 600, fontSize: '12px', marginBottom: '4px' }}>
              <Info size={14} color="var(--accent)" />
              <span>{lang === 'hi' ? 'बाज़ार अनुसंधान सिद्धांत एवं नियम' : 'Research Principles & Epistemological Boundaries'}</span>
            </div>
            <p style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: '1.5', margin: 0 }}>
              {lang === 'hi'
                ? 'सिद्धांत: कोई भी ज्योतिषीय अथवा तकनीकी नियम बिना पूर्व-पंजीकृत परीक्षण एवं एफडीआर सांख्यिकीय प्रमाणीकरण के मान्य नहीं माना जाता। केवल वही नियम "प्रमाणित" (Validated) श्रेणी में आते हैं जो शून्य परिकल्पना परीक्षणों को पार करते हैं; शेष सभी अवलोकन केवल "अन्वेषण" (Explore) हैं।'
                : 'Rule: No prediction is displayed without a validated rule ID and published false discovery rate (FDR). Unconfirmed descriptive features remain strictly in "Explore" mode. All technical indicators (Parabolic SAR, Elliott wave, JNSAR) are treated as testable features in the same cumulative ledger.'}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
