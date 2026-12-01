import os
import json
from datetime import date, datetime

import pandas as pd
import streamlit as st
from supabase import create_client, Client


# =========================================================
# CONFIGURAZIONE
# =========================================================

st.set_page_config(
    page_title="Spaccatura: passaggi",
    page_icon="🚗",
    layout="wide"
)

# Miglioramenti di leggibilità su smartphone
st.markdown(
    """
    <style>
    @media (max-width: 768px) {
      .block-container { padding-left: 0.8rem; padding-right: 0.8rem; }
      [data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: 0.6rem; }
      [data-testid="column"] { min-width: 100% !important; flex: 1 1 100% !important; }
      [data-testid="stDataFrame"] { overflow-x: auto; }
      .stButton > button, .stDownloadButton > button { min-height: 2.8rem; width: 100%; }
      input, textarea { font-size: 16px !important; }
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("🚗 Spaccatura: passaggi")

st.caption(
    "Registro condiviso dei viaggi, dei chilometri da ricambiare "
    "e delle modifiche effettuate."
)


def get_config():
    try:
        url = st.secrets["supabase"]["url"]
        key = st.secrets["supabase"]["key"]
    except Exception:
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")

    return url, key


url, key = get_config()

if not url or not key:
    st.error(
        "Configurazione Supabase non trovata. "
        "Controlla secrets.toml o le variabili d'ambiente."
    )
    st.stop()


supabase: Client = create_client(url, key)


# =========================================================
# FUNZIONI DI SUPPORTO
# =========================================================

def log_change(actor_name, action, trip_id, description,
               old_data=None, new_data=None):
    """
    Registra un'operazione nella tabella change_log.
    """

    payload = {
        "actor_name": actor_name,
        "action": action,
        "trip_id": str(trip_id) if trip_id is not None else None,
        "description": description,
        "old_data": old_data,
        "new_data": new_data
    }

    supabase.table("change_log").insert(payload).execute()


def trip_snapshot(trip, name_by_id):
    """
    Crea una copia leggibile dei dati del viaggio,
    utile per confrontare la situazione precedente e successiva.
    """
