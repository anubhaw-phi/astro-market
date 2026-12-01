import React, { useState, useEffect } from 'react';
import { Calendar } from 'lucide-react';
import { formatDateDDMMYYYY, formatDateTimeDDMMYYYY } from '../utils/timezone';

interface DateInputProps {
  id?: string;
  value: string; // YYYY-MM-DD (or '')
  onChange: (isoDate: string) => void;
  style?: React.CSSProperties;
  className?: string;
  required?: boolean;
  'data-testid'?: string;
  title?: string;
}

/** Date input that displays DD-MM-YYYY while storing YYYY-MM-DD internally and keeping native calendar picker access. */
export const DateDDMMYYYYInput: React.FC<DateInputProps> = ({
  id,
  value,
  onChange,
  style,
  className,
  required,
  'data-testid': dataTestId,
  title,
}) => {
  const [draft, setDraft] = useState<string>(() => (value ? formatDateDDMMYYYY(value) : ''));

  useEffect(() => {
    setDraft(value ? formatDateDDMMYYYY(value) : '');
  }, [value]);

  const handleTextChange = (raw: string) => {
    setDraft(raw);
    const trimmed = raw.trim();
    if (!trimmed) {
      onChange('');
      return;
    }
    const m = trimmed.match(/^(\d{2})-(\d{2})-(\d{4})$/);
    if (m) {
      const dd = Number(m[1]);
      const mm = Number(m[2]);
      const yyyy = Number(m[3]);
      if (dd >= 1 && dd <= 31 && mm >= 1 && mm <= 12 && yyyy >= 1800 && yyyy <= 2200) {
        onChange(`${m[3]}-${m[2]}-${m[1]}`);
      }
    }
  };

  return (
    <div
      className={className}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        background: 'var(--surface-2)',
        border: '1px solid var(--border)',
        borderRadius: 'var(--radius)',
        paddingInline: '6px',
        minBlockSize: '26px',
        ...style,
      }}
      title={title || 'DD-MM-YYYY'}
    >
      <input
        id={id}
        type="text"
        value={draft}
        onChange={(e) => handleTextChange(e.target.value)}
        placeholder="DD-MM-YYYY"
        required={required}
        data-testid={dataTestId}
        style={{
          border: 'none',
          background: 'transparent',
          padding: '2px 0',
          fontSize: 'inherit',
          fontFamily: 'var(--font-mono)',
          color: 'var(--text)',
          width: '10.8ch',
          flex: 1,
          minInlineSize: '10.8ch',
          outline: 'none',
          boxShadow: 'none',
        }}
      />
      <span
        style={{
          position: 'relative',
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          width: '20px',
          height: '20px',
          color: 'var(--text-muted)',
          flexShrink: 0,
          cursor: 'pointer',
        }}
      >
        <Calendar size={12} />
        <input
          type="date"
          value={value && /^\d{4}-\d{2}-\d{2}/.test(value) ? value.slice(0, 10) : ''}
          onChange={(e) => onChange(e.target.value)}
          aria-label="Pick date from calendar"
          style={{
            position: 'absolute',
            inset: 0,
            opacity: 0,
            cursor: 'pointer',
            width: '100%',
            height: '100%',
            padding: 0,
            border: 'none',
          }}
        />
      </span>
    </div>
  );
};

interface DateTimeInputProps {
  id?: string;
  value: string; // YYYY-MM-DDTHH:MM[:SS]
  onChange: (isoDateTime: string) => void;
  style?: React.CSSProperties;
  includeSeconds?: boolean;
  title?: string;
}

/** Datetime input that displays DD-MM-YYYY HH:MM while storing YYYY-MM-DDTHH:MM[:SS] internally. */
export const DateTimeDDMMYYYYInput: React.FC<DateTimeInputProps> = ({
  id,
  value,
  onChange,
  style,
  includeSeconds = false,
  title,
}) => {
  const formatForDisplay = (iso: string) => {
    if (!iso) return '';
    const trimmed = iso.slice(0, includeSeconds ? 19 : 16);
    return formatDateTimeDDMMYYYY(trimmed);
  };

  const [draft, setDraft] = useState<string>(() => formatForDisplay(value));

  useEffect(() => {
    setDraft(formatForDisplay(value));
  }, [value, includeSeconds]);

  const handleTextChange = (raw: string) => {
    setDraft(raw);
    const m = raw.trim().match(/^(\d{2})-(\d{2})-(\d{4})[ ,T]+(\d{2}):(\d{2})(?::(\d{2}))?$/);
    if (m) {
      const sec = m[6] ? `:${m[6]}` : (includeSeconds ? ':00' : '');
      onChange(`${m[3]}-${m[2]}-${m[1]}T${m[4]}:${m[5]}${sec}`);
    }
  };

  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
        background: 'var(--surface-2)',
        border: '1px solid var(--border)',
        borderRadius: 'var(--radius)',
        paddingInline: '6px',
        minBlockSize: '26px',
        minInlineSize: 0,
        ...style,
      }}
      title={title || 'DD-MM-YYYY HH:MM'}
    >
      <input
        id={id}
        type="text"
        value={draft}
        onChange={(e) => handleTextChange(e.target.value)}
        placeholder={includeSeconds ? 'DD-MM-YYYY HH:MM:SS' : 'DD-MM-YYYY HH:MM'}
        style={{
          border: 'none',
          background: 'transparent',
          padding: '2px 0',
          fontSize: 'inherit',
          fontFamily: 'var(--font-mono)',
          color: 'var(--text)',
          width: includeSeconds ? '19.8ch' : '16.8ch',
          flex: 1,
          minInlineSize: 0,
          outline: 'none',
          boxShadow: 'none',
        }}
      />
      <span
        style={{
          position: 'relative',
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          width: '20px',
          height: '20px',
          color: 'var(--text-muted)',
          flexShrink: 0,
          cursor: 'pointer',
        }}
      >
        <Calendar size={12} />
        <input
          type="datetime-local"
          value={value ? value.slice(0, 16) : ''}
          onChange={(e) => onChange(includeSeconds && e.target.value.length === 16 ? `${e.target.value}:00` : e.target.value)}
          aria-label="Pick date and time"
          style={{
            position: 'absolute',
            inset: 0,
            opacity: 0,
            cursor: 'pointer',
            width: '100%',
            height: '100%',
            padding: 0,
            border: 'none',
          }}
        />
      </span>
    </div>
  );
};
