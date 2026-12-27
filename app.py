import streamlit as st
import swisseph as swe
import pandas as pd
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import math

st.set_page_config(page_title="HK Vedic Astrology Engine", page_icon="🪐", layout="wide")

SIGNS = ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
         "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"]
NAKSHATRAS = [
    "अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा",
    "पुनर्वसु", "पुष्य", "आश्लेषा", "मघा", "पूर्वा फाल्गुनी", "उत्तरा फाल्गुनी",
    "हस्त", "चित्रा", "स्वाती", "विशाखा", "अनुराधा", "ज्येष्ठा",
    "मूल", "पूर्वाषाढ़ा", "उत्तराषाढ़ा", "श्रवण", "धनिष्ठा", "शतभिषा",
    "पूर्वाभाद्रपद", "उत्तराभाद्रपद", "रेवती"
]
PLANETS = [
    ("सूर्य", swe.SUN), ("चंद्र", swe.MOON), ("मंगल", swe.MARS),
    ("बुध", swe.MERCURY), ("गुरु", swe.JUPITER), ("शुक्र", swe.VENUS),
    ("शनि", swe.SATURN), ("राहु (True)", swe.TRUE_NODE)
]
DASHA_LORDS = ["केतु", "शुक्र", "सूर्य", "चंद्र", "मंगल", "राहु", "गुरु", "शनि", "बुध"]
DASHA_YEARS = {"केतु": 7, "शुक्र": 20, "सूर्य": 6, "चंद्र": 10, "मंगल": 7,
               "राहु": 18, "गुरु": 16, "शनि": 19, "बुध": 17}
NAK_LEN = 360.0 / 27.0

def norm360(x):
    return x % 360.0

def sign_name(lon):
    return SIGNS[int(norm360(lon) // 30)]

def deg_in_sign(lon):
    return norm360(lon) % 30.0

def dms(value):
    d = int(value)
    m_float = (value - d) * 60
    m = int(m_float)
    s = (m_float - m) * 60
    return f"{d:02d}° {m:02d}' {s:04.1f}\""

def nakshatra_info(lon):
    x = norm360(lon)
    idx = min(26, int(x / NAK_LEN))
    within = x - idx * NAK_LEN
    pada = min(4, int(within / (NAK_LEN / 4)) + 1)
    return NAKSHATRAS[idx], pada, idx, within / NAK_LEN

def navamsa_sign(lon):
    x = norm360(lon)
    rashi = int(x // 30)
    part = int((x % 30) // (30 / 9))
    # Movable: same sign; fixed: 9th from it; dual: 5th from it.
    modality = rashi % 3  # 0 movable, 1 fixed, 2 dual
    if modality == 0:
        start = rashi
    elif modality == 1:
        start = (rashi + 8) % 12
    else:
        start = (rashi + 4) % 12
    return (start + part) % 12

def get_positions(jd_ut):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_MOSEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    out = []
    longitudes = {}
    for name, body in PLANETS:
        xx, retflags = swe.calc_ut(jd_ut, body, flags)
        lon = norm360(xx[0])
        longitudes[name] = lon
        nak, pada, _, _ = nakshatra_info(lon)
        out.append({
            "ग्रह": name,
            "राशि": sign_name(lon),
            "अंश": dms(deg_in_sign(lon)),
            "निरयन देशांतर°": round(lon, 6),
            "नक्षत्र": nak,
            "पाद": pada,
            "गति°/दिन": round(xx[3], 6),
            "वक्री": "हाँ" if xx[3] < 0 else "नहीं"
        })
    # Ketu is opposite the True Node.
    ketu_lon = norm360(longitudes["राहु (True)"] + 180)
    nak, pada, _, _ = nakshatra_info(ketu_lon)
    out.append({
        "ग्रह": "केतु",
        "राशि": sign_name(ketu_lon),
        "अंश": dms(deg_in_sign(ketu_lon)),
        "निरयन देशांतर°": round(ketu_lon, 6),
        "नक्षत्र": nak,
        "पाद": pada,
        "गति°/दिन": None,
        "वक्री": "हाँ (परंपरागत)"
    })
    longitudes["केतु"] = ketu_lon
    return out, longitudes

def get_ascendant(jd_ut, lat, lon):
    # Whole-sign chart is used for the first release; ascendant is computed sidereally.
    cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b'W', swe.FLG_SIDEREAL)
    return norm360(ascmc[0])

def vimshottari_birth_sequence(moon_lon, birth_utc):
    nak, pada, nak_idx, fraction_elapsed = nakshatra_info(moon_lon)
    first_lord = DASHA_LORDS[nak_idx % 9]
    start_index = DASHA_LORDS.index(first_lord)
    remaining_fraction = 1.0 - fraction_elapsed
    first_balance = DASHA_YEARS[first_lord] * remaining_fraction
    days_per_year = 365.2425
    rows = []
    cursor = birth_utc
    for i in range(9):
        lord = DASHA_LORDS[(start_index + i) % 9]
        years = first_balance if i == 0 else DASHA_YEARS[lord]
        end = cursor + timedelta(days=years * days_per_year)
        rows.append({
            "महादशा": lord,
            "अवधि (वर्ष)": round(years, 3),
            "आरंभ (UTC)": cursor.strftime("%d-%m-%Y"),
            "समाप्ति (UTC)": end.strftime("%d-%m-%Y")
        })
        cursor = end
    return nak, pada, rows

def current_dasha(rows, now_utc):
    for row in rows:
        start = datetime.strptime(row["आरंभ (UTC)"], "%d-%m-%Y").replace(tzinfo=timezone.utc)
        end = datetime.strptime(row["समाप्ति (UTC)"], "%d-%m-%Y").replace(tzinfo=timezone.utc)
        if start <= now_utc < end:
            return row["महादशा"]
    return "दिए गए पहले चक्र में नहीं"

def make_whole_sign_table(asc_lon, longitudes, divisional=False):
    asc_sign = int(norm360(asc_lon) // 30)
    rows = []
    for name, lon in longitudes.items():
        target_sign = navamsa_sign(lon) if divisional else int(norm360(lon) // 30)
        lagna_sign = navamsa_sign(asc_lon) if divisional else asc_sign
        house = (target_sign - lagna_sign) % 12 + 1
        rows.append({"ग्रह": name, "राशि": SIGNS[target_sign], "भाव (पूर्ण राशि)": house})
    return pd.DataFrame(rows).sort_values(["भाव (पूर्ण राशि)", "ग्रह"])

def chart_grid(asc_lon, longitudes, divisional=False):
    asc_sign = navamsa_sign(asc_lon) if divisional else int(norm360(asc_lon) // 30)
    houses = {i: [] for i in range(1, 13)}
    for name, lon in longitudes.items():
        s = navamsa_sign(lon) if divisional else int(norm360(lon) // 30)
        h = (s - asc_sign) % 12 + 1
        houses[h].append(name)
    cols = st.columns(4)
    order = [1, 2, 3, 4, 12, None, None, 5, 11, 10, 9, 8]  # readable house list, not a traditional diamond chart
    for idx, h in enumerate(order):
        with cols[idx % 4]:
            if h is None:
                st.empty()
            else:
                st.markdown(f"**भाव {h} · {SIGNS[(asc_sign + h - 1) % 12]}**")
                st.caption(", ".join(houses[h]) if houses[h] else "—")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1200px;}
.hero {padding: 1.2rem; border-radius: 16px; background: linear-gradient(120deg,#101a35,#263e69); color: white;}
.small-note {font-size: .86rem; color: #777;}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🪐 HK Vedic Astrology Engine</h1><p>वैदिक ज्योतिष · जन्म कुंडली · नवांश · विंशोत्तरी दशा</p></div>', unsafe_allow_html=True)
st.caption("प्रारंभिक संस्करण 0.1 · गणना-आधारित अध्ययन उपकरण · परिणामों को विशेषज्ञ/पंचांग से सत्यापित करें")

with st.sidebar:
    st.header("जन्म विवरण")
    person = st.text_input("नाम (वैकल्पिक)", value="")
    birth_date = st.date_input("जन्म तारीख", value=datetime(2000, 1, 1).date(), min_value=datetime(1800,1,1).date(), max_value=datetime.now().date())
    birth_time = st.time_input("जन्म समय", value=datetime.strptime("12:00", "%H:%M").time())
    tz_name = st.text_input("समय क्षेत्र (IANA)", value="Asia/Kolkata", help="भारत के लिए Asia/Kolkata")
    place = st.text_input("जन्म स्थान", value="New Delhi, India (sample location)")
    lat = st.number_input("अक्षांश (Latitude)", value=28.6139, min_value=-90.0, max_value=90.0, format="%.6f")
    lon = st.number_input("देशांतर (Longitude)", value=77.2090, min_value=-180.0, max_value=180.0, format="%.6f")
    st.caption("स्थान के निर्देशांक मानचित्र/विश्वसनीय स्रोत से जाँचें।")
    calculate = st.button("कुंडली गणना करें", type="primary", use_container_width=True)

st.info("यह संस्करण Lahiri अयनांश, True Node और Whole Sign भाव-पद्धति का उपयोग करता है। जन्म समय और निर्देशांक की शुद्धता परिणामों के लिए आवश्यक है।")

if calculate:
    try:
        tz = ZoneInfo(tz_name.strip())
        local_dt = datetime.combine(birth_date, birth_time).replace(tzinfo=tz)
        utc_dt = local_dt.astimezone(timezone.utc)
        hour_decimal = utc_dt.hour + utc_dt.minute / 60 + utc_dt.second / 3600
        jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, hour_decimal, swe.GREG_CAL)

        rows, longs = get_positions(jd_ut)
        asc = get_ascendant(jd_ut, lat, lon)
        moon = longs["चंद्र"]
        nak, pada, dasha_rows = vimshottari_birth_sequence(moon, utc_dt)

        st.session_state["calc"] = {
            "person": person, "birth": local_dt.strftime("%d-%m-%Y %H:%M %Z"),
            "place": place, "lat": lat, "lon": lon, "rows": rows,
            "longitudes": longs, "asc": asc, "nak": nak, "pada": pada,
            "dasha": dasha_rows, "utc": utc_dt.isoformat()
        }
    except ZoneInfoNotFoundError:
        st.error("समय क्षेत्र पहचान में नहीं आया। भारत के लिए Asia/Kolkata लिखें।")
    except Exception as e:
        st.error(f"गणना में त्रुटि: {e}")
        st.exception(e)

if "calc" in st.session_state:
    data = st.session_state["calc"]
    st.divider()
    st.subheader("जन्म कुंडली सारांश")
    a, b, c = st.columns(3)
    a.metric("लग्न राशि", sign_name(data["asc"]))
    b.metric("चंद्र राशि", sign_name(data["longitudes"]["चंद्र"]))
    c.metric("जन्म नक्षत्र", data["nak"])
    st.write(f"**जन्म विवरण:** {data['birth']} · {data['place']}")
    st.write(f"**लग्न अंश:** {dms(deg_in_sign(data['asc']))} · **नक्षत्र पाद:** {data['pada']}")

    tab1, tab2, tab3, tab4 = st.tabs(["ग्रह स्थिति", "D1 जन्म कुंडली", "D9 नवांश", "विंशोत्तरी दशा"])
    with tab1:
        st.dataframe(pd.DataFrame(data["rows"]), use_container_width=True, hide_index=True)
        st.download_button("ग्रह स्थिति CSV डाउनलोड करें",
                           pd.DataFrame(data["rows"]).to_csv(index=False).encode("utf-8-sig"),
                           file_name="hk_graha_positions.csv", mime="text/csv")
    with tab2:
        st.markdown("### D1 – राशि आधारित भाव")
        st.caption("यह दृश्य 12 भावों की सूची है; पारंपरिक उत्तर भारतीय हीरे के आकार का चार्ट नहीं।")
        chart_grid(data["asc"], data["longitudes"], divisional=False)
        st.dataframe(make_whole_sign_table(data["asc"], data["longitudes"]), use_container_width=True, hide_index=True)
    with tab3:
        st.markdown("### D9 – नवांश")
        st.caption("नवांश राशि की गणना ग्रहों के निरयन देशांतर से की गई है।")
        nav_asc = navamsa_sign(data["asc"]) * 30
        chart_grid(data["asc"], data["longitudes"], divisional=True)
        st.dataframe(make_whole_sign_table(data["asc"], data["longitudes"], divisional=True), use_container_width=True, hide_index=True)
    with tab4:
        st.markdown("### विंशोत्तरी महादशा")
        st.write(f"जन्म नक्षत्र: **{data['nak']}**, पाद **{data['pada']}**")
        st.dataframe(pd.DataFrame(data["dasha"]), use_container_width=True, hide_index=True)
        now = datetime.now(timezone.utc)
        st.info("वर्तमान महादशा (पहले 120-वर्षीय चक्र में अनुमानित): " + current_dasha(data["dasha"], now))
        st.caption("यह प्रारंभिक महादशा-क्रम है। अंतर्दशा/प्रत्यंतर दशा और सूक्ष्म समय-गणना अगले संस्करण में जोड़ी जाएगी।")

    st.divider()
    st.subheader("व्याख्या की सीमाएँ")
    st.warning(
        "यह संस्करण गणना और डेटा प्रदर्शन का शुरुआती आधार है। यह अभी पूर्ण फलादेश इंजन नहीं है। "
        "D10, अष्टकवर्ग, षड्बल, अंतर्दशा, योगों की शर्त-आधारित जाँच और PDF रिपोर्ट अगले चरणों में जोड़ी जाएँगी। "
        "ज्योतिष पारंपरिक मान्यता है, वैज्ञानिक रूप से प्रमाणित भविष्यवाणी नहीं।"
    )
else:
    st.markdown("### शुरुआत कैसे करें")
    st.write("बाईं ओर जन्म तारीख, समय, समय क्षेत्र और जन्म स्थान के निर्देशांक भरें, फिर **कुंडली गणना करें** दबाएँ।")
    st.write("डिफॉल्ट निर्देशांक केवल नमूना स्थान (New Delhi) के हैं; वास्तविक जन्म स्थान के अनुसार इन्हें बदलें।")
