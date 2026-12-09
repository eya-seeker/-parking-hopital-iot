# Application Streamlit de supervision temps reel (IHM Operateur - 4 Zones Hospitalieres)
# Deployee sur Streamlit Cloud et executable localement via : streamlit run app.py

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import os

st.set_page_config(page_title="Gestion Parking Hopital", layout="wide")

if not os.path.exists("donnees_parking_hopital.csv"):
    st.markdown(":red[Fichier donnees_parking_hopital.csv introuvable. Executez d'abord la simulation.]")
    st.stop()

# Lecture du CSV en forcant Etat_Places en chaine de caracteres (evite OverflowError)
df = pd.read_csv("donnees_parking_hopital.csv", dtype={"Etat_Places": str})

# Barre laterale : Logo Ministere de la Sante + Controle horaire + 4 Zones
if os.path.exists("logo_sante.png"):
    c1, c2, c3 = st.sidebar.columns([1, 2, 1])
    with c2:
        st.image("logo_sante.png", width=120)

st.sidebar.title("Poste de Controle")
heure = st.sidebar.select_slider(
    "Heure de supervision :",
    options=df["Heure"].tolist(),
    value="10:30"
)

st.sidebar.divider()
st.sidebar.subheader("Organisation des 4 Zones")
st.sidebar.markdown("""
- **P1 - P6 (6 pl.) :** Urgences & Ambulances
- **P7 - P15 (9 pl.) :** Staff Medical *(Medecins, Infirmiers, Residents)*
- **P16 - P20 (5 pl.) :** Zone Tampon *(reservee aux urgences)*
- **P21 - P50 (30 pl.) :** Visiteurs & Familles
""")

# En-tete principal
st.title("Systeme Intelligent de Regulation — Parking Hospitalier")
st.caption("Supervision IoT (MQTT) : controle d'acces en temps reel, protection des urgences, du staff de garde et dispositif Plan Blanc.")

row = df[df["Heure"] == heure].iloc[0]
plan_blanc = int(row["Plan_Blanc"])
cap_u = 11  # P1-P6 + tampon P16-P20
cap_s = 9
cap_v = 30

# Navigation par onglets
tab1, tab2, tab3 = st.tabs([
    "1. Supervision & Controle d'Acces",
    "2. Bilan & Performance (24h)",
    "3. Journal des Capteurs (CSV)"
])

with tab1:
    st.subheader(f"Situation a {heure} — {row['Periode']}")

    # 5 Indicateurs cles (les 4 zones + Mode Plan Blanc)
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Urgences (Libres)", f"{int(row['Libres_Urgences'])} / {cap_u}")
    k2.metric("Staff Medical (Libres)", f"{int(row['Libres_Staff'])} / {cap_s}")
    k3.metric("Visiteurs (Libres)", f"{int(row['Libres_Visiteurs'])} / {cap_v}")
    k4.metric("Attente Visiteurs", f"{row['Attente_min']:.0f} min")
    k5.metric("Mode Plan Blanc", "ACTIVE" if plan_blanc == 1 else "Normal")

    st.write("")
    b1, b2 = st.columns(2)
    with b1:
        if int(row["Debordement_Urgences"]) > 0:
            st.markdown(f"**Barriere Urgences :** :orange[OUVERTE : {int(row['Debordement_Urgences'])} vehicule(s) diriges vers d'autres zones]")
        else:
            st.markdown("**Barriere Urgences & Staff Garde :** :green[OUVERTE (Acces prioritaire)]")
    with b2:
        statut = str(row["Statut_Panneau"])
        if "COMPLET" in statut:
            st.markdown(f"**Barriere Visiteurs :** :red[FERMEE — Panneau : {statut}]")
        elif "ALERTE" in statut:
            st.markdown(f"**Barriere Visiteurs :** :orange[OUVERTE — Panneau : {statut}]")
        else:
            st.markdown(f"**Barriere Visiteurs :** :green[OUVERTE — Panneau : {statut}]")

    st.divider()

    g1, g2 = st.columns(2)
    with g1:
        st.markdown(f"**Etat reel des 50 capteurs a {heure}** *(Vert = Libre, Rouge = Occupe)*")
        chaine_etat = str(row["Etat_Places"]).zfill(50)
        grille = np.array([int(c) for c in chaine_etat])
        matrice = grille.reshape(5, 10)

        fig, ax = plt.subplots(figsize=(6.8, 3.8))
        ax.imshow(matrice, cmap=ListedColormap(["#2E8B57", "#D9534F"]), vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(10))
        ax.set_xticklabels([f"C{j+1}" for j in range(10)], fontsize=8)
        ax.set_yticks(range(5))
        ax.set_yticklabels([
            "Urg (1-6) + Staff (7-10)",
            "Staff (11-15) + Tamp (16-20)",
            "Visiteurs (P21-P30)",
            "Visiteurs (P31-P40)",
            "Visiteurs (P41-P50)"
        ], fontsize=8)

        ax.set_xticks(np.arange(-0.5, 10, 1), minor=True)
        ax.set_yticks(np.arange(-0.5, 5, 1), minor=True)
        ax.grid(which="minor", color="white", linestyle="-", linewidth=1.5)
        ax.tick_params(which="minor", bottom=False, left=False)

        for i in range(5):
            for j in range(10):
                num = i * 10 + j + 1
                txt = "OCC" if matrice[i, j] == 1 else "LIB"
                ax.text(j, i, f"P{num}\n{txt}", ha="center", va="center", color="white", fontsize=7, fontweight="bold")

        plt.tight_layout()
        st.pyplot(fig)

    with g2:
        st.markdown("**Evolution du taux d'occupation des zones sur 24h**")
        fig2, ax2 = plt.subplots(figsize=(6.8, 3.8))
        ax2.plot(df["Heure"], df["Taux_Visiteurs"], label="Visiteurs (%)", color="#D9534F", linewidth=2)
        ax2.plot(df["Heure"], df["Taux_Staff"], label="Staff Medical (%)", color="#337AB7", linewidth=2)
        ax2.plot(df["Heure"], df["Taux_Urgences"], label="Urgences (%)", color="#2E8B57", linewidth=2)
        ax2.axhline(85, color="#F0AD4E", linestyle="--", linewidth=1, label="Alerte (85%)")
        ax2.axvline(heure, color="#333333", linestyle=":", linewidth=1.5, label=f"Heure ({heure})")
        ax2.set_xticks(df["Heure"][::6])
        ax2.tick_params(axis="x", rotation=45)
        ax2.set_ylim(0, 110)
        ax2.set_ylabel("Occupation (%)")
        ax2.grid(True, alpha=0.3)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        ax2.legend(fontsize=8, loc="upper left")
        plt.tight_layout()
        st.pyplot(fig2)

with tab2:
    st.subheader("Synthese des performances sur 24 heures")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Occ. Moyenne Visiteurs", f"{df['Taux_Visiteurs'].mean():.1f} %")
    m2.metric("Occ. Moyenne Staff Medical", f"{df['Taux_Staff'].mean():.1f} %")
    m3.metric("Occ. Moyenne Urgences", f"{df['Taux_Urgences'].mean():.1f} %")
    m4.metric("Temps d'attente Moyen", f"{df['Attente_min'].mean():.1f} min")
    n1, n2, n3 = st.columns(3)
    n1.metric("Places libres (moyenne)", f"{df['Libres_Total'].mean():.1f} / 50")
    n2.metric("Frequence de saturation", f"{df['Saturation'].mean() * 100:.1f} %")
    n3.metric("Urgences bloquees", f"{int(df['Urgences_Refusees'].iloc[-1])}")
    if os.path.exists("comparaison_strategies.csv"):
        st.markdown("**Classique vs Intelligente (memes arrivees)**")
        st.dataframe(pd.read_csv("comparaison_strategies.csv"), hide_index=True)

    st.divider()
    c_tab, c_graph = st.columns([1, 1.3])
    resume = df.groupby("Periode")[["Taux_Visiteurs", "Taux_Staff", "Taux_Urgences", "Attente_min"]].mean().round(1)

    with c_tab:
        st.markdown("**Comparaison par periode hospitaliere**")
        st.dataframe(resume, use_container_width=True)

    with c_graph:
        fig3, ax3 = plt.subplots(figsize=(7, 3.5))
        x = np.arange(len(resume.index))
        w = 0.2
        ax3.bar(x - 1.5*w, resume["Taux_Visiteurs"], w, label="Visiteurs (%)", color="#D9534F")
        ax3.bar(x - 0.5*w, resume["Taux_Staff"], w, label="Staff Medical (%)", color="#337AB7")
        ax3.bar(x + 0.5*w, resume["Taux_Urgences"], w, label="Urgences (%)", color="#2E8B57")
        ax3.bar(x + 1.5*w, resume["Attente_min"], w, label="Attente (min)", color="#F0AD4E")
        ax3.set_xticks(x)
        ax3.set_xticklabels(resume.index, rotation=15, ha="right", fontsize=8.5)
        ax3.set_ylabel("Valeur (% ou min)")
        ax3.grid(True, axis="y", alpha=0.3)
        ax3.spines["top"].set_visible(False)
        ax3.spines["right"].set_visible(False)
        ax3.legend(fontsize=8)
        plt.tight_layout()
        st.pyplot(fig3)

with tab3:
    st.subheader("Historique des donnees capteurs (Subscriber MQTT -> CSV)")
    st.dataframe(df, use_container_width=True)
