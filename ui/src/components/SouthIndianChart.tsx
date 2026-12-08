import React from 'react';
import type { AstroState } from '../types/astro';
import {
  getSouthCellLayout,
  getSouthPlanetFontSize,
} from '../utils/chartLayout';
import { formatGrahaShort } from '../i18n/jyotishaGlossary';

interface Props {
  state: AstroState;
  lang: 'en' | 'hi';
  showDegrees?: boolean;
  rahuKetuExaltation?: string;
  id?: string;
  compact?: boolean;
  highlightedPlanets?: Set<string>;
  centerLabel?: string;
  savBySign?: number[];
  bavBySign?: number[];
  planetBavByPlanet?: Record<string, number>;
  overlayTransitState?: AstroState;
  overlayTransitBav?: Record<string, number>;
  overlayNadiHits?: Record<string, string[]>;
}

function southBinduColors(val: number, mode: 'sav' | 'bav'): { bg: string; border: string; text: string } {
  const strongThreshold = mode === 'sav' ? 30 : 5;
  const modThreshold = mode === 'sav' ? 25 : 4;
  if (val >= strongThreshold) return { bg: 'var(--success-bg)', border: 'var(--success)', text: 'var(--success)' };
  if (val >= modThreshold) return { bg: 'var(--accent-subtle)', border: 'var(--accent)', text: 'var(--accent)' };
  return { bg: 'var(--danger-bg)', border: 'var(--danger)', text: 'var(--danger)' };
}

const EXALT_MAP: Record<string, number> = {
  sun: 1,
  moon: 2,
  mars: 10,
  mercury: 6,
  jupiter: 4,
  venus: 12,
  saturn: 7,
};

const DEBIL_MAP: Record<string, number> = {
  sun: 7,
  moon: 8,
  mars: 4,
  mercury: 12,
  jupiter: 10,
  venus: 6,
  saturn: 1,
};

const SOUTH_SIGN_POSITIONS: Record<number, { r: number; c: number; nameEn: string; nameHi: string }> = {
  12: { r: 0, c: 0, nameEn: 'Pisces', nameHi: 'मीन' },
  1:  { r: 0, c: 1, nameEn: 'Aries', nameHi: 'मेष' },
  2:  { r: 0, c: 2, nameEn: 'Taurus', nameHi: 'वृषभ' },
  3:  { r: 0, c: 3, nameEn: 'Gemini', nameHi: 'मिथुन' },
  4:  { r: 1, c: 3, nameEn: 'Cancer', nameHi: 'कर्क' },
  5:  { r: 2, c: 3, nameEn: 'Leo', nameHi: 'सिंह' },
  6:  { r: 3, c: 3, nameEn: 'Virgo', nameHi: 'कन्या' },
  7:  { r: 3, c: 2, nameEn: 'Libra', nameHi: 'तुला' },
  8:  { r: 3, c: 1, nameEn: 'Scorpio', nameHi: 'वृश्चिक' },
  9:  { r: 3, c: 0, nameEn: 'Sagittarius', nameHi: 'धनु' },
  10: { r: 2, c: 0, nameEn: 'Capricorn', nameHi: 'मकर' },
  11: { r: 1, c: 0, nameEn: 'Aquarius', nameHi: 'कुंभ' },
};

interface OccupantItem {
  planet: string;
  nameLabel: string;
  degLabel: string;
  fullLabel: string;
  isTransit?: boolean;
}

export const SouthIndianChart: React.FC<Props> = ({
  state,
  lang,
  showDegrees = true,
  rahuKetuExaltation = 'none',
  id = 'south-indian-chart',
  compact = false,
  highlightedPlanets,
  centerLabel,
  savBySign,
  bavBySign,
  planetBavByPlanet,
  overlayTransitState,
  overlayTransitBav,
  overlayNadiHits,
}) => {
  const ascRashi = state.ascendant_rashi;

  // Configure node exaltation if selected
  const activeExalt = { ...EXALT_MAP };
  const activeDebil = { ...DEBIL_MAP };
  if (rahuKetuExaltation === 'taurus_scorpio') {
    activeExalt.rahu = 2; activeDebil.rahu = 8;
    activeExalt.ketu = 8; activeDebil.ketu = 2;
  } else if (rahuKetuExaltation === 'gemini_sagittarius') {
    activeExalt.rahu = 3; activeDebil.rahu = 9;
    activeExalt.ketu = 9; activeDebil.ketu = 3;
  }

  // Group planets by sign (1 to 12)
  const signOccupants: Record<number, OccupantItem[]> = {};
  for (let s = 1; s <= 12; s++) {
    signOccupants[s] = [];
  }

  const pushSignGrahas = (grahaMap: AstroState['grahas'], isTransit: boolean) => {
    Object.values(grahaMap).forEach((g) => {
      const abbr = formatGrahaShort(g.planet, lang);
      let dignSymbol = '';
      if (activeExalt[g.planet] === g.rashi) dignSymbol = '↑';
      else if (activeDebil[g.planet] === g.rashi) dignSymbol = '↓';

      let nameLabel = `${isTransit ? (lang === 'hi' ? 'गो·' : 'T·') : ''}${abbr}${dignSymbol}`;
      if (g.retrograde) nameLabel += lang === 'hi' ? '(व)' : '(R)';
      if (g.combust) nameLabel += lang === 'hi' ? '(अ)' : '(C)';
      if (g.vargottama) nameLabel += '(V)';

      const degLabel = g.deg_dms === '—' || g.degree === null || g.degree === undefined
        ? '—'
        : `${Math.floor(g.degree % 30)}°`;
      const fullLabel = `${isTransit ? 'TRANSIT ' : ''}${g.planet.toUpperCase()}: ${g.deg_dms} in Sign ${g.rashi}`;
      signOccupants[g.rashi].push({ planet: g.planet, nameLabel, degLabel, fullLabel, isTransit });
    });
  };

  pushSignGrahas(state.grahas, false);
  if (overlayTransitState) {
    pushSignGrahas(overlayTransitState.grahas, true);
  }

  return (
    <div
      className="chart-container"
      id={id}
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        width: '100%',
        maxWidth: compact ? '100%' : '556px',
        padding: compact ? '0' : 'var(--space-2)',
        background: compact ? 'transparent' : 'var(--surface)',
        border: compact ? 'none' : '1px solid var(--border)',
        borderRadius: compact ? '0' : 'var(--radius)',
        boxSizing: 'border-box',
      }}
    >
      <svg
        viewBox="0 0 400 400"
        width="100%"
        height="100%"
        style={{
          width: '100%',
          aspectRatio: '1 / 1',
          display: 'block',
        }}
      >
        {/* Outer Square */}
        <rect x="2" y="2" width="396" height="396" fill="none" stroke="var(--chart-line)" strokeWidth="1.25" />

        {/* 4x4 Grid Lines */}
        <line x1="100" y1="2" x2="100" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="200" y1="2" x2="200" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="300" y1="2" x2="300" y2="398" stroke="var(--chart-line)" strokeWidth="1" />

        <line x1="2" y1="100" x2="398" y2="100" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="200" x2="398" y2="200" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="300" x2="398" y2="300" stroke="var(--chart-line)" strokeWidth="1" />

        {/* Central Blank Area (2x2) */}
        <rect x="100" y="100" width="200" height="200" fill="var(--surface-2)" />
        <text
          x="200"
          y="200"
          fill="var(--text)"
          fillOpacity={0.7}
          fontSize="13"
          fontWeight="600"
          textAnchor="middle"
          dominantBaseline="middle"
        >
          {centerLabel || (lang === 'hi' ? 'दक्षिण भारतीय कुण्डली' : 'SOUTH INDIAN CHART')}
        </text>

        {/* Render 12 Fixed Sign Cells */}
        {Object.entries(SOUTH_SIGN_POSITIONS).map(([signStr, pos]) => {
          const s = Number(signStr);
          const occupants = signOccupants[s] || [];
          const total = occupants.length;
          const isLagna = s === ascRashi;
          const cellX = pos.c * 100;
          const cellY = pos.r * 100;
          const houseFromRef = (((s - ascRashi) % 12) + 12) % 12 + 1;

          const { coords, baseFontSize } = getSouthCellLayout(cellX, cellY, total);

          return (
            <g key={s} data-sign={s} data-house={houseFromRef}>
              {/* Ascendant Marker in Cell */}
              {isLagna && (
                <text
                  x={cellX + 6}
                  y={cellY + 16}
                  fill="var(--chart-accent)"
                  fontSize="10"
                  fontWeight="700"
                >
                  {lang === 'hi' ? 'लग्न' : 'ASC'}
                  {showDegrees ? ` ${state.ascendant_deg_dms === '—' ? '—' : `${Math.floor((state.ascendant_degree ?? 0) % 30)}°`}` : ''}
                </text>
              )}

              {/* Bold Sign Number in Top-Right Corner */}
              <text
                x={cellX + 94}
                y={cellY + 16}
                fill="var(--text)"
                fillOpacity={0.75}
                fontSize="12"
                fontWeight="700"
                textAnchor="end"
                className="tabular-nums"
              >
                {s}
              </text>

              {/* Inside-Sign SAV / BAV Bindu Badge in Bottom-Right Corner */}
              {(savBySign ?? bavBySign) && (() => {
                const activeBindus = savBySign ?? bavBySign;
                const binduMode: 'sav' | 'bav' = savBySign ? 'sav' : 'bav';
                const binduVal = activeBindus?.[s - 1];
                if (typeof binduVal !== 'number') return null;
                const sc = southBinduColors(binduVal, binduMode);
                return (
                  <g data-testid={`south-${binduMode}-s${s}`}>
                    <title>{`House ${houseFromRef} (Sign ${s}) ${binduMode.toUpperCase()}: ${binduVal} bindus`}</title>
                    <rect
                      x={cellX + 73}
                      y={cellY + 82}
                      width="23"
                      height="14"
                      rx="3"
                      fill={sc.bg}
                      stroke={sc.border}
                      strokeWidth="0.9"
                    />
                    <text
                      x={cellX + 84.5}
                      y={cellY + 89.5}
                      fill={sc.text}
                      fontSize="9.5"
                      fontWeight="800"
                      textAnchor="middle"
                      dominantBaseline="middle"
                      className="tabular-nums"
                    >
                      {binduVal}
                    </text>
                  </g>
                );
              })()}

              {/* Non-overlapping Stacked Planet Occupants with optional colored BAV Box & Overlay/Nadi Pills */}
              {occupants.map((occ, idx) => {
                const pt = coords[idx] || { x: cellX + 50, y: cellY + 50 };
                const isShifted = !occ.isTransit && highlightedPlanets?.has(occ.planet);
                const nameWithShift = isShifted ? `${occ.nameLabel}*` : occ.nameLabel;
                const pBav = occ.isTransit ? overlayTransitBav?.[occ.planet] : planetBavByPlanet?.[occ.planet];
                const hasBav = typeof pBav === 'number';
                const label = total > 6
                  ? nameWithShift
                  : (showDegrees && occ.degLabel !== '—' ? `${nameWithShift} ${occ.degLabel}` : nameWithShift);
                const sizeLbl = hasBav ? `${label} 88` : label;
                const fontSize = getSouthPlanetFontSize(total, baseFontSize, sizeLbl);
                const boxW = Math.max(14, fontSize * 1.2);
                const boxH = Math.max(12.5, fontSize * 1.05);
                const gap = 3;
                const estTextW = label.length * fontSize * 0.54;
                const textX = hasBav ? pt.x - (boxW + gap) / 2 : pt.x;
                const boxCenterX = pt.x + (estTextW + gap) / 2;
                const bavStyle = hasBav ? southBinduColors(pBav, 'bav') : null;
                const nadiKey = occ.isTransit ? `transit:${occ.planet}` : `natal:${occ.planet}`;
                const nadiHits = overlayNadiHits?.[nadiKey];
                const isNadiHit = Boolean(nadiHits && nadiHits.length > 0);
                const pillW = (hasBav ? estTextW + gap + boxW : estTextW) + 8;
                const pillH = Math.max(boxH, fontSize * 1.15) + 3;

                return (
                  <g key={idx} data-testid={occ.isTransit ? `south-transit-${occ.planet}` : undefined}>
                    <title>
                      {occ.fullLabel}
                      {isShifted ? ' (Shifted in Chalit)' : ''}
                      {hasBav ? ` · ${occ.isTransit ? 'Transit' : 'Natal'} BAV: ${pBav}/8` : ''}
                      {isNadiHit ? ` · Nadi ±3°: ${nadiHits!.join('; ')}` : ''}
                    </title>
                    {(occ.isTransit || isNadiHit) && (
                      <>
                        {isNadiHit && (
                          <rect
                            x={pt.x - pillW / 2 - 1.5}
                            y={pt.y - pillH / 2 - 1.5}
                            width={pillW + 3}
                            height={pillH + 3}
                            rx="4"
                            fill="none"
                            stroke="var(--accent)"
                            strokeOpacity="0.5"
                            strokeWidth="2.2"
                          />
                        )}
                        <rect
                          x={pt.x - pillW / 2}
                          y={pt.y - pillH / 2}
                          width={pillW}
                          height={pillH}
                          rx="3"
                          fill={occ.isTransit ? 'rgba(6, 182, 212, 0.14)' : 'var(--accent-subtle)'}
                          stroke={isNadiHit ? 'var(--accent)' : '#06b6d4'}
                          strokeWidth={isNadiHit ? 1.25 : 0.9}
                        />
                      </>
                    )}
                    <text
                      x={textX}
                      y={pt.y}
                      fill={isShifted ? 'var(--chart-accent)' : occ.isTransit ? 'var(--info)' : 'var(--chart-text)'}
                      fontSize={fontSize}
                      fontWeight="700"
                      textAnchor="middle"
                      dominantBaseline="middle"
                    >
                      {label}
                    </text>
                    {hasBav && bavStyle && (
                      <g data-testid={`south-${occ.isTransit ? 'transit' : 'planet'}-bav-${occ.planet}`}>
                        <rect
                          x={boxCenterX - boxW / 2}
                          y={pt.y - boxH / 2}
                          width={boxW}
                          height={boxH}
                          rx="2.5"
                          fill={bavStyle.bg}
                          stroke={bavStyle.border}
                          strokeWidth="0.85"
                        />
                        <text
                          x={boxCenterX}
                          y={pt.y + 0.5}
                          fill={bavStyle.text}
                          fontSize={Math.max(9.5, fontSize * 0.88)}
                          fontWeight="500"
                          textAnchor="middle"
                          dominantBaseline="middle"
                          className="tabular-nums"
                        >
                          {pBav}
                        </text>
                      </g>
                    )}
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
      {!compact && (
        <div style={{ marginTop: 'var(--space-2)', fontSize: '11px', color: 'var(--text-muted)' }}>
          {lang === 'hi' ? 'दक्षिण भारतीय (स्थिर राशि)' : 'South Indian Fixed Sign Chart'}
        </div>
      )}
    </div>
  );
};
