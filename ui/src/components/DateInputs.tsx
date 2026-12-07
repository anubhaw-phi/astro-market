import React, { useState, useEffect, useRef } from 'react';
import { Calendar } from 'lucide-react';
import { formatDateTimeDDMMYYYY } from '../utils/timezone';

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

/** Auto-advancing segmented Date input (DD - MM - YYYY) storing YYYY-MM-DD internally with calendar picker access. */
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
  const parseIso = (iso: string) => {
    const m = (iso || '').match(/^(\d{4})-(\d{2})-(\d{2})$/);
    return m ? { dd: m[3], mm: m[2], yyyy: m[1] } : { dd: '', mm: '', yyyy: '' };
  };

  const [dd, setDd] = useState<string>(() => parseIso(value).dd);
  const [mm, setMm] = useState<string>(() => parseIso(value).mm);
  const [yyyy, setYyyy] = useState<string>(() => parseIso(value).yyyy);

  const ddRef = useRef<HTMLInputElement>(null);
  const mmRef = useRef<HTMLInputElement>(null);
  const yyyyRef = useRef<HTMLInputElement>(null);
  const freshClickRef = useRef<boolean>(false);

  useEffect(() => {
    const p = parseIso(value);
    if (value) {
      setDd(p.dd);
      setMm(p.mm);
      setYyyy(p.yyyy);
    } else if (!dd && !mm && !yyyy) {
      setDd('');
      setMm('');
      setYyyy('');
    }
  }, [value]);

  const emitIfComplete = (dVal: string, mVal: string, yVal: string) => {
    if (!dVal && !mVal && !yVal) {
      onChange('');
      return;
    }
    if (dVal.length === 2 && mVal.length === 2 && yVal.length === 4) {
      const dn = Number(dVal);
      const mn = Number(mVal);
      const yn = Number(yVal);
      if (dn >= 1 && dn <= 31 && mn >= 1 && mn <= 12 && yn >= 1800 && yn <= 2200) {
        onChange(`${yVal}-${mVal}-${dVal}`);
      }
    }
  };

  const handleDdChange = (raw: string) => {
    const digits = raw.replace(/\D/g, '').slice(0, 2);
    setDd(digits);
    emitIfComplete(digits, mm, yyyy);
    if (digits.length === 2) {
      const dn = Number(digits);
      if (dn >= 1 && dn <= 31) {
        mmRef.current?.focus();
        mmRef.current?.select();
      }
    }
  };

  const handleMmChange = (raw: string) => {
    const digits = raw.replace(/\D/g, '').slice(0, 2);
    setMm(digits);
    emitIfComplete(dd, digits, yyyy);
    if (digits.length === 2) {
      const mn = Number(digits);
      if (mn >= 1 && mn <= 12) {
        yyyyRef.current?.focus();
        yyyyRef.current?.select();
      }
    }
  };

  const handleYyyyChange = (raw: string) => {
    const digits = raw.replace(/\D/g, '').slice(0, 4);
    setYyyy(digits);
    emitIfComplete(dd, mm, digits);
  };

  const segStyle: React.CSSProperties = {
    border: 'none',
    background: 'transparent',
    padding: '2px 0',
    fontSize: 'inherit',
    fontFamily: 'var(--font-mono)',
    color: 'var(--text)',
    textAlign: 'center',
    outline: 'none',
  };

  return (
    <div
      className={className}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '2px',
        background: 'var(--surface-2)',
        border: '1px solid var(--border)',
        borderRadius: 'var(--radius)',
        paddingInline: '6px',
        minBlockSize: '28px',
        ...style,
      }}
      title={title || 'DD-MM-YYYY'}
    >
      <input
        ref={ddRef}
        id={id}
        type="text"
        inputMode="numeric"
        value={dd}
        onFocus={(e) => {
          freshClickRef.current = true;
          e.currentTarget.select();
        }}
        onMouseUp={(e) => {
          if (freshClickRef.current) {
            e.preventDefault();
            e.currentTarget.select();
            freshClickRef.current = false;
          }
        }}
        onKeyDown={(e) => {
          if (/^[0-9]$/.test(e.key) && e.currentTarget.selectionStart === e.currentTarget.selectionEnd && dd.length >= 2) {
            e.preventDefault();
            handleDdChange(e.key);
          }
        }}
        onChange={(e) => handleDdChange(e.target.value)}
        placeholder="DD"
        required={required}
        data-testid={dataTestId}
        style={{ ...segStyle, width: '2.4ch', minInlineSize: '2.4ch' }}
      />
      <span style={{ color: 'var(--text-muted)', userSelect: 'none' }}>-</span>
      <input
        ref={mmRef}
        type="text"
        inputMode="numeric"
        value={mm}
        onFocus={(e) => {
          freshClickRef.current = true;
          e.currentTarget.select();
        }}
        onMouseUp={(e) => {
          if (freshClickRef.current) {
            e.preventDefault();
            e.currentTarget.select();
            freshClickRef.current = false;
          }
        }}
        onChange={(e) => handleMmChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Backspace' && !mm) {
            e.preventDefault();
            ddRef.current?.focus();
            ddRef.current?.select();
            return;
          }
          if (/^[0-9]$/.test(e.key) && e.currentTarget.selectionStart === e.currentTarget.selectionEnd && mm.length >= 2) {
            e.preventDefault();
            handleMmChange(e.key);
          }
        }}
        placeholder="MM"
        required={required}
        data-testid={dataTestId ? `${dataTestId}-mm` : undefined}
        style={{ ...segStyle, width: '2.6ch', minInlineSize: '2.6ch' }}
      />
      <span style={{ color: 'var(--text-muted)', userSelect: 'none' }}>-</span>
      <input
        ref={yyyyRef}
        type="text"
        inputMode="numeric"
        value={yyyy}
        onFocus={(e) => {
          freshClickRef.current = true;
          e.currentTarget.select();
        }}
        onMouseUp={(e) => {
          if (freshClickRef.current) {
            e.preventDefault();
            e.currentTarget.select();
            freshClickRef.current = false;
          }
        }}
        onChange={(e) => handleYyyyChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Backspace' && !yyyy) {
            e.preventDefault();
            mmRef.current?.focus();
            mmRef.current?.select();
            return;
          }
          if (/^[0-9]$/.test(e.key) && e.currentTarget.selectionStart === e.currentTarget.selectionEnd && yyyy.length >= 4) {
            e.preventDefault();
            handleYyyyChange(e.key);
          }
        }}
        placeholder="YYYY"
        required={required}
        data-testid={dataTestId ? `${dataTestId}-yyyy` : undefined}
        style={{ ...segStyle, width: '4.4ch', minInlineSize: '4.4ch', flex: 1, textAlign: 'left' }}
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

interface TimeInputProps {
  value: string; // HH:MM or HH:MM:SS
  onChange: (hhmmss: string) => void;
  style?: React.CSSProperties;
  required?: boolean;
  'data-testid'?: string;
}

/** Auto-advancing 24h segmented Time input (HH : MM) with optional + sec toggle for BTR/Prashna. */
export const SegmentedTimeInput: React.FC<TimeInputProps> = ({
  value,
  onChange,
  style,
  required,
  'data-testid': dataTestId,
}) => {
  const parseTime = (val: string) => {
    const m = (val || '').trim().match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
    if (!m) return { hh: '', mm: '', ss: '00' };
    return {
      hh: m[1].padStart(2, '0'),
      mm: m[2].padStart(2, '0'),
      ss: (m[3] || '00').padStart(2, '0'),
    };
  };

  const init = parseTime(value);
  const [hh, setHh] = useState<string>(() => init.hh);
  const [mm, setMm] = useState<string>(() => init.mm);
  const [ss, setSs] = useState<string>(() => init.ss);
  const [showSec, setShowSec] = useState<boolean>(() => Boolean(init.ss && init.ss !== '00'));

  const hhRef = useRef<HTMLInputElement>(null);
  const mmRef = useRef<HTMLInputElement>(null);
  const ssRef = useRef<HTMLInputElement>(null);
  const freshClickRef = useRef<boolean>(false);

  useEffect(() => {
    const p = parseTime(value);
    if (value) {
      setHh(p.hh);
      setMm(p.mm);
      setSs(p.ss);
      if (p.ss && p.ss !== '00') setShowSec(true);
    }
  }, [value]);

  const emitIfComplete = (hVal: string, mVal: string, sVal: string, secVisible: boolean) => {
    if (hVal.length === 2 && mVal.length === 2) {
      const hn = Number(hVal);
      const mn = Number(mVal);
      const sn = secVisible && sVal.length === 2 ? Number(sVal) : 0;
      if (hn >= 0 && hn <= 23 && mn >= 0 && mn <= 59 && sn >= 0 && sn <= 59) {
        const sStr = secVisible && sVal.length === 2 ? sVal : '00';
        onChange(`${hVal}:${mVal}:${sStr}`);
      }
    }
  };

  const handleHhChange = (raw: string) => {
    const digits = raw.replace(/\D/g, '').slice(0, 2);
    setHh(digits);
    emitIfComplete(digits, mm, ss, showSec);
    if (digits.length === 2) {
      const hn = Number(digits);
      if (hn >= 0 && hn <= 23) {
        mmRef.current?.focus();
        mmRef.current?.select();
      }
    }
  };

  const handleMmChange = (raw: string) => {
    const digits = raw.replace(/\D/g, '').slice(0, 2);
    setMm(digits);
    emitIfComplete(hh, digits, ss, showSec);
    if (showSec && digits.length === 2) {
      const mn = Number(digits);
      if (mn >= 0 && mn <= 59) {
        ssRef.current?.focus();
        ssRef.current?.select();
      }
    }
  };

  const handleSsChange = (raw: string) => {
    const digits = raw.replace(/\D/g, '').slice(0, 2);
    setSs(digits);
    emitIfComplete(hh, mm, digits, true);
  };

  const segStyle: React.CSSProperties = {
    border: 'none',
    background: 'transparent',
    padding: '2px 0',
    fontSize: 'inherit',
    fontFamily: 'var(--font-mono)',
    color: 'var(--text)',
    textAlign: 'center',
    outline: 'none',
  };

  return (
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', width: '100%', ...style }}>
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: '2px',
          background: 'var(--surface-2)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
          paddingInline: '8px',
          minBlockSize: '28px',
          flex: 1,
        }}
        title={showSec ? 'HH:MM:SS (24h)' : 'HH:MM (24h)'}
      >
        <input
          ref={hhRef}
          type="text"
          inputMode="numeric"
          value={hh}
          onFocus={(e) => {
            freshClickRef.current = true;
            e.currentTarget.select();
          }}
          onMouseUp={(e) => {
            if (freshClickRef.current) {
              e.preventDefault();
              e.currentTarget.select();
              freshClickRef.current = false;
            }
          }}
          onKeyDown={(e) => {
            if (/^[0-9]$/.test(e.key) && e.currentTarget.selectionStart === e.currentTarget.selectionEnd && hh.length >= 2) {
              e.preventDefault();
              handleHhChange(e.key);
            }
          }}
          onChange={(e) => handleHhChange(e.target.value)}
          placeholder="HH"
          required={required}
          data-testid={dataTestId}
          style={{ ...segStyle, width: '2.4ch', minInlineSize: '2.4ch' }}
        />
        <span style={{ color: 'var(--text-muted)', userSelect: 'none' }}>:</span>
        <input
          ref={mmRef}
          type="text"
          inputMode="numeric"
          value={mm}
          onFocus={(e) => {
            freshClickRef.current = true;
            e.currentTarget.select();
          }}
          onMouseUp={(e) => {
            if (freshClickRef.current) {
              e.preventDefault();
              e.currentTarget.select();
              freshClickRef.current = false;
            }
          }}
          onChange={(e) => handleMmChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Backspace' && !mm) {
              e.preventDefault();
              hhRef.current?.focus();
              hhRef.current?.select();
              return;
            }
            if (/^[0-9]$/.test(e.key) && e.currentTarget.selectionStart === e.currentTarget.selectionEnd && mm.length >= 2) {
              e.preventDefault();
              handleMmChange(e.key);
            }
          }}
          placeholder="MM"
          required={required}
          data-testid={dataTestId ? `${dataTestId}-mm` : undefined}
          style={{ ...segStyle, width: '2.6ch', minInlineSize: '2.6ch' }}
        />
        {showSec && (
          <>
            <span style={{ color: 'var(--text-muted)', userSelect: 'none' }}>:</span>
            <input
              ref={ssRef}
              type="text"
              inputMode="numeric"
              value={ss}
              onFocus={(e) => {
                freshClickRef.current = true;
                e.currentTarget.select();
              }}
              onMouseUp={(e) => {
                if (freshClickRef.current) {
                  e.preventDefault();
                  e.currentTarget.select();
                  freshClickRef.current = false;
                }
              }}
              onChange={(e) => handleSsChange(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Backspace' && !ss) {
                  e.preventDefault();
                  mmRef.current?.focus();
                  mmRef.current?.select();
                  return;
                }
                if (/^[0-9]$/.test(e.key) && e.currentTarget.selectionStart === e.currentTarget.selectionEnd && ss.length >= 2) {
                  e.preventDefault();
                  handleSsChange(e.key);
                }
              }}
              placeholder="SS"
              data-testid={dataTestId ? `${dataTestId}-ss` : undefined}
              style={{ ...segStyle, width: '2.4ch', minInlineSize: '2.4ch' }}
            />
          </>
        )}
      </div>
      <button
        type="button"
        data-testid="toggle-time-seconds"
        className="badge"
        onClick={() => {
          const next = !showSec;
          setShowSec(next);
          if (!next) {
            setSs('00');
            emitIfComplete(hh, mm, '00', false);
          } else {
            setTimeout(() => ssRef.current?.focus(), 0);
          }
        }}
        style={{
          cursor: 'pointer',
          fontSize: '10.5px',
          padding: '2px 7px',
          whiteSpace: 'nowrap',
          background: showSec ? 'var(--accent-subtle)' : 'var(--surface-2)',
          color: showSec ? 'var(--accent)' : 'var(--text-muted)',
          borderColor: showSec ? 'var(--accent)' : 'var(--border)',
        }}
        title="Toggle seconds for Birth Time Rectification (BTR) / Prashna"
      >
        {showSec ? '− sec' : '+ sec'}
      </button>
    </div>
  );
};
