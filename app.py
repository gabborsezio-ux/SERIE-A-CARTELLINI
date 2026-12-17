import pandas as pd
import streamlit as st
from engine import Arbitro, Partita, Squadra, analizza_partita

st.set_page_config(page_title="Serie A - Over Cartellini", page_icon="🟨", layout="wide")
st.title("🟨 Serie A – Analisi Predittiva Over Cartellini")
st.caption("Modello statistico Poisson + trend arbitrali + contesto + Expected Value (EV)")

if "partite" not in st.session_state:
    st.session_state.partite = []

with st.sidebar:
    st.header("Impostazioni")
    soglia_ev = st.slider("Soglia minima EV (%)", min_value=0.0, max_value=15.0, value=3.0, step=0.5)
    if st.button("Svuota elenco partite"):
        st.session_state.partite = []
        st.rerun()

with st.expander("➕ Aggiungi una partita", expanded=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("Squadra Casa")
        casa_nome = st.text_input("Nome casa", value="Sassuolo")
        casa_pos = st.number_input("Posizione casa", 1, 20, 18)
        casa_falli = st.number_input("Falli medi casa", 0.0, 30.0, 13.5, 0.1)
        casa_gialli = st.number_input("Gialli medi casa", 0.0, 6.0, 2.2, 0.1)
        casa_u5 = st.number_input("Gialli ultime 5 casa", 0.0, 6.0, 2.4, 0.1)

    with col2:
        st.subheader("Squadra Trasferta")
        trasf_nome = st.text_input("Nome trasferta", value="Parma")
        trasf_pos = st.number_input("Posizione trasferta", 1, 20, 17)
        trasf_falli = st.number_input("Falli medi trasferta", 0.0, 30.0, 14.0, 0.1)
        trasf_gialli = st.number_input("Gialli medi trasferta", 0.0, 6.0, 2.3, 0.1)
        trasf_u5 = st.number_input("Gialli ultime 5 trasferta", 0.0, 6.0, 2.6, 0.1)

    with col3:
        st.subheader("Arbitro")
        arb_nome = st.text_input("Nome arbitro", value="Abisso")
        arb_stag = st.number_input("Media gialli stagione", 0.0, 10.0, 5.0, 0.1)
        arb_u10 = st.number_input("Media gialli ultime 10", 0.0, 10.0, 5.1, 0.1)
        arb_u5 = st.number_input("Media gialli ultime 5", 0.0, 10.0, 5.4, 0.1)
        arb_rossi = st.number_input("Media rossi stagione", 0.0, 2.0, 0.20, 0.02)
        arb_falli = st.number_input("Media falli fischiati", 0.0, 45.0, 27.5, 0.5)

    c1, c2, c3, c4 = st.columns(4)
    salvezza = c1.checkbox("Scontro salvezza", value=True)
    derby = c2.checkbox("Derby / rivalità", value=False)
    alta = c3.checkbox("Alta classifica", value=False)
    nota = c4.text_input("Nota tattica/duelli", value="")

    q1, q2, q3, q4 = st.columns(4)
    q25 = q1.number_input("Quota Over 2.5 (0=vuota)", 0.0, 10.0, 0.0, 0.05)
    q35 = q2.number_input("Quota Over 3.5 (0=vuota)", 0.0, 10.0, 0.0, 0.05)
    q45 = q3.number_input("Quota Over 4.5 (0=vuota)", 0.0, 10.0, 0.0, 0.05)
    q55 = q4.number_input("Quota Over 5.5 (0=vuota)", 0.0, 10.0, 0.0, 0.05)

    if st.button("Aggiungi alla classifica", type="primary"):
        p = Partita(
            casa=Squadra(casa_nome, int(casa_pos), casa_falli, casa_gialli, casa_u5),
            trasferta=Squadra(trasf_nome, int(trasf_pos), trasf_falli, trasf_gialli, trasf_u5),
            arbitro=Arbitro(arb_nome, arb_stag, arb_u5, arb_u10, arb_rossi, arb_falli),
            is_scontro_salvezza=salvezza,
            is_derby_o_rivalita=derby,
            is_alta_classifica=alta,
            nota_tattica=nota,
            quota_over_2_5=q25 if q25 > 1.0 else None,
            quota_over_3_5=q35 if q35 > 1.0 else None,
            quota_over_4_5=q45 if q45 > 1.0 else None,
            quota_over_5_5=q55 if q55 > 1.0 else None,
        )
        st.session_state.partite.append(p)
        st.success(f"Aggiunta: {casa_nome} - {trasf_nome}")

st.divider()
st.subheader("📊 Classifica Giornata")

if not st.session_state.partite:
    st.info("Inserisci una o più partite qui sopra per vedere la classifica ordinata.")
else:
    risultati = [analizza_partita(p, soglia_ev_pct=soglia_ev) for p in st.session_state.partite]
    df = pd.DataFrame(risultati).sort_values(by="xC (Cart. Attesi)", ascending=False).reset_index(drop=True)
    st.dataframe(df, use_container_width=True)

    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Scarica classifica CSV", data=csv_data, file_name="classifica_cartellini.csv", mime="text/csv")
