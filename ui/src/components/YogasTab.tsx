import React, { useState, useEffect } from 'react';
import { API_BASE } from '../services/api';
import { ShieldAlert, BookOpen, Info, Sparkles, Filter, AlertCircle } from 'lucide-react';

interface YogaResult {
  id: string;
  name: string;
  name_hi: string;
  group: string;
  source_text: string;
  chapter_verse: string;
  source_quote: string | null;
  source_status?: string;
  confidence_label: string;
  claim_label: string;
  is_active: boolean;
  is_cancelled: boolean;
  cancellation_reason?: string;
  planets_involved: string[];
  houses_involved: number[];
  explanation: string;
}

interface DoshaResult {
  dosha_id: string;
  name: string;
  name_hi: string;
  is_present: boolean;
  source_text: string;
  chapter_verse: string;
  source_quote: string | null;
  source_status?: string;
  confidence_label: string;
  claim_label: string;
  details: Record<string, any>;
  exceptions_triggered: string[];
  explanation: string;
}

interface YogasDoshasReport {
  active_yogas: YogaResult[];
  cancelled_yogas: YogaResult[];
  doshas: Record<string, DoshaResult>;
  skipped_yogas_count: number;
  skipped_categories: string[];
  total_canonical_evaluated: number;
  chart_summary: Record<string, any>;
}

interface YogasTabProps {
  kundaliId: string;
  lang?: 'en' | 'hi';
}

const EXCEPTION_MAP_HI: Record<string, string> = {
  'Mars in own sign (Aries/Scorpio)': 'मंगल स्वराशि (मेष/वृश्चिक) में स्थित',
  'Mars in exaltation sign (Capricorn)': 'मंगल उच्च राशि (मकर) में स्थित',
  'Mars in Cancer conjunct Moon (Bhattotpala rule)': 'कर्क राशि में चन्द्रमा के साथ मंगल (भट्टोत्पल नियम)',
  'Mars aspected by Jupiter': 'मंगल पर गुरु की दृष्टि',
  'Mars in Leo/Aquarius special house exception': 'सिंह/कुम्भ राशि में मंगल का विशेष भाव अपवाद',
};

const CLAIM_LABELS_HI: Record<string, string> = {
  'textual claim, not validated': 'ग्रंथोक्त दावा, अप्रमाणित',
  'explicit text': 'प्रामाणिक श्लोक',
  'commentary': 'पारम्परिक भाष्य',
  'modern': 'आधुनिक मत',
};

const CONFIDENCE_LABELS_HI: Record<string, string> = {
  'explicit text': 'प्रामाणिक श्लोक',
  'commentary': 'पारम्परिक भाष्य',
  'modern': 'आधुनिक मत',
};

const CANCELLATION_REASONS_HI: Record<string, string> = {
  'Combust with Sun': 'सूर्य के साथ अस्त होने के कारण निष्फल',
};

function translateDoshaExplanation(d: DoshaResult, lang: 'en' | 'hi'): string {
  if (lang !== 'hi' || !d.explanation) return d.explanation;

  if (d.dosha_id === 'manglik') {
    if (d.is_present) {
      return d.explanation
        .replace('Mars occupies active house from:', 'मंगल सक्रिय भाव में स्थित है:')
        .replace(/\bLagna\b/g, 'लग्न')
        .replace(/\bMoon\b/g, 'चन्द्र')
        .replace(/\bVenus\b/g, 'शुक्र');
    }
    return 'मंगल चयनित सन्दर्भ बिन्दुओं से दोष भावों में नहीं है।';
  }

  if (d.dosha_id === 'kalsarpa') {
    if (d.is_present) {
      return d.explanation
        .replace('All 7 planets are hemmed (Kalsarpa Yoga).', 'सभी 7 ग्रह राहु-केतु अक्ष के मध्य स्थित हैं (कालसर्प योग)।')
        .replace('All 7 planets are hemmed (Kaal Amrita Yoga).', 'सभी 7 ग्रह राहु-केतु अक्ष के मध्य स्थित हैं (काल अमृत योग)।');
    }
    return d.explanation
      .replace(/Planets occupy both sides of Rahu-Ketu axis \((\d+) on one side, (\d+) on other side\)\. Free from Kalsarpa\./,
        'ग्रह राहु-केतु अक्ष के दोनों ओर स्थित हैं ($1 एक ओर, $2 दूसरी ओर)। कालसर्प दोष से मुक्त।');
  }

  if (d.dosha_id === 'pitru') {
    if (!d.is_present) {
      return 'सूर्य अथवा नवम भाव पर कोई प्रमुख पाप प्रभाव नहीं है।';
    }
    return d.explanation
      .split('; ')
      .map((item) => {
        let s = item;
        s = s.replace(/Sun conjunct Saturn/g, 'सूर्य-शनि युति');
        s = s.replace(/Sun conjunct Rahu/g, 'सूर्य-राहु युति');
        s = s.replace(/Sun conjunct Ketu/g, 'सूर्य-केतु युति');
        s = s.replace(/Sun aspected by Saturn/g, 'सूर्य पर शनि की दृष्टि');
        s = s.replace(/Sun aspected by Rahu/g, 'सूर्य पर राहु की दृष्टि');
        s = s.replace(/Rahu\/Ketu occupying 9th house/g, 'नवम भाव में राहु/केतु');
        s = s.replace(/9th lord \((.+)\) conjunct Saturn/g, 'नवमेश ($1) और शनि की युति');
        s = s.replace(/9th lord \((.+)\) conjunct Rahu/g, 'नवमेश ($1) और राहु की युति');
        s = s.replace(/\bSun\b/g, 'सूर्य')
             .replace(/\bMoon\b/g, 'चन्द्र')
             .replace(/\bMars\b/g, 'मंगल')
             .replace(/\bMercury\b/g, 'बुध')
             .replace(/\bJupiter\b/g, 'गुरु')
             .replace(/\bVenus\b/g, 'शुक्र')
             .replace(/\bSaturn\b/g, 'शनि');
        return s;
      })
      .join('; ');
  }

  if (d.dosha_id === 'guru_chandala') {
    if (!d.is_present) {
      return 'बृहस्पति राहु या केतु की युति से मुक्त है।';
    }
    return d.explanation
      .replace(/Jupiter is conjunct (\w+) in (\w+)\./, 'बृहस्पति $2 राशि में $1 के साथ युत है।')
      .replace(/\bRahu\b/g, 'राहु')
      .replace(/\bKetu\b/g, 'केतु');
  }

  if (d.dosha_id === 'shrapit') {
    if (!d.is_present) {
      return 'शनि और राहु अलग-अलग राशियों में स्थित हैं।';
    }
    return d.explanation
      .replace(/Saturn and Rahu occupy the same sign \((.+)\)\./, 'शनि और राहु एक ही राशि ($1) में स्थित हैं।');
  }

  if (d.dosha_id === 'ganda_moola') {
    if (!d.is_present) {
      return d.explanation
        .replace(/Moon is in Nakshatra (\d+) \(not a junction sandhi\)\. Free from Ganda Moola\./,
          'चन्द्रमा नक्षत्र $1 में स्थित है (संधि नक्षत्र नहीं)। गण्ड मूल दोष से मुक्त।');
    }
    return d.explanation
      .replace(/Moon is in junction nakshatra (.+)\./, 'चन्द्रमा संधि नक्षत्र $1 में स्थित है।');
  }

  return d.explanation;
}

function translateYogaExplanation(exp: string, lang: 'en' | 'hi'): string {
  if (lang !== 'hi' || !exp) return exp;
  let s = exp;
  s = s.replace(/Sun and Mercury occupy the same sign \((.+)\)\./, 'सूर्य और बुध एक ही राशि ($1) में युत हैं (बुधादित्य योग)।');
  s = s.replace(/Moon and Mars are conjunct in the same sign\./, 'चन्द्रमा और मंगल एक ही राशि में युत हैं (चन्द्र-मंगल योग)।');
  s = s.replace(/Jupiter is in (\d+)th house \(Kendra\) from natal Moon\./, 'बृहस्पति जन्म चन्द्र से $1वें भाव (केन्द्र) में स्थित है (गजकेसरी योग)।');
  s = s.replace(/Lord of H(\d+) \((.+)\) occupies dusthana house H(\d+)\./, 'भाव $1 का स्वामी ($2) दुस्थान भाव H$3 में स्थित है (विपरीत राजयोग)।');
  s = s.replace(/(.+) is in Kendra \(H(\d+)\) in sign (.+) \(own\/exalted\)\./, '$1 केन्द्र भाव (H$2) में अपनी $3 राशि (स्व/उच्च) में स्थित है।');
  s = s.replace(/Lords of 9th \((.+)\) and 10th \((.+)\) are conjunct or mutually aspecting\./, 'नवमेश ($1) व दशमेश ($2) की युति अथवा परस्पर दृष्टि है (धर्म-कर्माधिपति योग)।');
  s = s.replace(/Kendra lord H(\d+) \((.+)\) and Trikona lord H(\d+) \((.+)\) associate\./, 'केन्द्रेश H$1 ($2) व त्रिकोणेश H$3 ($4) का सम्बन्ध है (राजयोग)।');
  s = s.replace(/Lord of H(\d+) \((.+)\) and Lord of H(\d+) \((.+)\) associate\./, 'भाव $1 के स्वामी ($2) और भाव $3 के स्वामी ($4) का सम्बन्ध है (धन योग)।');
  s = s.replace(/Mutual exchange of signs between lord of H(\d+) \((.+)\) and lord of H(\d+) \((.+)\)\./, 'भाव $1 के स्वामी ($2) और भाव $3 के स्वामी ($4) के मध्य राशि परिवर्तन है।');
  s = s.replace(/All natural benefics \(Jupiter, Venus, Mercury\) occupy upachayas from (.+)\./, 'सभी नैसर्गिक शुभ ग्रह (गुरु, शुक्र, बुध) $1 से उपचय भावों में स्थित हैं (वसुमति योग)।');
  s = s.replace(/Only benefic planet\(s\) \((.+)\) occupy 10th house from (.+)\./, '$2 से दशम भाव में केवल शुभ ग्रह ($1) स्थित हैं (अमला योग)।');
  s = s.replace(/Planets occupy both 2nd \((.+)\) and 12th \((.+)\) from Moon\./, 'चन्द्रमा से द्वितीय ($1) और द्वादश ($2) दोनों भावों में ग्रह स्थित हैं (दुरुधरा योग)।');
  s = s.replace(/Planet\(s\) \((.+)\) occupy 2nd house from Moon\./, 'चन्द्रमा से द्वितीय भाव में ग्रह ($1) स्थित हैं (सुनफा योग)।');
  s = s.replace(/Planet\(s\) \((.+)\) occupy 12th house from Moon\./, 'चन्द्रमा से द्वादश भाव में ग्रह ($1) स्थित हैं (अनफा योग)।');
  s = s.replace(/No non-Sun planets in 1st, 2nd, or 12th from Moon; cancelled by Kendra occupation\./, 'चन्द्र से 1, 2 या 12 में कोई ग्रह नहीं; केन्द्र में ग्रह होने से केमद्रुम निरस्त।');
  s = s.replace(/Planets occupy both 2nd \((.+)\) and 12th \((.+)\) from Sun\./, 'सूर्य से द्वितीय ($1) और द्वादश ($2) दोनों भावों में ग्रह स्थित हैं (उभयचरी योग)।');
  s = s.replace(/Planet\(s\) \((.+)\) in 2nd from Sun\./, 'सूर्य से द्वितीय भाव में ग्रह ($1) स्थित हैं (वेशि योग)।');
  s = s.replace(/Planet\(s\) \((.+)\) in 12th from Sun\./, 'सूर्य से द्वादश भाव में ग्रह ($1) स्थित हैं (वाशि योग)।');
  s = s.replace(/Debilitation of (.+) cancelled by: (.+)\./, '$1 का नीच भंग: $2।');

  s = s.replace(/\bSun\b/g, 'सूर्य')
       .replace(/\bMoon\b/g, 'चन्द्र')
       .replace(/\bMars\b/g, 'मंगल')
       .replace(/\bMercury\b/g, 'बुध')
       .replace(/\bJupiter\b/g, 'गुरु')
       .replace(/\bVenus\b/g, 'शुक्र')
       .replace(/\bSaturn\b/g, 'शनि')
       .replace(/\bRahu\b/g, 'राहु')
       .replace(/\bKetu\b/g, 'केतु');

  return s;
}

export const YogasTab: React.FC<YogasTabProps> = ({ kundaliId, lang = 'en' }) => {
  const [data, setData] = useState<YogasDoshasReport | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Named Settings State
  const [manglikRefs, setManglikRefs] = useState<string[]>(['lagna', 'moon']);
  const [manglikHouseScheme, setManglikHouseScheme] = useState<'south' | 'north'>('south');
  const [applyExceptions, setApplyExceptions] = useState<boolean>(true);

  // Group filter for yogas
  const [selectedGroup, setSelectedGroup] = useState<string>('all');

  useEffect(() => {
    let isMounted = true;
    const fetchYogas = async () => {
      setLoading(true);
      setError(null);
      try {
        const housesStr = manglikHouseScheme === 'south' ? '1,2,4,7,8,12' : '1,4,7,8,12';
        const refsStr = manglikRefs.join(',');
        const url = `${API_BASE}/kundalis/${kundaliId}/yogas?manglik_refs=${encodeURIComponent(refsStr)}&manglik_houses=${encodeURIComponent(housesStr)}&apply_exceptions=${applyExceptions}`;
        const res = await fetch(url);
        if (!res.ok) {
          throw new Error(`Failed to load yogas and doshas (Status: ${res.status})`);
        }
        const json: YogasDoshasReport = await res.json();
        if (isMounted) {
          setData(json);
        }
      } catch (err: any) {
        if (isMounted) {
          setError(err.message || 'Error fetching yogas and doshas');
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchYogas();
    return () => {
      isMounted = false;
    };
  }, [kundaliId, manglikRefs, manglikHouseScheme, applyExceptions]);

  const toggleRef = (ref: string) => {
    if (manglikRefs.includes(ref)) {
      if (manglikRefs.length > 1) {
        setManglikRefs(manglikRefs.filter((r) => r !== ref));
      }
    } else {
      setManglikRefs([...manglikRefs, ref]);
    }
  };

  if (loading) {
    return (
      <div style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        {lang === 'hi' ? 'योग एवं दोषों की गणना हो रही है...' : 'Evaluating classical yogas and doshas...'}
      </div>
    );
  }

  if (error || !data) {
    return (
      <div style={{ padding: 'var(--space-4)', color: 'var(--danger)', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <AlertCircle size={18} />
        <span>{error || 'Failed to load report'}</span>
      </div>
    );
  }

  // Groupings required: Raja, Dhana, Pancha Mahapurusha, Gaja Kesari, Vipareeta, Parivartana, Neecha Bhanga, others
  const GROUPS_ORDER = [
    'Raja',
    'Dhana',
    'Pancha Mahapurusha',
    'Gaja Kesari',
    'Vipareeta',
    'Parivartana',
    'Neecha Bhanga',
    'others',
  ];

  const groupedYogas = GROUPS_ORDER.map((grp) => ({
    group: grp,
    yogas: data.active_yogas.filter((y) => y.group.toLowerCase() === grp.toLowerCase()),
  })).filter((g) => g.yogas.length > 0);

  const displayedGroups = selectedGroup === 'all'
    ? groupedYogas
    : groupedYogas.filter((g) => g.group.toLowerCase() === selectedGroup.toLowerCase());

  return (
    <div className="workbench-section-stack">
      {/* 1. Header Banner & Preregistered Principle */}
      <div className="panel" style={{ padding: 'var(--space-3)', display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
          <div>
            <h3 style={{ margin: 0, fontSize: '15px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sparkles size={16} style={{ color: 'var(--accent)' }} />
              {lang === 'hi' ? 'वैदिक योग एवं दोष विश्लेषण' : 'Classical Yogas & Doshas Engine'}
            </h3>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '2px' }}>
              {lang === 'hi'
                ? 'केवल प्रामाणिक संस्कृत श्लोकों पर आधारित योग जिनकी शर्तें पूर्ण हैं। कोई फलित या भविष्यवाणियां नहीं।'
                : 'Condition-validated canonical yogas cited with chapter and verse. Strictly no scores or predictions.'}
            </div>
          </div>
          <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
            <span className="badge">
              {lang === 'hi' ? `सक्रिय योग: ${data.active_yogas.length}` : `Active Yogas: ${data.active_yogas.length}`}
            </span>
            <span className="badge">
              {lang === 'hi' ? `छोड़े गए PyJHora योग: ${data.skipped_yogas_count}` : `Skipped PyJHora: ${data.skipped_yogas_count}`}
            </span>
          </div>
        </div>

        <div className="info-banner-note" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Info size={14} style={{ color: 'var(--accent)', flexShrink: 0 }} />
          <span>
            {lang === 'hi'
              ? 'सिद्धांत: सभी योग केवल शास्त्रीय ग्रंथोक्त दावे हैं (Textual claims, not validated)। शोध में इनकी कोई सांख्यिकीय पुष्टि नहीं हुई है।'
              : 'Protocol Notice: All classical combinations carry the mandatory label "textual claim, not validated". Zero predictive efficacy asserted.'}
          </span>
        </div>
      </div>

      {/* 2. Classical Doshas Assessment Card */}
      <div className="panel" style={{ padding: 'var(--space-3)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
          <h4 style={{ margin: 0, fontSize: '13.5px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldAlert size={15} style={{ color: 'var(--accent)' }} />
            {lang === 'hi' ? 'षड् दोष विश्लेषण (6 Classical Doshas)' : 'Classical Doshas Assessment'}
          </h4>

          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: 'var(--text-muted)' }}>
              <span>{lang === 'hi' ? 'मांगलिक आधार:' : 'Manglik Refs:'}</span>
              <div className="segmented-group">
                {(['lagna', 'moon', 'venus'] as const).map((r) => (
                  <button
                    key={r}
                    type="button"
                    className="segmented-btn"
                    aria-pressed={manglikRefs.includes(r)}
                    onClick={() => toggleRef(r)}
                  >
                    {r.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>

            <button
              type="button"
              onClick={() => setManglikHouseScheme(manglikHouseScheme === 'south' ? 'north' : 'south')}
              style={{ padding: '3px 8px', fontSize: '11px', background: 'var(--surface-2)' }}
            >
              {manglikHouseScheme === 'south' ? 'Houses: 1,2,4,7,8,12 (South/BPHS)' : 'Houses: 1,4,7,8,12 (North)'}
            </button>

            <label style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: 'var(--text-muted)', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={applyExceptions}
                onChange={(e) => setApplyExceptions(e.target.checked)}
              />
              <span>{lang === 'hi' ? 'अपवाद (Exceptions)' : 'Apply Exceptions'}</span>
            </label>
          </div>
        </div>

        {/* Doshas Grid */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
            gap: 'var(--space-3)',
          }}
        >
          {Object.entries(data.doshas).map(([k, d]) => {
            const isPresent = d.is_present;
            return (
              <div
                key={k}
                style={{
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius)',
                  padding: 'var(--space-3)',
                  background: isPresent ? 'var(--surface-2)' : 'var(--surface)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontWeight: 600, fontSize: '13px' }}>
                    {lang === 'hi' ? d.name_hi : d.name}
                  </span>
                  <span
                    style={{
                      fontSize: '11px',
                      padding: '2px 6px',
                      borderRadius: 'var(--radius)',
                      fontWeight: 600,
                      whiteSpace: 'nowrap',
                      background: isPresent ? 'var(--danger-bg, #f8d7da)' : 'var(--success-bg, #d4edda)',
                      color: isPresent ? 'var(--danger)' : 'var(--success)',
                      border: `1px solid ${isPresent ? 'var(--danger)' : 'var(--success)'}`,
                    }}
                  >
                    {isPresent ? (lang === 'hi' ? 'विद्यमान (Present)' : 'PRESENT') : (lang === 'hi' ? 'अनुपस्थित (Absent)' : 'ABSENT')}
                  </span>
                </div>

                <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: '1.4' }}>
                  {translateDoshaExplanation(d, lang)}
                </div>

                {d.exceptions_triggered && d.exceptions_triggered.length > 0 && (
                  <div style={{ fontSize: '11px', color: 'var(--accent)', background: 'var(--surface)', padding: '3px 6px', borderRadius: 'var(--radius)', border: '1px solid var(--border)' }}>
                    <strong>{lang === 'hi' ? 'सक्रिय अपवाद: ' : 'Exception: '}</strong>
                    {d.exceptions_triggered.map((e) => (lang === 'hi' ? EXCEPTION_MAP_HI[e] || e : e)).join(', ')}
                  </div>
                )}

                <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between', borderTop: '1px solid var(--border)', paddingTop: '4px', marginTop: 'auto' }}>
                  <span>{d.chapter_verse}</span>
                  <span style={{ fontStyle: 'italic' }}>
                    {lang === 'hi' ? CLAIM_LABELS_HI[d.claim_label] || d.claim_label : d.claim_label}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* 3. Group Filter & Yogas Section */}
      <div
        style={{
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
          padding: 'var(--space-4)',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
          <h4 style={{ fontSize: '14px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}>
            <BookOpen size={16} style={{ color: 'var(--accent)' }} />
            {lang === 'hi' ? 'सक्रिय योग (Active Yogas by Group)' : 'Active Classical Yogas'}
          </h4>

          {/* Group Filter Chips */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexWrap: 'wrap' }}>
            <Filter size={12} style={{ color: 'var(--text-muted)' }} />
            <button
              type="button"
              onClick={() => setSelectedGroup('all')}
              style={{
                padding: '2px 8px',
                fontSize: '11px',
                borderRadius: 'var(--radius)',
                border: '1px solid var(--border)',
                background: selectedGroup === 'all' ? 'var(--accent)' : 'var(--surface-2)',
                color: selectedGroup === 'all' ? 'var(--accent-text)' : 'var(--text)',
                cursor: 'pointer',
              }}
            >
              {lang === 'hi' ? 'सभी (All)' : 'All'}
            </button>
            {GROUPS_ORDER.map((grp) => {
              const count = data.active_yogas.filter((y) => y.group.toLowerCase() === grp.toLowerCase()).length;
              if (count === 0) return null;
              return (
                <button
                  key={grp}
                  type="button"
                  onClick={() => setSelectedGroup(grp.toLowerCase())}
                  style={{
                    padding: '2px 8px',
                    fontSize: '11px',
                    borderRadius: 'var(--radius)',
                    border: '1px solid var(--border)',
                    background: selectedGroup === grp.toLowerCase() ? 'var(--accent)' : 'var(--surface-2)',
                    color: selectedGroup === grp.toLowerCase() ? 'var(--accent-text)' : 'var(--text)',
                    cursor: 'pointer',
                  }}
                >
                  {grp} ({count})
                </button>
              );
            })}
          </div>
        </div>

        {/* Display Grouped Cards */}
        {displayedGroups.length === 0 ? (
          <div style={{ padding: 'var(--space-4)', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
            {lang === 'hi' ? 'इस श्रेणी में कोई सक्रिय योग नहीं मिला।' : 'No active yogas found in selected group.'}
          </div>
        ) : (
          displayedGroups.map((groupObj) => (
            <div key={groupObj.group} style={{ marginBottom: 'var(--space-4)' }}>
              <div
                style={{
                  fontSize: '12.5px',
                  fontWeight: 600,
                  color: 'var(--accent)',
                  paddingBottom: 'var(--space-1)',
                  borderBottom: '1px solid var(--border)',
                  marginBottom: 'var(--space-2)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <span>{groupObj.group}</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 400 }}>
                  ({groupObj.yogas.length} {groupObj.yogas.length === 1 ? 'yoga' : 'yogas'})
                </span>
              </div>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
                  gap: 'var(--space-3)',
                }}
              >
                {groupObj.yogas.map((y) => (
                  <div
                    key={y.id}
                    style={{
                      border: '1px solid var(--border)',
                      borderRadius: 'var(--radius)',
                      padding: 'var(--space-3)',
                      background: 'var(--surface-2)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '6px',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 600, fontSize: '13px' }}>
                        {lang === 'hi' ? y.name_hi : y.name}
                      </span>
                      <span
                        style={{
                          fontSize: '10.5px',
                          padding: '1px 6px',
                          borderRadius: 'var(--radius)',
                          background: 'var(--surface)',
                          border: '1px solid var(--border)',
                          color: 'var(--text-muted)',
                        }}
                      >
                        {lang === 'hi' ? CONFIDENCE_LABELS_HI[y.confidence_label] || y.confidence_label : y.confidence_label}
                      </span>
                    </div>

                    {/* Source Quote */}
                    {y.source_quote && (
                    <div
                      style={{
                        fontSize: '11.5px',
                        fontStyle: 'italic',
                        color: 'var(--text)',
                        background: 'var(--surface)',
                        padding: '4px 8px',
                        borderRadius: 'var(--radius)',
                        borderLeft: '2px solid var(--accent)',
                      }}
                    >
                      "{y.source_quote}"
                    </div>
                    )}
                    {y.source_status === 'unverified' && (
                      <span className="badge" style={{ fontSize: '9.5px', alignSelf: 'flex-start', color: 'var(--text-muted)' }}>
                        source not verified
                      </span>
                    )}

                    {/* Evidence & Occurrence in this Chart */}
                    <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', lineHeight: '1.4' }}>
                      <strong>{lang === 'hi' ? 'कुण्डली प्रमाण: ' : 'Evidence: '}</strong>
                      {translateYogaExplanation(y.explanation, lang)}
                    </div>

                    {/* Footer citation & mandatory label */}
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        fontSize: '10.5px',
                        color: 'var(--text-muted)',
                        borderTop: '1px solid var(--border)',
                        paddingTop: '4px',
                        marginTop: 'auto',
                      }}
                    >
                      <span>{y.chapter_verse}</span>
                      <span
                        style={{
                          fontSize: '10px',
                          padding: '1px 5px',
                          borderRadius: 'var(--radius)',
                          background: 'var(--surface)',
                          border: '1px solid var(--border)',
                          fontWeight: 500,
                        }}
                      >
                        {lang === 'hi' ? CLAIM_LABELS_HI[y.claim_label] || y.claim_label : y.claim_label}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </div>

      {/* 4. Cancelled Yogas Section (Neecha Bhanga / Kemadruma / Combustion) */}
      {data.cancelled_yogas && data.cancelled_yogas.length > 0 && (
        <div
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius)',
            padding: 'var(--space-4)',
          }}
        >
          <h4 style={{ fontSize: '14px', fontWeight: 600, marginBottom: 'var(--space-2)', color: 'var(--text-muted)' }}>
            {lang === 'hi' ? 'निरस्त योग (Cancelled Combinations)' : 'Cancelled Combinations (Conditions Overridden)'}
          </h4>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-2)' }}>
            {data.cancelled_yogas.map((cy) => (
              <div
                key={cy.id}
                style={{
                  padding: 'var(--space-2) var(--space-3)',
                  border: '1px dashed var(--border)',
                  borderRadius: 'var(--radius)',
                  fontSize: '11.5px',
                  background: 'var(--surface-2)',
                }}
              >
                <div style={{ fontWeight: 600, color: 'var(--text)' }}>
                  {lang === 'hi' ? cy.name_hi : cy.name}
                </div>
                <div style={{ color: 'var(--text-muted)', marginTop: '2px' }}>
                  <strong>{lang === 'hi' ? 'निरस्तीकरण कारण: ' : 'Reason: '}</strong>
                  {lang === 'hi' ? CANCELLATION_REASONS_HI[cy.cancellation_reason || ''] || cy.cancellation_reason : cy.cancellation_reason}
                </div>
                <div style={{ fontSize: '10.5px', color: 'var(--text-muted)', marginTop: '4px' }}>
                  {cy.chapter_verse}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 5. Chart Facts & Skipped Catalog Info Panel (en/hi) */}
      <div
        style={{
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius)',
          padding: 'var(--space-4)',
        }}
      >
        <h4 style={{ fontSize: '13.5px', fontWeight: 600, marginBottom: 'var(--space-2)' }}>
          {lang === 'hi' ? 'योग एवं दोष प्रमाण व शास्त्रीय विवरण (Chart Facts & Scope)' : 'Chart Facts & Verification Scope'}
        </h4>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)', lineHeight: '1.5' }}>
          <p>
            {lang === 'hi'
              ? `इस कुण्डली में कुल ${data.total_canonical_evaluated} शास्त्रीय योगों की गणना की गई, जिनमें से ${data.active_yogas.length} योग सक्रिय हैं। PyJHora के 781 योगों में से बिना श्लोक-संदर्भ वाले ${data.skipped_yogas_count} द्वितीयक योगों को स्वेच्छा से सम्मिलित नहीं किया गया है।`
              : `Evaluated ${data.total_canonical_evaluated} canonical Parashari yogas; ${data.active_yogas.length} conditions satisfied. Rather than wholesale importing PyJHora's 781 parameterizations, exactly ${data.skipped_yogas_count} unverified secondary functions (curses, disease combinations, unreferenced variants) were explicitly skipped.`}
          </p>
          <div style={{ marginTop: '8px', fontSize: '11px' }}>
            <strong>{lang === 'hi' ? 'छोड़ी गई श्रेणियां: ' : 'Skipped PyJHora Categories: '}</strong>
            {data.skipped_categories.join(' • ')}
          </div>
        </div>
      </div>
    </div>
  );
};
