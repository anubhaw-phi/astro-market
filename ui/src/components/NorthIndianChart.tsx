import React from 'react';
import type { AstroState } from '../types/astro';
import {
  getNorthLayoutCoords,
  getNorthPlanetFontSize,
  getPlanetChartAbbr,
} from '../utils/chartLayout';

interface Props {
  state: AstroState;
  lang: 'en' | 'hi';
  showDegrees?: boolean;
  rahuKetuExaltation?: string;
  id?: string;
  compact?: boolean;
  houseSigns?: Record<number, number>;
  highlightedPlanets?: Set<string>;
  savBySign?: number[];
  bavBySign?: number[];
  planetBavByPlanet?: Record<string, number>;
}

function getNorthSavCoord(house: number, numPlanets: number): { x: number; y: number } {
  if (house === 1) return { x: 258, y: 100 };
  if (house === 7) return { x: 258, y: 300 };
  if (house === 4) return { x: 100, y: 266 };
  if (house === 10) return { x: 300, y: 266 };
  if (house === 2) return { x: 100, y: 60 };
  if (house === 12) return { x: 300, y: 60 };
  if (house === 6) return { x: 100, y: 340 };
  if (house === 8) return { x: 300, y: 340 };
  // Side triangles H3, H5, H11, H9
  const xBase = numPlanets === 1 || numPlanets === 3 ? 33 : 62;
  const yLocal = numPlanets === 1 || numPlanets === 3 ? 148 : 100;
  const flipX = house === 11 || house === 9;
  const shiftY = house === 5 || house === 9;
  return {
    x: flipX ? 400 - xBase : xBase,
    y: shiftY ? yLocal + 200 : yLocal,
  };
}

function binduColors(val: number, mode: 'sav' | 'bav'): { bg: string; border: string; text: string } {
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

interface OccupantItem {
  planet: string;
  nameLabel: string;
  degLabel: string;
  fullLabel: string;
}

export const NorthIndianChart: React.FC<Props> = ({
  state,
  lang,
  showDegrees = true,
  rahuKetuExaltation = 'none',
  id = 'north-indian-chart',
  compact = false,
  houseSigns,
  highlightedPlanets,
  savBySign,
  bavBySign,
  planetBavByPlanet,
}) => {
  const effectiveAscRashi = state.ascendant_rashi;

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

  // Group planets by shifted house (1 to 12)
  const houseOccupants: Record<number, OccupantItem[]> = {};
  for (let h = 1; h <= 12; h++) {
    houseOccupants[h] = [];
  }

  Object.values(state.grahas).forEach((g) => {
    const abbr = getPlanetChartAbbr(g.planet, lang);
    let dignSymbol = '';
    if (activeExalt[g.planet] === g.rashi) dignSymbol = '↑';
    else if (activeDebil[g.planet] === g.rashi) dignSymbol = '↓';

    let nameLabel = `${abbr}${dignSymbol}`;
    if (g.retrograde) nameLabel += '(R)';
    if (g.combust) nameLabel += '(C)';
    if (g.vargottama) nameLabel += '(V)';

    const degLabel = g.deg_dms === '—' || g.degree === null || g.degree === undefined
      ? '—'
      : `${Math.floor(g.degree % 30)}°`;

    const destHouse = g.house >= 1 && g.house <= 12
      ? g.house
      : ((((g.house - 1) % 12) + 12) % 12) + 1;

    const fullLabel = `${g.planet.toUpperCase()}: ${g.deg_dms} in Sign ${g.rashi} (H${destHouse})`;

    if (houseOccupants[destHouse]) {
      houseOccupants[destHouse].push({
        planet: g.planet,
        nameLabel,
        degLabel,
        fullLabel,
      });
    }
  });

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
        <rect
          x="2"
          y="2"
          width="396"
          height="396"
          fill="none"
          stroke="var(--chart-line)"
          strokeWidth="1.25"
        />

        {/* Diagonal Crosses */}
        <line x1="2" y1="2" x2="398" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="398" x2="398" y2="2" stroke="var(--chart-line)" strokeWidth="1" />

        {/* Central Rhombus (Diamond) */}
        <polygon
          points="200,2 398,200 200,398 2,200"
          fill="none"
          stroke="var(--chart-line)"
          strokeWidth="1"
        />

        {/* House Content */}
        {Array.from({ length: 12 }, (_, hIdx) => {
          const houseNum = hIdx + 1;
          const signForHouse = houseSigns?.[houseNum] ?? (((effectiveAscRashi - 1 + (houseNum - 1)) % 12) + 1);
          const occupants = houseOccupants[houseNum] || [];
          const total = occupants.length;
          const layout = getNorthLayoutCoords(houseNum, total);
          const labels = occupants.map((occ) => {
            const shiftedMark = highlightedPlanets?.has(occ.planet) ? '*' : '';
            const nameWithShift = `${occ.nameLabel}${shiftedMark}`;
            return total > 6
              ? nameWithShift
              : (showDegrees && occ.degLabel !== '—' ? `${nameWithShift} ${occ.degLabel}` : nameWithShift);
          });
          const fontSize = labels.reduce(
            (acc, lbl, idx) => {
              const pBav = planetBavByPlanet?.[occupants[idx]?.planet];
              const sizeLbl = typeof pBav === 'number' ? `${lbl} 88` : lbl;
              return Math.min(acc, getNorthPlanetFontSize(houseNum, total, sizeLbl));
            },
            14.0
          );

          const activeBindus = savBySign ?? bavBySign;
          const binduMode: 'sav' | 'bav' = savBySign ? 'sav' : 'bav';

          return (
            <g key={houseNum} data-house={houseNum}>
              {/* Bold House / Rashi Number */}
              <text
                x={layout.rx}
                y={layout.ry}
                fill="var(--text)"
                fillOpacity={0.78}
                fontSize="11.5"
                fontWeight="700"
                textAnchor="middle"
                dominantBaseline="middle"
                className="tabular-nums"
              >
                {signForHouse}
              </text>

              {/* Inside-House SAV / BAV Bindu Badge */}
              {activeBindus && typeof activeBindus[signForHouse - 1] === 'number' && (() => {
                const binduVal = activeBindus[signForHouse - 1];
                const sc = binduColors(binduVal, binduMode);
                const ptSav = getNorthSavCoord(houseNum, total);
                return (
                  <g data-testid={`north-${binduMode}-h${houseNum}`}>
                    <title>{`House ${houseNum} (${signForHouse}) ${binduMode.toUpperCase()}: ${binduVal} bindus`}</title>
                    <rect
                      x={ptSav.x - 11}
                      y={ptSav.y - 7}
                      width="22"
                      height="14"
                      rx="3"
                      fill={sc.bg}
                      stroke={sc.border}
                      strokeWidth="0.9"
                    />
                    <text
                      x={ptSav.x}
                      y={ptSav.y + 0.5}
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

              {/* Ascendant Marker for House 1 */}
              {houseNum === 1 && (
                <text
                  x={200}
                  y={34}
                  fill="var(--chart-accent)"
                  stroke="var(--surface)"
                  strokeWidth="3"
                  paintOrder="stroke"
                  fontSize="11"
                  fontWeight="700"
                  textAnchor="middle"
                  dominantBaseline="middle"
                >
                  {(() => {
                    const ascDegStr = state.ascendant_deg_dms === '—'
                      ? '—'
                      : `${Math.floor((state.ascendant_degree ?? 0) % 30)}°`;
                    return lang === 'hi'
                      ? `लग्न${showDegrees ? ` ${ascDegStr}` : ''}`
                      : `ASC${showDegrees ? ` ${ascDegStr}` : ''}`;
                  })()}
                </text>
              )}

              {/* Non-overlapping Stacked Planet Occupants with optional colored BAV Box */}
              {occupants.map((occ, idx) => {
                const pt = layout.pts[idx] || { x: 200, y: 200 };
                const label = labels[idx];
                const isShifted = highlightedPlanets?.has(occ.planet);
                const pBav = planetBavByPlanet?.[occ.planet];
                const hasBav = typeof pBav === 'number';
                const boxW = Math.max(13, fontSize * 1.15);
                const boxH = Math.max(11, fontSize * 0.95);
                const gap = 3;
                const estTextW = label.length * fontSize * 0.54;
                const textX = hasBav ? pt.x - (boxW + gap) / 2 : pt.x;
                const boxCenterX = pt.x + (estTextW + gap) / 2;
                const bavStyle = hasBav ? binduColors(pBav, 'bav') : null;

                return (
                  <g key={idx}>
                    <title>
                      {occ.fullLabel}
                      {isShifted ? ' (Shifted in Chalit)' : ''}
                      {hasBav ? ` · Transit BAV: ${pBav}/8` : ''}
                    </title>
                    <text
                      x={textX}
                      y={pt.y}
                      fill={isShifted ? 'var(--chart-accent)' : 'var(--chart-text)'}
                      fontSize={fontSize}
                      fontWeight="700"
                      textAnchor="middle"
                      dominantBaseline="middle"
                    >
                      {label}
                    </text>
                    {hasBav && bavStyle && (
                      <g data-testid={`north-planet-bav-${occ.planet}`}>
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
                          fontSize={Math.max(8, fontSize * 0.72)}
                          fontWeight="800"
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
          {lang === 'hi' ? 'उत्तर भारतीय (लग्न कुण्डली)' : 'North Indian Lagna Chart (Whole Sign)'}
        </div>
      )}
    </div>
  );
};
