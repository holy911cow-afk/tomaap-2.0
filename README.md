# Portfolio Dashboard — News Finder + Portfolio Overview

This app has a main menu with:

1. News Finder
2. Portfolio
3. Future modules placeholder

## News Finder

The RSS-based News Finder remains unchanged: Google News RSS and Yahoo Finance RSS are used to avoid the GDELT 429 rate-limit problem on Streamlit Cloud.

## Portfolio

The Portfolio section contains two chart views:

- **Portfolio**: pie chart of individual products by current value. Slice labels show the product abbreviations, not percentages.
- **Companies**: pie chart of market/category exposure: Europe, USA, China, Global. Slice labels show the market category, not percentages. Categories with 0% are automatically hidden.

The Portfolio section uses the current portfolio values supplied by the user:

| Product | Abbreviation | Current value | Market category | Reason |
|---|---|---:|---|---|
| Siemens Healthineers | SHL.DE | €852.00 | Europe | German |
| Verbund | VER.VI | €838.50 | Europe | Austria |
| Tomra Systems | TOM.OL | €1,011.60 | Europe | Norway |
| ANTA Sports | 2020.HK | €944.13 | China | China/Hong Kong |
| MS Europe 26/27 ABJ | MS EU 26/27 | €1,017.40 | Europe | Europe-Exposure |

Total current portfolio value: **€4,663.63**.

## Deploy

Upload/replace these files in GitHub:

- `app.py`
- `requirements.txt`
- `README.md`
- `.gitignore`
- `.streamlit/config.toml`

Then reboot/redeploy the Streamlit app.
