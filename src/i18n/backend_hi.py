"""Backend practical/conversational Hindi (व्यावहारिक हिंदी) localization dictionaries."""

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
    "Great Friend": "परम मित्र",
    "Friend": "मित्र",
    "Neutral": "सम (तटस्थ)",
    "Enemy": "शत्रु",
    "Bitter Enemy": "कट्टर शत्रु",
    "Debilitated": "नीच",
    "Neecha Bhanga": "नीचभंग",
}

STRENGTH_TIER_HI = {
    "Very Strong": "बहुत मजबूत",
    "Strong": "मजबूत",
    "Moderate": "मध्यम",
    "Weak": "कमजोर",
    "Weak / Afflicted": "कमजोर / पीड़ित",
    "Deficit": "कम",
}

WORKBENCH_TERMS_HI = {
    "Neutral Baseline": "सामान्य आधार",
    "Sade Sati / Dhaiya": "साढ़ेसाती / ढैय्या",
    "Double Transit": "डबल ट्रांजिट (दोहरा गोचर)",
    "Double Transit (Ju + Sa)": "डबल ट्रांजिट (गुरु + शनि)",
    "Muntha Placement": "मुंथा की स्थिति",
    "Varsheshwara": "वर्षेश्वर (साल का स्वामी)",
    "Active Mudda Dasha": "वर्तमान मुद्दा दशा",
    "Nadi ±3°": "नाड़ी ±3°",
    "Favorable Window": "अनुकूल समय",
    "Caution / High Friction": "सावधानी का समय",
    "Mixed / Selective": "मिला-जुला समय",
    "Disciplined / Effort-Driven": "मेहनत और अनुशासन से सफलता",
    "Grace / Benefic-Aligned": "शुभ और आसान सहयोग",
    "Turbulent / Friction-Prone": "रुकावट और संघर्ष वाला",
    "Balanced / Mixed": "मिला-जुला और संतुलित",
    "Yogakaraka Proxy": "योगकारक सहयोगी",
    "Dispositor Shadbala & Dignity": "राशि स्वामी की ताकत और स्थिति",
    "D1 Sign Dignity": "D1 राशि में स्थिति",
    "House Placement & SAV Potency": "भाव की स्थिति और SAV क्षमता",
    "D9 Navamsha Dignity & Graha Drishti": "D9 नवांश और ग्रह दृष्टि",
    "Empty": "खाली",
}


def localize_term(term: str, lang: str = "en") -> str:
    """Translate a known Jyotisha or Workbench term to conversational Hindi when lang == 'hi'."""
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
        title_t = term.strip().title()
        if title_t in mapping:
            return mapping[title_t]
    return term
