import React from 'react';
import { AlertTriangle, ArrowRight, CheckCircle2, Sparkles } from 'lucide-react';

export interface DashaChainItem {
  level: number;
  level_code: string;
  level_name: string;
  raw_name: string;
  planet: string;
  display_tag: string;
  sign_index?: number;
  sign_name?: string;
  house?: number;
  weight: number;
  role_label: string;
  start_utc?: string | null;
  end_utc?: string | null;
}

export interface DashaLordProfile {
  level?: number;
  level_code?: string;
  scope: string;
  role_label?: string;
  weight?: number;
  raw_name?: string;
  sign_name?: string;
  planet: string;
  sanskrit_name: string;
  d1_house: number;
  chalit_house: number;
  chalit_shifted: boolean;
  rashi_sign: string;
  owned_houses: number[];
  sav_bindus_occupied: number;
  bhava_bala?: number | null;
  bhava_rank?: number | null;
  occupants?: string[];
  rashi_drishti?: string[];
  strength_pct: number;
  ishta_phala: number;
  kashta_phala: number;
  combust: boolean;
  nakshatra_lord_summary?: string | null;
  result_tendency?: string | null;
  functional_role?: string | null;
}

export interface DashaInsightCard {
  scope: string;
  planet: string;
  source_type: 'graha' | 'house';
  house: number;
  house_name?: string;
  trigger_badges?: string[];
  weight?: number;
  rule_citation: string;
  reason: string;
  items: string[];
}

export interface DashaInsightsPayload {
  system?: string;
  max_level?: number;
  target_datetime?: string;
  active_dasha: {
    mahadasha_lord?: string;
    antardasha_lord?: string;
    pratyantardasha_lord?: string | null;
    sookshma_lord?: string | null;
  };
  chain?: DashaChainItem[];
  lords: DashaLordProfile[];
  favorable_fruits: DashaInsightCard[];
  caution_warnings: DashaInsightCard[];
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

interface Props {
  insights: DashaInsightsPayload;
}

export const DashaInsightsView: React.FC<Props> = ({ insights }) => {
  const chain = insights.chain || [];
  const isChara = insights.system === 'chara';

  return (
    <div data-testid="dasha-insights-view" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      {/* Active Chain Pills */}
      {chain.length > 0 && (
        <div
          data-testid="dasha-insights-chain"
          style={{
            display: 'flex',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '6px',
            padding: '8px 10px',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          <Sparkles size={13} color="var(--accent)" style={{ flexShrink: 0 }} />
          {chain.map((step, idx) => (
            <React.Fragment key={`${step.level}-${step.raw_name}`}>
              <span
                className="badge"
                title={`${step.level_name} (${step.role_label})`}
                style={{
                  fontSize: '11px',
                  fontWeight: idx === 0 ? 700 : 600,
                  background: idx === 0 ? 'var(--accent-subtle)' : 'var(--surface-2)',
                  borderColor: idx === 0 ? 'var(--accent)' : 'var(--border)',
                  color: idx === 0 ? 'var(--accent)' : 'var(--text)',
                }}
              >
                {step.level_code}: {step.raw_name}
                {step.house ? ` (H${step.house})` : step.raw_name.toLowerCase() !== step.planet ? ` (${(PLANET_META[step.planet]?.label || step.planet)})` : ''}
              </span>
              {idx < chain.length - 1 && (
                <ArrowRight size={12} color="var(--text-muted)" style={{ flexShrink: 0 }} />
              )}
            </React.Fragment>
          ))}
        </div>
      )}

      {/* Involved Planets / Signs Strip */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
        {insights.lords.map((ld, idx) => {
          const meta = PLANET_META[ld.planet] || { label: ld.planet, glyph: '' };
          const isNode = ld.planet === 'rahu' || ld.planet === 'ketu';
          const titlePrefix = ld.level_code || ld.scope;
          const mainName = isChara
            ? `${ld.sign_name || ld.raw_name} (H${ld.d1_house} · Lord ${meta.glyph} ${meta.label})`
            : ld.raw_name && ld.raw_name.toLowerCase() !== ld.planet
              ? `${ld.raw_name} (${meta.glyph} ${meta.label})`
              : `${meta.glyph} ${meta.label} (${ld.sanskrit_name})`;

          return (
            <div
              key={`${titlePrefix}-${ld.planet}-${idx}`}
              style={{
                flex: '1 1 255px',
                background: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius-sm)',
                padding: '8px 10px',
                fontSize: '11px',
                display: 'flex',
                flexDirection: 'column',
                gap: '4px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px' }}>
                <span style={{ fontWeight: 700, fontSize: '11.5px', color: 'var(--text)' }}>
                  {titlePrefix}: {mainName}
                </span>
                <span
                  className="badge"
                  style={{
                    borderColor: ld.strength_pct >= (isNode ? 65 : 100) ? 'var(--success)' : 'var(--danger)',
                    color: ld.strength_pct >= (isNode ? 65 : 100) ? 'var(--success)' : 'var(--danger)',
                    background: ld.strength_pct >= (isNode ? 65 : 100) ? 'var(--success-bg)' : 'var(--danger-bg)',
                    fontWeight: 700,
                  }}
                >
                  {ld.strength_pct}%{isNode ? ' Nodal' : ''}
                </span>
              </div>

              <div style={{ color: 'var(--text-muted)', display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                <span>D1: H{ld.d1_house} ({ld.rashi_sign})</span>
                {ld.chalit_shifted && <span style={{ color: 'var(--warning)' }}>Chalit: H{ld.chalit_house}</span>}
                {!isChara && (
                  <span>Owned: {ld.owned_houses.length ? ld.owned_houses.map((h) => `H${h}`).join(', ') : 'Shadow Node'}</span>
                )}
                <span>SAV: {ld.sav_bindus_occupied}/337</span>
                {!isNode && (
                  <span>Ishta {ld.ishta_phala} vs Kashta {ld.kashta_phala}</span>
                )}
              </div>

              {ld.nakshatra_lord_summary && (
                <div style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                  {ld.nakshatra_lord_summary}
                </div>
              )}

              {isChara && (ld.bhava_rank || ld.occupants?.length || ld.rashi_drishti?.length) && (
                <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', display: 'flex', flexDirection: 'column', gap: '2px' }}>
                  {ld.bhava_rank && <span>Bhava Bala: Rank #{ld.bhava_rank} ({ld.bhava_bala}v)</span>}
                  {ld.occupants && ld.occupants.length > 0 && <span>Occupants: {ld.occupants.join(', ')}</span>}
                  {ld.rashi_drishti && ld.rashi_drishti.length > 0 && (
                    <span>Rashi Drishti: {ld.rashi_drishti.slice(0, 3).join(', ')}</span>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Deduplicated Favorable Fruits vs Caution Warnings */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))', gap: '10px' }}>
        <div
          data-testid="dasha-favorable-fruits"
          style={{
            background: 'var(--success-bg)',
            border: '1px solid var(--success)',
            borderRadius: 'var(--radius-sm)',
            padding: '10px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700, fontSize: '12px', color: 'var(--success)', marginBottom: '6px' }}>
            <CheckCircle2 size={14} />
            <span>Favorable Fruits ({insights.favorable_fruits.length})</span>
          </div>
          {insights.favorable_fruits.length === 0 ? (
            <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>No strong favorable triggers active in this configuration.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {insights.favorable_fruits.map((f, idx) => (
                <div
                  key={`${f.source_type}-${f.house}-${f.planet}-${idx}`}
                  data-testid={f.source_type === 'house' ? `fruit-house-${f.house}` : `fruit-graha-${f.planet}`}
                  style={{
                    fontSize: '11px',
                    background: 'var(--surface)',
                    padding: '7px 9px',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border)',
                  }}
                >
                  {f.trigger_badges && f.trigger_badges.length > 0 && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '4px' }}>
                      {f.trigger_badges.map((tb) => (
                        <span
                          key={tb}
                          className="badge"
                          style={{
                            fontSize: '10px',
                            background: 'var(--success-bg)',
                            color: 'var(--success)',
                            borderColor: 'var(--success)',
                            fontWeight: 600,
                          }}
                        >
                          {tb}
                        </span>
                      ))}
                    </div>
                  )}
                  <div style={{ fontWeight: 700, color: 'var(--text)' }}>{f.reason}</div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginBottom: '4px' }}>{f.rule_citation}</div>
                  <ul style={{ margin: 0, paddingLeft: '16px', color: 'var(--text)' }}>
                    {f.items.slice(0, 3).map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>

        <div
          data-testid="dasha-caution-warnings"
          style={{
            background: 'var(--danger-bg)',
            border: '1px solid var(--danger)',
            borderRadius: 'var(--radius-sm)',
            padding: '10px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700, fontSize: '12px', color: 'var(--danger)', marginBottom: '6px' }}>
            <AlertTriangle size={14} />
            <span>Caution / Risk Warnings ({insights.caution_warnings.length})</span>
          </div>
          {insights.caution_warnings.length === 0 ? (
            <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>No major caution warnings triggered.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {insights.caution_warnings.map((w, idx) => (
                <div
                  key={`${w.source_type}-${w.house}-${w.planet}-${idx}`}
                  data-testid={w.source_type === 'house' ? `warning-house-${w.house}` : `warning-graha-${w.planet}`}
                  style={{
                    fontSize: '11px',
                    background: 'var(--surface)',
                    padding: '7px 9px',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border)',
                  }}
                >
                  {w.trigger_badges && w.trigger_badges.length > 0 && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '4px' }}>
                      {w.trigger_badges.map((tb) => (
                        <span
                          key={tb}
                          className="badge"
                          style={{
                            fontSize: '10px',
                            background: 'var(--danger-bg)',
                            color: 'var(--danger)',
                            borderColor: 'var(--danger)',
                            fontWeight: 600,
                          }}
                        >
                          {tb}
                        </span>
                      ))}
                    </div>
                  )}
                  <div style={{ fontWeight: 700, color: 'var(--text)' }}>{w.reason}</div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginBottom: '4px' }}>{w.rule_citation}</div>
                  <ul style={{ margin: 0, paddingLeft: '16px', color: 'var(--text)' }}>
                    {w.items.slice(0, 3).map((item, i) => (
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
  );
};
