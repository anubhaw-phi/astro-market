import React, { useState, useEffect } from 'react';
import type { AstroEventItem } from '../types/astro';
import { fetchEvents } from '../services/api';
import { formatDateDDMMYYYY } from '../utils/timezone';

interface Props {
  currentDate: string;
  t: (key: string) => any;
  lang: 'en' | 'hi';
}

export const TransitTimeline: React.FC<Props> = ({ currentDate, t, lang }) => {
  const [events, setEvents] = useState<AstroEventItem[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const year = new Date(currentDate).getFullYear() || 2024;
        const start = `${year}-01-01`;
        const end = `${year}-12-31`;
        const list = await fetchEvents(start, end);
        setEvents(list.slice(0, 15)); // top 15 events of current year
      } catch (err) {
        console.error('Failed to load events', err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [currentDate]);

  return (
    <div className="glass-panel" id="transits-section">
      <h3 style={{ marginBottom: '1rem', fontSize: '1.1rem', fontWeight: 600 }}>
        {t('transits_title')} ({new Date(currentDate).getFullYear() || 2024})
      </h3>

      {loading ? (
        <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>Loading events...</div>
      ) : events.length === 0 ? (
        <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>No pre-computed events in this window.</div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
          {events.map((e) => {
            const planetName = t('planets')[e.body_primary] || e.body_primary.toUpperCase();
            const d = new Date(e.datetime_utc);
            const dateStr = isNaN(d.getTime())
              ? formatDateDDMMYYYY(e.datetime_utc)
              : `${formatDateDDMMYYYY(d.toISOString())} ${d.toISOString().slice(11, 16)}`;

            return (
              <div
                key={e.event_id}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '0.55rem 0.85rem',
                  background: 'var(--surface)',
                  borderRadius: 'var(--radius)',
                  border: '1px solid var(--border)',
                  fontSize: '0.85rem',
                }}
              >
                <div>
                  <strong style={{ color: 'var(--accent)', marginRight: '0.5rem' }}>{planetName}</strong>
                  <span style={{ color: 'var(--text)' }}>
                    {e.event_type.replace(/_/g, ' ').toUpperCase()}
                  </span>
                  {e.value_to && (
                    <span style={{ color: 'var(--text-muted)', marginLeft: '0.4rem' }}>
                      → {e.value_to}
                    </span>
                  )}
                  {e.is_india_visible && (
                    <span
                      style={{
                        marginLeft: '0.5rem',
                        fontSize: '0.7rem',
                        background: 'var(--surface-2)',
                        color: 'var(--text)',
                        border: '1px solid var(--border)',
                        padding: '0.1rem 0.35rem',
                        borderRadius: 'var(--radius-sm)',
                      }}
                    >
                      {lang === 'hi' ? 'भारत में दृश्य' : 'India Visible'}
                    </span>
                  )}
                </div>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem', fontFamily: 'monospace' }}>
                  {dateStr}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
