# HK Vedic Astrology Engine — Version 2

Hindi Streamlit application for educational Vedic astrology calculations.

## Features
- Lahiri sidereal planetary longitudes, nakshatra and pada
- Whole-sign D1, D9, D7, D10 and D12 divisional charts
- North Indian-style chart visualization
- Vimshottari Mahadasha, Antardasha and Pratyantardasha tables
- CSV export for planetary positions

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Notes
- Default birth data and coordinates are sample values for New Delhi; replace them for testing.
- Divisional chart mappings follow common Parashari conventions. Verify results against a trusted panchanga/software before relying on them.
- Dasha dates use 365.2425 days per year; traditional calculation conventions can differ slightly.
- Astrology is a traditional belief system, not a scientifically validated method of prediction. This is an educational calculator, not professional advice.
- `pyswisseph` is distributed under AGPL-3.0; check the applicable Swiss Ephemeris licensing terms before public/commercial use.
