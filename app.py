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

# Barre laterale : Logo Ministere de la Sante + Controle horaire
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
st.sidebar.subheader("Organisation des Zones")
st.sidebar.markdown("""
- **P1 - P10 :** Urgences & Staff de garde
- **P11 - P15 :** Zone Tampon (Plan Blanc)
- **P16 - P50 :** Visiteurs & Familles
""")

# En-tete principal
st.title("Systeme Intelligent de Regulation — Parking Hospitalier")
st.caption("Supervision IoT (MQTT) : controle d'acces en temps reel, protection des urgences et dispositif Plan Blanc.")

row = df[df["Heure"] == heure].iloc[0]
plan_blanc = int(row["Plan_Blanc"])
cap_u = 15 if plan_blanc == 1 else 10
cap_v = 35 if plan_blanc == 1 else 40

# Navigation par onglets
tab1, tab2, tab3 = st.tabs([
    "1. Supervision & Controle d'Acces",
    "2. Bilan & Performance (24h)",
    "3. Journal des Capteurs (CSV)"
])

with tab1:
    st.subheader(f"Situation a {heure} — {row['Periode']}")
    
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Urgences & Garde (Libres)", f"{int(row['Libres_Urgences'])} / {cap_u}")
    k2.metric("Visiteurs (Libres)", f"{int(row['Libres_Visiteurs'])} / {cap_v}")
    k3.metric("Temps d'attente Visiteurs", f"{row['Attente_min']:.0f} min")
    k4.metric("Mode Plan Blanc", "ACTIVE (+5 pl.)" if plan_blanc == 1 else "Normal")

    st.write("")
    b1, b2 = st.columns(2)
    with b1:
        st.markdown("**Barriere Urgences / Garde :** :green[OUVERTE (Acces prioritaire)]")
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
        
        fig, ax = plt.subplots(figsize=(6.5, 3.6))
        ax.imshow(matrice, cmap=ListedColormap(["#2E8B57", "#D9534F"]), vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(10))
        ax.set_xticklabels([f"C{j+1}" for j in range(10)], fontsize=8)
        ax.set_yticks(range(5))
        ax.set_yticklabels(["Urgences (1-10)", "Tampon (11-15) / Vis.", "Visiteurs (21-30)", "Visiteurs (31-40)", "Visiteurs (41-50)"], fontsize=8)
        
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
        st.markdown("**Evolution du taux d'occupation sur 24h**")
        fig2, ax2 = plt.subplots(figsize=(6.5, 3.6))
        ax2.plot(df["Heure"], df["Taux_Visiteurs"], label="Visiteurs (%)", color="#D9534F", linewidth=2)
        ax2.plot(df["Heure"], df["Taux_Urgences"], label="Urgences / Garde (%)", color="#2E8B57", linewidth=2)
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
    m2.metric("Occ. Moyenne Urgences", f"{df['Taux_Urgences'].mean():.1f} %")
    m3.metric("Temps d'attente Moyen", f"{df['Attente_min'].mean():.1f} min")
    m4.metric("Frequence Saturation", f"{(df['Saturation'].mean()*100):.1f} %")

    st.divider()
    c_tab, c_graph = st.columns([1, 1.3])
    resume = df.groupby("Periode")[["Taux_Visiteurs", "Taux_Urgences", "Attente_min"]].mean().round(1)
    
    with c_tab:
        st.markdown("**Comparaison par periode hospitaliere**")
        st.dataframe(resume, use_container_width=True)
        
    with c_graph:
        fig3, ax3 = plt.subplots(figsize=(7, 3.5))
        x = np.arange(len(resume.index))
        w = 0.25
        ax3.bar(x - w, resume["Taux_Visiteurs"], w, label="Occ. Visiteurs (%)", color="#D9534F")
        ax3.bar(x, resume["Taux_Urgences"], w, label="Occ. Urgences (%)", color="#2E8B57")
        ax3.bar(x + w, resume["Attente_min"], w, label="Attente (min)", color="#337AB7")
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
