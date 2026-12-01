import React from 'react';
import type { RunningDasha } from '../types/astro';
import { formatDateDDMMYYYY } from '../utils/timezone';

interface Props {
  runningDasha: RunningDasha;
  t: (key: string) => any;
  lang: 'en' | 'hi';
}

export const DashaTree: React.FC<Props> = ({ runningDasha, t, lang }) => {
  const getLordName = (lord: string) => {
    return t('planets')[lord] || lord.toUpperCase();
  };

  const formatDate = (isoStr: string) => formatDateDDMMYYYY(isoStr);

  return (
    <div className="glass-panel" id="dasha-section">
      <h3 style={{ marginBottom: '1rem', fontSize: '1.1rem', fontWeight: 600 }}>
        {t('dasha_title')}
      </h3>

      <div className="running-dasha-pill">
        <div>
          <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginRight: '0.5rem' }}>
            {t('running_periods')}:
          </span>
          <strong style={{ color: 'var(--accent)', fontSize: '0.95rem' }}>
            {getLordName(runningDasha.mahadasha_lord)} / {getLordName(runningDasha.antardasha_lord)} / {getLordName(runningDasha.pratyantardasha_lord)}
          </strong>
        </div>
        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          {runningDasha.year_length_days.toFixed(2)} {lang === 'hi' ? 'दिन/वर्ष' : 'days/yr'}
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.75rem' }}>
        {/* Mahadasha */}
        <div className="dasha-box">
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            1. {t('mahadasha')}
          </div>
          <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text)', marginTop: '0.2rem' }}>
            {getLordName(runningDasha.mahadasha_lord)}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
            {formatDate(runningDasha.mahadasha_start)} → {formatDate(runningDasha.mahadasha_end)}
          </div>
        </div>

        {/* Antardasha */}
        <div className="dasha-box">
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            2. {t('antardasha')}
          </div>
          <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text)', marginTop: '0.2rem' }}>
            {getLordName(runningDasha.antardasha_lord)}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
            {formatDate(runningDasha.antardasha_start)} → {formatDate(runningDasha.antardasha_end)}
          </div>
        </div>

        {/* Pratyantardasha */}
        <div className="dasha-box">
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            3. {t('pratyantardasha')}
          </div>
          <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text)', marginTop: '0.2rem' }}>
            {getLordName(runningDasha.pratyantardasha_lord)}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
            {formatDate(runningDasha.pratyantardasha_start)} → {formatDate(runningDasha.pratyantardasha_end)}
          </div>
        </div>
      </div>
    </div>
  );
};
