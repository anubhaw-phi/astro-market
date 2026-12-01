import React from 'react';
import type { ReferenceChartItem } from '../types/astro';

interface Props {
  formData: {
    datetime_str: string;
    latitude: number;
    longitude: number;
    timezone: string;
    ayanamsa_id: string;
    node_calc: string;
    pre_1906_setting?: string;
    d4_school?: string;
    d7_school?: string;
  };
  setFormData: React.Dispatch<React.SetStateAction<any>>;
  referenceCharts: ReferenceChartItem[];
  onSubmit: (e: React.FormEvent) => void;
  onDownloadMarkdown: () => void;
  loading: boolean;
  t: (key: string) => any;
  lang?: 'en' | 'hi';
}

const CITY_PRESETS = [
  { name: 'Mumbai', lat: 18.9220, lon: 72.8347, tz: 'Asia/Kolkata' },
  { name: 'New Delhi', lat: 28.6139, lon: 77.2090, tz: 'Asia/Kolkata' },
  { name: 'Bengaluru', lat: 12.9716, lon: 77.5946, tz: 'Asia/Kolkata' },
  { name: 'New York', lat: 40.7128, lon: -74.0060, tz: 'America/New_York' },
  { name: 'London', lat: 51.5074, lon: -0.1278, tz: 'Europe/London' },
];

export const ChartForm: React.FC<Props> = ({
  formData,
  setFormData,
  referenceCharts,
  onSubmit,
  onDownloadMarkdown,
  loading,
  t,
  lang = 'en',
}) => {
  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData((prev: any) => ({
      ...prev,
      [name]: name === 'latitude' || name === 'longitude' ? parseFloat(value) || 0 : value,
    }));
  };

  const loadReference = (rc: ReferenceChartItem) => {
    setFormData((prev: any) => ({
      ...prev,
      datetime_str: rc.chart.datetime_local_doc.replace(' IST', '').replace(' Bombay Time', ''),
      latitude: rc.chart.latitude,
      longitude: rc.chart.longitude,
      timezone: rc.chart.timezone_doc.includes('Bombay') ? 'bombay' : rc.chart.timezone_doc,
    }));
  };

  const loadCity = (city: typeof CITY_PRESETS[0]) => {
    setFormData((prev: any) => ({
      ...prev,
      latitude: city.lat,
      longitude: city.lon,
      timezone: city.tz,
    }));
  };

  return (
    <div className="glass-panel" id="chart-form-panel">
      <h3 style={{ marginBottom: '1rem', fontSize: '1.1rem', fontWeight: 600 }}>
        {t('chart_calculator')}
      </h3>

      {/* Preset Chips */}
      <div className="preset-list">
        {referenceCharts.map((rc) => (
          <button
            key={rc.chart.id}
            type="button"
            className="preset-chip"
            onClick={() => loadReference(rc)}
            title={rc.chart.source}
          >
            ★ {rc.chart.name.split('(')[0].trim()}
          </button>
        ))}
        {CITY_PRESETS.map((c) => (
          <button
            key={c.name}
            type="button"
            className="preset-chip"
            onClick={() => loadCity(c)}
          >
            📍 {c.name}
          </button>
        ))}
      </div>

      <form onSubmit={onSubmit}>
        <div className="form-group">
          <label>{t('date_time')}</label>
          <input
            type="text"
            name="datetime_str"
            className="form-input"
            value={formData.datetime_str}
            onChange={handleChange}
            placeholder="YYYY-MM-DD HH:MM:SS"
            required
          />
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
          <div className="form-group">
            <label>{t('latitude')}</label>
            <input
              type="number"
              step="0.0001"
              name="latitude"
              className="form-input"
              value={formData.latitude}
              onChange={handleChange}
              required
            />
          </div>
          <div className="form-group">
            <label>{t('longitude')}</label>
            <input
              type="number"
              step="0.0001"
              name="longitude"
              className="form-input"
              value={formData.longitude}
              onChange={handleChange}
              required
            />
          </div>
        </div>

        <div className="form-group">
          <label>{t('timezone')}</label>
          <input
            type="text"
            name="timezone"
            className="form-input"
            value={formData.timezone}
            onChange={handleChange}
            placeholder="Asia/Kolkata, UTC, bombay"
            required
          />
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
          <div className="form-group">
            <label>{t('ayanamsa')}</label>
            <select
              name="ayanamsa_id"
              className="form-select"
              value={formData.ayanamsa_id}
              onChange={handleChange}
            >
              <option value="lahiri_chitra_paksha">Lahiri (Chitra Paksha)</option>
              <option value="raman">B.V. Raman</option>
              <option value="krishnamurti">Krishnamurti (KP)</option>
              <option value="fagan_bradley">Fagan-Bradley</option>
            </select>
          </div>

          <div className="form-group">
            <label>{t('node_calc')}</label>
            <select
              name="node_calc"
              className="form-select"
              value={formData.node_calc}
              onChange={handleChange}
            >
              <option value="true_node">{t('true_node')}</option>
              <option value="mean_node">{t('mean_node')}</option>
            </select>
          </div>

          <div className="form-group" style={{ gridColumn: 'span 2' }}>
            <label>{lang === 'hi' ? '१९०६ से पूर्व समय पद्धति' : 'Pre-1906 India Setting'}</label>
            <select
              name="pre_1906_setting"
              className="form-select"
              value={formData.pre_1906_setting || 'local_mean_time'}
              onChange={handleChange}
            >
              <option value="local_mean_time">
                {lang === 'hi' ? 'स्थानीय सौर समय (LMT = lon × 4 मिनट/°) [डिफ़ॉल्ट]' : 'Local Mean Time (LMT = lon × 4 min/°) [Default]'}
              </option>
              <option value="railway_time">
                {lang === 'hi' ? 'मद्रास रेलवे समय (+05:21:00)' : 'Madras Railway Time (+05:21:00)'}
              </option>
            </select>
          </div>

          <div className="form-group">
            <label>{lang === 'hi' ? 'चतुर्थांश (D4) पद्धति' : 'D4 School (Chaturthamsha)'}</label>
            <select
              name="d4_school"
              className="form-select"
              value={formData.d4_school || 'parashari_kendra'}
              onChange={handleChange}
            >
              <option value="parashari_kendra">
                {lang === 'hi' ? 'पाराशरी केंद्र (डिफ़ॉल्ट - BPHS)' : 'Parashari Kendra (Default - BPHS)'}
              </option>
              <option value="parivritti_cyclic">
                {lang === 'hi' ? 'परिवृत्ति चक्रीय' : 'Parivritti Cyclic'}
              </option>
              <option value="astrosage">
                {lang === 'hi' ? 'एस्ट्रोसेज (स्वतंत्र राहु-केतु)' : 'AstroSage (Independent Nodes)'}
              </option>
            </select>
          </div>

          <div className="form-group">
            <label>{lang === 'hi' ? 'सप्तमांश (D7) पद्धति' : 'D7 School (Saptamamsha)'}</label>
            <select
              name="d7_school"
              className="form-select"
              value={formData.d7_school || 'parashari_standard'}
              onChange={handleChange}
            >
              <option value="parashari_standard">
                {lang === 'hi' ? 'पाराशरी मानक (डिफ़ॉल्ट)' : 'Parashari Standard (Default)'}
              </option>
              <option value="astrosage">
                {lang === 'hi' ? 'एस्ट्रोसेज (सम से ८वां)' : 'AstroSage (8th from Even)'}
              </option>
            </select>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginTop: '1.25rem' }}>
          <button type="submit" className="btn-primary" disabled={loading} id="calculate-chart-btn">
            {loading ? (lang === 'hi' ? 'गणना हो रही है...' : 'Calculating...') : `✦ ${t('calculate_btn')}`}
          </button>

          <button
            type="button"
            className="btn-secondary"
            onClick={onDownloadMarkdown}
            id="download-markdown-btn"
            style={{ justifyContent: 'center' }}
          >
            ⬇ {t('download_markdown')} (.md)
          </button>
        </div>
      </form>
    </div>
  );
};
