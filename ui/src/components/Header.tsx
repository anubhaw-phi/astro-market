import React from 'react';
import {
  Sun,
  Moon,
  Languages,
  PanelLeft,
  Globe,
  Compass,
  Calendar,
  TrendingUp,
  Orbit,
  User,
} from 'lucide-react';
import { getBrowserTimezone, getSupportedTimezones, getTimezoneOffsetAndAbbr } from '../utils/timezone';

export type TopPageKey = 'astrology' | 'panchang' | 'mundane' | 'market';

interface KundaliSummary {
  id: string;
  name: string;
}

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
  activeChartId?: string | null;
  kundalis?: KundaliSummary[];
  onSelectKundaliId?: (id: string) => void;
  isSidebarCollapsed?: boolean;
  onToggleSidebar?: () => void;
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
  activeChartId,
  kundalis = [],
  onSelectKundaliId,
  isSidebarCollapsed,
  onToggleSidebar,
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
      {/* Left: Sidebar Toggle + Brand + Active Profile Switcher */}
      <div className="app-header-left">
        {onToggleSidebar && topPage === 'astrology' && (
          <button
            type="button"
            onClick={onToggleSidebar}
            className="icon-btn"
            id="btn-toggle-sidebar"
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '5px',
              color: isSidebarCollapsed ? 'var(--accent)' : 'var(--text-muted)',
            }}
            title={
              isSidebarCollapsed
                ? lang === 'hi'
                  ? 'साइडबार खोलें'
                  : 'Expand Sidebar'
                : lang === 'hi'
                  ? 'साइडबार समेटें'
                  : 'Collapse Sidebar'
            }
          >
            <PanelLeft size={16} />
          </button>
        )}

        <span className="brand-mark">ASTRO-MARKET</span>

        {topPage === 'astrology' && kundalis.length > 0 && activeChartId && (
          <div
            className="active-profile-pill"
            id="header-active-profile-pill"
            title={lang === 'hi' ? 'चयनित कुण्डली' : 'Active Kundali'}
          >
            <User size={12} style={{ color: 'var(--accent)', flexShrink: 0 }} />
            {onSelectKundaliId ? (
              <select
                id="header-profile-switcher"
                aria-label={lang === 'hi' ? 'सक्रिय कुण्डली चुनें' : 'Select Active Kundali'}
                value={activeChartId}
                onChange={(e) => onSelectKundaliId(e.target.value)}
              >
                {kundalis.map((k) => (
                  <option key={k.id} value={k.id}>
                    {k.name}
                  </option>
                ))}
              </select>
            ) : (
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {kundalis.find((k) => k.id === activeChartId)?.name || ''}
              </span>
            )}
          </div>
        )}
      </div>

      {/* Center: Global Top-Level Workspace Navigation */}
      <nav className="top-nav" aria-label={lang === 'hi' ? 'मुख्य नेविगेशन' : 'Primary'}>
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
              maxWidth: '170px',
            }}
            title={`Active Display Timezone: ${effectiveTimezone} (${fullZoneStr})`}
          >
            <option value="browser">Browser ({browserTz})</option>
            {birthTz && <option value="birth">Birth place ({birthTz})</option>}
            <optgroup label="IANA Timezones">
              {timezones.map((tz) => (
                <option key={tz} value={tz}>
                  {tz}
                </option>
              ))}
            </optgroup>
          </select>
          <span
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
