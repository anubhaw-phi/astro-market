import type { ChartResponse, ReferenceChartItem, AstroEventItem } from '../types/astro';

export const API_BASE = 'http://127.0.0.1:8000/api/v1';

export function getActiveLang(): 'en' | 'hi' {
  try {
    return localStorage.getItem('astro_lang') === 'hi' ? 'hi' : 'en';
  } catch {
    return 'en';
  }
}

export function withLang(url: string, lang: string = getActiveLang()): string {
  const sep = url.includes('?') ? '&' : '?';
  return `${url}${sep}lang=${encodeURIComponent(lang)}`;
}

export async function fetchChart(params: {
  datetime_str: string;
  latitude: number;
  longitude: number;
  timezone: string;
  ayanamsa_id?: string;
  node_calc?: string;
  rahu_ketu_drishti?: boolean;
}): Promise<ChartResponse> {
  const res = await fetch(`${API_BASE}/chart`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to compute chart');
  }
  return res.json();
}

export async function fetchReferenceCharts(): Promise<ReferenceChartItem[]> {
  const res = await fetch(`${API_BASE}/reference-charts`);
  if (!res.ok) throw new Error('Failed to load reference charts');
  const data = await res.json();
  return data.reference_charts || [];
}

export async function fetchEvents(startDate: string, endDate: string): Promise<AstroEventItem[]> {
  const res = await fetch(`${API_BASE}/events?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`);
  if (!res.ok) throw new Error('Failed to load events');
  const data = await res.json();
  return data.events || [];
}

export async function downloadMarkdownReport(params: {
  datetime_str: string;
  latitude: number;
  longitude: number;
  timezone: string;
  lang?: string;
}): Promise<void> {
  const res = await fetch(`${API_BASE}/export/markdown`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error('Export failed');
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `astro_report_${params.datetime_str.replace(/[-: ]/g, '')}.md`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

// ----------------------------------------------------------------------------
// Kundali Workbench API
// ----------------------------------------------------------------------------

export async function fetchKundalis(): Promise<any[]> {
  const res = await fetch(`${API_BASE}/kundalis?limit=200`);
  if (!res.ok) throw new Error('Failed to fetch kundalis');
  return res.json();
}

export async function fetchDefaultKundali(): Promise<any> {
  const res = await fetch(`${API_BASE}/kundalis/default`);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error('Failed to fetch default kundali');
  return res.json();
}

export async function setDefaultKundali(id: string): Promise<void> {
  const res = await fetch(`${API_BASE}/kundalis/${id}/set-default`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to set default kundali');
}

export async function duplicateKundali(id: string): Promise<any> {
  const res = await fetch(`${API_BASE}/kundalis/${id}/duplicate`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to duplicate kundali');
  return res.json();
}

export async function deleteKundali(id: string): Promise<void> {
  const res = await fetch(`${API_BASE}/kundalis/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete kundali');
}
