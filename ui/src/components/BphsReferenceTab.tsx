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
  ChevronDown,
  ChevronUp,
  X,
} from 'lucide-react';
import { API_BASE } from '../services/api';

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

interface DashaInsightEntry {
  scope: string;
  planet: string;
  source_type: 'graha' | 'house';
  house: number;
  house_name?: string;
  rule_citation: string;
  reason: string;
  items: string[];
}

interface DashaInsightsResponse {
  active_dasha: {
    mahadasha_lord?: string;
    antardasha_lord?: string;
    pratyantardasha_lord?: string | null;
  };
  lords: Array<{
    scope: string;
    planet: string;
    sanskrit_name: string;
    d1_house: number;
    chalit_house: number;
    chalit_shifted: boolean;
    rashi_sign: string;
    owned_houses: number[];
    sav_bindus_occupied: number;
    strength_pct: number;
    ishta_phala: number;
    kashta_phala: number;
    combust: boolean;
  }>;
  favorable_fruits: DashaInsightEntry[];
  caution_warnings: DashaInsightEntry[];
  summary: string;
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
  const [mode, setMode] = useState<'bhavas' | 'grahas'>('bhavas');
  const [query, setQuery] = useState<string>('');
  const [bhavaTag, setBhavaTag] = useState<string>('All');
  const [grahaNature, setGrahaNature] = useState<string>('All');

  const [bhavas, setBhavas] = useState<BhavaEntry[]>([]);
  const [grahas, setGrahas] = useState<GrahaEntry[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [dashaInsights, setDashaInsights] = useState<DashaInsightsResponse | null>(null);
  const [loadingInsights, setLoadingInsights] = useState<boolean>(false);
  const [showDashaPanel, setShowDashaPanel] = useState<boolean>(false);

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
    fetch(`${API_BASE}/kundalis/${kundali.id}/dasha-insights`)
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
  }, [kundali?.id]);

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

  return (
    <div className="workbench-section-stack" data-testid="bphs-reference-tab">
      {/* Header & Controls Panel */}
      <div className="panel">
        <div className="panel-header" style={{ flexWrap: 'wrap', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <BookOpen size={16} color="var(--accent)" />
            <span style={{ fontWeight: 700, fontSize: '13.5px' }}>
              {lang === 'hi'
                ? 'ज्योतिष संदर्भ (बृहत्पाराशर होराशास्त्र + आधुनिक २०२६ व्याख्या)'
                : 'Jyotisha Reference — BPHS Classical & Modern 2026 Knowledge Base'}
            </span>
          </div>

          {/* Toggle 12 Bhavas vs 9 Grahas */}
          <div className="segmented-group" role="group" aria-label="BPHS Reference Mode">
            <button
              type="button"
              data-testid="bphs-mode-bhavas"
              className="segmented-btn"
              aria-pressed={mode === 'bhavas'}
              onClick={() => setMode('bhavas')}
            >
              {lang === 'hi' ? `१२ भाव (${filteredBhavas.length}/12)` : `12 Bhavas (${filteredBhavas.length}/12)`}
            </button>
            <button
              type="button"
              data-testid="bphs-mode-grahas"
              className="segmented-btn"
              aria-pressed={mode === 'grahas'}
              onClick={() => setMode('grahas')}
            >
              {lang === 'hi' ? `९ ग्रह (${filteredGrahas.length}/9)` : `9 Grahas (${filteredGrahas.length}/9)`}
            </button>
          </div>
        </div>

        {/* Search & Tag Filters */}
        <div
          style={{
            padding: 'var(--space-3)',
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            gap: '10px',
            borderBottom: '1px solid var(--border)',
          }}
        >
          <div style={{ position: 'relative', flex: '1 1 260px', maxWidth: '460px' }}>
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

          {/* Filter Pills */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {mode === 'bhavas'
              ? BHAVA_TAGS.map((tag) => {
                  const active = bhavaTag === tag;
                  return (
                    <button
                      key={tag}
                      type="button"
                      onClick={() => setBhavaTag(tag)}
                      style={{
                        fontSize: '11px',
                        padding: '4px 10px',
                        borderRadius: '14px',
                        border: `1px solid ${active ? 'var(--accent)' : 'var(--border)'}`,
                        background: active ? 'var(--accent-subtle)' : 'var(--surface-2)',
                        color: active ? 'var(--accent)' : 'var(--text-muted)',
                        fontWeight: active ? 700 : 500,
                      }}
                    >
                      {tag}
                    </button>
                  );
                })
              : GRAHA_NATURES.map((nat) => {
                  const active = grahaNature === nat;
                  return (
                    <button
                      key={nat}
                      type="button"
                      onClick={() => setGrahaNature(nat)}
                      style={{
                        fontSize: '11px',
                        padding: '4px 10px',
                        borderRadius: '14px',
                        border: `1px solid ${active ? 'var(--accent)' : 'var(--border)'}`,
                        background: active ? 'var(--accent-subtle)' : 'var(--surface-2)',
                        color: active ? 'var(--accent)' : 'var(--text-muted)',
                        fontWeight: active ? 700 : 500,
                      }}
                    >
                      {nat}
                    </button>
                  );
                })}
          </div>
        </div>

        {/* Optional Live Active Dasha Evaluation Drawer */}
        {kundali?.id && (
          <div style={{ padding: 'var(--space-2) var(--space-3)', background: 'var(--surface-2)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px' }}>
                <Sparkles size={14} color="var(--accent)" />
                <strong>
                  {lang === 'hi' ? `सक्रिय दशा फल (${kundali.name}):` : `Active Dasha Evaluation (${kundali.name}):`}
                </strong>
                {loadingInsights ? (
                  <span style={{ color: 'var(--text-muted)' }}>Evaluating...</span>
                ) : dashaInsights ? (
                  <span style={{ color: 'var(--text-muted)' }}>{dashaInsights.summary}</span>
                ) : (
                  <span style={{ color: 'var(--text-muted)' }}>Unavailable</span>
                )}
              </div>
              {dashaInsights && (
                <button
                  type="button"
                  data-testid="bphs-dasha-insights-toggle"
                  onClick={() => setShowDashaPanel((v) => !v)}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '11px',
                    padding: '4px 10px',
                    background: 'var(--surface)',
                    border: '1px solid var(--border)',
                  }}
                >
                  <span>{showDashaPanel ? 'Hide Dasha Fruits & Warnings' : 'Inspect Active Dasha Fruits & Warnings'}</span>
                  {showDashaPanel ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                </button>
              )}
            </div>

            {showDashaPanel && dashaInsights && (
              <div
                data-testid="bphs-dasha-insights-panel"
                style={{
                  marginTop: '10px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '10px',
                  borderTop: '1px solid var(--border)',
                  paddingTop: '10px',
                }}
              >
                {/* Active Lords Summary Pills */}
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                  {dashaInsights.lords.map((ld) => {
                    const meta = PLANET_META[ld.planet] || { label: ld.planet, glyph: '' };
                    return (
                      <div
                        key={`${ld.scope}-${ld.planet}`}
                        style={{
                          flex: '1 1 280px',
                          background: 'var(--surface)',
                          border: '1px solid var(--border)',
                          borderRadius: 'var(--radius-sm)',
                          padding: '8px 10px',
                          fontSize: '11.5px',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                          <span style={{ fontWeight: 700 }}>
                            {ld.scope}: {meta.glyph} {meta.label} ({ld.sanskrit_name})
                          </span>
                          <span className="badge" style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}>
                            {ld.strength_pct}%
                          </span>
                        </div>
                        <div style={{ color: 'var(--text-muted)', fontSize: '11px', display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                          <span>D1: H{ld.d1_house} ({ld.rashi_sign})</span>
                          {ld.chalit_shifted && <span style={{ color: 'var(--warning)' }}>Chalit: H{ld.chalit_house}</span>}
                          <span>Owned: {ld.owned_houses.length ? ld.owned_houses.map((h) => `H${h}`).join(', ') : 'Shadow Node'}</span>
                          <span>SAV: {ld.sav_bindus_occupied}/337</span>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Fruits vs Warnings Columns */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '10px' }}>
                  <div
                    style={{
                      background: 'var(--success-bg)',
                      border: '1px solid var(--success)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '10px',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700, fontSize: '12px', color: 'var(--success)', marginBottom: '6px' }}>
                      <CheckCircle2 size={14} />
                      <span>Favorable Fruits ({dashaInsights.favorable_fruits.length})</span>
                    </div>
                    {dashaInsights.favorable_fruits.length === 0 ? (
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>No strong favorable triggers active right now.</div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {dashaInsights.favorable_fruits.map((f, idx) => (
                          <div key={idx} style={{ fontSize: '11px', background: 'var(--surface)', padding: '6px 8px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                            <div style={{ fontWeight: 700, color: 'var(--text)' }}>{f.reason}</div>
                            <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginBottom: '4px' }}>{f.rule_citation}</div>
                            <ul style={{ margin: 0, paddingLeft: '16px', color: 'var(--text)' }}>
                              {f.items.slice(0, 2).map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div
                    style={{
                      background: 'var(--danger-bg)',
                      border: '1px solid var(--danger)',
                      borderRadius: 'var(--radius-sm)',
                      padding: '10px',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700, fontSize: '12px', color: 'var(--danger)', marginBottom: '6px' }}>
                      <AlertTriangle size={14} />
                      <span>Caution / Risk Warnings ({dashaInsights.caution_warnings.length})</span>
                    </div>
                    {dashaInsights.caution_warnings.length === 0 ? (
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>No major caution warnings triggered.</div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {dashaInsights.caution_warnings.map((w, idx) => (
                          <div key={idx} style={{ fontSize: '11px', background: 'var(--surface)', padding: '6px 8px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
                            <div style={{ fontWeight: 700, color: 'var(--text)' }}>{w.reason}</div>
                            <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginBottom: '4px' }}>{w.rule_citation}</div>
                            <ul style={{ margin: 0, paddingLeft: '16px', color: 'var(--text)' }}>
                              {w.items.slice(0, 2).map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Cards Feed: 12 Bhavas */}
      {mode === 'bhavas' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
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
                style={{ overflow: 'hidden' }}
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
        </div>
      )}

      {/* Cards Feed: 9 Grahas */}
      {mode === 'grahas' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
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
                  style={{ overflow: 'hidden' }}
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
        </div>
      )}
    </div>
  );
};
