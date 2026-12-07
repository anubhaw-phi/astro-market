import { useState, useEffect } from 'react';
import type { ChartResponse } from './types/astro';
import {
  fetchChart,
  fetchKundalis,
  fetchDefaultKundali,
  setDefaultKundali,
  duplicateKundali,
  deleteKundali,
} from './services/api';
import { Header, type TopPageKey } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { DashaWorkbench } from './components/DashaWorkbench';
import { AshtakavargaWorkbench } from './components/AshtakavargaWorkbench';
import { ExportTab } from './components/ExportTab';
import { PanchangPage } from './components/PanchangPage';
import { MarketPage } from './components/MarketPage';
import { SarvatobhadraChakra } from './components/SarvatobhadraChakra';
import { KotaChakraView } from './components/KotaChakraView';
import { MundaneTab } from './components/MundaneTab';
import { StrengthTab } from './components/StrengthTab';
import { YogasTab } from './components/YogasTab';
import { VarshaphalTab } from './components/VarshaphalTab';
import { ScrollableTabBar } from './components/ScrollableTabBar';
import { CompareTab } from './components/CompareTab';
import { BphsReferenceTab } from './components/BphsReferenceTab';
import { AnalysisWorkbenchTab } from './components/AnalysisWorkbenchTab';
import { NewKundaliDialog } from './components/NewKundaliDialog';
import { PrintPageView } from './components/PrintPageView';
import { AlertTriangle, MapPin, Clock, Calendar, Pencil, FileDown, Info, X } from 'lucide-react';
import {
  getSavedTimezoneSelection,
  saveTimezoneSelection,
  resolveEffectiveTimezone,
  formatInSelectedZone,
  formatDateTimeDDMMYYYY,
  canonicalizeTimezone,
} from './utils/timezone';

export default function App() {
  // Dedicated Print Route (/print/:kundaliId)
  if (typeof window !== 'undefined' && window.location.pathname.startsWith('/print')) {
    const parts = window.location.pathname.split('/');
    const pId = parts[2] || '';
    return <PrintPageView kundaliId={pId} />;
  }

  // 1. Theme State (Light warm yellowish / Dark blackish)
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    const saved = localStorage.getItem('astro_theme');
    if (saved === 'light' || saved === 'dark') return saved;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light';
  });

  // Apply theme to <html>
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('astro_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  // 2. Language State
  const [lang, setLang] = useState<'en' | 'hi'>(() => {
    const saved = localStorage.getItem('astro_lang');
    return saved === 'hi' ? 'hi' : 'en';
  });

  const toggleLang = () => {
    const next = lang === 'en' ? 'hi' : 'en';
    setLang(next);
    localStorage.setItem('astro_lang', next);
  };

  // 3. Sidebar Collapsed State
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(() => {
    const saved = localStorage.getItem('astro_sidebar_collapsed');
    if (saved !== null) return saved === 'true';
    return typeof window !== 'undefined' && window.innerWidth < 900;
  });
  const [isMobileDrawerOpen, setIsMobileDrawerOpen] = useState(false);
  const [isBirthInfoOpen, setIsBirthInfoOpen] = useState(false);

  useEffect(() => {
    localStorage.setItem('astro_sidebar_collapsed', String(isSidebarCollapsed));
  }, [isSidebarCollapsed]);

  // Auto-collapse sidebar below 900px
  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth < 900) {
        setIsSidebarCollapsed(true);
      }
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // 4. Kundalis & Workbench State
  const [kundalis, setKundalis] = useState<any[]>([]);
  const [activeKundali, setActiveKundali] = useState<any | null>(null);
  const [defaultKundaliId, setDefaultKundaliId] = useState<string | null>(null);
  const [isNewDialogOpen, setIsNewDialogOpen] = useState(false);
  const [editingKundali, setEditingKundali] = useState<any | null>(null);

  // 5. Chart Controls (North / South style & showDegrees toggle)
  const [chartStyle, setChartStyle] = useState<'north' | 'south'>('north');
  const [showDegrees, setShowDegrees] = useState<boolean>(() => {
    const saved = localStorage.getItem('astro_show_degrees');
    return saved !== 'false';
  });

  useEffect(() => {
    localStorage.setItem('astro_show_degrees', String(showDegrees));
  }, [showDegrees]);

  // Top-level Navigation: Astrology | Panchang | Mundane | Market
  const [topPage, setTopPage] = useState<TopPageKey>('astrology');

  // Global Timezone Selection
  const [timezoneSelection, setTimezoneSelection] = useState<string>(() => {
    return getSavedTimezoneSelection();
  });

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const urlTz = params.get('tz');
    if (urlTz) {
      const canon = canonicalizeTimezone(urlTz);
      setTimezoneSelection(canon);
      saveTimezoneSelection(canon);
      if (urlTz.toLowerCase() === 'asia/calcutta' || urlTz.toLowerCase() === 'calcutta') {
        params.set('tz', 'Asia/Kolkata');
        window.history.replaceState({}, '', `${window.location.pathname}?${params.toString()}`);
      }
    }
  }, []);

  const handleTimezoneChange = (tz: string) => {
    const canon = canonicalizeTimezone(tz);
    setTimezoneSelection(canon);
    saveTimezoneSelection(canon);
  };

  const effectiveTimezone = resolveEffectiveTimezone(timezoneSelection, activeKundali?.timezone);

  // Active Tab (Single-Glance Prediction Workbench is primary default view)
  type WorkbenchTab =
    | 'workbench'
    | 'dashas'
    | 'ashtakavarga'
    | 'strength'
    | 'yogas'
    | 'varshaphal'
    | 'chakras'
    | 'compare'
    | 'bphs_ref'
    | 'export';

  const [activeTab, setActiveTab] = useState<WorkbenchTab>('workbench');
  const [chakraSubView, setChakraSubView] = useState<'sarvatobhadra' | 'kota'>('sarvatobhadra');
  const [chartData, setChartData] = useState<ChartResponse | null>(null);
  const [isLoadingChart, setIsLoadingChart] = useState(false);
  const [chartError, setChartError] = useState<string | null>(null);


  // Load Kundalis & Default Kundali on Startup
  const loadKundalis = async () => {
    try {
      const list = await fetchKundalis();
      setKundalis(list);
      const def = await fetchDefaultKundali();
      if (def) {
        setDefaultKundaliId(def.id);
        if (!activeKundali) {
          setActiveKundali(def);
        }
      } else if (list.length > 0 && !activeKundali) {
        setActiveKundali(list[0]);
      }
    } catch (err) {
      console.error('Failed to load kundalis on startup:', err);
    }
  };

  useEffect(() => {
    loadKundalis();
  }, []);

  // Whenever activeKundali changes, compute its chart state
  useEffect(() => {
    if (!activeKundali) return;

    const computeActiveChart = async () => {
      setIsLoadingChart(true);
      setChartError(null);
      try {
        const res = await fetchChart({
          datetime_str: activeKundali.local_datetime.replace('T', ' '),
          latitude: activeKundali.lat,
          longitude: activeKundali.lon,
          timezone: activeKundali.timezone,
          ayanamsa_id: activeKundali.ayanamsa_id || 'lahiri_chitra_paksha',
          node_calc: activeKundali.node_calc || 'true_node',
        });
        setChartData(res);
      } catch (err: any) {
        setChartError(err.message || 'Error calculating chart state');
      } finally {
        setIsLoadingChart(false);
      }
    };

    computeActiveChart();
  }, [activeKundali]);

  const handleSetDefault = async (id: string) => {
    try {
      await setDefaultKundali(id);
      setDefaultKundaliId(id);
    } catch (err) {
      console.error('Failed to set default kundali:', err);
    }
  };

  const handleDuplicate = async (id: string) => {
    try {
      const dup = await duplicateKundali(id);
      await loadKundalis();
      setActiveKundali(dup);
    } catch (err) {
      console.error('Failed to duplicate kundali:', err);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm(lang === 'hi' ? 'क्या आप इस कुण्डली को हटाना चाहते हैं?' : 'Delete this Kundali profile?')) {
      return;
    }
    try {
      await deleteKundali(id);
      const remaining = kundalis.filter((k) => k.id !== id);
      setKundalis(remaining);
      if (activeKundali && activeKundali.id === id) {
        setActiveKundali(remaining[0] || null);
        if (remaining.length === 0) setChartData(null);
      }
    } catch (err) {
      console.error('Failed to delete kundali:', err);
    }
  };

  const handleCreated = async (savedK: any) => {
    await loadKundalis();
    setActiveKundali({ ...savedK });
    setChartData(null);
    setIsNewDialogOpen(false);
    setEditingKundali(null);
  };

  // Streamlined workbench tabs (Workbench promoted as primary Overview / Workbench view)
  const tabs: Array<{ key: Exclude<WorkbenchTab, 'export'>; labelEn: string; labelHi: string }> = [
    { key: 'workbench', labelEn: 'Overview', labelHi: 'अवलोकन' },
    { key: 'dashas', labelEn: 'Dashas', labelHi: 'दशा' },
    { key: 'ashtakavarga', labelEn: 'Ashtakavarga', labelHi: 'अष्टकवर्ग' },
    { key: 'strength', labelEn: 'Strength', labelHi: 'षड्बल व भाव बल' },
    { key: 'yogas', labelEn: 'Yogas', labelHi: 'योग व दोष' },
    { key: 'varshaphal', labelEn: 'Varshaphal', labelHi: 'वर्षफल' },
    { key: 'chakras', labelEn: 'Chakras', labelHi: 'चक्र' },
    { key: 'compare', labelEn: 'Compare', labelHi: 'तुलना' },
    { key: 'bphs_ref', labelEn: 'Jyotisha Reference', labelHi: 'ज्योतिष संदर्भ' },
  ];

  const handleTabKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, idx: number) => {
    let nextIdx: number | null = null;
    if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
    else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
    else if (e.key === 'Home') nextIdx = 0;
    else if (e.key === 'End') nextIdx = tabs.length - 1;
    if (nextIdx === null) return;
    e.preventDefault();
    const target = tabs[nextIdx];
    setActiveTab(target.key);
    const btn = document.getElementById(`workbench-tab-${target.key}`);
    btn?.focus();
    btn?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  };

  return (
    <div className="app-shell">
      {/* Top Header */}
      <Header
        theme={theme}
        onToggleTheme={toggleTheme}
        lang={lang}
        onToggleLang={toggleLang}
        topPage={topPage}
        onChangeTopPage={setTopPage}
        timezoneSelection={timezoneSelection}
        onChangeTimezoneSelection={handleTimezoneChange}
        effectiveTimezone={effectiveTimezone}
        birthTz={activeKundali?.timezone}
        onOpenMobileDrawer={() => setIsMobileDrawerOpen(true)}
      />

      {topPage === 'panchang' ? (
        <div style={{ flex: 1, overflowY: 'auto', background: 'var(--bg)' }}>
          <PanchangPage activeTz={effectiveTimezone} lang={lang} kundalis={kundalis} />
        </div>
      ) : topPage === 'mundane' ? (
        <div style={{ flex: 1, overflowY: 'auto', background: 'var(--bg)' }}>
          <MundaneTab
            lang={lang}
            activeTz={effectiveTimezone}
            kundalis={kundalis}
            chartStyle={chartStyle}
            onChangeChartStyle={setChartStyle}
            showDegrees={showDegrees}
          />
        </div>
      ) : topPage === 'market' ? (
        <div style={{ flex: 1, overflowY: 'auto', background: 'var(--bg)' }}>
          <MarketPage lang={lang} kundalis={kundalis} />
        </div>
      ) : (
        /* Main Workspace: Sidebar + Content */
        <div className="app-body">
          {/* Mobile Off-Canvas Kundali Drawer */}
          {isMobileDrawerOpen && (
            <div
              className="mobile-drawer-backdrop"
              data-testid="mobile-kundali-drawer-backdrop"
              onClick={() => setIsMobileDrawerOpen(false)}
            >
              <div
                className="mobile-drawer-panel"
                data-testid="mobile-kundali-drawer"
                onClick={(e) => e.stopPropagation()}
              >
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '10px 12px',
                    borderBottom: '1px solid var(--border)',
                  }}
                >
                  <span style={{ fontWeight: 700, fontSize: '13px' }}>
                    {lang === 'hi' ? 'कुण्डली सूची' : 'Kundali Profiles'}
                  </span>
                  <button
                    type="button"
                    className="icon-btn touch-target"
                    aria-label="Close drawer"
                    onClick={() => setIsMobileDrawerOpen(false)}
                    style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}
                  >
                    <X size={18} />
                  </button>
                </div>
                <div style={{ flex: 1, overflowY: 'auto' }}>
                  <Sidebar
                    kundalis={kundalis}
                    selectedId={activeKundali?.id || null}
                    defaultKundaliId={defaultKundaliId}
                    onSelect={(k) => {
                      setActiveKundali(k);
                      setIsMobileDrawerOpen(false);
                    }}
                    onNewClick={() => {
                      setEditingKundali(null);
                      setIsNewDialogOpen(true);
                      setIsMobileDrawerOpen(false);
                    }}
                    onEdit={(k) => {
                      setEditingKundali(k);
                      setIsNewDialogOpen(true);
                      setIsMobileDrawerOpen(false);
                    }}
                    onSetDefault={handleSetDefault}
                    onDelete={handleDelete}
                    onDuplicate={handleDuplicate}
                    lang={lang}
                    isCollapsed={false}
                  />
                </div>
              </div>
            </div>
          )}

          {/* Birth Info Bottom Sheet / Popover */}
          {isBirthInfoOpen && activeKundali && (
            <div
              className="responsive-sheet-backdrop"
              data-testid="birth-info-sheet-backdrop"
              onClick={() => setIsBirthInfoOpen(false)}
            >
              <div
                className="responsive-sheet-panel"
                data-testid="birth-info-sheet"
                onClick={(e) => e.stopPropagation()}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
                  <span style={{ fontWeight: 700, fontSize: '14px' }}>{activeKundali.name} — {lang === 'hi' ? 'जन्म विवरण' : 'Birth Details'}</span>
                  <button
                    type="button"
                    className="icon-btn touch-target"
                    aria-label="Close birth details"
                    onClick={() => setIsBirthInfoOpen(false)}
                    style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}
                  >
                    <X size={16} />
                  </button>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '12.5px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Calendar size={14} color="var(--accent)" />
                    <span>{formatDateTimeDDMMYYYY(activeKundali.local_datetime.replace('T', ' '))}</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <MapPin size={14} color="var(--accent)" />
                    <span>{activeKundali.place_name} ({activeKundali.lat.toFixed(4)}°, {activeKundali.lon.toFixed(4)}°)</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Clock size={14} color="var(--accent)" />
                    <span>{activeKundali.timezone} ({activeKundali.utc_offset_used || '+05:30:00'})</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Left Sidebar (Desktop) */}
          <Sidebar
            kundalis={kundalis}
            selectedId={activeKundali?.id || null}
            defaultKundaliId={defaultKundaliId}
            onSelect={setActiveKundali}
            onNewClick={() => {
              setEditingKundali(null);
              setIsNewDialogOpen(true);
            }}
            onEdit={(k) => {
              setEditingKundali(k);
              setIsNewDialogOpen(true);
            }}
            onSetDefault={handleSetDefault}
            onDelete={handleDelete}
            onDuplicate={handleDuplicate}
            lang={lang}
            isCollapsed={isSidebarCollapsed}
            onToggleCollapse={() => setIsSidebarCollapsed((v) => !v)}
          />

          {/* Content Area */}
          <main
            style={{
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden',
              background: 'var(--bg)',
            }}
          >
            {activeKundali ? (
              <>
                {/* Unified Compact Workspace Chrome: Single Context Strip + Single-Row Tablist */}
                <div className="workbench-chrome">
                  <div className="workbench-context-bar">
                    <div className="workbench-profile-meta">
                      <h2 style={{ fontSize: '14px', fontWeight: 700, margin: 0 }}>{activeKundali.name}</h2>
                      {activeKundali.id === defaultKundaliId && (
                        <span
                          className="badge"
                          style={{ background: 'var(--accent-subtle)', color: 'var(--accent)', borderColor: 'var(--accent)' }}
                        >
                          {lang === 'hi' ? 'डिफ़ॉल्ट' : 'Default'}
                        </span>
                      )}
                      <button
                        type="button"
                        className="icon-btn"
                        id="btn-edit-active-profile"
                        onClick={() => {
                          setEditingKundali(activeKundali);
                          setIsNewDialogOpen(true);
                        }}
                        title={lang === 'hi' ? 'कुण्डली संपादित करें' : 'Edit Active Kundali'}
                        aria-label={lang === 'hi' ? 'कुण्डली संपादित करें' : 'Edit Active Kundali'}
                        style={{ padding: '3px' }}
                      >
                        <Pencil size={12} />
                      </button>

                      <button
                        type="button"
                        className="icon-btn"
                        id="btn-birth-info"
                        onClick={() => setIsBirthInfoOpen(true)}
                        title={lang === 'hi' ? 'जन्म विवरण' : 'Birth Details'}
                        aria-label={lang === 'hi' ? 'जन्म विवरण' : 'Birth Details'}
                        style={{ padding: '4px' }}
                      >
                        <Info size={13} />
                      </button>

                      <div className="workbench-meta-chips">
                        <span className="workbench-meta-chip">
                          <Calendar size={11} />
                          {formatDateTimeDDMMYYYY(activeKundali.local_datetime.replace('T', ' '))}
                        </span>
                        <span className="workbench-meta-chip">
                          <MapPin size={11} />
                          {activeKundali.place_name} ({activeKundali.lat.toFixed(2)}°, {activeKundali.lon.toFixed(2)}°)
                        </span>
                        <span className="workbench-meta-chip">
                          <Clock size={11} />
                          {activeKundali.utc_offset_used || '+05:30:00'}
                          {parseInt(activeKundali.local_datetime.slice(0, 4)) < 1906 && (
                            <span style={{ color: 'var(--accent)', fontWeight: 600 }}>
                              [{activeKundali.pre_1906_setting === 'railway_time' ? 'Railway Time' : 'LMT'}]
                            </span>
                          )}
                        </span>
                        {effectiveTimezone !== activeKundali.timezone && (
                          <span className="workbench-meta-chip" style={{ color: 'var(--accent)', fontWeight: 500 }}>
                            [Display: {formatInSelectedZone(activeKundali.datetime_utc, effectiveTimezone, { showTime: true, includeOffset: true })}]
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Right Actions: North/South, Degrees, Export/PDF */}
                    <div className="workbench-actions">
                      <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'चक्र शैली' : 'Chart Style'}>
                        <button
                          type="button"
                          className="segmented-btn"
                          aria-pressed={chartStyle === 'north'}
                          onClick={() => setChartStyle('north')}
                        >
                          {lang === 'hi' ? 'उत्तर' : 'North'}
                        </button>
                        <button
                          type="button"
                          className="segmented-btn"
                          aria-pressed={chartStyle === 'south'}
                          onClick={() => setChartStyle('south')}
                        >
                          {lang === 'hi' ? 'दक्षिण' : 'South'}
                        </button>
                      </div>

                      <button
                        type="button"
                        id="btn-toggle-degrees"
                        onClick={() => setShowDegrees((v) => !v)}
                        aria-pressed={showDegrees}
                        style={{
                          padding: '4px 9px',
                          fontSize: '11.5px',
                          background: showDegrees ? 'var(--accent-subtle)' : 'var(--surface)',
                          color: showDegrees ? 'var(--accent)' : 'var(--text-muted)',
                          borderColor: showDegrees ? 'var(--accent)' : 'var(--border)',
                          fontWeight: showDegrees ? 600 : 500,
                        }}
                      >
                        {lang === 'hi' ? (showDegrees ? 'अंश: चालू' : 'अंश: बंद') : (showDegrees ? 'Degrees: On' : 'Degrees: Off')}
                      </button>

                      <button
                        type="button"
                        id="btn-open-export"
                        onClick={() => setActiveTab('export')}
                        aria-pressed={activeTab === 'export'}
                        style={{
                          padding: '4px 10px',
                          fontSize: '11.5px',
                          fontWeight: 600,
                          background: activeTab === 'export' ? 'var(--accent)' : 'var(--surface)',
                          color: activeTab === 'export' ? 'var(--accent-text)' : 'var(--text)',
                          borderColor: activeTab === 'export' ? 'var(--accent)' : 'var(--border)',
                        }}
                      >
                        <FileDown size={13} />
                        <span>{lang === 'hi' ? 'निर्यात / PDF' : 'Export / PDF'}</span>
                      </button>
                    </div>
                  </div>

                  {/* Unknown Birth Time Alert Banner */}
                  {activeKundali.time_known === false && (
                    <div
                      style={{
                        padding: '5px var(--space-4)',
                        background: 'var(--surface-2)',
                        borderBottom: '1px solid var(--border)',
                        color: 'var(--danger)',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 'var(--space-2)',
                        fontSize: '11.5px',
                      }}
                    >
                      <AlertTriangle size={14} />
                      <span>
                        {lang === 'hi'
                          ? 'जन्म समय अज्ञात/अनुमानित है: लग्न, भाव और वर्ग कुण्डलियां गणना नहीं की जा सकतीं।'
                          : 'Birth time unknown: Lagna, whole-sign houses, and divisional vargas are suppressed.'}
                      </span>
                    </div>
                  )}

                  {/* Single-Row Keyboard-Accessible Tablist */}
                  <ScrollableTabBar
                    className="workbench-tablist"
                    role="tablist"
                    aria-label={lang === 'hi' ? 'कुण्डली अनुभाग' : 'Kundali Workbench Sections'}
                  >
                    {tabs.map((tab, idx) => {
                      const isActive = activeTab === tab.key;
                      return (
                        <button
                          key={tab.key}
                          id={`workbench-tab-${tab.key}`}
                          type="button"
                          role="tab"
                          aria-selected={isActive}
                          tabIndex={isActive ? 0 : -1}
                          className="workbench-tab"
                          onClick={(e) => {
                            setActiveTab(tab.key);
                            e.currentTarget.scrollIntoView({ block: 'nearest', inline: 'nearest' });
                          }}
                          onKeyDown={(e) => handleTabKeyDown(e, idx)}
                        >
                          {lang === 'hi' ? tab.labelHi : tab.labelEn}
                        </button>
                      );
                    })}
                  </ScrollableTabBar>
                </div>

                {/* Tab Content Body */}
                <div
                  className="workbench-main"
                  role="tabpanel"
                  aria-labelledby={activeTab === 'export' ? 'btn-open-export' : `workbench-tab-${activeTab}`}
                  style={
                    activeTab === 'bphs_ref' || activeTab === 'strength' || activeTab === 'workbench'
                      ? { overflowY: 'hidden', display: 'flex', flexDirection: 'column' }
                      : undefined
                  }
                >
                  {isLoadingChart && (
                    <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)' }}>
                      {lang === 'hi' ? 'गणना हो रही है...' : 'Calculating deterministic astro state...'}
                    </div>
                  )}
                  {chartError && (
                    <div
                      style={{
                        padding: 'var(--space-3)',
                        border: '1px solid var(--danger)',
                        borderRadius: 'var(--radius)',
                        color: 'var(--danger)',
                        marginBottom: 'var(--space-3)',
                      }}
                    >
                      {chartError}
                    </div>
                  )}

                {/* Tab: Single-Glance Prediction Workbench */}
                {activeTab === 'workbench' && activeKundali && (
                  <AnalysisWorkbenchTab
                    key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`}
                    kundali={activeKundali}
                    lang={lang}
                    chartStyle={chartStyle}
                    showDegrees={showDegrees}
                  />
                )}

                {/* Tab: Dashas (S2: Vimshottari, Yogini, Ashtottari, Chara) */}
                {activeTab === 'dashas' && (
                  <DashaWorkbench kundali={activeKundali} lang={lang} activeTz={effectiveTimezone} />
                )}

                {/* Tab: Ashtakavarga (SAV, BAV, Prastara 8x12, Shodhana & Pindas) */}
                {activeTab === 'ashtakavarga' && activeKundali && (
                  <AshtakavargaWorkbench
                    key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`}
                    kundali={activeKundali}
                    lang={lang}
                    chartStyle={chartStyle}
                    ascRashi={chartData?.state.ascendant_rashi || 1}
                  />
                )}

                {/* Tab: Strength (S7: Shadbala & Bhava Bala) */}
                {activeTab === 'strength' && activeKundali && (
                  <StrengthTab key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`} kundali={activeKundali} lang={lang} activeTz={effectiveTimezone} />
                )}

                {/* Tab: Yogas & Doshas (S8) */}
                {activeTab === 'yogas' && activeKundali && (
                  <YogasTab key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`} kundaliId={activeKundali.id} lang={lang} />
                )}

                {/* Tab: Varshaphal (Annual Solar Return) */}
                {activeTab === 'varshaphal' && activeKundali && (
                  <VarshaphalTab key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`} kundali={activeKundali} lang={lang} />
                )}

                {/* Tab: Compare (Two Charts Descriptive Comparison) */}
                {activeTab === 'compare' && activeKundali && (
                  <CompareTab key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`} activeKundali={activeKundali} allKundalis={kundalis} lang={lang} chartStyle={chartStyle} />
                )}

                {/* Tab: Jyotisha Reference (BPHS Classical + Modern 2026 KB) */}
                {activeTab === 'bphs_ref' && (
                  <BphsReferenceTab kundali={activeKundali} lang={lang} />
                )}

                {/* Tab: Chakras (Sarvatobhadra & Kota grouped cleanly) */}
                {activeTab === 'chakras' && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                      <div className="segmented-group" role="group" aria-label={lang === 'hi' ? 'चक्र चयन' : 'Chakra Selection'}>
                        <button
                          type="button"
                          id="btn-chakra-sarvatobhadra"
                          className="segmented-btn"
                          aria-pressed={chakraSubView === 'sarvatobhadra'}
                          onClick={() => setChakraSubView('sarvatobhadra')}
                        >
                          {lang === 'hi' ? 'सर्वतोभद्र चक्र' : 'Sarvatobhadra Chakra'}
                        </button>
                        <button
                          type="button"
                          id="btn-chakra-kota"
                          className="segmented-btn"
                          aria-pressed={chakraSubView === 'kota'}
                          onClick={() => setChakraSubView('kota')}
                        >
                          {lang === 'hi' ? 'कोटा चक्र' : 'Kota Chakra'}
                        </button>
                      </div>
                    </div>

                    {chakraSubView === 'sarvatobhadra' ? (
                      <SarvatobhadraChakra
                        key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`}
                        activeKundali={activeKundali}
                        lang={lang}
                        activeTz={effectiveTimezone}
                      />
                    ) : (
                      <KotaChakraView
                        key={`${activeKundali.id}-${activeKundali.local_datetime}-${activeKundali.lat}-${activeKundali.lon}`}
                        activeKundali={activeKundali}
                        lang={lang}
                        activeTz={effectiveTimezone}
                      />
                    )}
                  </div>
                )}

                {/* Tab: Export */}
                {activeTab === 'export' && (
                  <ExportTab kundali={activeKundali} chartData={chartData} lang={lang} activeTz={effectiveTimezone} />
                )}
              </div>

            </>
          ) : (
            /* Empty State */
            <div
              style={{
                flex: 1,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'var(--text-muted)',
                gap: 'var(--space-2)',
              }}
            >
              <p style={{ fontSize: '13px' }}>
                {lang === 'hi' ? 'कोई जातक चयनित नहीं है।' : 'No Kundali profile selected.'}
              </p>
              <button
                type="button"
                className="primary"
                onClick={() => {
                  setEditingKundali(null);
                  setIsNewDialogOpen(true);
                }}
              >
                {lang === 'hi' ? '+ नया जातक बनाएं' : '+ Create New Kundali'}
              </button>
            </div>
          )}
        </main>
      </div>
    )}

      {/* New / Edit Kundali Dialog */}
      <NewKundaliDialog
        isOpen={isNewDialogOpen}
        initialKundali={editingKundali}
        onClose={() => {
          setIsNewDialogOpen(false);
          setEditingKundali(null);
        }}
        onCreated={handleCreated}
        lang={lang}
      />
    </div>
  );
}
