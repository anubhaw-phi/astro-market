import React from 'react';
import type { PanchangaState } from '../types/astro';

interface Props {
  panchanga: PanchangaState;
  t: (key: string) => any;
  lang: 'en' | 'hi';
}

export const PanchangCard: React.FC<Props> = ({ panchanga, t, lang }) => {
  return (
    <div className="glass-panel" id="panchang-section">
      <h3 style={{ marginBottom: '1rem', fontSize: '1.1rem', fontWeight: 600 }}>
        {t('panchang_title')}
      </h3>
      <div className="panchang-grid">
        {/* Tithi */}
        <div className="panchang-card">
          <div className="label">{t('tithi')}</div>
          <div className="value">
            {panchanga.tithi_name.replace(/_/g, ' ').toUpperCase()}
          </div>
          <div className="sub">
            {panchanga.tithi_paksha.toUpperCase()} PAKSHA • {panchanga.tithi_idx} / 30
          </div>
          <div style={{ marginTop: '0.5rem', background: 'var(--surface-2)', border: '1px solid var(--border)', height: '4px', borderRadius: 'var(--radius-sm)', overflow: 'hidden' }}>
            <div
              style={{
                width: `${panchanga.tithi_fraction * 100}%`,
                background: 'var(--accent)',
                height: '100%',
              }}
            />
          </div>
        </div>

        {/* Vara */}
        <div className="panchang-card">
          <div className="label">{t('vara')}</div>
          <div className="value">
            {panchanga.vara_name.toUpperCase()}
          </div>
          <div className="sub">
            {lang === 'hi' ? 'दिन क्रमांक' : 'Day index'}: {panchanga.vara_idx}
          </div>
        </div>

        {/* Yoga */}
        <div className="panchang-card">
          <div className="label">{t('yoga')}</div>
          <div className="value">
            {panchanga.yoga_name.toUpperCase()}
          </div>
          <div className="sub">
            {lang === 'hi' ? 'योग क्रमांक' : 'Yoga index'}: {panchanga.yoga_idx} / 27
          </div>
        </div>

        {/* Karana */}
        <div className="panchang-card">
          <div className="label">{t('karana')}</div>
          <div className="value">
            {panchanga.karana_name.toUpperCase()}
          </div>
          <div className="sub">
            {lang === 'hi' ? 'करण क्रमांक' : 'Half-tithi'}: {panchanga.karana_idx} / 60
          </div>
        </div>
      </div>
    </div>
  );
};
