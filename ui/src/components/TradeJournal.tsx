import React, { useState, useEffect } from 'react';
import {
  Upload,
  Lock,
  ShieldCheck,
  Play,
  Trash2,
  Database,
} from 'lucide-react';
import { API_BASE } from '../services/api';

interface KundaliItem {
  id: string;
  name: string;
}

interface Props {
  lang: 'en' | 'hi';
  kundalis: KundaliItem[];
}

export const TradeJournal: React.FC<Props> = ({ lang, kundalis }) => {
  // Journals state
  const [journals, setJournals] = useState<any[]>([]);
  const [activeJournalId, setActiveJournalId] = useState<string>('');
  const [, setIsLoadingJournals] = useState<boolean>(false);

  // Analysis & Test states
  const [analysisData, setAnalysisData] = useState<any>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>('hour_of_day');
  const [testResults, setTestResults] = useState<any>(null);
  const [, setIsLoadingAnalysis] = useState<boolean>(false);
  const [isLoadingTest, setIsLoadingTest] = useState<boolean>(false);

  // Import Modal states
  const [isImportOpen, setIsImportOpen] = useState<boolean>(false);
  const [csvText, setCsvText] = useState<string>('');
  const [journalName, setJournalName] = useState<string>('Personal Trade Log');
  const [selectedKundaliId, setSelectedKundaliId] = useState<string>('');
  const [importTz, setImportTz] = useState<string>('Asia/Kolkata');
  const [previewData, setPreviewData] = useState<any>(null);
  const [columnMapping, setColumnMapping] = useState<Record<string, string>>({});
  const [isParsingPreview, setIsParsingPreview] = useState<boolean>(false);
  const [isImporting, setIsImporting] = useState<boolean>(false);
  const [importError, setImportError] = useState<string | null>(null);

  // Load Journals
  const fetchJournals = async () => {
    setIsLoadingJournals(true);
    try {
      const res = await fetch(`${API_BASE}/trades/journals`);
      if (res.ok) {
        const data = await res.json();
        setJournals(data);
        if (data.length > 0 && !activeJournalId) {
          setActiveJournalId(data[0].id);
        }
      }
    } catch (err) {
      console.error('Failed to load trade journals', err);
    } finally {
      setIsLoadingJournals(false);
    }
  };

  useEffect(() => {
    fetchJournals();
  }, []);

  // Load Analysis when active journal changes
  useEffect(() => {
    if (!activeJournalId) {
      setAnalysisData(null);
      setTestResults(null);
      return;
    }
    fetchAnalysis(activeJournalId);
  }, [activeJournalId]);

  const fetchAnalysis = async (jId: string) => {
    setIsLoadingAnalysis(true);
    try {
      const res = await fetch(`${API_BASE}/trades/journals/${jId}/analysis`);
      if (res.ok) {
        const data = await res.json();
        setAnalysisData(data);
      }
    } catch (err) {
      console.error('Failed to load analysis', err);
    } finally {
      setIsLoadingAnalysis(false);
    }
  };

  // Run Hypothesis Testing
  const runTests = async () => {
    if (!activeJournalId) return;
    setIsLoadingTest(true);
    try {
      const res = await fetch(`${API_BASE}/trades/journals/${activeJournalId}/test`, {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        setTestResults(data);
      }
    } catch (err) {
      console.error('Failed to run tests', err);
    } finally {
      setIsLoadingTest(false);
    }
  };

  // Delete journal
  const handleDeleteJournal = async (jId: string) => {
    if (!window.confirm('Delete this trade journal and all imported trades?')) return;
    try {
      const res = await fetch(`${API_BASE}/trades/journals/${jId}`, { method: 'DELETE' });
      if (res.ok) {
        setActiveJournalId('');
        fetchJournals();
      }
    } catch (err) {
      console.error(err);
    }
  };

  // CSV Preview & Column Mapping
  const handlePreviewCSV = async () => {
    if (!csvText.trim()) return;
    setIsParsingPreview(true);
    setImportError(null);
    try {
      const res = await fetch(`${API_BASE}/trades/preview`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ csv_text: csvText }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to parse CSV preview');
      }
      const data = await res.json();
      setPreviewData(data);
      setColumnMapping(data.suggested_mapping || {});
    } catch (err: any) {
      setImportError(err.message);
    } finally {
      setIsParsingPreview(false);
    }
  };

  // Execute Import
  const handleExecuteImport = async () => {
    setIsImporting(true);
    setImportError(null);
    try {
      const res = await fetch(`${API_BASE}/trades/import`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          journal_name: journalName,
          csv_text: csvText,
          column_mapping: columnMapping,
          kundali_id: selectedKundaliId || null,
          timezone: importTz,
        }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Import failed');
      }
      const data = await res.json();
      if (!data.success) {
        throw new Error(data.error || 'Import failed');
      }
      setIsImportOpen(false);
      setCsvText('');
      setPreviewData(null);
      await fetchJournals();
      setActiveJournalId(data.journal_id);
    } catch (err: any) {
      setImportError(err.message);
    } finally {
      setIsImporting(false);
    }
  };

  // File upload helper
  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (evt) => {
        const content = evt.target?.result as string;
        setCsvText(content);
      };
      reader.readAsText(file);
    }
  };

  const activeMeta = journals.find((j) => j.id === activeJournalId);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
      {/* Top Header & Privacy Guarantee */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '8px',
          padding: '12px 16px',
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Database size={16} color="var(--accent)" />
          <span style={{ fontWeight: 700, fontSize: '13.5px' }}>
            {lang === 'hi' ? 'ट्रेड जर्नल (स्थानीय एवं गुप्त)' : 'Trade Journal (Local Only & Gitignored)'}
          </span>
          <span
            style={{
              fontSize: '10.5px',
              padding: '2px 8px',
              background: 'var(--success-bg)',
              color: 'var(--success)',
              border: '1px solid var(--success)',
              borderRadius: 'var(--radius)',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              fontWeight: 600,
            }}
          >
            <Lock size={11} />
            Stored in local app.db — Never sent to cloud APIs
          </span>
        </div>

        <button
          type="button"
          onClick={() => setIsImportOpen(true)}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 12px',
            fontSize: '12px',
            fontWeight: 600,
            background: 'var(--accent)',
            color: 'var(--accent-text)',
            border: 'none',
            borderRadius: 'var(--radius)',
            cursor: 'pointer',
          }}
        >
          <Upload size={14} />
          <span>Import CSV Trades</span>
        </button>
      </div>

      {/* Journal Selection & Metadata Toolbar */}
      {journals.length > 0 && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            padding: '10px 14px',
            background: 'var(--surface-2)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)' }}>Journal:</span>
            <select
              value={activeJournalId}
              onChange={(e) => setActiveJournalId(e.target.value)}
              style={{
                padding: '4px 10px',
                fontSize: '12px',
                background: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                color: 'var(--text)',
                fontWeight: 600,
              }}
            >
              {journals.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.name} ({j.total_trades} trades)
                </option>
              ))}
            </select>

            {activeMeta && (
              <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                <strong>Total Trades: {activeMeta.total_trades}</strong> | Discovery: {activeMeta.discovery_count} |{' '}
                <span style={{ color: 'var(--warning)', fontWeight: 600 }}>Holdout: {activeMeta.holdout_count} (30% locked)</span>
              </span>
            )}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              type="button"
              onClick={runTests}
              disabled={isLoadingTest}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                padding: '5px 12px',
                fontSize: '11.5px',
                fontWeight: 600,
                background: 'var(--info-bg)',
                color: 'var(--info)',
                border: '1px solid var(--info-border)',
                borderRadius: 'var(--radius)',
                cursor: 'pointer',
              }}
            >
              <Play size={13} />
              <span>{isLoadingTest ? 'Testing...' : 'Run 15 Preregistered Tests (BH-FDR)'}</span>
            </button>

            <button
              type="button"
              onClick={() => handleDeleteJournal(activeJournalId)}
              className="icon-btn"
              style={{ padding: '6px', color: '#ef4444' }}
              title="Delete this journal"
            >
              <Trash2 size={14} />
            </button>
          </div>
        </div>
      )}

      {/* No Journal Empty State */}
      {journals.length === 0 && (
        <div
          style={{
            padding: '40px 20px',
            textAlign: 'center',
            background: 'var(--surface)',
            border: '1px dashed var(--border)',
            borderRadius: 'var(--radius)',
          }}
        >
          <Database size={32} color="var(--text-muted)" style={{ margin: '0 auto 12px' }} />
          <div style={{ fontWeight: 700, fontSize: '14px', marginBottom: '6px' }}>
            No Trade Journal Imported Yet
          </div>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)', maxWidth: '480px', margin: '0 auto 16px' }}>
            Import your execution logs from Zerodha, TradingView, or any broker CSV. Trades will be enriched locally with
            planetary hours, Moon nakshatra, transit houses, and evaluated against 15 preregistered hypotheses with 30% locked holdout.
          </p>
          <button
            type="button"
            onClick={() => setIsImportOpen(true)}
            style={{
              padding: '8px 16px',
              fontSize: '12px',
              fontWeight: 600,
              background: 'var(--accent)',
              color: 'var(--accent-text)',
              border: 'none',
              borderRadius: 'var(--radius)',
              cursor: 'pointer',
            }}
          >
            Import Sample Trades CSV
          </button>
        </div>
      )}

      {/* Main Analysis View */}
      {analysisData && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          {/* Summary Metric Strip */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
              gap: 'var(--space-2)',
            }}
          >
            <div style={{ padding: '10px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Total Trade Count</div>
              <div style={{ fontSize: '16px', fontWeight: 700, marginTop: '2px' }}>{analysisData.total_trades}</div>
            </div>
                <div style={{ padding: '10px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Total Realized P&L</div>
              <div
                style={{
                  fontSize: '16px',
                  fontWeight: 700,
                  marginTop: '2px',
                  color: analysisData.total_pnl >= 0 ? '#16a34a' : '#ef4444',
                }}
              >
                ₹{analysisData.total_pnl.toLocaleString('en-IN')}
              </div>
            </div>
            <div style={{ padding: '10px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Overall Win Rate</div>
              <div style={{ fontSize: '16px', fontWeight: 700, marginTop: '2px', color: 'var(--accent)' }}>
                {(analysisData.overall_win_rate * 100).toFixed(1)}%
              </div>
            </div>
            <div style={{ padding: '10px', background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Holdout Partition</div>
              <div style={{ fontSize: '13.5px', fontWeight: 700, marginTop: '4px', color: '#eab308' }}>
                30% Locked (Hold-out)
              </div>
            </div>
          </div>

          {/* Hypothesis Testing Results Card (if run) */}
          {testResults && (
            <div
              style={{
                background: 'var(--surface)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                padding: 'var(--space-3)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <ShieldCheck size={16} color="var(--accent)" />
                  <span style={{ fontWeight: 700, fontSize: '13px' }}>
                    Preregistered Hypothesis Testing Results (Strict BH-FDR Control)
                  </span>
                </div>
                <span style={{ fontSize: '11.5px', color: 'var(--text-muted)' }}>
                  Total Trades: <strong>{testResults.total_trade_count}</strong> | Discovery: {testResults.discovery_trade_count} | Holdout: {testResults.holdout_trade_count}
                </span>
              </div>

              {/* Plain Outcome Callout */}
              <div
                style={{
                  padding: '10px 14px',
                  borderRadius: 'var(--radius)',
                  background: testResults.survivors_count > 0 ? 'rgba(34, 197, 94, 0.1)' : 'rgba(239, 68, 68, 0.08)',
                  border: `1px solid ${testResults.survivors_count > 0 ? 'rgba(34, 197, 94, 0.3)' : 'rgba(239, 68, 68, 0.2)'}`,
                  fontSize: '12px',
                  fontWeight: 600,
                  color: testResults.survivors_count > 0 ? '#16a34a' : '#ef4444',
                  marginBottom: '12px',
                }}
              >
                {testResults.summary}
              </div>

              {/* Table of 15 Tests */}
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', fontSize: '11px', borderCollapse: 'collapse' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border)', textAlign: 'left', color: 'var(--text-muted)' }}>
                      <th style={{ padding: '6px' }}>ID</th>
                      <th style={{ padding: '6px' }}>Type</th>
                      <th style={{ padding: '6px' }}>Hypothesis & Rule</th>
                      <th style={{ padding: '6px', textAlign: 'right' }}>Group 1 (N / Win%)</th>
                      <th style={{ padding: '6px', textAlign: 'right' }}>Group 2 (N / Win%)</th>
                      <th style={{ padding: '6px', textAlign: 'right' }}>Effect (bps)</th>
                      <th style={{ padding: '6px', textAlign: 'right' }}>Raw p</th>
                      <th style={{ padding: '6px', textAlign: 'right' }}>FDR q</th>
                      <th style={{ padding: '6px', textAlign: 'center' }}>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {testResults.results.map((t: any) => (
                      <tr key={t.id} style={{ borderBottom: '1px solid var(--border)' }}>
                        <td style={{ padding: '6px', fontWeight: 700 }}>{t.id}</td>
                        <td style={{ padding: '6px', color: 'var(--text-muted)' }}>{t.type}</td>
                        <td style={{ padding: '6px' }}>
                          <div style={{ fontWeight: 600 }}>{t.title}</div>
                          <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>{t.rule}</div>
                        </td>
                        <td style={{ padding: '6px', textAlign: 'right' }}>
                          {t.n_group1} ({(t.win_rate1 * 100).toFixed(1)}%)
                        </td>
                        <td style={{ padding: '6px', textAlign: 'right' }}>
                          {t.n_group2} ({(t.win_rate2 * 100).toFixed(1)}%)
                        </td>
                        <td
                          style={{
                            padding: '6px',
                            textAlign: 'right',
                            fontWeight: 600,
                            color: t.effect_bps > 0 ? '#16a34a' : (t.effect_bps < 0 ? '#ef4444' : 'var(--text)'),
                          }}
                        >
                          {t.effect_bps > 0 ? `+${t.effect_bps}` : t.effect_bps}
                        </td>
                        <td style={{ padding: '6px', textAlign: 'right' }}>{t.p_value.toFixed(4)}</td>
                        <td style={{ padding: '6px', textAlign: 'right', fontWeight: 600 }}>{t.q_value.toFixed(4)}</td>
                        <td style={{ padding: '6px', textAlign: 'center' }}>
                          {t.survives_fdr ? (
                            <span style={{ padding: '2px 6px', background: 'var(--success-bg)', color: 'var(--success)', border: '1px solid var(--success)', borderRadius: '4px', fontSize: '10px', fontWeight: 700 }}>
                              VALIDATED
                            </span>
                          ) : t.is_underpowered ? (
                            <span style={{ padding: '2px 6px', background: 'var(--warning-bg)', color: 'var(--warning)', border: '1px solid var(--warning-border)', borderRadius: '4px', fontSize: '10px' }}>
                              Underpowered
                            </span>
                          ) : (
                            <span style={{ padding: '2px 6px', background: 'var(--danger-bg)', color: 'var(--danger)', border: '1px solid var(--danger)', borderRadius: '4px', fontSize: '10px' }}>
                              No Edge
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Descriptive Bucketed Analysis Card */}
          <div
            style={{
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              padding: 'var(--space-3)',
            }}
          >
            {/* Category Selector Tabs */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '14px' }} className="segmented-group">
              {[
                { key: 'hour_of_day', label: 'Hour of Day' },
                { key: 'weekday', label: 'Weekday' },
                { key: 'holding_category', label: 'Holding Duration' },
                { key: 'size_category', label: 'Position Size' },
                { key: 'trades_since_loss', label: 'Streak Since Loss' },
                { key: 'tithi_paksha', label: 'Moon Paksha (Waxing/Waning)' },
                { key: 'hora_lord', label: 'Hora Lord' },
                { key: 'running_md', label: 'Mahadasha' },
                { key: 'sade_sati_status', label: 'Sade Sati' },
                { key: 'saturn_house_moon', label: 'Saturn From Moon' },
                { key: 'jupiter_house_moon', label: 'Jupiter From Moon' },
              ].map((c) => (
                <button
                  key={c.key}
                  type="button"
                  className="segmented-btn"
                  aria-pressed={selectedCategory === c.key}
                  onClick={() => setSelectedCategory(c.key)}
                >
                  {c.label}
                </button>
              ))}
            </div>

            {/* Buckets Table */}
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', fontSize: '11.5px', borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid var(--border)', textAlign: 'left', color: 'var(--text-muted)' }}>
                    <th style={{ padding: '6px' }}>Bucket</th>
                    <th style={{ padding: '6px', textAlign: 'right' }}>N Trades</th>
                    <th style={{ padding: '6px', textAlign: 'right' }}>Wins</th>
                    <th style={{ padding: '6px', textAlign: 'right' }}>Losses</th>
                    <th style={{ padding: '6px', textAlign: 'right' }}>Win Rate (95% Wilson CI)</th>
                    <th style={{ padding: '6px', textAlign: 'right' }}>Total P&L</th>
                    <th style={{ padding: '6px', textAlign: 'right' }}>Avg P&L / Trade</th>
                    <th style={{ padding: '6px', textAlign: 'center' }}>Sample Adequacy</th>
                  </tr>
                </thead>
                <tbody>
                  {analysisData.categories?.[selectedCategory]?.map((b: any) => (
                    <tr key={b.bucket} style={{ borderBottom: '1px solid var(--border)' }}>
                      <td style={{ padding: '6px', fontWeight: 600 }}>{b.bucket}</td>
                      <td style={{ padding: '6px', textAlign: 'right' }}>{b.n}</td>
                      <td style={{ padding: '6px', textAlign: 'right', color: 'var(--success)' }}>{b.wins}</td>
                      <td style={{ padding: '6px', textAlign: 'right', color: 'var(--danger)' }}>{b.losses}</td>
                      <td style={{ padding: '6px', textAlign: 'right' }}>
                        <strong>{(b.win_rate * 100).toFixed(1)}%</strong>{' '}
                        <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                          [{(b.ci_95[0] * 100).toFixed(1)}%, {(b.ci_95[1] * 100).toFixed(1)}%]
                        </span>
                      </td>
                      <td
                        style={{
                          padding: '6px',
                          textAlign: 'right',
                          fontWeight: 600,
                          color: b.total_pnl >= 0 ? 'var(--success)' : 'var(--danger)',
                        }}
                      >
                        ₹{b.total_pnl.toLocaleString('en-IN')}
                      </td>
                      <td style={{ padding: '6px', textAlign: 'right' }}>₹{b.avg_pnl.toLocaleString('en-IN')}</td>
                      <td style={{ padding: '6px', textAlign: 'center' }}>
                        {b.is_too_small ? (
                          <span
                            style={{
                              fontSize: '10px',
                              padding: '2px 6px',
                              background: 'var(--warning-bg)',
                              color: 'var(--warning)',
                              border: '1px solid var(--warning-border)',
                              borderRadius: '4px',
                            }}
                          >
                            N &lt; 20 (too small)
                          </span>
                        ) : (
                          <span
                            style={{
                              fontSize: '10px',
                              padding: '2px 6px',
                              background: 'var(--success-bg)',
                              color: 'var(--success)',
                              border: '1px solid var(--success)',
                              borderRadius: '4px',
                            }}
                          >
                            N ≥ 20 (Adequate)
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* CSV Import Modal */}
      {isImportOpen && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 9999,
            padding: '20px',
          }}
        >
          <div
            style={{
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              width: '100%',
              maxWidth: '680px',
              maxHeight: '90vh',
              overflowY: 'auto',
              padding: '20px',
              display: 'flex',
              flexDirection: 'column',
              gap: '14px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontWeight: 700, fontSize: '14px' }}>Import Trade Journal (CSV)</div>
              <button
                type="button"
                onClick={() => setIsImportOpen(false)}
                className="icon-btn"
                style={{ fontSize: '16px' }}
              >
                ✕
              </button>
            </div>

            {importError && (
              <div
                style={{
                  padding: '8px 12px',
                  background: 'rgba(239, 68, 68, 0.1)',
                  color: '#ef4444',
                  borderRadius: 'var(--radius)',
                  fontSize: '11.5px',
                }}
              >
                {importError}
              </div>
            )}

            {/* Inputs: Name, Kundali, Timezone */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px' }}>
              <div>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                  Journal Name:
                </label>
                <input
                  type="text"
                  value={journalName}
                  onChange={(e) => setJournalName(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '6px 8px',
                    fontSize: '12px',
                    background: 'var(--surface-2)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    color: 'var(--text)',
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                  Birth Kundali (For Astro State):
                </label>
                <select
                  value={selectedKundaliId}
                  onChange={(e) => setSelectedKundaliId(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '6px 8px',
                    fontSize: '12px',
                    background: 'var(--surface-2)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    color: 'var(--text)',
                  }}
                >
                  <option value="">No Natal Chart (Behavioural Only)</option>
                  {kundalis.map((k) => (
                    <option key={k.id} value={k.id}>
                      {k.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                  Timestamp Timezone:
                </label>
                <input
                  type="text"
                  value={importTz}
                  onChange={(e) => setImportTz(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '6px 8px',
                    fontSize: '12px',
                    background: 'var(--surface-2)',
                    border: '1px solid var(--border)',
                    borderRadius: 'var(--radius)',
                    color: 'var(--text)',
                  }}
                />
              </div>
            </div>

            {/* CSV File Upload or Textarea */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                <label style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Paste Raw CSV or Upload:</label>
                <input type="file" accept=".csv" onChange={handleFileUpload} style={{ fontSize: '11px' }} />
              </div>
              <textarea
                rows={6}
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
                placeholder="timestamp,symbol,side,qty,entry_price,exit_price,pnl,holding_time_min&#10;2026-09-01 09:18:00,NIFTY,BUY,50,25100,25180,4000,45"
                style={{
                  width: '100%',
                  padding: '8px',
                  fontSize: '11px',
                  fontFamily: 'monospace',
                  background: 'var(--surface-2)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  color: 'var(--text)',
                }}
              />
            </div>

            {/* Preview Step Button */}
            {!previewData && (
              <button
                type="button"
                onClick={handlePreviewCSV}
                disabled={isParsingPreview || !csvText.trim()}
                style={{
                  padding: '8px',
                  fontSize: '12px',
                  fontWeight: 600,
                  background: 'var(--surface-2)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  cursor: 'pointer',
                  color: 'var(--text)',
                }}
              >
                {isParsingPreview ? 'Parsing Headers...' : 'Parse Columns & Map Fields'}
              </button>
            )}

            {/* Column Mapping Table */}
            {previewData && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ fontSize: '12px', fontWeight: 600 }}>Map CSV Columns to Standard Fields:</div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', maxHeight: '180px', overflowY: 'auto' }}>
                  {previewData.standard_columns.map((col: string) => (
                    <div key={col} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '4px 6px', background: 'var(--surface-2)', borderRadius: '4px' }}>
                      <span style={{ fontSize: '11px', fontWeight: 600 }}>{col}:</span>
                      <select
                        value={columnMapping[col] || ''}
                        onChange={(e) => setColumnMapping({ ...columnMapping, [col]: e.target.value })}
                        style={{ fontSize: '11px', padding: '2px 4px', background: 'var(--surface)', border: '1px solid var(--border)', color: 'var(--text)' }}
                      >
                        <option value="">-- Ignore --</option>
                        {previewData.headers.map((h: string) => (
                          <option key={h} value={h}>
                            {h}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>

                {/* Import Action */}
                <button
                  type="button"
                  onClick={handleExecuteImport}
                  disabled={isImporting}
                  style={{
                    padding: '8px',
                    fontSize: '12px',
                    fontWeight: 700,
                    background: 'var(--accent)',
                    color: 'var(--accent-text)',
                    border: 'none',
                    borderRadius: 'var(--radius)',
                    cursor: 'pointer',
                    marginTop: '6px',
                  }}
                >
                  {isImporting ? 'Ingesting & Calculating Astrological Features...' : 'Confirm Import & Partition 30% Holdout'}
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
