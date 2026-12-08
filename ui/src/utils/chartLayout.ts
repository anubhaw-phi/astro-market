/**
 * Shared SVG Chart Geometry, Typography Scaling, and Planet Abbreviations
 * Synchronized with src/export/chart_svg.py for PDF <-> UI parity.
 */

export const PLANET_ABBR_EN: Record<string, string> = {
  sun: 'Su',
  moon: 'Mo',
  mars: 'Ma',
  mercury: 'Me',
  jupiter: 'Ju',
  venus: 'Ve',
  saturn: 'Sa',
  rahu: 'Ra',
  ketu: 'Ke',
};

/**
 * Devanagari Jyotish abbreviations used inside chart diagrams in Hindi mode
 * (`सू, चं, मं, बु, गु, शु, श, रा, के`).
 */
export const PLANET_ABBR_HI: Record<string, string> = {
  sun: 'सू',
  moon: 'चं',
  mars: 'मं',
  mercury: 'बु',
  jupiter: 'गु',
  venus: 'शु',
  saturn: 'श',
  rahu: 'रा',
  ketu: 'के',
};

export function getPlanetChartAbbr(planet: string, lang: 'en' | 'hi'): string {
  const key = planet.toLowerCase();
  const table = lang === 'hi' ? PLANET_ABBR_HI : PLANET_ABBR_EN;
  return table[key] ?? planet.slice(0, 2);
}

export interface Point2D {
  x: number;
  y: number;
}

/**
 * Computes non-overlapping Rashi number (rx, ry) and planet positions inside
 * a 400x400 North Indian diamond chart for up to 9+ planets per house.
 */
export function getNorthLayoutCoords(
  house: number,
  numPlanets: number,
): { rx: number; ry: number; pts: Point2D[] } {
  const n = Math.max(numPlanets, 0);

  // 1. Center Diamonds: Houses 1 (Top), 7 (Bottom)
  if (house === 1 || house === 7) {
    let ptsH1: Point2D[];
    if (n <= 1) ptsH1 = [{ x: 200, y: 95 }];
    else if (n === 2) ptsH1 = [{ x: 200, y: 82 }, { x: 200, y: 108 }];
    else if (n === 3) ptsH1 = [{ x: 200, y: 72 }, { x: 200, y: 94 }, { x: 200, y: 116 }];
    else if (n === 4) ptsH1 = [{ x: 200, y: 62 }, { x: 200, y: 82 }, { x: 200, y: 102 }, { x: 200, y: 122 }];
    else {
      const sp = 96 / Math.max(n - 1, 1);
      ptsH1 = Array.from({ length: n }, (_, i) => ({ x: 200, y: 52 + i * sp }));
    }
    if (house === 1) {
      return { rx: 200, ry: 178, pts: ptsH1.slice(0, numPlanets) };
    }
    return {
      rx: 200,
      ry: 222,
      pts: ptsH1.slice(0, numPlanets).map((p) => ({ x: p.x, y: 400 - p.y })),
    };
  }

  // Center Diamonds: Houses 4 (Left), 10 (Right)
  if (house === 4 || house === 10) {
    const cx = 100;
    let ptsH4: Point2D[];
    if (n <= 1) ptsH4 = [{ x: cx, y: 200 }];
    else if (n === 2) ptsH4 = [{ x: cx, y: 187 }, { x: cx, y: 213 }];
    else if (n === 3) ptsH4 = [{ x: cx, y: 178 }, { x: cx, y: 200 }, { x: cx, y: 222 }];
    else if (n === 4) ptsH4 = [{ x: cx, y: 168 }, { x: cx, y: 188 }, { x: cx, y: 208 }, { x: cx, y: 228 }];
    else {
      const sp = 104 / Math.max(n - 1, 1);
      ptsH4 = Array.from({ length: n }, (_, i) => ({ x: cx, y: 148 + i * sp }));
    }
    if (house === 4) {
      return { rx: 178, ry: 200, pts: ptsH4.slice(0, numPlanets) };
    }
    return {
      rx: 222,
      ry: 200,
      pts: ptsH4.slice(0, numPlanets).map((p) => ({ x: 400 - p.x, y: p.y })),
    };
  }

  // 2. Horizontal-Base Triangles: H2, H12, H6, H8
  if (house === 2 || house === 12 || house === 6 || house === 8) {
    let ptsH2: Point2D[];
    if (n <= 1) ptsH2 = [{ x: 100, y: 30 }];
    else if (n === 2) ptsH2 = [{ x: 100, y: 20 }, { x: 100, y: 44 }];
    else if (n === 3) ptsH2 = [{ x: 61, y: 18 }, { x: 139, y: 18 }, { x: 100, y: 44 }];
    else if (n === 4) ptsH2 = [{ x: 62, y: 14 }, { x: 138, y: 14 }, { x: 70, y: 32 }, { x: 130, y: 32 }];
    else if (n === 5) ptsH2 = [{ x: 58, y: 12 }, { x: 142, y: 12 }, { x: 64, y: 26 }, { x: 136, y: 26 }, { x: 100, y: 42 }];
    else if (n === 6) ptsH2 = [{ x: 46, y: 11 }, { x: 100, y: 11 }, { x: 154, y: 11 }, { x: 64, y: 25 }, { x: 136, y: 25 }, { x: 100, y: 40 }];
    else {
      ptsH2 = [
        { x: 34, y: 10 }, { x: 78, y: 10 }, { x: 122, y: 10 }, { x: 166, y: 10 },
        { x: 56, y: 24 }, { x: 100, y: 24 }, { x: 144, y: 24 },
        { x: 76, y: 38 }, { x: 124, y: 38 },
      ];
      while (ptsH2.length < n) {
        const idx = ptsH2.length;
        ptsH2.push({ x: 100, y: 52 + (idx - 9) * 11 });
      }
    }
    const flipX = house === 12 || house === 8;
    const flipY = house === 6 || house === 8;
    return {
      rx: flipX ? 300 : 100,
      ry: flipY ? 318 : 82,
      pts: ptsH2.slice(0, numPlanets).map((p) => ({
        x: flipX ? 400 - p.x : p.x,
        y: flipY ? 400 - p.y : p.y,
      })),
    };
  }

  // 3. Vertical-Base Side Triangles: H3, H5, H11, H9
  let ptsH3: Point2D[] = [];
  if (n <= 1) ptsH3 = [{ x: 42, y: 100 }];
  else if (n === 2) ptsH3 = [{ x: 34, y: 74 }, { x: 34, y: 126 }];
  else if (n === 3) ptsH3 = [{ x: 36, y: 76 }, { x: 42, y: 100 }, { x: 36, y: 124 }];
  else if (n === 4) ptsH3 = [{ x: 31, y: 66 }, { x: 41, y: 88 }, { x: 41, y: 112 }, { x: 31, y: 134 }];
  else if (n === 5) ptsH3 = [{ x: 29.5, y: 62 }, { x: 38, y: 81 }, { x: 41, y: 100 }, { x: 38, y: 119 }, { x: 29.5, y: 138 }];
  else if (n === 6) ptsH3 = [{ x: 27.6, y: 58 }, { x: 36, y: 75 }, { x: 41, y: 92 }, { x: 41, y: 109 }, { x: 36, y: 126 }, { x: 27.6, y: 143 }];
  else {
    const sp = 116 / Math.max(n - 1, 1);
    for (let i = 0; i < n; i++) {
      const py = 42 + i * sp;
      const edge = Math.min(py, 200 - py) - 5;
      ptsH3.push({ x: Math.min(40, (2 + edge) / 2), y: py });
    }
  }
  const flipX = house === 11 || house === 9;
  const shiftY = house === 5 || house === 9;
  return {
    rx: flipX ? 312 : 88,
    ry: shiftY ? 300 : 100,
    pts: ptsH3.slice(0, numPlanets).map((p) => ({
      x: flipX ? 400 - p.x : p.x,
      y: shiftY ? p.y + 200 : p.y,
    })),
  };
}

/**
 * Selects planet font size in a North Indian chart:
 * 14px for normal occupancy (n <= 2), cleanly stepped down for crowded houses.
 */
export function getNorthPlanetFontSize(house: number, count: number, text: string): number {
  if (count <= 1) {
    if ((house === 3 || house === 5 || house === 9 || house === 11) && text.length >= 10) {
      return 12.0;
    }
    return 14.0;
  }
  if (count === 2) {
    if (house === 3 || house === 5 || house === 9 || house === 11) {
      if (text.length >= 9) return 10.5;
      if (text.length >= 8) return 12.0;
    }
    return 14.0;
  }
  if (count === 3) {
    if (house === 3 || house === 5 || house === 9 || house === 11) return 10.5;
    if ((house === 2 || house === 6 || house === 8 || house === 12) && text.length >= 9) return 10.5;
    return 12.0;
  }
  if (count === 4) {
    if (house === 2 || house === 6 || house === 8 || house === 12) return 9.5;
    if (house === 3 || house === 5 || house === 9 || house === 11) return 9.0;
    return 10.5;
  }
  if (count === 5) {
    return (house === 3 || house === 5 || house === 9 || house === 11) ? 8.5 : 9.0;
  }
  if (count === 6) {
    return (house === 3 || house === 5 || house === 9 || house === 11) ? 8.2 : 8.5;
  }
  return 8.5;
}

/**
 * Computes non-overlapping planet positions & base font size for a 100x100 South Indian sign box.
 */
export function getSouthCellLayout(
  cellX: number,
  cellY: number,
  total: number,
): { coords: Point2D[]; baseFontSize: number } {
  if (total <= 1) {
    return { coords: [{ x: cellX + 50, y: cellY + 56 }], baseFontSize: 14.0 };
  }
  if (total === 2) {
    return {
      coords: [{ x: cellX + 50, y: cellY + 42 }, { x: cellX + 50, y: cellY + 68 }],
      baseFontSize: 14.0,
    };
  }
  if (total === 3) {
    return {
      coords: [{ x: cellX + 50, y: cellY + 36 }, { x: cellX + 50, y: cellY + 56 }, { x: cellX + 50, y: cellY + 76 }],
      baseFontSize: 12.0,
    };
  }
  if (total === 4) {
    return {
      coords: [
        { x: cellX + 26, y: cellY + 44 }, { x: cellX + 26, y: cellY + 70 },
        { x: cellX + 74, y: cellY + 44 }, { x: cellX + 74, y: cellY + 70 },
      ],
      baseFontSize: 8.0,
    };
  }
  if (total === 5) {
    return {
      coords: [
        { x: cellX + 26, y: cellY + 38 }, { x: cellX + 26, y: cellY + 60 }, { x: cellX + 26, y: cellY + 82 },
        { x: cellX + 74, y: cellY + 48 }, { x: cellX + 74, y: cellY + 72 },
      ],
      baseFontSize: 8.0,
    };
  }
  if (total === 6) {
    return {
      coords: [
        { x: cellX + 26, y: cellY + 38 }, { x: cellX + 26, y: cellY + 60 }, { x: cellX + 26, y: cellY + 82 },
        { x: cellX + 74, y: cellY + 38 }, { x: cellX + 74, y: cellY + 60 }, { x: cellX + 74, y: cellY + 82 },
      ],
      baseFontSize: 8.0,
    };
  }
  // 7..9+ planets: 2 columns using compact codes without degrees
  const leftCount = Math.ceil(total / 2);
  const rightCount = total - leftCount;
  const span = 62;
  const coords: Point2D[] = [];
  for (let i = 0; i < leftCount; i++) {
    const yOff = leftCount > 1 ? (i * span) / (leftCount - 1) : span / 2;
    coords.push({ x: cellX + 26, y: cellY + 30 + yOff });
  }
  for (let i = 0; i < rightCount; i++) {
    const yOff = rightCount > 1 ? (i * span) / (rightCount - 1) : span / 2;
    coords.push({ x: cellX + 74, y: cellY + 30 + yOff });
  }
  return { coords, baseFontSize: 8.0 };
}

export function getSouthPlanetFontSize(total: number, baseFontSize: number, text: string): number {
  if (total <= 2 && text.length > 10) return 12.0;
  return baseFontSize;
}

