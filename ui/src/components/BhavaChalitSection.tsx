import React, { useState, useEffect, useMemo } from 'react';
import { ArrowRight } from 'lucide-react';
import type { AstroState } from '../types/astro';
import { API_BASE } from '../services/api';
import { NorthIndianChart } from './NorthIndianChart';
import { SouthIndianChart } from './SouthIndianChart';
import { getPlanetChartAbbr } from '../utils/chartLayout';

interface BhavaChalitSectionProps {
  kundali: any;
  baseState?: AstroState | null;
  chartStyle?: 'north' | 'south';
  lang?: 'en' | 'hi';
  showDegrees?: boolean;
  rahuKetuExaltation?: string;
}

const SYSTEM_LABELS: Record<'sripati' | 'equal' | 'placidus', { en: string; hi: string }> = {
  sripati: { en: 'Sripati', hi: 'श्रीपति' },
  equal: { en: 'Equal', hi: 'समान' },
  placidus: { en: 'Placidus', hi: 'केपी' },
};

export const BhavaChalitSection: React.FC<BhavaChalitSectionProps> = ({
  kundali,
  baseState,
  chartStyle = 'north',
  lang = 'en',
  showDegrees = true,
  rahuKetuExaltation = 'none',
}) => {
  const [houseSystem, setHouseSystem] = useState<'sripati' | 'equal' | 'placidus'>('sripati');
  const [chalitData, setChalitData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!kundali) return;
    let isMounted = true;
    setIsLoading(true);
    setError(null);

    fetch(`${API_BASE}/kundalis/${kundali.id}/chalit?house_system=${houseSystem}`)
      .then(async (res) => {
        if (!res.ok) {
          const errJson = await res.json().catch(() => null);
          throw new Error(errJson?.detail || `Server error (${res.status}): Failed to load Bhava Chalit`);
        }
        return res.json();
      })
      .then((data) => {
        if (isMounted) {
          setChalitData(data);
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
  }, [kundali?.id, kundali?.local_datetime, kundali?.lat, kundali?.lon, houseSystem]);

  const { plottedChalitState, houseSigns, shiftedSet, shiftedItems } = useMemo(() => {
    if (!chalitData || !baseState) {
      return { plottedChalitState: null, houseSigns: undefined, shiftedSet: new Set<string>(), shiftedItems: [] as any[] };
    }

    const houseSignMap: Record<number, number> = {};
    (chalitData.houses || []).forEach((h: any) => {
      houseSignMap[h.house] = h.sign_at_madhya;
    });

    const shifted = new Set<string>();
    const shiftedList: any[] = [];
    const chalitGrahas: Record<string, any> = {};

    (chalitData.shifted_planets || []).forEach((sp: any) => {
      const key = sp.planet.toLowerCase();
      const natalG = baseState.grahas[key];
      if (!natalG) return;
      if (sp.shifted) {
        shifted.add(key);
        shiftedList.push(sp);
      }
      const targetHouse = sp.chalit_house;
      const targetSign = houseSignMap[targetHouse] ?? natalG.rashi;
      chalitGrahas[key] = {
        ...natalG,
        house: targetHouse,
        rashi: targetSign,
      };
    });

    // Preserve any graha missing from shifted_planets gracefully
    Object.entries(baseState.grahas).forEach(([k, g]) => {
      if (!chalitGrahas[k]) {
        chalitGrahas[k] = g;
      }
    });

    const ascSign = houseSignMap[1] ?? baseState.ascendant_rashi;
    const h1CuspDeg = chalitData.houses?.[0]?.madhya_deg;
    const stateOut: AstroState = {
      ...baseState,
      ascendant_rashi: ascSign,
      ascendant_degree: typeof h1CuspDeg === 'number' ? h1CuspDeg % 30 : baseState.ascendant_degree,
      grahas: chalitGrahas,
    };

    return {
      plottedChalitState: stateOut,
      houseSigns: houseSignMap,
      shiftedSet: shifted,
      shiftedItems: shiftedList,
    };
  }, [chalitData, baseState]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: '100%', gap: '8px' }}>
      {/* House System Selector Row */}
      <div
        style={{
          width: '100%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '6px',
          flexWrap: 'wrap',
        }}
      >
        <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'चलित पद्धति' : 'Chalit House System'}>
          {(['sripati', 'equal', 'placidus'] as const).map((sys) => (
            <button
              key={sys}
              type="button"
              className="segmented-btn"
              aria-pressed={houseSystem === sys}
              onClick={() => setHouseSystem(sys)}
              style={{ fontSize: '10.5px', padding: '2px 7px' }}
            >
              {lang === 'hi' ? SYSTEM_LABELS[sys].hi : SYSTEM_LABELS[sys].en}
            </button>
          ))}
        </div>

        <span style={{ fontSize: '10.5px', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
          {shiftedItems.length === 0
            ? (lang === 'hi' ? '० परिवर्तित' : '0 shifted')
            : (lang === 'hi' ? `${shiftedItems.length} परिवर्तित*` : `${shiftedItems.length} shifted*`)}
        </span>
      </div>

      {/* Chalit Wheel Display */}
      {isLoading ? (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '260px', color: 'var(--text-muted)', fontSize: '12px' }}>
          {lang === 'hi' ? 'चलित गणना हो रही है...' : 'Calculating Chalit wheel...'}
        </div>
      ) : error ? (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '260px', color: 'var(--danger)', fontSize: '11.5px', textAlign: 'center' }}>
          {error}
        </div>
      ) : plottedChalitState ? (
        <div style={{ width: '100%', maxWidth: '310px', aspectRatio: '1 / 1' }}>
          {chartStyle === 'north' ? (
            <NorthIndianChart
              id="dashboard-chalit-chart"
              state={plottedChalitState}
              lang={lang}
              showDegrees={showDegrees}
              rahuKetuExaltation={rahuKetuExaltation}
              houseSigns={houseSigns}
              highlightedPlanets={shiftedSet}
              compact
            />
          ) : (
            <SouthIndianChart
              id="dashboard-chalit-chart"
              state={plottedChalitState}
              lang={lang}
              showDegrees={showDegrees}
              rahuKetuExaltation={rahuKetuExaltation}
              highlightedPlanets={shiftedSet}
              centerLabel={`CHALIT (${SYSTEM_LABELS[houseSystem].en.toUpperCase()})`}
              compact
            />
          )}
        </div>
      ) : (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '260px', color: 'var(--text-muted)', fontSize: '12px' }}>
          {lang === 'hi' ? 'चलित डेटा उपलब्ध नहीं' : 'No Chalit data available'}
        </div>
      )}

      {/* Compact Shifted Graha Badges (instead of heavy 12-row table) */}
      {chalitData && (
        <div
          style={{
            width: '100%',
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            gap: '4px',
            fontSize: '10.5px',
          }}
        >
          {shiftedItems.length === 0 ? (
            <span style={{ color: 'var(--text-muted)' }}>
              {lang === 'hi'
                ? 'सभी ग्रह जन्म राशि भाव में स्थिर हैं।'
                : `All grahas match whole-sign houses (${SYSTEM_LABELS[houseSystem].en}).`}
            </span>
          ) : (
            shiftedItems.map((sp) => (
              <span
                key={sp.planet}
                className="badge"
                style={{
                  background: 'var(--accent-subtle)',
                  borderColor: 'var(--accent)',
                  color: 'var(--accent)',
                  gap: '3px',
                  padding: '2px 6px',
                  fontSize: '10.5px',
                }}
              >
                <span>{getPlanetChartAbbr(sp.planet, lang)}</span>
                <span>H{sp.whole_sign_house}</span>
                <ArrowRight size={10} />
                <span>H{sp.chalit_house}</span>
              </span>
            ))
          )}
        </div>
      )}
    </div>
  );
};
