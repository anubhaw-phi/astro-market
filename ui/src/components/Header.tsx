import React from 'react';
import {
  Sun,
  Moon,
  Languages,
  PanelLeftOpen,
  Globe,
  Compass,
  Calendar,
  TrendingUp,
  Orbit,
} from 'lucide-react';
import { getBrowserTimezone, getSupportedTimezones, getTimezoneOffsetAndAbbr } from '../utils/timezone';

export type TopPageKey = 'astrology' | 'panchang' | 'mundane' | 'market';

interface Props {
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
  lang: 'en' | 'hi';
  onToggleLang: () => void;
  topPage: TopPageKey;
  onChangeTopPage: (page: TopPageKey) => void;
  timezoneSelection: string;
  onChangeTimezoneSelection: (tz: string) => void;
  effectiveTimezone: string;
  birthTz?: string;
  onOpenMobileDrawer?: () => void;
}

export const Header: React.FC<Props> = ({
  theme,
  onToggleTheme,
  lang,
  onToggleLang,
  topPage,
  onChangeTopPage,
  timezoneSelection,
  onChangeTimezoneSelection,
  effectiveTimezone,
  birthTz,
  onOpenMobileDrawer,
}) => {
  const browserTz = getBrowserTimezone();
  const timezones = getSupportedTimezones();
  const { fullZoneStr } = getTimezoneOffsetAndAbbr(new Date(), effectiveTimezone);

  const navItems: Array<{
    key: TopPageKey;
    id: string;
    labelEn: string;
    labelHi: string;
    Icon: React.FC<{ size?: number }>;
  }> = [
    { key: 'astrology', id: 'nav-btn-astrology', labelEn: 'Astrology', labelHi: 'ज्योतिष', Icon: Compass },
    { key: 'panchang', id: 'nav-btn-panchang', labelEn: 'Panchang', labelHi: 'पञ्चाङ्ग', Icon: Calendar },
    { key: 'mundane', id: 'nav-btn-mundane', labelEn: 'Mundane', labelHi: 'मेदनीय', Icon: Orbit },
    { key: 'market', id: 'nav-btn-market', labelEn: 'Market', labelHi: 'बाज़ार', Icon: TrendingUp },
  ];

  return (
    <header id="workbench-header" className="app-header">
      {/* Left: Mobile Drawer Trigger + Brand */}
      <div className="app-header-left" style={{ minWidth: 0 }}>
        {onOpenMobileDrawer && topPage === 'astrology' && (
          <button
            type="button"
            onClick={onOpenMobileDrawer}
            className="icon-btn mobile-only touch-target"
            id="btn-mobile-drawer"
            aria-label={lang === 'hi' ? 'कुण्डली सूची खोलें' : 'Open Kundali Profiles'}
            style={{
              alignItems: 'center',
              justifyContent: 'center',
              padding: '6px',
            }}
          >
            <PanelLeftOpen size={18} />
          </button>
        )}

        <span className="brand-mark desktop-only">ASTRO-MARKET</span>

        {/* Mobile Compact Domain Switcher */}
        <select
          aria-label={lang === 'hi' ? 'मुख्य अनुभाग' : 'Primary Section'}
          className="mobile-only"
          value={topPage}
          onChange={(e) => onChangeTopPage(e.target.value as TopPageKey)}
          style={{
            height: '30px',
            fontSize: '11.5px',
            fontWeight: 700,
            padding: '0 6px',
            maxWidth: '94px',
            borderRadius: 'var(--radius)',
            border: '1px solid var(--border)',
            background: 'var(--surface-2)',
            color: 'var(--text)',
          }}
        >
          {navItems.map(({ key, labelEn, labelHi }) => (
            <option key={key} value={key}>
              {lang === 'hi' ? labelHi : labelEn}
            </option>
          ))}
        </select>
      </div>

      {/* Center: Global Top-Level Workspace Navigation (Desktop) */}
      <nav className="top-nav desktop-only" aria-label={lang === 'hi' ? 'मुख्य नेविगेशन' : 'Primary'}>
        {navItems.map(({ key, id, labelEn, labelHi, Icon }) => {
          const isCurrent = topPage === key;
          return (
            <button
              key={key}
              type="button"
              id={id}
              className="top-nav-btn"
              aria-current={isCurrent ? 'page' : undefined}
              onClick={() => onChangeTopPage(key)}
            >
              <Icon size={14} />
              <span>{lang === 'hi' ? labelHi : labelEn}</span>
            </button>
          );
        })}
      </nav>

      {/* Right: Global Timezone, Language, Theme */}
      <div className="app-header-utils">
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          <Globe size={13} color="var(--text-muted)" />
          <select
            id="global-timezone-selector"
            aria-label={lang === 'hi' ? 'समय क्षेत्र' : 'Display Timezone'}
            value={timezoneSelection}
            onChange={(e) => onChangeTimezoneSelection(e.target.value)}
            style={{
              padding: '3px 6px',
              fontSize: '11px',
              fontWeight: 600,
              background: 'var(--surface-2)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              color: 'var(--text)',
              cursor: 'pointer',
              maxWidth: '88px',
              textOverflow: 'ellipsis',
            }}
            title={`Active Display Timezone: ${effectiveTimezone} (${fullZoneStr})`}
          >
            <option value="browser">{browserTz.split('/').pop()?.replace(/_/g, ' ') || 'Local'}</option>
            {birthTz && <option value="birth">{birthTz.split('/').pop()?.replace(/_/g, ' ')}</option>}
            <optgroup label="IANA Timezones">
              {timezones.map((tz) => (
                <option key={tz} value={tz}>
                  {tz}
                </option>
              ))}
            </optgroup>
          </select>
          <span
            className="desktop-only"
            style={{
              fontSize: '10px',
              fontFamily: 'var(--font-mono)',
              color: 'var(--text-muted)',
              whiteSpace: 'nowrap',
            }}
          >
            {fullZoneStr}
          </span>
        </div>

        <button
          type="button"
          onClick={onToggleLang}
          className="icon-btn"
          id="btn-toggle-lang"
          style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', padding: '4px 6px' }}
          title={lang === 'hi' ? 'Switch to English' : 'हिंदी में बदलें'}
        >
          <Languages size={13} />
          <span style={{ fontWeight: 600 }}>{lang === 'hi' ? 'EN' : 'HI'}</span>
        </button>

        <button
          type="button"
          onClick={onToggleTheme}
          className="icon-btn"
          id="btn-toggle-theme"
          style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', padding: '4px 6px' }}
          title={theme === 'light' ? 'Switch to Dark Theme' : 'Switch to Light Theme'}
        >
          {theme === 'light' ? <Moon size={13} /> : <Sun size={13} />}
        </button>
      </div>
    </header>
  );
};
