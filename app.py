import streamlit as st
import os
import swisseph as swe
import pandas as pd
import matplotlib.pyplot as plt
import streamlit.components.v1 as components
from io import BytesIO
from matplotlib.patches import Polygon
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

st.set_page_config(page_title="HK Vedic Astrology Engine V4", page_icon="🪐", layout="wide")

SIGNS = ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"]
NAKSHATRAS = ["अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा", "पुनर्वसु", "पुष्य", "आश्लेषा", "मघा", "पूर्वा फाल्गुनी", "उत्तरा फाल्गुनी", "हस्त", "चित्रा", "स्वाती", "विशाखा", "अनुराधा", "ज्येष्ठा", "मूल", "पूर्वाषाढ़ा", "उत्तराषाढ़ा", "श्रवण", "धनिष्ठा", "शतभिषा", "पूर्वाभाद्रपद", "उत्तराभाद्रपद", "रेवती"]
PLANETS = [("सूर्य", swe.SUN), ("चंद्र", swe.MOON), ("मंगल", swe.MARS), ("बुध", swe.MERCURY), ("गुरु", swe.JUPITER), ("शुक्र", swe.VENUS), ("शनि", swe.SATURN), ("राहु (True)", swe.TRUE_NODE)]
DASHA_LORDS = ["केतु", "शुक्र", "सूर्य", "चंद्र", "मंगल", "राहु", "गुरु", "शनि", "बुध"]
DASHA_YEARS = {"केतु": 7, "शुक्र": 20, "सूर्य": 6, "चंद्र": 10, "मंगल": 7, "राहु": 18, "गुरु": 16, "शनि": 19, "बुध": 17}
NAK_LEN = 360.0 / 27.0
DAYS_PER_YEAR = 365.2425


def norm360(x): return x % 360.0

def sign_name(lon): return SIGNS[int(norm360(lon) // 30)]

def deg_in_sign(lon): return norm360(lon) % 30.0

def dms(value):
    d = int(value); mf = (value - d) * 60; m = int(mf); sec = (mf - m) * 60
    return f"{d:02d}° {m:02d}' {sec:04.1f}\""

def nakshatra_info(lon):
    x = norm360(lon); idx = min(26, int(x / NAK_LEN)); within = x - idx * NAK_LEN
    pada = min(4, int(within / (NAK_LEN / 4)) + 1)
    return NAKSHATRAS[idx], pada, idx, within / NAK_LEN

def divisional_sign(lon, division):
    """Parashari sign mapping for D1, D7, D9, D10 and D12."""
    rashi = int(norm360(lon) // 30)
    part = min(division - 1, int((norm360(lon) % 30) / (30 / division)))
    if division == 1: start = rashi
    elif division == 9:
        modality = rashi % 3
        start = rashi if modality == 0 else (rashi + 8) % 12 if modality == 1 else (rashi + 4) % 12
    elif division == 7:
        start = rashi if rashi % 2 == 0 else (rashi + 6) % 12
    elif division == 10:
        start = rashi if rashi % 2 == 0 else (rashi + 8) % 12
    elif division == 12: start = rashi
    else: raise ValueError("Unsupported divisional chart")
    return (start + part) % 12

def get_positions(jd_ut):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_MOSEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    out, longs = [], {}
    for name, body in PLANETS:
        xx, _ = swe.calc_ut(jd_ut, body, flags); lon = norm360(xx[0]); longs[name] = lon
        nak, pada, _, _ = nakshatra_info(lon)
        out.append({"ग्रह": name, "राशि": sign_name(lon), "अंश": dms(deg_in_sign(lon)), "निरयन देशांतर°": round(lon, 6), "नक्षत्र": nak, "पाद": pada, "गति°/दिन": round(xx[3], 6), "वक्री": "हाँ" if xx[3] < 0 else "नहीं"})
    ketu = norm360(longs["राहु (True)"] + 180); nak, pada, _, _ = nakshatra_info(ketu); longs["केतु"] = ketu
    out.append({"ग्रह": "केतु", "राशि": sign_name(ketu), "अंश": dms(deg_in_sign(ketu)), "निरयन देशांतर°": round(ketu, 6), "नक्षत्र": nak, "पाद": pada, "गति°/दिन": None, "वक्री": "हाँ (परंपरागत)"})
    return out, longs

def get_ascendant(jd_ut, lat, lon):
    _, ascmc = swe.houses_ex(jd_ut, lat, lon, b'W', swe.FLG_SIDEREAL)
    return norm360(ascmc[0])

def build_dasha_tree(moon_lon, birth_utc):
    """Build Vimshottari periods, clipping the birth Mahadasha/Antardasha at birth."""
    _, _, nak_idx, frac_elapsed = nakshatra_info(moon_lon)
    first_lord = DASHA_LORDS[nak_idx % 9]
    first_idx = DASHA_LORDS.index(first_lord)
    balance = DASHA_YEARS[first_lord] * (1 - frac_elapsed)
    elapsed_first_md = DASHA_YEARS[first_lord] - balance
    md_rows, ad_map, pd_map = [], {}, {}
    md_cursor = birth_utc
    for i in range(9):
        md = DASHA_LORDS[(first_idx + i) % 9]
        md_years = balance if i == 0 else DASHA_YEARS[md]
        md_end = md_cursor + timedelta(days=md_years * DAYS_PER_YEAR)
        md_rows.append({"महादशा": md, "अवधि (वर्ष)": round(md_years, 4), "आरंभ": md_cursor, "समाप्ति": md_end})

        # For the birth MD, reconstruct its nominal start to locate the running AD.
        nominal_md_start = birth_utc - timedelta(days=elapsed_first_md * DAYS_PER_YEAR) if i == 0 else md_cursor
        ad_rows = []
        ad_cursor = nominal_md_start
        ad_start_idx = DASHA_LORDS.index(md)
        for j in range(9):
            ad = DASHA_LORDS[(ad_start_idx + j) % 9]
            full_ad_years = DASHA_YEARS[md] * DASHA_YEARS[ad] / 120.0
            ad_end = ad_cursor + timedelta(days=full_ad_years * DAYS_PER_YEAR)
            visible_start = max(ad_cursor, birth_utc) if i == 0 else ad_cursor
            if ad_end > visible_start:
                ad_rows.append({"अंतर्दशा": ad, "अवधि (वर्ष)": (ad_end-visible_start).total_seconds()/(DAYS_PER_YEAR*86400), "आरंभ": visible_start, "समाप्ति": ad_end})

            # Generate full Pratyantardasha cycle, clipping only the period active at birth.
            pd_rows = []
            pd_cursor = ad_cursor
            pd_start_idx = DASHA_LORDS.index(ad)
            for k in range(9):
                pd = DASHA_LORDS[(pd_start_idx + k) % 9]
                pd_years = full_ad_years * DASHA_YEARS[pd] / 120.0
                pd_end = pd_cursor + timedelta(days=pd_years * DAYS_PER_YEAR)
                pd_visible_start = max(pd_cursor, birth_utc) if i == 0 else pd_cursor
                if pd_end > pd_visible_start:
                    pd_rows.append({"प्रत्यंतर": pd, "अवधि (वर्ष)": (pd_end-pd_visible_start).total_seconds()/(DAYS_PER_YEAR*86400), "आरंभ": pd_visible_start, "समाप्ति": pd_end})
                pd_cursor = pd_end
            pd_map[(md, ad)] = pd_rows
            ad_cursor = ad_end
        ad_map[md] = ad_rows
        md_cursor = md_end
    return md_rows, ad_map, pd_map

def fmt_date(dt): return dt.astimezone(timezone.utc).strftime("%d-%m-%Y")

SIGN_TRAITS = {
    "मेष": "पहल, ऊर्जा और सीधे ढंग से काम करने की परंपरागत प्रवृत्ति",
    "वृषभ": "स्थिरता, धैर्य और व्यावहारिकता",
    "मिथुन": "जिज्ञासा, संवाद और सीखने की प्रवृत्ति",
    "कर्क": "संवेदनशीलता, देखभाल और भावनात्मक जुड़ाव",
    "सिंह": "आत्म-अभिव्यक्ति, नेतृत्व और रचनात्मकता",
    "कन्या": "विश्लेषण, व्यवस्था और सूक्ष्म निरीक्षण",
    "तुला": "संतुलन, सहयोग और संबंधों में सामंजस्य",
    "वृश्चिक": "गहराई, दृढ़ता और शोधपरक दृष्टि",
    "धनु": "ज्ञान, व्यापक दृष्टिकोण और सीखने की चाह",
    "मकर": "अनुशासन, धैर्य और लक्ष्य-केंद्रितता",
    "कुंभ": "नवीन विचार, समूह-भावना और स्वतंत्र सोच",
    "मीन": "कल्पनाशीलता, सहानुभूति और अंतर्मुखी चिंतन",
}
PLANET_THEMES = {
    "सूर्य": "आत्मविश्वास, पहचान, नेतृत्व और जिम्मेदारी",
    "चंद्र": "मन, भावनाएँ, आदतें और मानसिक सहजता",
    "मंगल": "साहस, ऊर्जा, पहल और प्रतिस्पर्धा",
    "बुध": "बुद्धि, संवाद, गणना और सीखना",
    "गुरु": "ज्ञान, मार्गदर्शन, विस्तार और नैतिक दृष्टि",
    "शुक्र": "कला, सौंदर्य, संबंध और सामंजस्य",
    "शनि": "अनुशासन, धैर्य, सीमाएँ और दीर्घकालिक प्रयास",
    "राहु (True)": "महत्त्वाकांक्षा, असामान्य रुचि और नए अनुभव",
    "केतु": "अंतर्मुखता, विश्लेषण और वैराग्य की परंपरागत थीम",
}
HOUSE_THEMES = {
    1: "स्वभाव, व्यक्तित्व और जीवन-दृष्टि", 2: "वाणी, परिवार और संसाधन", 3: "संचार, साहस और कौशल",
    4: "घर, शिक्षा का आधार और आंतरिक सहजता", 5: "रचनात्मकता, अध्ययन और अभिव्यक्ति", 6: "दिनचर्या, सेवा और चुनौतियों से निपटना",
    7: "साझेदारी और सहयोग", 8: "परिवर्तन, शोध और गहन अध्ययन", 9: "उच्च शिक्षा, सिद्धांत और व्यापक दृष्टि",
    10: "कर्म, जिम्मेदारी और सार्वजनिक भूमिका", 11: "लक्ष्य, मित्र-वृत्त और सामूहिक प्रयास", 12: "एकांत, विश्राम और आत्मचिंतन",
}

def build_hindi_analysis(data):
    """Transparent, deterministic interpretation from computed chart facts; no external AI/API."""
    asc_sign = sign_name(data["asc"])
    planet_house = {}
    for name, plon in data["longitudes"].items():
        house = (int(norm360(plon) // 30) - int(norm360(data["asc"]) // 30)) % 12 + 1
        planet_house[name] = house
    lines = []
    lines.append("# HK Vedic Astrology Engine — हिंदी कुंडली विश्लेषण")
    lines.append(f"लग्न राशि: {asc_sign} | चंद्र राशि: {sign_name(data['longitudes']['चंद्र'])} | जन्म नक्षत्र: {nakshatra_info(data['longitudes']['चंद्र'])[0]}")
    lines.append("")
    lines.append("## 1. लग्न का पारंपरिक संकेत")
    lines.append(f"{asc_sign} लग्न के लिए पारंपरिक ज्योतिषीय साहित्य में {SIGN_TRAITS[asc_sign]} को प्रमुख विषय माना जाता है। इसे व्यक्तित्व का निश्चित वर्णन न समझें; वास्तविक व्यवहार अनुभव, परिवेश और चुनावों से भी बनता है।")
    lines.append("")
    lines.append("## 2. ग्रह-स्थिति के आधार पर विषय")
    for name, plon in data["longitudes"].items():
        house = planet_house[name]
        lines.append(f"- **{name}** {sign_name(plon)} राशि में, {house}वें भाव में: {PLANET_THEMES[name]} का पारंपरिक संकेत; यह भाव {HOUSE_THEMES[house]} से जुड़ा है।")
    lines.append("")
    lines.append("## 3. विशेष ध्यान के क्षेत्र")
    occupied = {}
    for name, house in planet_house.items(): occupied.setdefault(house, []).append(name)
    for house in sorted(occupied):
        if len(occupied[house]) >= 2:
            lines.append(f"- {house}वें भाव में {', '.join(occupied[house])} साथ स्थित हैं। पारंपरिक व्याख्या में {HOUSE_THEMES[house]} के विषयों पर अधिक ध्यान दिया जाता है।")
    if not any(len(v) >= 2 for v in occupied.values()):
        lines.append("- इस गणना में कोई ऐसा भाव नहीं मिला जिसमें दो या अधिक सूचीबद्ध ग्रह साथ हों।")
    lines.append("")
    lines.append("## 4. दशा को समझने का तरीका")
    if data.get("md"):
        current = data["md"][0]
        lines.append(f"जन्म के समय चल रही महादशा गणना के अनुसार **{current['महादशा']}** है। दशा-फल की विस्तृत व्याख्या के लिए महादशा स्वामी की राशि, भाव, दृष्टि और संबंधित अंतर्दशा को साथ देखना चाहिए। यह मॉड्यूल अभी निश्चित घटना या तारीख की भविष्यवाणी नहीं करता।")
    lines.append("")
    lines.append("## 5. संतुलित निष्कर्ष")
    lines.append("यह रिपोर्ट ग्रहों की गणितीय स्थिति से जुड़े पारंपरिक ज्योतिषीय विषयों का शैक्षिक सारांश है। इसे स्वास्थ्य, शिक्षा, धन, विवाह या करियर के बड़े निर्णयों का अकेला आधार न बनाएँ। कोई भी ग्रह किसी परिणाम की गारंटी नहीं देता।")
    lines.append("")
    lines.append("### पद्धति और सीमा")
    lines.append("यह संस्करण नियम-आधारित हिंदी व्याख्या बनाता है; यह बाहरी जनरेटिव AI सेवा से नहीं जुड़ता और कोई API key नहीं माँगता। ग्रहों/भावों की गणना और व्याख्या की परंपराएँ सॉफ्टवेयर के अनुसार बदल सकती हैं।")
    return "\n".join(lines)



def offline_astrology_answer(question, data):
    """Deterministic educational Q&A; deliberately not presented as generative AI."""
    q = (question or "").strip().lower()
    asc = sign_name(data["asc"])
    moon = sign_name(data["longitudes"]["चंद्र"])
    nak = nakshatra_info(data["longitudes"]["चंद्र"])[0]
    planet_houses = {}
    for pname, plon in data["longitudes"].items():
        house = (int(norm360(plon) // 30) - int(norm360(data["asc"]) // 30)) % 12 + 1
        planet_houses[pname] = house

    def planets_in(house):
        names = [p for p, h in planet_houses.items() if h == house]
        return ", ".join(names) if names else "इस गणना में कोई सूचीबद्ध ग्रह नहीं"

    disclaimer = (
        "\n\nयह उत्तर उपलब्ध कुंडली-गणना और पारंपरिक ज्योतिषीय शब्दावली पर आधारित "
        "नियम-आधारित जानकारी है—यह भविष्यवाणी, निश्चित परिणाम या पेशेवर सलाह नहीं है।"
    )

    if any(k in q for k in ["प्रेम", "लव", "love", "relationship", "रिश्ता"]):
        body = (
            f"सप्तम भाव (साझेदारी) में: {planets_in(7)}। "
            f"पंचम भाव (रचनात्मकता और अभिव्यक्ति) में: {planets_in(5)}। "
            "परंपरागत ज्योतिष में इन भावों को संबंधों के विषय समझने के लिए देखा जाता है। "
            "सम्मान, स्पष्ट संवाद, सहमति और व्यक्तिगत सीमाएँ वास्तविक संबंधों के लिए अधिक महत्वपूर्ण हैं।"
        )
    elif any(k in q for k in ["विवाह", "शादी", "marriage", "दांपत्य"]):
        body = (
            f"सप्तम भाव में: {planets_in(7)}। शुक्र की स्थिति: "
            f"{sign_name(data['longitudes']['शुक्र'])} राशि, {planet_houses['शुक्र']}वाँ भाव। "
            "परंपरागत ज्योतिष में विवाह-विषयक अध्ययन के लिए सप्तम भाव, उसका स्वामी, शुक्र "
            "और दशा को साथ देखा जाता है। यह मॉड्यूल विवाह की उम्र या तारीख तय नहीं करता। "
            "विवाह वयस्कता, स्वतंत्र सहमति और जीवन-परिस्थितियों से जुड़ा निर्णय है।"
        )
    elif any(k in q for k in ["करियर", "career", "नौकरी", "व्यवसाय", "काम"]):
        body = (
            f"दशम भाव (कर्म और सार्वजनिक भूमिका) में: {planets_in(10)}। "
            f"बुध: {sign_name(data['longitudes']['बुध'])} राशि, {planet_houses['बुध']}वाँ भाव। "
            "पारंपरिक व्याख्या में दशम भाव और बुध को काम, कौशल तथा संवाद के संदर्भ में देखा जाता है। "
            "वास्तविक करियर निर्णय रुचि, पढ़ाई, कौशल और अवसरों के आधार पर लें।"
        )
    elif any(k in q for k in ["शिक्षा", "पढ़ाई", "study", "education", "परीक्षा"]):
        body = (
            f"चतुर्थ भाव (शिक्षा का आधार) में: {planets_in(4)}। "
            f"पंचम भाव (अध्ययन और अभिव्यक्ति) में: {planets_in(5)}। "
            f"बुध {sign_name(data['longitudes']['बुध'])} राशि में है। "
            "ज्योतिषीय परंपरा में इन संकेतों पर विचार किया जाता है; पढ़ाई में नियमित अभ्यास, "
            "अच्छी योजना और शिक्षक से मदद सबसे उपयोगी व्यावहारिक साधन हैं।"
        )
    elif any(k in q for k in ["दशा", "महादशा", "अंतर्दशा", "dasha"]):
        if data.get("md"):
            current = data["md"][0]
            body = (
                f"जन्म के समय गणना की गई महादशा: {current['महादशा']}। "
                f"दिखाई गई अवधि लगभग {current['अवधि (वर्ष)']:.2f} वर्ष है। "
                "यह जन्म-समय से शुरू होने वाली गणना का सार है; वर्तमान चल रही दशा जानने के लिए "
                "जन्म तारीख से आगे की समय-रेखा में संबंधित अवधि देखनी होगी।"
            )
        else:
            body = "दशा डेटा उपलब्ध नहीं है। पहले कुंडली की गणना करें।"
    elif any(k in q for k in ["लग्न", "चंद्र", "राशि", "नक्षत्र", "स्वभाव"]):
        body = (
            f"इस गणना के अनुसार लग्न {asc}, चंद्र राशि {moon} और जन्म नक्षत्र {nak} है। "
            f"लग्न राशि के पारंपरिक विषय: {SIGN_TRAITS[asc]}। "
            "इसे व्यक्ति के स्वभाव का निश्चित या संपूर्ण वर्णन न मानें।"
        )
    else:
        body = (
            "मैं इस ऑफलाइन संस्करण में इन विषयों पर मदद कर सकता हूँ: लग्न/राशि, नक्षत्र, "
            "प्रेम-संबंधों की पारंपरिक व्याख्या, सप्तम भाव, शिक्षा, करियर और दशा। "
            "उदाहरण के लिए पूछें: “मेरे दशम भाव का पारंपरिक अर्थ क्या है?”"
        )
    return body + disclaimer



def gemini_astrology_answer(question, data, history):
    """Generate an educational Hindi explanation using Gemini and computed chart facts."""
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("Gemini SDK उपलब्ध नहीं है। requirements.txt में google-genai जोड़कर ऐप रीबूट करें।") from exc

    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = os.getenv("GEMINI_API_KEY", "")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY नहीं मिली। Streamlit App Settings → Secrets में key सेट करें।")

    # Share only chart calculation facts needed for the answer; omit name, exact birth date and place.
    planet_lines = []
    asc_sign = sign_name(data["asc"])
    for row in data["rows"]:
        planet_lines.append(
            f"{row['ग्रह']}: राशि {row['राशि']}, अंश {row['अंश']}, "
            f"नक्षत्र {row['नक्षत्र']}, पाद {row['पाद']}"
        )
    chart_context = (
        f"लग्न राशि: {asc_sign}\n"
        f"चंद्र राशि: {sign_name(data['longitudes']['चंद्र'])}\n"
        f"जन्म नक्षत्र: {nakshatra_info(data['longitudes']['चंद्र'])[0]}\n"
        "ग्रह स्थिति:\n" + "\n".join(planet_lines)
    )

    system_instruction = (
        "आप HK Vedic Astrology Engine के हिंदी शैक्षिक सहायक हैं। "
        "उत्तर सरल, सम्मानजनक हिंदी में दें। ज्योतिष को पारंपरिक/सांस्कृतिक व्याख्या के रूप में रखें, "
        "वैज्ञानिक रूप से प्रमाणित तथ्य या निश्चित भविष्यवाणी न बताएं। "
        "किसी घटना, विवाह की उम्र/तारीख, धन, स्वास्थ्य, परीक्षा या करियर सफलता की गारंटी न दें। "
        "उपयोगकर्ता किशोर हो सकता है: संबंधों पर बात करते समय उम्र-उपयुक्त, सम्मान, सहमति, "
        "सीमाओं और पढ़ाई/व्यक्तिगत विकास पर जोर दें; विवाह या यौन विषयों को प्रोत्साहित न करें। "
        "स्वास्थ्य, कानूनी, वित्तीय या शिक्षा के बड़े निर्णय केवल ज्योतिष के आधार पर लेने को न कहें। "
        "दिए गए चार्ट डेटा से बाहर ग्रह-स्थिति या जन्म विवरण न गढ़ें। "
        "यदि डेटा पर्याप्त न हो तो स्पष्ट कहें। उत्तर के अंत में संक्षेप में याद दिलाएं कि "
        "यह पारंपरिक ज्योतिषीय व्याख्या है, निश्चित परिणाम नहीं।"
    )

    client = genai.Client(api_key=api_key)
    contents = [
        {"role": "user", "parts": [{"text": system_instruction + "\n\nकुंडली डेटा:\n" + chart_context}]}
    ]
    for item in history[-8:]:
        role = "model" if item.get("role") == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": item.get("content", "")}]})
    contents.append({"role": "user", "parts": [{"text": question}]})

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=contents,
    )
    answer = (getattr(response, "text", None) or "").strip()
    if not answer:
        raise RuntimeError("Gemini से खाली उत्तर मिला। कृपया प्रश्न दोबारा पूछें।")
    return answer


def build_pdf_bytes(report_text):
    """Create a Hindi-capable PDF when the Devanagari font can be fetched."""
    try:
        import requests
        from fpdf import FPDF
        font_url = (
            "https://raw.githubusercontent.com/google/fonts/main/ofl/"
            "notosansdevanagari/NotoSansDevanagari%5Bwght%5D.ttf"
        )
        response = requests.get(font_url, timeout=15)
        response.raise_for_status()
        font_path = "/tmp/HK_NotoSansDevanagari.ttf"
        with open(font_path, "wb") as f:
            f.write(response.content)

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.add_font("NotoDeva", style="", fname=font_path)
        try:
            pdf.set_text_shaping(use_shaping_engine=True, direction="ltr", script="Deva", language="hin")
        except Exception:
            pass
        pdf.set_font("NotoDeva", size=11)
        for line in report_text.splitlines():
            if line.startswith("#"):
                pdf.ln(2)
                pdf.set_font("NotoDeva", size=14 if line.startswith("# ") else 12)
                pdf.multi_cell(0, 8, line.lstrip("# ").strip())
                pdf.set_font("NotoDeva", size=11)
            elif line.strip():
                clean = line.replace("**", "").replace("- ", "• ")
                pdf.multi_cell(0, 7, clean)
            else:
                pdf.ln(3)
        return bytes(pdf.output())
    except Exception as exc:
        raise RuntimeError(
            "हिंदी PDF बनाने के लिए Devanagari font/नेटवर्क उपलब्ध नहीं हो पाया। "
            "कृपया Markdown रिपोर्ट डाउनलोड करें या बाद में पुनः प्रयास करें।"
        ) from exc


def voice_read_button(text_to_read, element_id="hk_voice"):
    """Browser-native text-to-speech; no API key or audio upload."""
    safe_text = (text_to_read or "").replace("\\", "\\\\").replace("`", "\\`").replace("</", "<\\/")
    html = f"""
    <div style="font-family: sans-serif; padding: 4px 0;">
      <button id="{element_id}_speak" style="padding:10px 16px;border-radius:8px;border:0;background:#315a9b;color:white;">
        🔊 हिंदी में सुनें
      </button>
      <button id="{element_id}_stop" style="padding:10px 16px;border-radius:8px;border:1px solid #888;background:transparent;margin-left:8px;">
        रोकें
      </button>
      <script>
        const txt = `{safe_text}`;
        const speakBtn = document.getElementById("{element_id}_speak");
        const stopBtn = document.getElementById("{element_id}_stop");
        speakBtn.onclick = () => {{
          if (!('speechSynthesis' in window)) {{
            alert('इस ब्राउज़र में Text-to-Speech उपलब्ध नहीं है।');
            return;
          }}
          window.speechSynthesis.cancel();
          const u = new SpeechSynthesisUtterance(txt);
          u.lang = 'hi-IN';
          u.rate = 0.92;
          window.speechSynthesis.speak(u);
        }};
        stopBtn.onclick = () => window.speechSynthesis.cancel();
      </script>
    </div>
    """
    components.html(html, height=60)



def chart_positions(asc_lon, longitudes, division):
    asc_sign = divisional_sign(asc_lon, division)
    houses = {i: [] for i in range(1, 13)}
    for name, lon in longitudes.items():
        s = divisional_sign(lon, division); h = (s - asc_sign) % 12 + 1
        houses[h].append(name)
    return asc_sign, houses

def draw_north_chart(asc_sign, houses, title):
    fig, ax = plt.subplots(figsize=(6, 6)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_aspect('equal'); ax.axis('off')
    ax.add_patch(Polygon([(5,5),(95,5),(95,95),(5,95)], fill=False, linewidth=2))
    ax.plot([5,95],[5,95], linewidth=1.4); ax.plot([5,95],[95,5], linewidth=1.4)
    ax.plot([50,5],[95,50], linewidth=1.4); ax.plot([5,50],[50,5], linewidth=1.4)
    ax.plot([50,95],[5,50], linewidth=1.4); ax.plot([95,50],[50,95], linewidth=1.4)
    # Cell centers for houses 1..12 in a traditional North-Indian diamond layout.
    centers = {1:(50,77),2:(27,88),3:(12,66),4:(27,50),5:(12,34),6:(27,12),7:(50,23),8:(73,12),9:(88,34),10:(73,50),11:(88,66),12:(73,88)}
    for h, (x,y) in centers.items():
        sign = SIGNS[(asc_sign + h - 1) % 12]
        planets = ", ".join(houses[h]) if houses[h] else "—"
        ax.text(x,y+5,f"{h} · {sign}",ha='center',va='center',fontsize=8,fontweight='bold')
        ax.text(x,y-3,planets,ha='center',va='center',fontsize=7,wrap=True)
    ax.set_title(title, fontsize=13, pad=12)
    fig.tight_layout(); return fig

st.markdown("""<style>.block-container{padding-top:1.3rem;max-width:1250px}.hero{padding:1.1rem;border-radius:16px;background:linear-gradient(120deg,#101a35,#263e69);color:white}</style>""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🪐 HK Vedic Astrology Engine</h1><p>Version 4 · D1 · D9 · D7 · D10 · D12 · दशा · Offline Hindi Assistant · PDF · Voice</p></div>', unsafe_allow_html=True)
st.caption("गणना-आधारित अध्ययन उपकरण · Offline assistant · परिणामों को विश्वसनीय पंचांग/विशेषज्ञ से सत्यापित करें")

with st.sidebar:
    st.header("जन्म विवरण")
    person = st.text_input("नाम (वैकल्पिक)", value="")
    birth_date = st.date_input("जन्म तारीख", value=datetime(2000,1,1).date(), min_value=datetime(1800,1,1).date(), max_value=datetime.now().date())
    birth_time = st.time_input("जन्म समय", value=datetime.strptime("12:00","%H:%M").time())
    tz_name = st.text_input("समय क्षेत्र (IANA)", value="Asia/Kolkata")
    place = st.text_input("जन्म स्थान", value="New Delhi, India (sample location)")
    lat = st.number_input("अक्षांश (Latitude)", value=28.6139, min_value=-90.0, max_value=90.0, format="%.6f")
    lon = st.number_input("देशांतर (Longitude)", value=77.2090, min_value=-180.0, max_value=180.0, format="%.6f")
    st.caption("डिफॉल्ट निर्देशांक नमूना हैं; वास्तविक स्थान के अनुसार बदलें।")
    calculate = st.button("कुंडली गणना करें", type="primary", use_container_width=True)

st.info("Lahiri अयनांश · True Rahu/Ketu · Whole-sign भाव। सही जन्म समय, समय क्षेत्र और निर्देशांक आवश्यक हैं।")
if calculate:
    try:
        tz = ZoneInfo(tz_name.strip()); local_dt = datetime.combine(birth_date,birth_time).replace(tzinfo=tz); utc_dt = local_dt.astimezone(timezone.utc)
        jd_ut = swe.julday(utc_dt.year,utc_dt.month,utc_dt.day,utc_dt.hour+utc_dt.minute/60+utc_dt.second/3600,swe.GREG_CAL)
        rows, longs = get_positions(jd_ut); asc = get_ascendant(jd_ut,lat,lon)
        md_rows, ad_map, pd_map = build_dasha_tree(longs["चंद्र"],utc_dt)
        st.session_state["calc_v3"] = {"person":person,"birth":local_dt,"place":place,"rows":rows,"longitudes":longs,"asc":asc,"md":md_rows,"ad":ad_map,"pd":pd_map}
    except ZoneInfoNotFoundError:
        st.error("समय क्षेत्र पहचान में नहीं आया। भारत के लिए Asia/Kolkata लिखें।")
    except Exception as e:
        st.error(f"गणना में त्रुटि: {e}")
        st.exception(e)

if "calc_v3" in st.session_state:
    data=st.session_state["calc_v3"]
    st.subheader("जन्म कुंडली सारांश")
    c1,c2,c3=st.columns(3); c1.metric("लग्न राशि",sign_name(data["asc"])); c2.metric("चंद्र राशि",sign_name(data["longitudes"]["चंद्र"])); c3.metric("जन्म नक्षत्र",nakshatra_info(data["longitudes"]["चंद्र"])[0])
    st.write(f"**जन्म विवरण:** {data['birth'].strftime('%d-%m-%Y %H:%M %Z')} · {data['place']}")
    tabs=st.tabs(["ग्रह स्थिति","D1","D9","D7","D10","D12","विंशोत्तरी दशा","हिंदी विश्लेषण","ऑफलाइन ज्योतिष सहायक","Gemini AI सहायक","PDF रिपोर्ट","Voice Assistant"])
    with tabs[0]:
        st.dataframe(pd.DataFrame(data["rows"]),use_container_width=True,hide_index=True)
        st.download_button("ग्रह स्थिति CSV डाउनलोड",pd.DataFrame(data["rows"]).to_csv(index=False).encode("utf-8-sig"),"hk_graha_positions_v2.csv","text/csv")
    for tab, div, label in [(tabs[1],1,"D1 – राशि कुंडली"),(tabs[2],9,"D9 – नवांश"),(tabs[3],7,"D7 – सप्तांश"),(tabs[4],10,"D10 – दशांश"),(tabs[5],12,"D12 – द्वादशांश")]:
        with tab:
            asc_sign, houses=chart_positions(data["asc"],data["longitudes"],div)
            st.pyplot(draw_north_chart(asc_sign,houses,label),use_container_width=True)
            detail=[]
            for name,plon in data["longitudes"].items():
                s=divisional_sign(plon,div); h=(s-asc_sign)%12+1
                detail.append({"ग्रह":name,"वर्ग राशि":SIGNS[s],"भाव":h})
            st.dataframe(pd.DataFrame(detail).sort_values(["भाव","ग्रह"]),use_container_width=True,hide_index=True)
    with tabs[6]:
        md_df=pd.DataFrame([{"महादशा":r["महादशा"],"अवधि (वर्ष)":round(r["अवधि (वर्ष)"],4),"आरंभ (UTC)":fmt_date(r["आरंभ"]),"समाप्ति (UTC)":fmt_date(r["समाप्ति"])} for r in data["md"]])
        st.markdown("#### महादशा"); st.dataframe(md_df,use_container_width=True,hide_index=True)
        md_names=[r["महादशा"] for r in data["md"]]
        selected_md=st.selectbox("अंतर्दशा देखने के लिए महादशा चुनें",md_names)
        ad_rows=data["ad"][selected_md]
        st.markdown(f"#### {selected_md} महादशा की अंतर्दशाएँ")
        ad_df=pd.DataFrame([{"अंतर्दशा":r["अंतर्दशा"],"अवधि (वर्ष)":round(r["अवधि (वर्ष)"],5),"आरंभ (UTC)":fmt_date(r["आरंभ"]),"समाप्ति (UTC)":fmt_date(r["समाप्ति"])} for r in ad_rows])
        st.dataframe(ad_df,use_container_width=True,hide_index=True)
        selected_ad=st.selectbox("प्रत्यंतर दशा देखने के लिए अंतर्दशा चुनें",[r["अंतर्दशा"] for r in ad_rows],key="selected_ad_v2")
        st.markdown(f"#### {selected_md}-{selected_ad} प्रत्यंतर दशाएँ")
        pd_df=pd.DataFrame([{"प्रत्यंतर":r["प्रत्यंतर"],"अवधि (वर्ष)":round(r["अवधि (वर्ष)"],6),"आरंभ (UTC)":fmt_date(r["आरंभ"]),"समाप्ति (UTC)":fmt_date(r["समाप्ति"])} for r in data["pd"][(selected_md,selected_ad)]])
        st.dataframe(pd_df,use_container_width=True,hide_index=True)
        st.caption("दशा अवधि के लिए 365.2425 दिन/वर्ष का गणितीय मान लिया गया है; विभिन्न परंपराओं/सॉफ्टवेयर में सूक्ष्म अंतर हो सकते हैं।")
    with tabs[7]:
        st.subheader("🤖 हिंदी कुंडली विश्लेषण")
        st.info("यह संस्करण कुंडली के गणना किए गए तथ्यों पर आधारित नियम-आधारित हिंदी व्याख्या देता है। यह बाहरी जनरेटिव AI सेवा नहीं है और API key की जरूरत नहीं है।")
        report = build_hindi_analysis(data)
        st.markdown(report)
        st.download_button("हिंदी विश्लेषण डाउनलोड करें", report.encode("utf-8"), "hk_hindi_kundli_analysis_v4.md", "text/markdown", use_container_width=True)
    with tabs[8]:
        st.subheader("💬 ऑफलाइन हिंदी ज्योतिष सहायक")
        st.info("यह API Key के बिना चलने वाला नियम-आधारित सहायक है; यह ChatGPT जैसा जनरेटिव AI नहीं है।")
        question = st.text_input("अपना प्रश्न लिखें", placeholder="उदाहरण: मेरे दशम भाव का पारंपरिक अर्थ क्या है?")
        if st.button("उत्तर देखें", key="offline_assistant_ask"):
            if question.strip():
                st.session_state["hk_v4_answer"] = offline_astrology_answer(question, data)
            else:
                st.warning("पहले अपना प्रश्न लिखें।")
        if st.session_state.get("hk_v4_answer"):
            st.markdown(st.session_state["hk_v4_answer"])
            voice_read_button(st.session_state["hk_v4_answer"], "hk_chat_answer")
        st.caption("उपलब्ध विषय: लग्न, राशि, नक्षत्र, संबंध, सप्तम भाव, शिक्षा, करियर और दशा।")
    with tabs[9]:
        st.subheader("✨ Gemini Generative AI ज्योतिष सहायक")
        st.info("यह सुविधा Gemini API से उत्तर बनाती है। API Key केवल Streamlit Secrets में रखें; GitHub या चैट में साझा न करें।")
        if "hk_v5_chat" not in st.session_state:
            st.session_state["hk_v5_chat"] = []
        chat_col1, chat_col2 = st.columns([4, 1])
        with chat_col1:
            st.caption("प्रश्न कुंडली के उपलब्ध गणना-डेटा के आधार पर समझाए जाएंगे।")
        with chat_col2:
            if st.button("चैट साफ़ करें", key="hk_v5_clear"):
                st.session_state["hk_v5_chat"] = []
                st.rerun()
        for message in st.session_state["hk_v5_chat"]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        user_question = st.chat_input("अपना प्रश्न हिंदी में लिखें…", key="hk_v5_chat_input")
        if user_question:
            st.session_state["hk_v5_chat"].append({"role": "user", "content": user_question})
            with st.chat_message("user"):
                st.markdown(user_question)
            with st.chat_message("assistant"):
                with st.spinner("Gemini उत्तर तैयार कर रहा है…"):
                    try:
                        answer = gemini_astrology_answer(
                            user_question, data,
                            [m for m in st.session_state["hk_v5_chat"][:-1]]
                        )
                        st.markdown(answer)
                        st.session_state["hk_v5_chat"].append({"role": "assistant", "content": answer})
                    except Exception as exc:
                        st.error(f"Gemini से उत्तर नहीं मिल पाया: {exc}")
                        st.caption("API quota, इंटरनेट या Secrets सेटिंग जाँचें। API Key को किसी के साथ साझा न करें।")
    with tabs[10]:
        st.subheader("📄 PDF कुंडली रिपोर्ट")
        st.write("इस रिपोर्ट में ग्रह-स्थिति और V4 हिंदी विश्लेषण शामिल हैं।")
        pdf_report = report + "\n\n## ग्रह स्थिति\n" + pd.DataFrame(data["rows"]).to_string(index=False)
        if st.button("PDF तैयार करें", key="make_hk_pdf"):
            try:
                st.session_state["hk_v4_pdf"] = build_pdf_bytes(pdf_report)
                st.success("PDF तैयार है।")
            except Exception as e:
                st.error(str(e))
        if st.session_state.get("hk_v4_pdf"):
            st.download_button("PDF डाउनलोड करें", st.session_state["hk_v4_pdf"], "HK_Vedic_Kundli_Report_V4.pdf", "application/pdf")
        st.download_button("वैकल्पिक Markdown रिपोर्ट डाउनलोड करें", pdf_report.encode("utf-8"), "HK_Vedic_Kundli_Report_V4.md", "text/markdown")
    with tabs[11]:
        st.subheader("🔊 हिंदी Voice Assistant")
        st.write("यह सुविधा आपके ब्राउज़र की built-in आवाज़ से रिपोर्ट पढ़ती है। माइक्रोफ़ोन से बोलकर प्रश्न पहचानना इस API-free संस्करण में शामिल नहीं है।")
        voice_read_button(report, "hk_full_report")
    st.divider(); st.caption("यह शैक्षिक/अनुसंधान उपकरण है। ज्योतिष पारंपरिक मान्यता है, वैज्ञानिक रूप से प्रमाणित भविष्यवाणी नहीं। इसे निश्चित जीवन-निर्णयों का आधार न बनाएँ।")
else:
    st.markdown("### शुरुआत कैसे करें")
    st.write("बाईं ओर जन्म तारीख, समय, समय क्षेत्र और निर्देशांक भरें, फिर **कुंडली गणना करें** दबाएँ। पहले नमूना डेटा से जाँचें।")
