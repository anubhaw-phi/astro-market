import React from 'react';

interface Props {
  bindusBySign: number[]; // 12 numbers for signs 1 (Aries) .. 12 (Pisces)
  ascRashi: number;       // Lagna sign (1 to 12)
  chartStyle: 'north' | 'south';
  lang: 'en' | 'hi';
  title?: string;
  isSav?: boolean;        // If true, applies >=28 (strong) and <25 (weak) thresholds
  id?: string;
}

const HOUSE_COORDS: Record<number, { cx: number; cy: number; rashiX: number; rashiY: number }> = {
  1:  { cx: 200, cy: 76,  rashiX: 200, rashiY: 132 },
  2:  { cx: 100, cy: 36,  rashiX: 100, rashiY: 72 },
  3:  { cx: 36,  cy: 100, rashiX: 72,  rashiY: 100 },
  4:  { cx: 76,  cy: 200, rashiX: 132, rashiY: 200 },
  5:  { cx: 36,  cy: 300, rashiX: 72,  rashiY: 300 },
  6:  { cx: 100, cy: 364, rashiX: 100, rashiY: 328 },
  7:  { cx: 200, cy: 324, rashiX: 200, rashiY: 268 },
  8:  { cx: 300, cy: 364, rashiX: 300, rashiY: 328 },
  9:  { cx: 364, cy: 300, rashiX: 328, rashiY: 300 },
  10: { cx: 324, cy: 200, rashiX: 268, rashiY: 200 },
  11: { cx: 364, cy: 100, rashiX: 328, rashiY: 100 },
  12: { cx: 300, cy: 36,  rashiX: 300, rashiY: 72 },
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

export const AshtakavargaChart: React.FC<Props> = ({
  bindusBySign,
  ascRashi,
  chartStyle,
  lang,
  isSav = true,
  id = 'ashtakavarga-chart',
}) => {
  // Renders threshold marker using text / shape (no extra colours)
  const getThresholdMarker = (bindus: number) => {
    if (!isSav) {
      if (bindus >= 5) return ' ▲';
      if (bindus <= 3) return ' ▼';
      return '';
    }
    if (bindus >= 28) return ' ★';  // Strong
    if (bindus < 25) return ' ▾';   // Weak
    return '';
  };

  if (chartStyle === 'south') {
    return (
      <div
        id={id}
        style={{
          width: '100%',
          maxWidth: '100%',
          aspectRatio: '1 / 1',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxSizing: 'border-box',
        }}
      >
        <svg viewBox="0 0 400 400" width="100%" height="100%" style={{ display: 'block' }}>
          <rect x="2" y="2" width="396" height="396" fill="none" stroke="var(--chart-line)" strokeWidth="1.25" />
          <line x1="100" y1="2" x2="100" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
          <line x1="200" y1="2" x2="200" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
          <line x1="300" y1="2" x2="300" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
          <line x1="2" y1="100" x2="398" y2="100" stroke="var(--chart-line)" strokeWidth="1" />
          <line x1="2" y1="200" x2="398" y2="200" stroke="var(--chart-line)" strokeWidth="1" />
          <line x1="2" y1="300" x2="398" y2="300" stroke="var(--chart-line)" strokeWidth="1" />
          <rect x="100" y="100" width="200" height="200" fill="var(--surface-2)" />
          <text x="200" y="200" fill="var(--text-muted)" fontSize="13" fontWeight="600" textAnchor="middle" dominantBaseline="middle">
            {isSav ? (lang === 'hi' ? 'सर्वाष्टकवर्ग' : 'SARVASHTAKAVARGA') : (lang === 'hi' ? 'भिन्नाष्टकवर्ग' : 'BHINNASHTAKAVARGA')}
          </text>

          {Object.entries(SOUTH_SIGN_POSITIONS).map(([signStr, pos]) => {
            const s = Number(signStr);
            const bindus = bindusBySign[s - 1] ?? 0;
            const marker = getThresholdMarker(bindus);
            const isLagna = s === ascRashi;
            const x = pos.c * 100 + 50;
            const y = pos.r * 100 + 50;

            return (
              <g key={s}>
                {isLagna && (
                  <text x={pos.c * 100 + 8} y={pos.r * 100 + 16} fill="var(--chart-accent)" fontSize="10" fontWeight="700">
                    {lang === 'hi' ? 'लग्न' : 'ASC'}
                  </text>
                )}
                <text x={pos.c * 100 + 92} y={pos.r * 100 + 16} fill="var(--text-muted)" fontSize="11" fontWeight="600" textAnchor="end">
                  {s}
                </text>
                <text x={x} y={y} fill="var(--chart-text)" fontSize="17" fontWeight="700" textAnchor="middle" dominantBaseline="middle">
                  {bindus}{marker}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    );
  }

  // North Indian Chart
  return (
    <div
      id={id}
      style={{
        width: '100%',
        maxWidth: '100%',
        aspectRatio: '1 / 1',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        boxSizing: 'border-box',
      }}
    >
      <svg viewBox="0 0 400 400" width="100%" height="100%" style={{ display: 'block' }}>
        <rect x="2" y="2" width="396" height="396" fill="none" stroke="var(--chart-line)" strokeWidth="1.25" />
        <line x1="2" y1="2" x2="398" y2="398" stroke="var(--chart-line)" strokeWidth="1" />
        <line x1="2" y1="398" x2="398" y2="2" stroke="var(--chart-line)" strokeWidth="1" />
        <polygon points="200,2 398,200 200,398 2,200" fill="none" stroke="var(--chart-line)" strokeWidth="1" />

        {Object.entries(HOUSE_COORDS).map(([houseStr, coords]) => {
          const houseNum = Number(houseStr);
          const signForHouse = ((ascRashi - 1 + (houseNum - 1)) % 12) + 1;
          const bindus = bindusBySign[signForHouse - 1] ?? 0;
          const marker = getThresholdMarker(bindus);

          return (
            <g key={houseNum}>
              {/* Bold House / Sign Number */}
              <text
                x={coords.rashiX}
                y={coords.rashiY}
                fill="var(--text-muted)"
                fontSize="11.5"
                fontWeight="700"
                textAnchor="middle"
                dominantBaseline="middle"
              >
                {signForHouse}
              </text>

              {/* Ascendant Marker for House 1 */}
              {houseNum === 1 && (
                <text x={coords.cx} y={coords.cy - 24} fill="var(--chart-accent)" fontSize="10" fontWeight="700" textAnchor="middle">
                  {lang === 'hi' ? 'लग्न' : 'ASC'}
                </text>
              )}

              {/* Bindus Display with Threshold text/shape marker */}
              <text
                x={coords.cx}
                y={coords.cy + 2}
                fill="var(--chart-text)"
                fontSize="15.5"
                fontWeight="700"
                textAnchor="middle"
                dominantBaseline="middle"
              >
                {bindus}{marker}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
};
