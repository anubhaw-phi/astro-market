import { useState } from 'react';
import { Plus, Search, Star, Trash2, Copy, Pencil, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import { formatDateTimeDDMMYYYY } from '../utils/timezone';

interface KundaliItem {
  id: string;
  name: string;
  local_datetime: string;
  place_name: string;
  timezone: string;
  lat: number;
  lon: number;
  time_known: boolean;
  folder_id?: string | null;
  [key: string]: any;
}

interface Props {
  kundalis: KundaliItem[];
  selectedId: string | null;
  defaultKundaliId: string | null;
  onSelect: (k: KundaliItem) => void;
  onNewClick: () => void;
  onEdit: (k: KundaliItem) => void;
  onSetDefault: (id: string) => void;
  onDelete: (id: string) => void;
  onDuplicate: (id: string) => void;
  lang: 'en' | 'hi';
  isCollapsed?: boolean;
  onToggleCollapse?: () => void;
}

export const Sidebar: React.FC<Props> = ({
  kundalis,
  selectedId,
  defaultKundaliId,
  onSelect,
  onNewClick,
  onEdit,
  onSetDefault,
  onDelete,
  onDuplicate,
  lang,
  isCollapsed = false,
  onToggleCollapse,
}) => {
  const [search, setSearch] = useState('');

  const filtered = kundalis.filter((k) => {
    const q = search.toLowerCase();
    return (
      k.name.toLowerCase().includes(q) ||
      (k.place_name && k.place_name.toLowerCase().includes(q))
    );
  });

  const getMonogram = (name: string) => {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    if (parts.length === 0) return 'KU';
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  };

  const getShortName = (name: string) => {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    return parts[0] || name;
  };

  // Render informative compact rail when collapsed (avatar + short name so active chart is unmistakable)
  if (isCollapsed) {
    return (
      <aside id="workbench-sidebar" className="app-sidebar is-collapsed">
        {/* Reopen / Expand Button */}
        {onToggleCollapse && (
          <button
            type="button"
            onClick={onToggleCollapse}
            className="icon-btn"
            id="btn-expand-sidebar"
            style={{ padding: '6px', borderRadius: 'var(--radius)' }}
            title={lang === 'hi' ? 'साइडबार विस्तार करें' : 'Expand Sidebar'}
          >
            <PanelLeftOpen size={16} />
          </button>
        )}

        {/* New Kundali Action */}
        <button
          type="button"
          onClick={onNewClick}
          className="primary"
          id="btn-new-kundali-collapsed"
          style={{
            width: '36px',
            height: '32px',
            padding: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            borderRadius: 'var(--radius)',
          }}
          title={lang === 'hi' ? 'नया जातक' : 'New Kundali'}
        >
          <Plus size={16} />
        </button>

        <div style={{ width: '80%', height: '1px', background: 'var(--border)', margin: '2px 0' }} />

        {/* Profile Rail with Monogram + Short Name */}
        <div
          style={{
            flex: 1,
            overflowY: 'auto',
            width: '100%',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: '6px',
          }}
        >
          {kundalis.map((k) => {
            const isSelected = selectedId === k.id;
            const isDefault = defaultKundaliId === k.id;
            const monogram = getMonogram(k.name);
            const shortName = getShortName(k.name);

            return (
              <button
                key={k.id}
                type="button"
                className="sidebar-rail-item"
                aria-current={isSelected ? 'true' : undefined}
                onClick={() => onSelect(k)}
                title={`${k.name} (${k.place_name || ''})`}
              >
                <span className="sidebar-rail-avatar">
                  {monogram}
                  {isDefault && (
                    <span
                      style={{
                        position: 'absolute',
                        top: '-3px',
                        right: '-3px',
                        width: '7px',
                        height: '7px',
                        borderRadius: '50%',
                        background: 'var(--accent)',
                        border: '1px solid var(--surface)',
                      }}
                    />
                  )}
                </span>
                <span className="sidebar-rail-label">{shortName}</span>
              </button>
            );
          })}
        </div>
      </aside>
    );
  }

  // Expanded View
  return (
    <aside id="workbench-sidebar" className="app-sidebar">
      {/* Sidebar Header */}
      <div
        style={{
          padding: 'var(--space-2) var(--space-3)',
          borderBottom: '1px solid var(--border)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--surface-2)',
        }}
      >
        <span style={{ fontWeight: 600, fontSize: '13px' }}>
          {lang === 'hi' ? 'कुण्डलियाँ' : 'Saved Kundalis'}
        </span>
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          <button
            type="button"
            className="primary"
            onClick={onNewClick}
            style={{ padding: '2px 8px', fontSize: '12px' }}
            id="btn-new-kundali"
          >
            <Plus size={13} />
            <span>{lang === 'hi' ? 'नया' : 'New'}</span>
          </button>
          {onToggleCollapse && (
            <button
              type="button"
              onClick={onToggleCollapse}
              className="icon-btn"
              id="btn-collapse-sidebar"
              style={{ padding: '3px' }}
              title={lang === 'hi' ? 'समेटें' : 'Collapse Sidebar'}
            >
              <PanelLeftClose size={15} />
            </button>
          )}
        </div>
      </div>

      {/* Search Bar */}
      <div style={{ padding: 'var(--space-2)', borderBottom: '1px solid var(--border)' }}>
        <div style={{ position: 'relative' }}>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={lang === 'hi' ? 'खोजें...' : 'Search...'}
            style={{ width: '100%', paddingLeft: '24px', fontSize: '12px', height: '28px' }}
          />
          <Search
            size={13}
            style={{
              position: 'absolute',
              left: '7px',
              top: '50%',
              transform: 'translateY(-50%)',
              color: 'var(--text-muted)',
            }}
          />
        </div>
      </div>

      {/* Kundali List */}
      <div style={{ flex: 1, overflowY: 'auto' }}>
        {filtered.length === 0 ? (
          <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
            {lang === 'hi' ? 'कोई कुण्डली नहीं मिली' : 'No kundalis found'}
          </div>
        ) : (
          filtered.map((k) => {
            const isSelected = selectedId === k.id;
            const isDefault = defaultKundaliId === k.id;

            return (
              <div
                key={k.id}
                onClick={() => onSelect(k)}
                style={{
                  padding: 'var(--space-2) var(--space-3)',
                  borderBottom: '1px solid var(--border)',
                  cursor: 'pointer',
                  background: isSelected ? 'var(--surface-2)' : 'transparent',
                  borderLeft: isSelected ? '3px solid var(--accent)' : '3px solid transparent',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '2px',
                  transition: 'background 0.1s ease',
                }}
              >
                {/* Title & Badge */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px', overflow: 'hidden' }}>
                    <span style={{ fontWeight: 600, fontSize: '12.5px', whiteSpace: 'nowrap', textOverflow: 'ellipsis', overflow: 'hidden' }}>
                      {k.name}
                    </span>
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() => onSetDefault(k.id)}
                      title={isDefault ? (lang === 'hi' ? 'डिफ़ॉल्ट जातक' : 'Default Kundali') : (lang === 'hi' ? 'डिफ़ॉल्ट बनाएं' : 'Set as default')}
                      style={{ padding: '2px', display: 'flex', alignItems: 'center' }}
                    >
                      <Star
                        size={11}
                        fill={isDefault ? 'var(--accent)' : 'none'}
                        color={isDefault ? 'var(--accent)' : 'var(--text-muted)'}
                      />
                    </button>
                  </div>

                  {/* Context Actions */}
                  <div
                    style={{ display: 'flex', alignItems: 'center', gap: '2px' }}
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      type="button"
                      className="icon-btn btn-edit-kundali"
                      onClick={() => onEdit(k)}
                      title="Edit"
                      aria-label="Edit"
                      data-testid={`btn-edit-kundali-${k.id}`}
                      style={{ padding: '2px' }}
                    >
                      <Pencil size={12} />
                    </button>
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() => onDuplicate(k.id)}
                      title={lang === 'hi' ? 'प्रतिलिपि बनाएं' : 'Duplicate'}
                      style={{ padding: '2px' }}
                    >
                      <Copy size={12} />
                    </button>
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() => onDelete(k.id)}
                      title={lang === 'hi' ? 'हटाएं' : 'Delete'}
                      style={{ padding: '2px', color: 'var(--danger)' }}
                    >
                      <Trash2 size={12} />
                    </button>
                  </div>
                </div>

                {/* Subtitle details */}
                <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  {formatDateTimeDDMMYYYY(k.local_datetime.slice(0, 19).replace('T', ' '))}
                </div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {k.place_name || 'Unknown Location'}
                </div>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
};
