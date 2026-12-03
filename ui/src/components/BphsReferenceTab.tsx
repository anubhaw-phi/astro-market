import React, { useEffect, useMemo, useState } from 'react';
import {
  BookOpen,
  Search,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
  Compass,
  HeartPulse,
  Briefcase,
  Coins,
  Users,
  Brain,
  X,
  Calendar,
  RotateCcw,
  Eye,
  EyeOff,
} from 'lucide-react';
import { API_BASE } from '../services/api';
import { DashaInsightsView, type DashaInsightsPayload } from './DashaInsightsView';

interface BphsReferenceTabProps {
  kundali?: any;
  lang?: string;
}

interface BhavaEntry {
  house: number;
  sanskrit_name: string;
  bphs_chapters: string;
  classification: string[];
  sthira_karakas: string[];
  bhavat_bhavam_house: number;
  body_parts_health: string[];
  classical_significations: string[];
  modern_era_domains: {
    career_and_business: string[];
    finance_and_assets: string[];
    relationships_and_family: string[];
    psychology_and_lifestyle: string[];
  };
  favorable_triggers: {
    criteria: string;
    fruits: string[];
  };
  unfavorable_triggers: {
    criteria: string;
    warnings: string[];
  };
}

interface GrahaEntry {
  planet: string;
  sanskrit_name: string;
  bphs_references: string;
  natural_nature: string;
  tatva: string;
  guna: string;
  caste_varna: string;
  direction: string;
  gem_and_color: string;
  exaltation_sign: string;
  exaltation_peak_deg: number;
  moolatrikona_sign_range: string;
  own_signs: string[];
  debilitation_sign: string;
  debilitation_peak_deg: number;
  sthira_karaka_for_houses: number[];
  body_parts_and_ailments: string[];
  classical_karakatwas: string[];
  modern_era_karakatwas: string[];
  strong_ishta_fruits: string[];
  afflicted_kashta_warnings: string[];
}

const PLANET_META: Record<string, { label: string; glyph: string }> = {
  sun: { label: 'Sun', glyph: '☉' },
  moon: { label: 'Moon', glyph: '☽' },
  mars: { label: 'Mars', glyph: '♂' },
  mercury: { label: 'Mercury', glyph: '☿' },
  jupiter: { label: 'Jupiter', glyph: '♃' },
  venus: { label: 'Venus', glyph: '♀' },
  saturn: { label: 'Saturn', glyph: '♄' },
  rahu: { label: 'Rahu', glyph: '☊' },
  ketu: { label: 'Ketu', glyph: '☋' },
};

const BHAVA_TAGS = ['All', 'Kendra', 'Trikona', 'Upachaya', 'Dusthana', 'Maraka'] as const;
const GRAHA_NATURES = ['All', 'Benefic', 'Malefic', 'Conditional'] as const;

const FilterPillGroup: React.FC<{
  options: readonly string[];
  value: string;
  onChange: (val: string) => void;
}> = ({ options, value, onChange }) => (
  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '5px' }}>
    {options.map((opt) => {
      const active = value === opt;
      return (
        <button
          key={opt}
          type="button"
          onClick={() => onChange(opt)}
          style={{
            fontSize: '10.5px',
            padding: '2px 9px',
            borderRadius: '14px',
            border: `1px solid ${active ? 'var(--accent)' : 'var(--border)'}`,
            background: active ? 'var(--accent-subtle)' : 'var(--surface)',
            color: active ? 'var(--accent)' : 'var(--text-muted)',
            fontWeight: active ? 700 : 500,
          }}
        >
          {opt}
        </button>
      );
    })}
  </div>
);

const RowSection: React.FC<{
  testId: string;
  scrollTestId: string;
  title: React.ReactNode;
  headerExtra?: React.ReactNode;
  onHide: () => void;
  noInnerScroll?: boolean;
  children: React.ReactNode;
}> = ({ testId, scrollTestId, title, headerExtra, onHide, noInnerScroll = false, children }) => (
  <section
    data-testid={testId}
    className="panel"
    style={{
      width: '100%',
      height: '100%',
      minHeight: '420px',
      flexShrink: 0,
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
    }}
  >
    <div
      className="panel-header"
      style={{
        flexShrink: 0,
        flexWrap: 'wrap',
        gap: '8px',
        background: 'var(--surface-2)',
        borderBottom: '1px solid var(--border)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
        {title}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginLeft: 'auto' }}>
        {headerExtra}
        <button
          type="button"
          onClick={onHide}
          title="Hide this row"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '4px',
            fontSize: '10.5px',
            padding: '3px 8px',
            background: 'var(--surface)',
            borderColor: 'var(--border)',
            color: 'var(--text-muted)',
          }}
        >
          <EyeOff size={11} />
          <span>Hide</span>
        </button>
      </div>
    </div>

    <div
      data-testid={scrollTestId}
      style={{
        flex: '1 1 0',
        minHeight: 0,
        overflowY: noInnerScroll ? 'hidden' : 'auto',
        padding: 'var(--space-3)',
        display: 'flex',
        flexDirection: 'column',
        gap: 'var(--space-3)',
      }}
    >
      {children}
    </div>
  </section>
);

const escapeRegex = (str: string) => str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

const HighlightText: React.FC<{ text: string; query: string }> = ({ text, query }) => {
  const trimmed = query.trim();
  if (!trimmed || !text) return <>{text}</>;
  const regex = new RegExp(`(${escapeRegex(trimmed)})`, 'gi');
  const parts = text.split(regex);
  if (parts.length === 1) return <>{text}</>;
  const needle = trimmed.toLowerCase();
  return (
    <>
      {parts.map((part, idx) =>
        part.toLowerCase() === needle ? (
          <mark
            key={idx}
            data-testid="bphs-search-highlight"
            style={{
              background: 'var(--highlight-bg)',
              color: 'var(--highlight-text)',
              borderBottom: '1.5px solid var(--highlight-border)',
              borderRadius: '2px',
              padding: '0 2px',
              fontWeight: 600,
            }}
          >
            {part}
          </mark>
        ) : (
          <React.Fragment key={idx}>{part}</React.Fragment>
        )
      )}
    </>
  );
};

export const BphsReferenceTab: React.FC<BphsReferenceTabProps> = ({ kundali, lang = 'en' }) => {
  const [showBhavasRow, setShowBhavasRow] = useState<boolean>(true);
  const [showGrahasRow, setShowGrahasRow] = useState<boolean>(true);
  const [showDashaRow, setShowDashaRow] = useState<boolean>(true);
  const [query, setQuery] = useState<string>('');
  const [bhavaTag, setBhavaTag] = useState<string>('All');
  const [grahaNature, setGrahaNature] = useState<string>('All');

  const [bhavas, setBhavas] = useState<BhavaEntry[]>([]);
  const [grahas, setGrahas] = useState<GrahaEntry[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [dashaSystem, setDashaSystem] = useState<'vimshottari' | 'yogini' | 'chara'>('vimshottari');
  const [dashaMaxLevel, setDashaMaxLevel] = useState<2 | 3 | 4>(3);
  const [targetDatetime, setTargetDatetime] = useState<string>('');
  const [dashaInsights, setDashaInsights] = useState<DashaInsightsPayload | null>(null);
  const [loadingInsights, setLoadingInsights] = useState<boolean>(false);

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    setError(null);
    fetch(`${API_BASE}/bphs-reference`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        if (cancelled) return;
        setBhavas(Array.isArray(data.bhavas) ? data.bhavas : []);
        setGrahas(Array.isArray(data.grahas) ? data.grahas : []);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Failed to load BPHS Reference data');
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!kundali?.id) {
      setDashaInsights(null);
      return;
    }
    let cancelled = false;
    setLoadingInsights(true);
    const qs = new URLSearchParams({
      kundali_id: kundali.id,
      system: dashaSystem,
      max_level: String(dashaMaxLevel),
    });
    if (targetDatetime) {
      const parsed = new Date(targetDatetime);
      if (!isNaN(parsed.getTime())) {
        qs.set('target_datetime', parsed.toISOString());
      }
    }
    fetch(`${API_BASE}/bphs-reference/dasha-insights?${qs.toString()}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!cancelled && data) setDashaInsights(data);
      })
      .catch(() => {
        if (!cancelled) setDashaInsights(null);
      })
      .finally(() => {
        if (!cancelled) setLoadingInsights(false);
      });

    return () => {
      cancelled = true;
    };
  }, [kundali?.id, dashaSystem, dashaMaxLevel, targetDatetime]);

  const normalizedQuery = query.trim().toLowerCase();

  const filteredBhavas = useMemo(() => {
    return bhavas.filter((b) => {
      if (bhavaTag !== 'All' && !b.classification.includes(bhavaTag)) {
        return false;
      }
      if (!normalizedQuery) return true;
      const haystack = [
        `h${b.house}`,
        `house ${b.house}`,
        b.sanskrit_name,
        b.bphs_chapters,
        ...b.classification,
        ...b.sthira_karakas,
        ...b.body_parts_health,
        ...b.classical_significations,
        ...b.modern_era_domains.career_and_business,
        ...b.modern_era_domains.finance_and_assets,
        ...b.modern_era_domains.relationships_and_family,
        ...b.modern_era_domains.psychology_and_lifestyle,
        b.favorable_triggers.criteria,
        ...b.favorable_triggers.fruits,
        b.unfavorable_triggers.criteria,
        ...b.unfavorable_triggers.warnings,
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(normalizedQuery);
    });
  }, [bhavas, bhavaTag, normalizedQuery]);

  const filteredGrahas = useMemo(() => {
    return grahas.filter((g) => {
      if (grahaNature !== 'All' && g.natural_nature !== grahaNature) {
        return false;
      }
      if (!normalizedQuery) return true;
      const haystack = [
        g.planet,
        g.sanskrit_name,
        g.bphs_references,
        g.natural_nature,
        g.tatva,
        g.guna,
        g.caste_varna,
        g.direction,
        g.gem_and_color,
        g.exaltation_sign,
        g.moolatrikona_sign_range,
        ...g.own_signs,
        g.debilitation_sign,
        ...g.sthira_karaka_for_houses.map((h) => `h${h}`),
        ...g.body_parts_and_ailments,
        ...g.classical_karakatwas,
        ...g.modern_era_karakatwas,
        ...g.strong_ishta_fruits,
        ...g.afflicted_kashta_warnings,
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(normalizedQuery);
    });
  }, [grahas, grahaNature, normalizedQuery]);

  if (isLoading) {
    return (
      <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)' }}>
        {lang === 'hi' ? 'बृहत्पाराशर होराशास्त्र संदर्भ लोड हो रहा है...' : 'Loading BPHS Classical & Modern Reference...'}
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: 'var(--space-4)', color: 'var(--danger)', textAlign: 'center' }}>
        {error}
      </div>
    );
  }

  const allRowsShown = showBhavasRow && showGrahasRow && showDashaRow;
  const anyRowShown = showBhavasRow || showGrahasRow || showDashaRow;

  const toggleAllRows = () => {
    const next = !allRowsShown;
    setShowBhavasRow(next);
    setShowGrahasRow(next);
    setShowDashaRow(next);
  };

  return (
    <div
      data-testid="bphs-reference-tab"
      style={{
        flex: '1 1 0',
        minHeight: 0,
        display: 'flex',
        flexDirection: 'column',
        gap: 'var(--space-2)',
        overflow: 'hidden',
      }}
    >
      {/* Fixed Search Bar & Row Show/Hide Toolbar */}
      <div className="panel" data-testid="bphs-fixed-toolbar" style={{ flexShrink: 0 }}>
        <div className="panel-header" style={{ flexWrap: 'wrap', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <BookOpen size={16} color="var(--accent)" />
            <span style={{ fontWeight: 700, fontSize: '13.5px' }}>
              {lang === 'hi'
                ? 'ज्योतिष संदर्भ (बृहत्पाराशर होराशास्त्र + आधुनिक २०२६ व्याख्या)'
                : 'Jyotisha Reference — BPHS Classical & Modern 2026 Knowledge Base'}
            </span>
          </div>

          {/* Hide / Show Controls for All 3 Rows */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            <button
              type="button"
              data-testid="bphs-row-toggle-bhavas"
              aria-pressed={showBhavasRow}
              onClick={() => setShowBhavasRow((v) => !v)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '11px',
                padding: '4px 9px',
                background: showBhavasRow ? 'var(--accent-subtle)' : 'var(--surface-2)',
                color: showBhavasRow ? 'var(--accent)' : 'var(--text-muted)',
                borderColor: showBhavasRow ? 'var(--accent)' : 'var(--border)',
                fontWeight: showBhavasRow ? 700 : 500,
              }}
            >
              {showBhavasRow ? <Eye size={12} /> : <EyeOff size={12} />}
              <span>{lang === 'hi' ? `१२ भाव (${filteredBhavas.length}/12)` : `12 Bhavas (${filteredBhavas.length}/12)`}</span>
            </button>

            <button
              type="button"
              data-testid="bphs-row-toggle-grahas"
              aria-pressed={showGrahasRow}
              onClick={() => setShowGrahasRow((v) => !v)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '11px',
                padding: '4px 9px',
                background: showGrahasRow ? 'var(--accent-subtle)' : 'var(--surface-2)',
                color: showGrahasRow ? 'var(--accent)' : 'var(--text-muted)',
                borderColor: showGrahasRow ? 'var(--accent)' : 'var(--border)',
                fontWeight: showGrahasRow ? 700 : 500,
              }}
            >
              {showGrahasRow ? <Eye size={12} /> : <EyeOff size={12} />}
              <span>{lang === 'hi' ? `९ ग्रह (${filteredGrahas.length}/9)` : `9 Grahas (${filteredGrahas.length}/9)`}</span>
            </button>

            <button
              type="button"
              data-testid="bphs-row-toggle-dasha"
              aria-pressed={showDashaRow}
              onClick={() => setShowDashaRow((v) => !v)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '11px',
                padding: '4px 9px',
                background: showDashaRow ? 'var(--accent-subtle)' : 'var(--surface-2)',
                color: showDashaRow ? 'var(--accent)' : 'var(--text-muted)',
                borderColor: showDashaRow ? 'var(--accent)' : 'var(--border)',
                fontWeight: showDashaRow ? 700 : 500,
              }}
            >
              {showDashaRow ? <Eye size={12} /> : <EyeOff size={12} />}
              <span>{lang === 'hi' ? 'सक्रिय दशा' : 'Active Dasha'}</span>
            </button>

            <button
              type="button"
              data-testid="bphs-toggle-all-rows"
              onClick={toggleAllRows}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '11px',
                padding: '4px 9px',
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                color: 'var(--text)',
                fontWeight: 600,
              }}
            >
              <span>{allRowsShown ? 'Hide All 3 Rows' : 'Show All 3 Rows'}</span>
            </button>
          </div>
        </div>

        {/* Fixed Search Row */}
        <div
          data-testid="bphs-search-row"
          style={{
            padding: 'var(--space-2) var(--space-3)',
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            gap: '10px',
          }}
        >
          <div style={{ position: 'relative', flex: '1 1 260px', maxWidth: '520px' }}>
            <Search
              size={14}
              style={{
                position: 'absolute',
                left: '10px',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-muted)',
                pointerEvents: 'none',
              }}
            />
            <input
              type="text"
              data-testid="bphs-search-input"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={
                lang === 'hi'
                  ? 'खोजें: "liquid cash", "software", "marriage", "debt"...'
                  : 'Search keyword: "liquid cash", "software", "marriage", "debt"...'
              }
              style={{
                width: '100%',
                paddingLeft: '30px',
                paddingRight: query ? '28px' : '10px',
                height: '32px',
                fontSize: '12px',
              }}
            />
            {query && (
              <button
                type="button"
                aria-label="Clear search"
                onClick={() => setQuery('')}
                style={{
                  position: 'absolute',
                  right: '6px',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  border: 'none',
                  background: 'transparent',
                  color: 'var(--text-muted)',
                  padding: '2px',
                  cursor: 'pointer',
                  display: 'flex',
                }}
              >
                <X size={13} />
              </button>
            )}
          </div>

          <div style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <span className="badge" style={{ background: 'var(--surface-2)', borderColor: 'var(--border)' }}>
              {filteredBhavas.length}/12 Bhavas · {filteredGrahas.length}/9 Grahas
            </span>
          </div>
        </div>
      </div>

      {/* Scrollable Stack of Full-Height, Full-Width Rows */}
      <div
        data-testid="bphs-rows-scroll"
        style={{
          flex: '1 1 0',
          minHeight: 0,
          overflowY: 'auto',
          display: 'flex',
          flexDirection: 'column',
          gap: 'var(--space-3)',
          paddingRight: '2px',
        }}
      >
        {!anyRowShown && (
          <div className="panel" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
            <p style={{ margin: '0 0 10px 0', fontSize: '13px' }}>All 3 Jyotisha Reference rows are currently hidden.</p>
            <button type="button" className="primary" onClick={toggleAllRows}>
              Show All 3 Rows
            </button>
          </div>
        )}

        {/* Row 1: 12 Bhavas (Full Height & Width, Internal Scroll) */}
        {showBhavasRow && (
          <RowSection
            testId="bphs-row-bhavas"
            scrollTestId="bphs-bhavas-scroll"
            title={
              <span style={{ fontWeight: 700, fontSize: '13px', color: 'var(--text)' }}>
                {lang === 'hi' ? `पंक्ति १ · १२ भाव (${filteredBhavas.length}/12)` : `Row 1 · 12 Bhavas — Houses (${filteredBhavas.length}/12)`}
              </span>
            }
            headerExtra={<FilterPillGroup options={BHAVA_TAGS} value={bhavaTag} onChange={setBhavaTag} />}
            onHide={() => setShowBhavasRow(false)}
          >
          {filteredBhavas.length === 0 ? (
            <div className="panel" style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)' }}>
              No houses match "{query}". Try terms like "liquid cash", "software", "marriage", or "debt".
            </div>
          ) : (
            filteredBhavas.map((b) => (
              <div
                key={b.house}
                data-testid={`bphs-bhava-card-${b.house}`}
                className="panel"
                style={{ overflow: 'hidden', flexShrink: 0 }}
              >
                {/* Card Header */}
                <div
                  className="panel-header"
                  style={{ flexWrap: 'wrap', gap: '8px', background: 'var(--surface-2)' }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                    <span
                      style={{
                        fontFamily: 'var(--font-mono)',
                        fontWeight: 800,
                        fontSize: '13px',
                        padding: '2px 8px',
                        borderRadius: 'var(--radius-sm)',
                        background: 'var(--accent)',
                        color: 'var(--accent-text)',
                      }}
                    >
                      H{b.house}
                    </span>
                    <span style={{ fontWeight: 700, fontSize: '14px' }}>
                      <HighlightText text={b.sanskrit_name} query={query} />
                    </span>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      <HighlightText text={b.bphs_chapters} query={query} />
                    </span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                    {b.classification.map((tag) => (
                      <span
                        key={tag}
                        className="badge"
                        style={{
                          fontSize: '10.5px',
                          borderColor: tag === 'Dusthana' ? 'var(--danger)' : tag === 'Kendra' || tag === 'Trikona' ? 'var(--accent)' : 'var(--border)',
                          color: tag === 'Dusthana' ? 'var(--danger)' : tag === 'Kendra' || tag === 'Trikona' ? 'var(--accent)' : 'var(--text)',
                          background: 'var(--surface)',
                        }}
                      >
                        <HighlightText text={tag} query={query} />
                      </span>
                    ))}
                    <span
                      className="badge"
                      title="Bhavat Bhavam mirror (house rotated as far from itself as it is from Lagna)"
                      style={{
                        fontSize: '10.5px',
                        background: 'var(--accent-subtle)',
                        borderColor: 'var(--accent)',
                        color: 'var(--accent)',
                        fontWeight: 600,
                      }}
                    >
                      <Compass size={11} style={{ marginRight: '3px' }} />
                      Bhavat Bhavam → H{b.bhavat_bhavam_house}
                    </span>
                    <span
                      className="badge"
                      style={{ fontSize: '10.5px', background: 'var(--surface)', borderColor: 'var(--border)' }}
                    >
                      Sthira Karaka:{' '}
                      <HighlightText
                        text={b.sthira_karakas
                          .map((k) => {
                            const m = PLANET_META[k] || { label: k, glyph: '' };
                            return `${m.glyph} ${m.label}`;
                          })
                          .join(', ')}
                        query={query}
                      />
                    </span>
                  </div>
                </div>

                {/* Body: Side-by-Side Classical vs Modern 2026 Domains */}
                <div style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '12px' }}>
                    {/* Left: Classical BPHS + Anatomy */}
                    <div
                      style={{
                        background: 'var(--surface-2)',
                        border: '1px solid var(--border)',
                        borderRadius: 'var(--radius-sm)',
                        padding: '10px 12px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '8px',
                      }}
                    >
                      <div style={{ fontWeight: 700, fontSize: '11.5px', textTransform: 'uppercase', letterSpacing: '0.03em', color: 'var(--accent)' }}>
                        Classical BPHS Significations
                      </div>
                      <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', lineHeight: 1.55, color: 'var(--text)' }}>
                        {b.classical_significations.map((sig, i) => (
                          <li key={i}>
                            <HighlightText text={sig} query={query} />
                          </li>
                        ))}
                      </ul>
                      <div style={{ borderTop: '1px solid var(--border)', paddingTop: '6px', fontSize: '11.5px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '3px' }}>
                          <HeartPulse size={12} color="var(--accent)" />
                          <span>Body Parts & Health:</span>
                        </div>
                        <div style={{ color: 'var(--text)' }}>
                          <HighlightText text={b.body_parts_health.join(' · ')} query={query} />
                        </div>
                      </div>
                    </div>

                    {/* Right: Modern 2026 Domains */}
                    <div
                      style={{
                        background: 'var(--surface-2)',
                        border: '1px solid var(--border)',
                        borderRadius: 'var(--radius-sm)',
                        padding: '10px 12px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '8px',
                      }}
                    >
                      <div style={{ fontWeight: 700, fontSize: '11.5px', textTransform: 'uppercase', letterSpacing: '0.03em', color: 'var(--accent)' }}>
                        Modern 2026 Era Domains
                      </div>
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '7px', fontSize: '11.5px', lineHeight: 1.45 }}>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--text)' }}>
                            <Briefcase size={12} color="var(--accent)" />
                            <span>Career & Business</span>
                          </div>
                          <div style={{ color: 'var(--text-muted)', paddingLeft: '17px' }}>
                            <HighlightText text={b.modern_era_domains.career_and_business.join(' · ')} query={query} />
                          </div>
                        </div>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--text)' }}>
                            <Coins size={12} color="var(--accent)" />
                            <span>Finance & Assets</span>
                          </div>
                          <div style={{ color: 'var(--text-muted)', paddingLeft: '17px' }}>
                            <HighlightText text={b.modern_era_domains.finance_and_assets.join(' · ')} query={query} />
                          </div>
                        </div>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--text)' }}>
                            <Users size={12} color="var(--accent)" />
                            <span>Relationships & Family</span>
                          </div>
                          <div style={{ color: 'var(--text-muted)', paddingLeft: '17px' }}>
                            <HighlightText text={b.modern_era_domains.relationships_and_family.join(' · ')} query={query} />
                          </div>
                        </div>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--text)' }}>
                            <Brain size={12} color="var(--accent)" />
                            <span>Psychology & Lifestyle</span>
                          </div>
                          <div style={{ color: 'var(--text-muted)', paddingLeft: '17px' }}>
                            <HighlightText text={b.modern_era_domains.psychology_and_lifestyle.join(' · ')} query={query} />
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Favorable Fruits vs Unfavorable Warnings */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '12px' }}>
                    <div
                      style={{
                        background: 'var(--success-bg)',
                        border: '1px solid var(--success)',
                        borderRadius: 'var(--radius-sm)',
                        padding: '8px 11px',
                        fontSize: '11.5px',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--success)', marginBottom: '4px' }}>
                        <CheckCircle2 size={13} />
                        <span>Favorable Fruits</span>
                      </div>
                      <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', marginBottom: '5px' }}>
                        <em>Trigger:</em> <HighlightText text={b.favorable_triggers.criteria} query={query} />
                      </div>
                      <ul style={{ margin: 0, paddingLeft: '16px', lineHeight: 1.45, color: 'var(--text)' }}>
                        {b.favorable_triggers.fruits.map((fr, i) => (
                          <li key={i}>
                            <HighlightText text={fr} query={query} />
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div
                      style={{
                        background: 'var(--danger-bg)',
                        border: '1px solid var(--danger)',
                        borderRadius: 'var(--radius-sm)',
                        padding: '8px 11px',
                        fontSize: '11.5px',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--danger)', marginBottom: '4px' }}>
                        <AlertTriangle size={13} />
                        <span>Unfavorable Warnings</span>
                      </div>
                      <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', marginBottom: '5px' }}>
                        <em>Trigger:</em> <HighlightText text={b.unfavorable_triggers.criteria} query={query} />
                      </div>
                      <ul style={{ margin: 0, paddingLeft: '16px', lineHeight: 1.45, color: 'var(--text)' }}>
                        {b.unfavorable_triggers.warnings.map((wn, i) => (
                          <li key={i}>
                            <HighlightText text={wn} query={query} />
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
          </RowSection>
        )}

        {/* Row 2: 9 Grahas (Full Height & Width, Internal Scroll) */}
        {showGrahasRow && (
          <RowSection
            testId="bphs-row-grahas"
            scrollTestId="bphs-grahas-scroll"
            title={
              <span style={{ fontWeight: 700, fontSize: '13px', color: 'var(--text)' }}>
                {lang === 'hi' ? `पंक्ति २ · ९ ग्रह (${filteredGrahas.length}/9)` : `Row 2 · 9 Grahas — Planets (${filteredGrahas.length}/9)`}
              </span>
            }
            headerExtra={<FilterPillGroup options={GRAHA_NATURES} value={grahaNature} onChange={setGrahaNature} />}
            onHide={() => setShowGrahasRow(false)}
          >
          {filteredGrahas.length === 0 ? (
            <div className="panel" style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)' }}>
              No Grahas match "{query}".
            </div>
          ) : (
            filteredGrahas.map((g) => {
              const meta = PLANET_META[g.planet] || { label: g.planet, glyph: '' };
              return (
                <div
                  key={g.planet}
                  data-testid={`bphs-graha-card-${g.planet}`}
                  className="panel"
                  style={{ overflow: 'hidden', flexShrink: 0 }}
                >
                  {/* Card Header */}
                  <div
                    className="panel-header"
                    style={{ flexWrap: 'wrap', gap: '8px', background: 'var(--surface-2)' }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                      <span style={{ fontSize: '17px', color: 'var(--accent)' }}>{meta.glyph}</span>
                      <span style={{ fontWeight: 700, fontSize: '14px' }}>
                        <HighlightText text={`${meta.label} · ${g.sanskrit_name}`} query={query} />
                      </span>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        <HighlightText text={g.bphs_references} query={query} />
                      </span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                      <span
                        className="badge"
                        style={{
                          fontSize: '10.5px',
                          background: g.natural_nature === 'Benefic' ? 'var(--success-bg)' : g.natural_nature === 'Malefic' ? 'var(--danger-bg)' : 'var(--warning-bg)',
                          color: g.natural_nature === 'Benefic' ? 'var(--success)' : g.natural_nature === 'Malefic' ? 'var(--danger)' : 'var(--warning)',
                          borderColor: g.natural_nature === 'Benefic' ? 'var(--success)' : g.natural_nature === 'Malefic' ? 'var(--danger)' : 'var(--warning-border)',
                          fontWeight: 700,
                        }}
                      >
                        <HighlightText text={g.natural_nature} query={query} />
                      </span>
                      <span className="badge" style={{ fontSize: '10.5px', background: 'var(--surface)', borderColor: 'var(--border)' }}>
                        <HighlightText text={`${g.tatva} · ${g.guna} · ${g.caste_varna}`} query={query} />
                      </span>
                      <span className="badge" style={{ fontSize: '10.5px', background: 'var(--surface)', borderColor: 'var(--border)' }}>
                        Dir: <HighlightText text={g.direction} query={query} />
                      </span>
                      {g.sthira_karaka_for_houses.length > 0 ? (
                        <span className="badge" style={{ fontSize: '10.5px', background: 'var(--accent-subtle)', color: 'var(--accent)', borderColor: 'var(--accent)', fontWeight: 600 }}>
                          Sthira Karaka: {g.sthira_karaka_for_houses.map((h) => `H${h}`).join(', ')}
                        </span>
                      ) : (
                        <span className="badge" style={{ fontSize: '10.5px', background: 'var(--surface)', borderColor: 'var(--border)' }}>
                          Chaya Graha (Dispositor Proxy)
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Dignity Strip */}
                  <div
                    style={{
                      padding: '6px var(--space-3)',
                      borderBottom: '1px solid var(--border)',
                      background: 'var(--surface)',
                      display: 'flex',
                      flexWrap: 'wrap',
                      gap: '12px',
                      fontSize: '11px',
                      color: 'var(--text-muted)',
                    }}
                  >
                    <span>
                      <strong style={{ color: 'var(--success)' }}>Exalted:</strong> <HighlightText text={g.exaltation_sign} query={query} /> ({g.exaltation_peak_deg}°)
                    </span>
                    <span>
                      <strong style={{ color: 'var(--accent)' }}>Moolatrikona:</strong> <HighlightText text={g.moolatrikona_sign_range} query={query} />
                    </span>
                    <span>
                      <strong style={{ color: 'var(--text)' }}>Own Signs:</strong> <HighlightText text={g.own_signs.join(', ')} query={query} />
                    </span>
                    <span>
                      <strong style={{ color: 'var(--danger)' }}>Debilitated:</strong> <HighlightText text={g.debilitation_sign} query={query} /> ({g.debilitation_peak_deg}°)
                    </span>
                    <span>
                      <strong style={{ color: 'var(--text)' }}>Gem/Color Ref:</strong> <HighlightText text={g.gem_and_color} query={query} />
                    </span>
                  </div>

                  {/* Side-by-Side Classical vs Modern + Fruits/Warnings */}
                  <div style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '12px' }}>
                      <div
                        style={{
                          background: 'var(--surface-2)',
                          border: '1px solid var(--border)',
                          borderRadius: 'var(--radius-sm)',
                          padding: '10px 12px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '8px',
                        }}
                      >
                        <div style={{ fontWeight: 700, fontSize: '11.5px', textTransform: 'uppercase', letterSpacing: '0.03em', color: 'var(--accent)' }}>
                          Classical BPHS Karakatwas
                        </div>
                        <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', lineHeight: 1.5, color: 'var(--text)' }}>
                          {g.classical_karakatwas.map((item, i) => (
                            <li key={i}>
                              <HighlightText text={item} query={query} />
                            </li>
                          ))}
                        </ul>
                        <div style={{ borderTop: '1px solid var(--border)', paddingTop: '6px', fontSize: '11.5px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '3px' }}>
                            <HeartPulse size={12} color="var(--accent)" />
                            <span>Body Parts & Ailments:</span>
                          </div>
                          <div style={{ color: 'var(--text)' }}>
                            <HighlightText text={g.body_parts_and_ailments.join(' · ')} query={query} />
                          </div>
                        </div>
                      </div>

                      <div
                        style={{
                          background: 'var(--surface-2)',
                          border: '1px solid var(--border)',
                          borderRadius: 'var(--radius-sm)',
                          padding: '10px 12px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '8px',
                        }}
                      >
                        <div style={{ fontWeight: 700, fontSize: '11.5px', textTransform: 'uppercase', letterSpacing: '0.03em', color: 'var(--accent)' }}>
                          Modern 2026 Karakatwas & Industries
                        </div>
                        <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', lineHeight: 1.5, color: 'var(--text)' }}>
                          {g.modern_era_karakatwas.map((item, i) => (
                            <li key={i}>
                              <HighlightText text={item} query={query} />
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '12px' }}>
                      <div
                        style={{
                          background: 'var(--success-bg)',
                          border: '1px solid var(--success)',
                          borderRadius: 'var(--radius-sm)',
                          padding: '8px 11px',
                          fontSize: '11.5px',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--success)', marginBottom: '4px' }}>
                          <CheckCircle2 size={13} />
                          <span>Strong / Ishta Fruits (Shadbala ≥ 100% / Nodal ≥ 65%, Ishta &gt; Kashta)</span>
                        </div>
                        <ul style={{ margin: 0, paddingLeft: '16px', lineHeight: 1.45, color: 'var(--text)' }}>
                          {g.strong_ishta_fruits.map((fr, i) => (
                            <li key={i}>
                              <HighlightText text={fr} query={query} />
                            </li>
                          ))}
                        </ul>
                      </div>

                      <div
                        style={{
                          background: 'var(--danger-bg)',
                          border: '1px solid var(--danger)',
                          borderRadius: 'var(--radius-sm)',
                          padding: '8px 11px',
                          fontSize: '11.5px',
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontWeight: 700, color: 'var(--danger)', marginBottom: '4px' }}>
                          <AlertTriangle size={13} />
                          <span>Afflicted / Kashta Warnings (Shadbala &lt; 100%, Combust, or Dusthana)</span>
                        </div>
                        <ul style={{ margin: 0, paddingLeft: '16px', lineHeight: 1.45, color: 'var(--text)' }}>
                          {g.afflicted_kashta_warnings.map((wn, i) => (
                            <li key={i}>
                              <HighlightText text={wn} query={query} />
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })
          )}
          </RowSection>
        )}

        {/* Row 3: Active Dasha Evaluation (Full Height & Width, Per-Section Scroll) */}
        {showDashaRow && (
          <RowSection
            testId="bphs-row-dasha"
            scrollTestId="bphs-dasha-insights-panel"
            noInnerScroll
            title={
              <>
                <Sparkles size={14} color="var(--accent)" />
                <span style={{ fontWeight: 700, fontSize: '13px', color: 'var(--text)' }}>
                  {lang === 'hi'
                    ? `पंक्ति ३ · सक्रिय दशा फल${kundali?.name ? ` (${kundali.name})` : ''}`
                    : `Row 3 · Active Dasha Fruits & Warnings${kundali?.name ? ` (${kundali.name})` : ''}`}
                </span>
              </>
            }
            onHide={() => setShowDashaRow(false)}
          >
            {!kundali?.id ? (
              <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12.5px' }}>
                Select a Kundali profile to inspect live Vimshottari, Yogini, and Chara Dasha Fruits & Caution Warnings.
              </div>
            ) : (
              <>
                {/* Dynamic Controls: Dasha System, Date/Time Picker, Depth Selector */}
                <div
                  style={{
                    flexShrink: 0,
                    display: 'flex',
                    flexWrap: 'wrap',
                    alignItems: 'center',
                    gap: '10px',
                    padding: '8px 10px',
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius-sm)',
                  }}
                >
                  <div className="segmented-group" role="group" aria-label="Dasha System">
                    {[
                      { key: 'vimshottari' as const, label: 'Vimshottari' },
                      { key: 'yogini' as const, label: 'Yogini' },
                      { key: 'chara' as const, label: 'Chara Dasha' },
                    ].map((s) => (
                      <button
                        key={s.key}
                        type="button"
                        data-testid={`bphs-dasha-sys-${s.key}`}
                        className="segmented-btn"
                        aria-pressed={dashaSystem === s.key}
                        onClick={() => setDashaSystem(s.key)}
                      >
                        {s.label}
                      </button>
                    ))}
                  </div>

                  <div className="segmented-group" role="group" aria-label="Dasha Depth Level">
                    {[
                      { lvl: 2 as const, label: '2 Levels (MD · AD)' },
                      { lvl: 3 as const, label: '3 Levels (MD · AD · PD)' },
                      { lvl: 4 as const, label: '4 Levels (MD · AD · PD · SD)' },
                    ].map((d) => (
                      <button
                        key={d.lvl}
                        type="button"
                        data-testid={`bphs-dasha-depth-${d.lvl}`}
                        className="segmented-btn"
                        aria-pressed={dashaMaxLevel === d.lvl}
                        onClick={() => setDashaMaxLevel(d.lvl)}
                      >
                        {d.label}
                      </button>
                    ))}
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginLeft: 'auto', flexWrap: 'wrap' }}>
                    <Calendar size={13} color="var(--text-muted)" />
                    <input
                      type="datetime-local"
                      data-testid="bphs-dasha-date-input"
                      aria-label="Target Date and Time"
                      value={targetDatetime}
                      onChange={(e) => setTargetDatetime(e.target.value)}
                      style={{ height: '28px', fontSize: '11.5px', padding: '2px 8px' }}
                    />
                    <button
                      type="button"
                      data-testid="bphs-dasha-now-btn"
                      onClick={() => setTargetDatetime('')}
                      style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        height: '28px',
                        fontSize: '11px',
                        padding: '0 9px',
                        background: !targetDatetime ? 'var(--accent-subtle)' : 'var(--surface-2)',
                        color: !targetDatetime ? 'var(--accent)' : 'var(--text)',
                        borderColor: !targetDatetime ? 'var(--accent)' : 'var(--border)',
                        fontWeight: !targetDatetime ? 700 : 500,
                      }}
                    >
                      <RotateCcw size={11} />
                      <span>{targetDatetime ? 'Reset to Now' : 'Current / Active Now'}</span>
                    </button>
                  </div>
                </div>

                {loadingInsights ? (
                  <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
                    Evaluating {dashaSystem} L1–L{dashaMaxLevel} period triggers...
                  </div>
                ) : dashaInsights ? (
                  <DashaInsightsView insights={dashaInsights} fillHeight />
                ) : (
                  <div style={{ padding: 'var(--space-3)', color: 'var(--text-muted)', fontSize: '12px' }}>
                    Unable to evaluate insights for this date.
                  </div>
                )}
              </>
            )}
          </RowSection>
        )}
      </div>
    </div>
  );
};
