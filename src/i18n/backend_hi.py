"""Backend Hindi (Devanagari) localization dictionaries for Jyotisha & Workbench outputs."""

GRAHA_HI = {
    "Sun": "सूर्य",
    "Moon": "चंद्र",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "गुरु",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु",
    "Lagna": "लग्न",
}

RASHI_HI = {
    "Aries": "मेष",
    "Taurus": "वृषभ",
    "Gemini": "मिथुन",
    "Cancer": "कर्क",
    "Leo": "सिंह",
    "Virgo": "कन्या",
    "Libra": "तुला",
    "Scorpio": "वृश्चिक",
    "Sagittarius": "धनु",
    "Capricorn": "मकर",
    "Aquarius": "कुंभ",
    "Pisces": "मीन",
}

DIGNITY_HI = {
    "Exalted": "उच्च",
    "Moolatrikona": "मूलत्रिकोण",
    "Own Sign": "स्वराशि",
    "Great Friend": "अधिमित्र",
    "Friend": "मित्र",
    "Neutral": "सम",
    "Enemy": "शत्रु",
    "Bitter Enemy": "अधिशत्रु",
    "Debilitated": "नीच",
    "Neecha Bhanga": "नीचभंग",
}

STRENGTH_TIER_HI = {
    "Very Strong": "अति बली",
    "Strong": "बली",
    "Moderate": "मध्यम",
    "Weak": "निर्बल",
    "Weak / Afflicted": "निर्बल / पीड़ित",
}

WORKBENCH_TERMS_HI = {
    "Neutral Baseline": "सामान्य आधार",
    "Sade Sati / Dhaiya": "साढ़ेसाती / ढैय्या",
    "Double Transit": "द्वि-गोचर",
    "Double Transit (Ju + Sa)": "द्वि-गोचर (गुरु + शनि)",
    "Muntha Placement": "मुंथा स्थिति",
    "Varsheshwara": "वर्षेश्वर",
    "Active Mudda Dasha": "सक्रिय मुद्दा दशा",
    "Nadi ±3°": "नाड़ी ±3°",
    "Disciplined / Effort-Driven": "अनुशासित / परिश्रम-प्रधान",
    "Grace / Benefic-Aligned": "शुभ / सौम्य-प्रधान",
    "Turbulent / Friction-Prone": "संघर्षपूर्ण / अवरोध-प्रधान",
    "Balanced / Mixed": "संतुलित / मिश्रित",
    "Yogakaraka Proxy": "योगकारक प्रतिनिधि",
    "Dispositor Shadbala & Dignity": "राशिस्वामी षड्बल एवं स्थिति",
    "D1 Sign Dignity": "D1 राशि स्थिति",
    "House Placement & SAV Potency": "भाव स्थिति एवं SAV क्षमता",
    "D9 Navamsha Dignity & Graha Drishti": "D9 नवांश एवं ग्रह दृष्टि",
}


def localize_term(term: str, lang: str = "en") -> str:
    """Translate a known Jyotisha or Workbench term to Hindi when lang == 'hi'."""
    if lang != "hi" or not term:
        return term
    for mapping in (
        WORKBENCH_TERMS_HI,
        STRENGTH_TIER_HI,
        DIGNITY_HI,
        GRAHA_HI,
        RASHI_HI,
    ):
        if term in mapping:
            return mapping[term]
    return term
