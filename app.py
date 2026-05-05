from __future__ import annotations

import os
import tempfile
from typing import List

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from scraper import BusinessRecord, GMBScraper, export_csv

load_dotenv()

st.set_page_config(page_title="GMB Scraper", page_icon="🔎", layout="wide")

st.markdown(
    """
    <style>
    .stApp { background: #171717; color: #f4f4f4; }
    .block-container { padding-top: 1.2rem; }
    div[data-testid="stTextInput"] input, div[data-testid="stSelectbox"] div[data-baseweb="select"], div[data-testid="stNumberInput"] input {
        background-color:#222 !important; color:#fff !important; border:1px solid #444 !important;
    }
    .metric-line {font-size:1.1rem; font-weight:600; margin-top:0.5rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Prospection Google Maps — Test UI")

with st.form("search"):
    c1, c2, c3 = st.columns(3)
    with c1:
        keyword = st.text_input("SECTEUR", value="pâtisserie")
    with c2:
        country = st.selectbox("PAYS", options=["France", "Belgique", "Suisse", "Canada"], index=0)
    with c3:
        zone = st.text_input("ZONE (OPTIONNEL)", value="Lyon")

    c4, c5, c6, c7 = st.columns([1, 1, 1, 1])
    with c4:
        extract_email = st.checkbox("Extraction email", value=True)
    with c5:
        detailed_hours = st.checkbox("Horaires détaillés", value=False)
    with c6:
        only_with_website = st.checkbox("Sans site web seulement", value=False)
    with c7:
        limit = st.number_input("Limite", min_value=10, max_value=500, value=50, step=10)

    lat = st.number_input("Latitude centre", value=45.7640, format="%.6f")
    lng = st.number_input("Longitude centre", value=4.8357, format="%.6f")

    submitted = st.form_submit_button("Lancer la recherche")

if submitted:
    api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
    if not api_key:
        st.error("Ajoute GOOGLE_MAPS_API_KEY dans le fichier .env")
        st.stop()

    query = keyword if not zone else f"{keyword} {zone} {country}"
    scraper = GMBScraper(api_key=api_key, email_enabled=extract_email)

    with st.spinner("Scraping en cours…"):
        raw = scraper.search_exhaustive(query, center_lat=lat, center_lng=lng)
        rows: List[BusinessRecord] = scraper.enrich_details(raw)

    if only_with_website:
        rows = [r for r in rows if r.website]

    rows = rows[: int(limit)]

    st.markdown(f"<div class='metric-line'>{len(rows)} prospects trouvés</div>", unsafe_allow_html=True)

    data = []
    for r in rows:
        data.append(
            {
                "Entreprise": r.name,
                "Catégorie": r.category,
                "Email": r.email,
                "Téléphone": r.phone,
                "Site web": r.website,
                "Adresse": r.address,
                "Note": r.rating,
                "Avis": r.reviews_count,
                "Horaires": r.opening_hours if detailed_hours else "",
            }
        )

    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        export_csv(rows, tmp.name)
        tmp_path = tmp.name

    with open(tmp_path, "rb") as f:
        st.download_button("Exporter CSV", data=f.read(), file_name="prospects.csv", mime="text/csv")
