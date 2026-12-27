# HK Vedic Astrology Engine — Version 3

Hindi Streamlit application for educational Vedic astrology calculations and transparent rule-based Hindi interpretation.

## Features
- Lahiri sidereal planetary longitudes, nakshatra and pada
- Whole-sign D1, D9, D7, D10 and D12 divisional charts
- North Indian-style chart visualization
- Vimshottari Mahadasha, Antardasha and Pratyantardasha tables
- CSV export for planetary positions
- Hindi analysis report generated from calculated chart facts using transparent rules (no external AI service/API key)
- Downloadable Markdown analysis report

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Notes
- Default birth data and coordinates are sample values for New Delhi; replace them for testing.
- The Hindi analysis is deterministic/rule-based, not a generative AI model. It does not invent missing chart values or promise future events.
- Divisional chart mappings follow common Parashari conventions. Verify results against a trusted panchanga/software before relying on them.
- Dasha dates use 365.2425 days per year; traditional calculation conventions can differ slightly.
- Astrology is a traditional belief system, not a scientifically validated method of prediction. This is an educational calculator, not professional advice.
- `pyswisseph` is distributed under AGPL-3.0; check the applicable Swiss Ephemeris licensing terms before public/commercial use.
