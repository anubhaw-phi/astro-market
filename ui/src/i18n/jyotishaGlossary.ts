export type Lang = 'en' | 'hi';

const GRAHA_HI: Record<string, string> = {
  sun: 'सूर्य',
  moon: 'चंद्र',
  mars: 'मंगल',
  mercury: 'बुध',
  jupiter: 'गुरु',
  venus: 'शुक्र',
  saturn: 'शनि',
  rahu: 'राहु',
  ketu: 'केतु',
  lagna: 'लग्न',
  ascendant: 'लग्न',
  asc: 'लग्न',
};

const RASHI_HI: Record<string, string> = {
  aries: 'मेष',
  mesha: 'मेष',
  taurus: 'वृषभ',
  vrishabha: 'वृषभ',
  gemini: 'मिथुन',
  mithuna: 'मिथुन',
  cancer: 'कर्क',
  karka: 'कर्क',
  leo: 'सिंह',
  simha: 'सिंह',
  virgo: 'कन्या',
  kanya: 'कन्या',
  libra: 'तुला',
  tula: 'तुला',
  scorpio: 'वृश्चिक',
  vrishchika: 'वृश्चिक',
  sagittarius: 'धनु',
  dhanu: 'धनु',
  capricorn: 'मकर',
  makara: 'मकर',
  aquarius: 'कुंभ',
  kumbha: 'कुंभ',
  pisces: 'मीन',
  meena: 'मीन',
};

const NAKSHATRA_HI: Record<string, string> = {
  ashwini: 'अश्विनी',
  bharani: 'भरणी',
  krittika: 'कृत्तिका',
  rohini: 'रोहिणी',
  mrigashira: 'मृगशिरा',
  ardra: 'आर्द्रा',
  punarvasu: 'पुनर्वसु',
  pushya: 'पुष्य',
  ashlesha: 'अश्लेषा',
  magha: 'मघा',
  'purva phalguni': 'पूर्वा फाल्गुनी',
  'uttara phalguni': 'उत्तरा फाल्गुनी',
  hasta: 'हस्त',
  chitra: 'चित्रा',
  swati: 'स्वाति',
  vishakha: 'विशाखा',
  anuradha: 'अनुराधा',
  jyeshtha: 'ज्येष्ठा',
  mula: 'मूल',
  moola: 'मूल',
  'purva ashadha': 'पूर्वाषाढ़ा',
  'uttara ashadha': 'उत्तराषाढ़ा',
  shravana: 'श्रवण',
  dhanishta: 'धनिष्ठा',
  shatabhisha: 'शतभिषा',
  'purva bhadrapada': 'पूर्वाभाद्रपद',
  'uttara bhadrapada': 'उत्तराभाद्रपद',
  revati: 'रेवती',
};

const DIGNITY_HI: Record<string, string> = {
  exalted: 'उच्च',
  moolatrikona: 'मूलत्रिकोण',
  'own sign': 'स्वराशि',
  own: 'स्वराशि',
  'great friend': 'अधिमित्र',
  'adhi mitra': 'अधिमित्र',
  friend: 'मित्र',
  mitra: 'मित्र',
  neutral: 'सम',
  sama: 'सम',
  enemy: 'शत्रु',
  shatru: 'शत्रु',
  'bitter enemy': 'अधिशत्रु',
  'adhi shatru': 'अधिशत्रु',
  debilitated: 'नीच',
  'neecha bhanga': 'नीचभंग',
  retrograde: 'वक्री',
  combust: 'अस्त',
  vargottama: 'वर्गोत्तम',
};

const STRENGTH_TIER_HI: Record<string, string> = {
  'very strong': 'अति बली',
  strong: 'बली',
  moderate: 'मध्यम',
  weak: 'निर्बल',
};

const AVASTHA_HI: Record<string, string> = {
  bala: 'बाल',
  kumara: 'कुमार',
  yuva: 'युवा',
  vriddha: 'वृद्ध',
  mrita: 'मृत',
  jagrata: 'जाग्रत',
  swapna: 'स्वप्न',
  sushupta: 'सुषुप्त',
};

const HOUSE_SHORT_HI: Record<number, string> = {
  1: 'भाव 1 तनु / स्वास्थ्य',
  2: 'भाव 2 धन / वाणी',
  3: 'भाव 3 सहज / पराक्रम',
  4: 'भाव 4 सुख / वाहन',
  5: 'भाव 5 सुत / बुद्धि',
  6: 'भाव 6 रिपु / रोग',
  7: 'भाव 7 युवती / विवाह',
  8: 'भाव 8 रंध्र / आयु',
  9: 'भाव 9 धर्म / भाग्य',
  10: 'भाव 10 कर्म / आजीविका',
  11: 'भाव 11 लाभ / आय',
  12: 'भाव 12 व्यय / विदेश',
};

const HOUSE_SHORT_EN: Record<number, string> = {
  1: 'H1 Self/Health',
  2: 'H2 Liquid Wealth',
  3: 'H3 Skills/Effort',
  4: 'H4 Home/Assets',
  5: 'H5 Intellect/Speculation',
  6: 'H6 Debt/Service',
  7: 'H7 Marriage/Partners',
  8: 'H8 Sudden Events',
  9: 'H9 Luck/Dharma',
  10: 'H10 Career',
  11: 'H11 Gains',
  12: 'H12 Expenses/Foreign',
};

export function formatGraha(name: string, lang: Lang | string = 'en'): string {
  if (lang !== 'hi' || !name) return name;
  return GRAHA_HI[name.trim().toLowerCase()] || name;
}

export function formatRashi(sign: string, lang: Lang | string = 'en'): string {
  if (lang !== 'hi' || !sign) return sign;
  return RASHI_HI[sign.trim().toLowerCase()] || sign;
}

export function formatNakshatra(nak: string, pada?: number | null, lang: Lang | string = 'en'): string {
  if (!nak) return '';
  const base = lang === 'hi' ? (NAKSHATRA_HI[nak.trim().toLowerCase()] || nak) : nak;
  if (pada !== undefined && pada !== null) {
    return lang === 'hi' ? `${base} (चरण ${pada})` : `${base} (Pada ${pada})`;
  }
  return base;
}

export function formatDignity(dignity: string, lang: Lang | string = 'en'): string {
  if (lang !== 'hi' || !dignity) return dignity;
  return DIGNITY_HI[dignity.trim().toLowerCase()] || dignity;
}

export function formatStrengthTier(tier: string, lang: Lang | string = 'en'): string {
  if (lang !== 'hi' || !tier) return tier;
  return STRENGTH_TIER_HI[tier.trim().toLowerCase()] || tier;
}

export function formatAvastha(avastha: string, lang: Lang | string = 'en'): string {
  if (lang !== 'hi' || !avastha) return avastha;
  return AVASTHA_HI[avastha.trim().toLowerCase()] || avastha;
}

export function formatHouseShort(houseNum: number, lang: Lang | string = 'en'): string {
  if (lang === 'hi') return HOUSE_SHORT_HI[houseNum] || `भाव ${houseNum}`;
  return HOUSE_SHORT_EN[houseNum] || `H${houseNum}`;
}

const KARANA_HI: Record<string, string> = {
  bava: 'बव',
  balava: 'बालव',
  kaulava: 'कौलव',
  taitila: 'तैतिल',
  gara: 'गर',
  garaja: 'गरज',
  vanija: 'वणिज',
  vishti: 'विष्टि (भद्रा)',
  bhadra: 'भद्रा',
  shakuni: 'शकुनि',
  chatushpada: 'चतुष्पाद',
  naga: 'नाग',
  kimstughna: 'किंस्तुघ्न',
};

const YOGINI_HI: Record<string, string> = {
  mangala: 'मंगला',
  pingala: 'पिंगला',
  dhanya: 'धान्या',
  bhramari: 'भ्रामरी',
  bhadrika: 'भद्रिका',
  ulka: 'उल्का',
  siddha: 'सिद्धा',
  sankata: 'संकटा',
};

export function formatKarana(karana: string, lang: Lang | string = 'en'): string {
  if (lang !== 'hi' || !karana) return karana;
  return KARANA_HI[karana.trim().toLowerCase()] || karana;
}

export function formatYogini(name: string, lang: Lang | string = 'en'): string {
  if (lang !== 'hi' || !name) return name;
  return YOGINI_HI[name.trim().toLowerCase()] || name;
}

const GRAHA_SHORT_HI: Record<string, string> = {
  sun: 'सू',
  moon: 'चं',
  mars: 'मं',
  mercury: 'बु',
  jupiter: 'गु',
  venus: 'शु',
  saturn: 'श',
  rahu: 'रा',
  ketu: 'के',
  lagna: 'लग्न',
  asc: 'लग्न',
  ascendant: 'लग्न',
};

const GRAHA_SHORT_EN: Record<string, string> = {
  sun: 'Su',
  moon: 'Mo',
  mars: 'Ma',
  mercury: 'Me',
  jupiter: 'Ju',
  venus: 'Ve',
  saturn: 'Sa',
  rahu: 'Ra',
  ketu: 'Ke',
  lagna: 'Asc',
  asc: 'Asc',
  ascendant: 'Asc',
};

export function formatGrahaShort(planetId: string, lang: Lang | string = 'en'): string {
  const key = (planetId || '').trim().toLowerCase();
  if (lang === 'hi') return GRAHA_SHORT_HI[key] ?? planetId.slice(0, 2);
  return GRAHA_SHORT_EN[key] ?? planetId.slice(0, 2);
}
