# HK Vedic Astrology Engine

यह एक शुरुआती, ओपन-सोर्स वैदिक ज्योतिष गणना वेब ऐप है।

## वर्तमान सुविधाएँ
- जन्म तारीख, स्थानीय समय, IANA time zone और निर्देशांक
- Lahiri ayanamsha
- ग्रहों के sidereal longitudes
- राशि, नक्षत्र और पाद
- Whole-sign D1 भाव तालिका
- D9 नवांश राशि गणना
- विंशोत्तरी महादशा का प्रारंभिक क्रम
- CSV export

## अभी शामिल नहीं
D10, अन्य वर्ग कुंडलियाँ, अंतर्दशा/प्रत्यंतर दशा, षड्बल, अष्टकवर्ग,
शास्त्रीय योगों का पूर्ण नियम-आधारित परीक्षण, PDF रिपोर्ट और पारंपरिक
उत्तर भारतीय/दक्षिण भारतीय चार्ट ड्रॉइंग।

## स्थानीय रूप से चलाएँ
Python 3.10+ की सलाह दी जाती है।

```bash
pip install -r requirements.txt
streamlit run app.py
```

## मुफ्त में ऑनलाइन प्रकाशित करना
1. GitHub पर नया **Public repository** बनाएँ, उदाहरण: `hk-vedic-astrology-engine`.
2. इस ZIP की सभी फाइलें repository में अपलोड करें।
3. https://share.streamlit.io/ पर GitHub से साइन इन करें।
4. Create app चुनें।
5. Repository, branch `main`, और file path `app.py` चुनें।
6. Deploy दबाएँ।

## लाइसेंस
इस प्रोजेक्ट का Python dependency `pyswisseph` AGPL-3.0 के अंतर्गत है।
यदि इसे सार्वजनिक रूप से चलाते/संशोधित करते हैं, तो AGPL की शर्तें लागू हो सकती हैं।
Swiss Ephemeris के आधिकारिक लाइसेंस विकल्प और शर्तें स्वयं जाँचें:
https://www.astro.com/swisseph/swephinfo_e.htm

## सटीकता नोट
- डिफॉल्ट timezone `Asia/Kolkata` है।
- जन्म स्थान के latitude/longitude की पुष्टि करें।
- इस संस्करण में Swiss Ephemeris के Moshier calculation mode का उपयोग किया गया है,
  ताकि अलग ephemeris data files की आवश्यकता न हो।
- यह प्रारंभिक शैक्षिक/अनुसंधान उपकरण है, पेशेवर पंचांग का विकल्प नहीं।
- ज्योतिष पारंपरिक मान्यता है; वैज्ञानिक रूप से प्रमाणित भविष्यवाणी नहीं।
