import streamlit as st
import pandas as pd
import json
import os
import base64
from datetime import date, timedelta
import streamlit.components.v1 as components
from moteur import Lecteur, Programme, JOURS_SEMAINE, premiere_semaine_complete
from generateur_pdf import creer_pdf_planning

st.set_page_config(
    page_title="Planning des Lecteurs",
    page_icon="./static/apple-touch-icon.png",
    layout="wide"
)

# ==========================================
# ICÔNE IPHONE (Injection Base64 anti-cache)
# ==========================================
def injecter_icone_ios(chemin_image: str):
    if os.path.exists(chemin_image):
        with open(chemin_image, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        components.html(f"""
        <script>
            const doc = window.parent.document;
            const dataUrl = "data:image/png;base64,{b64}";

            function forcerIcone() {{
                doc.querySelectorAll('link[rel*="icon"]').forEach(el => {{
                    if (el.href !== dataUrl) el.remove();
                }});
                if (!doc.querySelector('link[rel="apple-touch-icon"]')) {{
                    const linkApple = doc.createElement('link');
                    linkApple.rel = 'apple-touch-icon';
                    linkApple.sizes = '180x180';
                    linkApple.href = dataUrl;
                    doc.head.appendChild(linkApple);
                }}
            }}

            forcerIcone();
            new MutationObserver(forcerIcone).observe(doc.head, {{ childList: true }});
        </script>
        """, height=0, width=0)

injecter_icone_ios("./static/apple-touch-icon.png")

# ==========================================
# GESTION DU THÈME (CLAIR / SOMBRE)
# ==========================================
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

def appliquer_theme(dark: bool):
    if dark:
        bg_app = "#180808"          # Lie-de-vin très sombre
        bg_card = "#220D0D"         # Légèrement plus clair pour les cartes
        fg_main = "#FFF7E6"         # Milk pour textes et bordures
        accent_btn = "#B8140E"      # Wine lumineux
        accent_hover = "#930400"
        shadow_color = "#95BAEB"    # Ombre Heavenly Blue pour contraster sur le sombre
        vedette_bg = "#1F3A5F"      # Bleu nuit profond
        vedette_title = "#95BAEB"
        vedette_shadow = "#180808"
    else:
        bg_app = "#FFF7E6"          # Milk
        bg_card = "#FFF7E6"
        fg_main = "#930400"         # Wine
        accent_btn = "#930400"
        accent_hover = "#700300"
        shadow_color = "#930400"
        vedette_bg = "#95BAEB"      # Heavenly Blue
        vedette_title = "#FFF7E6"
        vedette_shadow = "#930400"

    st.markdown(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,800;9..144,900&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        .stApp {{
            background-color: {bg_app};
            color: {fg_main};
            font-family: 'Plus Jakarta Sans', sans-serif;
            transition: background-color 0.2s ease, color 0.2s ease;
        }}
        header[data-testid="stHeader"] {{ background: transparent; }}

        h1, h2, h3, .titre-affiche {{
            font-family: 'Fraunces', serif !important;
            font-weight: 900 !important;
            color: {fg_main} !important;
            letter-spacing: -0.02em;
            text-transform: lowercase !important;
        }}
        .titre-affiche {{
            font-size: 2.8rem;
            line-height: 1.05;
            margin-bottom: 0.2rem;
        }}

        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {bg_card};
            border: 2.5px solid {fg_main} !important;
            border-radius: 16px !important;
            padding: 1rem !important;
            box-shadow: 4px 4px 0px {shadow_color};
        }}

        .carte-vedette {{
            background-color: {vedette_bg};
            border: 2.5px solid {fg_main};
            border-radius: 16px;
            padding: 1.5rem;
            box-shadow: 5px 5px 0px {shadow_color};
            color: #FFF7E6;
            margin-bottom: 1rem;
        }}
        .carte-vedette h2 {{
            color: {vedette_title} !important;
            text-shadow: 2px 2px 0px {vedette_shadow};
        }}

        .stButton > button, .stDownloadButton > button {{
            background-color: {accent_btn} !important;
            color: #FFF7E6 !important;
            border: 2px solid {fg_main} !important;
            border-radius: 12px !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-weight: 700 !important;
            box-shadow: 3px 3px 0px #95BAEB;
            transition: all 0.1s ease;
        }}
        .stButton > button:hover, .stDownloadButton > button:hover {{
            background-color: {accent_hover} !important;
            transform: translate(-1px, -1px);
            box-shadow: 4px 4px 0px #95BAEB;
        }}

        /* Bouton et zone de dépôt du st.file_uploader */
        section[data-testid="stFileUploaderDropzone"] {{
            background-color: {vedette_bg} !important;
            border: 2px dashed {fg_main} !important;
            border-radius: 12px !important;
        }}
        section[data-testid="stFileUploaderDropzone"] small,
        section[data-testid="stFileUploaderDropzone"] span {{
            color: {vedette_title} !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button {{
            background-color: {accent_btn} !important;
            color: #FFF7E6 !important;
            border: 2px solid {fg_main} !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button:hover {{
            background-color: {accent_hover} !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button svg {{
            fill: #FFF7E6 !important;
        }}

        label, .stMarkdown p, div[data-testid="stCaptionContainer"] p {{
            color: {fg_main} !important;
            font-weight: 600;
        }}

        /* Onglets (Tabs) */
        button[data-baseweb="tab"] p {{
            color: {fg_main} !important;
        }}

        div[data-testid="stDataFrame"], div[data-testid="stDataEditor"] {{
            border: 2px solid {fg_main};
            border-radius: 12px;
            overflow: hidden;
        }}

        div[data-testid="stAlert"],
        div[data-testid="stAlertContainer"],
        div[role="alert"] {{
            background-color: {accent_btn} !important;
            border: 2px solid {fg_main} !important;
            border-radius: 12px !important;
            color: #FFF7E6 !important;
        }}
        div[data-testid="stAlert"] p,
        div[data-testid="stAlertContainer"] p,
        div[role="alert"] p {{
            color: #FFF7E6 !important;
            font-weight: 600 !important;
        }}

        /* ==========================================
           OPTIMISATION MOBILE (iPhone / Smartphone)
           ========================================== */
        @media (max-width: 768px) {{
            .titre-affiche {{
                font-size: 1.9rem !important;
                line-height: 1.1 !important;
            }}
            div[data-testid="stVerticalBlockBorderWrapper"] {{
                padding: 0.75rem !important;
                box-shadow: 3px 3px 0px {shadow_color} !important;
            }}
            .carte-vedette {{
                padding: 1rem !important;
                margin-top: 1rem !important;
            }}
            .stButton > button, .stDownloadButton > button {{
                min-height: 48px !important;
                font-size: 1rem !important;
            }}
        }}
    </style>
    """, unsafe_allow_html=True)

appliquer_theme(st.session_state.dark_mode)

# ==========================================
# AUTHENTIFICATION & INITIALISATION
# ==========================================
def verifier_acces() -> bool:
    if st.session_state.get("authentifie", False):
        return True

    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        with st.container(border=True):
            t_lock, t_dark = st.columns([3, 1.3])
            with t_lock:
                st.markdown('<div class="titre-affiche">accès protégé</div>', unsafe_allow_html=True)
            with t_dark:
                st.toggle("🌙 sombre", key="dark_mode")

            st.markdown("Connecte-toi pour charger ta liste privée, ou démarre avec une liste vierge à importer.")
            
            mdp_saisi = st.text_input("Mot de passe", type="password", placeholder="••••••••")
            
            b1, b2 = st.columns(2)
            with b1:
                if st.button("Se connecter", use_container_width=True):
                    mdp_attendu = st.secrets.get("MOT_DE_PASSE", "")
                    if mdp_attendu and mdp_saisi == mdp_attendu:
                        st.session_state.authentifie = True
                        st.session_state.lecteurs = sorted(list(st.secrets.get("LECTEURS_PRIVES", [])))
                        st.rerun()
                    else:
                        st.error("Mot de passe incorrect.")
            with b2:
                if st.button("Liste vierge", use_container_width=True):
                    st.session_state.authentifie = True
                    st.session_state.lecteurs = []
                    st.rerun()
    return False

if not verifier_acces():
    st.stop()

if "lecteurs" not in st.session_state:
    st.session_state.lecteurs = []
if "absences" not in st.session_state:
    st.session_state.absences = []
if "evenements" not in st.session_state:
    st.session_state.evenements = []
if "planning_hebdo" not in st.session_state:
    st.session_state.planning_hebdo = None

# ==========================================
# LAYOUT ASYMÉTRIQUE
# ==========================================
col_gauche, col_droite = st.columns([1.85, 1], gap="large")

with col_gauche:
    # 1. BLOC SUPÉRIEUR : Période & Horaires + Dark Mode + Verrouiller
    with st.container(border=True):
        t_col, dark_col, btn_deco_col = st.columns([3.2, 1.1, 1.1])
        with t_col:
            st.markdown('<div class="titre-affiche">planning des lecteurs</div>', unsafe_allow_html=True)
        with dark_col:
            st.toggle("🌙 sombre", key="dark_mode")
        with btn_deco_col:
            if st.button("Verrouiller", use_container_width=True):
                st.session_state.authentifie = False
                st.session_state.lecteurs = []
                st.session_state.planning_hebdo = None
                st.rerun()
        
        mois_noms = {
            1: "janvier", 2: "février", 3: "mars", 4: "avril",
            5: "mai", 6: "juin", 7: "juillet", 8: "août",
            9: "septembre", 10: "octobre", 11: "novembre", 12: "décembre"
        }
        p1, p2, p3 = st.columns(3)
        with p1:
            mois_debut = st.selectbox("Mois de début", options=list(mois_noms.keys()), format_func=lambda x: mois_noms[x], index=0)
        with p2:
            annee = st.number_input("Année", min_value=2026, max_value=2035, value=2027)
        with p3:
            duree_mois = st.slider("Durée (mois)", min_value=1, max_value=6, value=4)

        h1, h2, h3, h4 = st.columns(4)
        with h1:
            jour_eba = st.selectbox("Jour réunion semaine", options=list(JOURS_SEMAINE.keys()), format_func=lambda x: JOURS_SEMAINE[x], index=1)
        with h2:
            heure_eba = st.text_input("Horaire semaine", value="19h30")
        with h3:
            jour_tdg = st.selectbox("Jour réunion week-end", options=list(JOURS_SEMAINE.keys()), format_func=lambda x: JOURS_SEMAINE[x], index=6)
        with h4:
            heure_tdg = st.text_input("Horaire week-end", value="10h00")

    premier_lundi = premiere_semaine_complete(mois_debut, annee)

    # 2. BLOC CENTRAL ASYMÉTRIQUE
    sub_gauche, sub_droite = st.columns([1, 1.5], gap="medium")

    with sub_gauche:
        with st.container(border=True):
            st.subheader("exceptions & effectif")
            pas_tdg = st.multiselect(f"Jamais le {JOURS_SEMAINE[jour_tdg]} :", options=st.session_state.lecteurs)
            pas_eba = st.multiselect(f"Jamais le {JOURS_SEMAINE[jour_eba]} :", options=st.session_state.lecteurs)
            
            st.divider()
            with st.expander(f"effectif ({len(st.session_state.lecteurs)})", expanded=(len(st.session_state.lecteurs) == 0)):
                fichier_importe = st.file_uploader(
                    "Importer une liste (.txt ou .json)",
                    type=["txt", "json"],
                    help="Un nom par ligne (.txt) ou export .json"
                )
                if fichier_importe is not None:
                    contenu = fichier_importe.read().decode("utf-8")
                    if fichier_importe.name.endswith(".json"):
                        nouvelle_liste = json.loads(contenu)
                    else:
                        nouvelle_liste = [ligne.strip() for ligne in contenu.splitlines() if ligne.strip()]
                    
                    if nouvelle_liste and sorted(list(set(nouvelle_liste))) != st.session_state.lecteurs:
                        st.session_state.lecteurs = sorted(list(set(nouvelle_liste)))
                        st.toast(f"{len(st.session_state.lecteurs)} lecteurs importés !")
                        st.rerun()

                nouveau_nom = st.text_input("Nouveau lecteur", placeholder="Prénom Nom")
                if st.button("Ajouter", use_container_width=True):
                    nom_propre = nouveau_nom.strip()
                    if nom_propre and nom_propre not in st.session_state.lecteurs:
                        st.session_state.lecteurs.append(nom_propre)
                        st.session_state.lecteurs.sort()
                        st.rerun()
                
                if st.session_state.lecteurs:
                    lecteur_suppr = st.selectbox("Retirer", options=[""] + st.session_state.lecteurs)
                    if st.button("Supprimer", use_container_width=True) and lecteur_suppr:
                        st.session_state.lecteurs.remove(lecteur_suppr)
                        st.rerun()

                    export_json = json.dumps(st.session_state.lecteurs, ensure_ascii=False, indent=2).encode("utf-8")
                    st.download_button(
                        label="Exporter la liste (.json)",
                        data=export_json,
                        file_name="liste_lecteurs.json",
                        mime="application/json",
                        use_container_width=True
                    )

    with sub_droite:
        with st.container(border=True):
            onglet_abs, onglet_evt = st.tabs(["absences & vacances", "événements spéciaux"])
            
            with onglet_abs:
                if not st.session_state.lecteurs:
                    st.info("Ajoute ou importe d'abord des lecteurs dans l'effectif.")
                else:
                    lecteur_abs = st.selectbox("Lecteur concerné", options=st.session_state.lecteurs)
                    d1, d2 = st.columns(2)
                    with d1:
                        date_debut_abs = st.date_input("Du", value=premier_lundi, key="abs_d1")
                    with d2:
                        date_fin_abs = st.date_input("Au", value=date_debut_abs + timedelta(days=6), min_value=date_debut_abs, key="abs_d2")
                    
                    if st.button("Enregistrer l'absence", use_container_width=True):
                        st.session_state.absences.append({
                            "Lecteur": lecteur_abs,
                            "Du": date_debut_abs.strftime("%d/%m/%Y"),
                            "Au": date_fin_abs.strftime("%d/%m/%Y"),
                            "debut": date_debut_abs,
                            "fin": date_fin_abs
                        })
                        st.toast(f"Absence enregistrée pour {lecteur_abs}")
                        st.rerun()

                    if st.session_state.absences:
                        st.dataframe(pd.DataFrame(st.session_state.absences)[["Lecteur", "Du", "Au"]], use_container_width=True, hide_index=True, height=110)
                        if st.button("Vider absences", use_container_width=True):
                            st.session_state.absences = []
                            st.rerun()

            with onglet_evt:
                nom_evt = st.text_input("Nom de l'événement", value="Assemblée de circonscription")
                e1, e2 = st.columns(2)
                with e1:
                    date_debut_evt = st.date_input("Début", value=premier_lundi, key="evt_d1")
                with e2:
                    date_fin_evt = st.date_input("Fin", value=date_debut_evt + timedelta(days=6), min_value=date_debut_evt, key="evt_d2")
                
                if st.button("Bloquer cette période", use_container_width=True):
                    if not nom_evt.strip():
                        st.error("Indique un nom pour l'événement.")
                    else:
                        st.session_state.evenements.append({
                            "Événement": nom_evt.strip(),
                            "Du": date_debut_evt.strftime("%d/%m/%Y"),
                            "Au": date_fin_evt.strftime("%d/%m/%Y"),
                            "nom": nom_evt.strip(),
                            "debut": date_debut_evt,
                            "fin": date_fin_evt
                        })
                        st.toast(f"Période bloquée : {nom_evt.strip()}")
                        st.rerun()

                if st.session_state.evenements:
                    st.dataframe(pd.DataFrame(st.session_state.evenements)[["Événement", "Du", "Au"]], use_container_width=True, hide_index=True, height=110)
                    if st.button("Vider événements", use_container_width=True):
                        st.session_state.evenements = []
                        st.rerun()

    # 3. BLOC INFÉRIEUR : Génération + Tableau Modifiable + Export PDF
    with st.container(border=True):
        if st.button("générer le programme", use_container_width=True):
            if not st.session_state.lecteurs:
                st.error("Ajoute ou importe au moins un lecteur avant de générer le programme.")
            else:
                objets_lecteurs = []
                for nom in st.session_state.lecteurs:
                    interdits = []
                    if nom in pas_tdg:
                        interdits.append(jour_tdg)
                    if nom in pas_eba:
                        interdits.append(jour_eba)
                        
                    lecteur = Lecteur(nom, jours_interdits=interdits)
                    for abs_item in st.session_state.absences:
                        if abs_item["Lecteur"] == nom:
                            lecteur.definir_absence(abs_item["debut"], abs_item["fin"])
                    objets_lecteurs.append(lecteur)

                pgm = Programme(
                    objets_lecteurs,
                    mois_debut=mois_debut,
                    annee=annee,
                    duree_mois=duree_mois,
                    jour_eba=jour_eba,
                    heure_eba=heure_eba,
                    jour_tdg=jour_tdg,
                    heure_tdg=heure_tdg,
                    evenements_speciaux=st.session_state.evenements
                )
                pgm.generer()
                st.session_state.planning_hebdo = pgm.planning_hebdo
                st.rerun()

        planning_mis_a_jour = []

        if isinstance(st.session_state.planning_hebdo, list) and len(st.session_state.planning_hebdo) > 0:
            st.subheader("aperçu du programme (modifiable)")
            st.caption("Double-clique sur une cellule pour modifier manuellement un lecteur ou un événement.")

            col_eba_label = f"Lecteur EBA ({JOURS_SEMAINE[jour_eba]} {heure_eba})"
            col_tdg_label = f"Lecteur TdG ({JOURS_SEMAINE[jour_tdg]} {heure_tdg})"

            df_affichage = pd.DataFrame([
                {
                    "Date": item["Semaine"],
                    col_eba_label: item["EBA"],
                    col_tdg_label: item["TdG"]
                }
                for item in st.session_state.planning_hebdo
            ])

            df_edite = st.data_editor(
                df_affichage,
                use_container_width=True,
                hide_index=True,
                height=390,
                disabled=["Date"],
                key="editeur_planning"
            )

            for _, row in df_edite.iterrows():
                planning_mis_a_jour.append({
                    "Semaine": str(row["Date"]),
                    "EBA": str(row[col_eba_label]),
                    "TdG": str(row[col_tdg_label])
                })

            mois_fin_num = ((mois_debut + duree_mois - 2) % 12) + 1
            titre_pdf = f"Programme lecture EBA/TG - {mois_noms[mois_debut]} à {mois_noms[mois_fin_num]} {annee}"

            pdf_bytes = creer_pdf_planning(
                planning_mis_a_jour,
                jour_eba, heure_eba,
                jour_tdg, heure_tdg,
                titre_pdf
            )

            b_pdf, b_csv = st.columns(2)
            with b_pdf:
                st.download_button(
                    label="Télécharger le PDF",
                    data=pdf_bytes,
                    file_name=f"Pgm_Lectures_{annee}_{mois_debut:02d}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            with b_csv:
                csv = df_edite.to_csv(index=False, sep=";").encode("utf-8-sig")
                st.download_button(
                    label="Télécharger en CSV / Excel",
                    data=csv,
                    file_name=f"Pgm_Lectures_{annee}_{mois_debut:02d}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

# ==========================================
# ZONE VEDETTE DE DROITE (Recalculée en temps réel selon les éditions)
# ==========================================
with col_droite:
    st.markdown(f"""
    <div class="carte-vedette">
        <h2>bilan & équité</h2>
        <p style="color: #FFF7E6 !important; font-weight: 500; margin-bottom: 0;">
            contrôle en direct de la répartition entre eba ({JOURS_SEMAINE[jour_eba]}) et tdg ({JOURS_SEMAINE[jour_tdg]}).
        </p>
    </div>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        if planning_mis_a_jour:
            compteur = {nom: {"EBA": 0, "TdG": 0} for nom in st.session_state.lecteurs}
            for item in planning_mis_a_jour:
                if item["EBA"] in compteur:
                    compteur[item["EBA"]]["EBA"] += 1
                if item["TdG"] in compteur:
                    compteur[item["TdG"]]["TdG"] += 1

            df_bilan = pd.DataFrame([
                {
                    "Lecteur": nom,
                    "Total": stats["EBA"] + stats["TdG"],
                    "EBA": stats["EBA"],
                    "TdG": stats["TdG"]
                }
                for nom, stats in sorted(compteur.items())
            ])

            st.dataframe(
                df_bilan,
                use_container_width=True,
                hide_index=True,
                height=680,
                column_config={
                    "Total": st.column_config.ProgressColumn(
                        "Total",
                        min_value=0,
                        max_value=4,
                        format="%d"
                    )
                }
            )
        else:
            st.info("clique sur « générer le programme » à gauche pour afficher le bilan d'équité ici.")