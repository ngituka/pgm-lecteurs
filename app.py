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
        bg_app = "#180808"
        bg_card = "#220D0D"
        fg_main = "#FFF7E6"
        accent_btn = "#B8140E"
        accent_hover = "#930400"
        shadow_color = "#95BAEB"
        vedette_bg = "#1F3A5F"
        vedette_title = "#95BAEB"
        vedette_shadow = "#180808"
    else:
        bg_app = "#FFF7E6"
        bg_card = "#FFF7E6"
        fg_main = "#930400"
        accent_btn = "#930400"
        accent_hover = "#700300"
        shadow_color = "#930400"
        vedette_bg = "#95BAEB"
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
# UTILITAIRES DE SAUVEGARDE (JSON & LOCALSTORAGE)
# ==========================================
def serialiser_etat(planning_courant: list[dict] | None = None) -> str:
    """Convertit toute la session en JSON propre pour iCloud ou localStorage."""
    absences_ser = [
        {
            "Lecteur": a["Lecteur"],
            "Du": a["Du"],
            "Au": a["Au"],
            "debut": a["debut"].isoformat(),
            "fin": a["fin"].isoformat(),
        }
        for a in st.session_state.get("absences", [])
    ]
    evenements_ser = [
        {
            "Événement": e["Événement"],
            "Du": e["Du"],
            "Au": e["Au"],
            "nom": e["nom"],
            "debut": e["debut"].isoformat(),
            "fin": e["fin"].isoformat(),
        }
        for e in st.session_state.get("evenements", [])
    ]
    payload = {
        "type": "projet_planning_lecteurs",
        "lecteurs": st.session_state.get("lecteurs", []),
        "absences": absences_ser,
        "evenements": evenements_ser,
        "planning_hebdo": planning_courant if planning_courant is not None else st.session_state.get("planning_hebdo"),
        "config": {
            "mois_debut": st.session_state.get("cfg_mois_debut", 1),
            "annee": st.session_state.get("cfg_annee", 2027),
            "duree_mois": st.session_state.get("cfg_duree_mois", 4),
            "jour_eba": st.session_state.get("cfg_jour_eba", 1),
            "heure_eba": st.session_state.get("cfg_heure_eba", "19h30"),
            "jour_tdg": st.session_state.get("cfg_jour_tdg", 6),
            "heure_tdg": st.session_state.get("cfg_heure_tdg", "10h00"),
            "pas_tdg": st.session_state.get("cfg_pas_tdg", []),
            "pas_eba": st.session_state.get("cfg_pas_eba", []),
        }
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)

def restaurer_etat_depuis_json(contenu_json: str) -> bool:
    """Charge un fichier de projet complet (.json) dans st.session_state."""
    try:
        data = json.loads(contenu_json)
        if not isinstance(data, dict) or "lecteurs" not in data:
            return False

        if isinstance(data["lecteurs"], list):
            st.session_state.lecteurs = sorted(list(set(data["lecteurs"])))

        if "absences" in data:
            st.session_state.absences = [
                {
                    "Lecteur": a["Lecteur"],
                    "Du": a["Du"],
                    "Au": a["Au"],
                    "debut": date.fromisoformat(a["debut"]),
                    "fin": date.fromisoformat(a["fin"]),
                }
                for a in data["absences"]
            ]

        if "evenements" in data:
            st.session_state.evenements = [
                {
                    "Événement": e["Événement"],
                    "Du": e["Du"],
                    "Au": e["Au"],
                    "nom": e["nom"],
                    "debut": date.fromisoformat(e["debut"]),
                    "fin": date.fromisoformat(e["fin"]),
                }
                for e in data["evenements"]
            ]

        if "planning_hebdo" in data:
            st.session_state.planning_hebdo = data["planning_hebdo"]

        cfg = data.get("config", {})
        if cfg:
            st.session_state.cfg_mois_debut = cfg.get("mois_debut", 1)
            st.session_state.cfg_annee = cfg.get("annee", 2027)
            st.session_state.cfg_duree_mois = cfg.get("duree_mois", 4)
            st.session_state.cfg_jour_eba = cfg.get("jour_eba", 1)
            st.session_state.cfg_heure_eba = cfg.get("heure_eba", "19h30")
            st.session_state.cfg_jour_tdg = cfg.get("jour_tdg", 6)
            st.session_state.cfg_heure_tdg = cfg.get("heure_tdg", "10h00")
            # On ne garde que les noms qui existent bien dans les lecteurs restaurés
            st.session_state.cfg_pas_tdg = [n for n in cfg.get("pas_tdg", []) if n in st.session_state.lecteurs]
            st.session_state.cfg_pas_eba = [n for n in cfg.get("pas_eba", []) if n in st.session_state.lecteurs]

        return True
    except Exception:
        return False

def synchroniser_localstorage(planning_courant: list[dict] | None = None):
    """Sauvegarde automatiquement le brouillon dans le localStorage du navigateur."""
    etat_b64 = base64.b64encode(serialiser_etat(planning_courant).encode("utf-8")).decode("utf-8")
    components.html(f"""
    <script>
        try {{
            const b64 = "{etat_b64}";
            const jsonStr = decodeURIComponent(escape(window.atob(b64)));
            window.parent.localStorage.setItem("planning_lecteurs_brouillon_v1", jsonStr);
        }} catch (e) {{}}
    </script>
    """, height=0, width=0)

def injecter_recuperation_localstorage():
    """Propose un vrai bouton Streamlit natif si un brouillon existe dans le localStorage."""
    if st.session_state.get("planning_hebdo") or st.session_state.get("absences") or st.session_state.get("evenements"):
        return
    if st.session_state.get("brouillon_ignore", False):
        return

    brouillon_recu = st.text_input("ls_bridge", key="ls_bridge_input", label_visibility="collapsed")

    st.markdown("""
    <style>
        div[data-testid="stTextInput"]:has(input[aria-label="ls_bridge"]) {
            position: fixed !important;
            left: -9999px !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }
    </style>
    """, unsafe_allow_html=True)

    components.html("""
    <script>
        function transmettreBrouillon() {
            const doc = window.parent.document;
            const saved = window.parent.localStorage.getItem("planning_lecteurs_brouillon_v1");
            if (!saved) return;

            try {
                const parsed = JSON.parse(saved);
                const hasData = (parsed.planning_hebdo && parsed.planning_hebdo.length > 0) ||
                                (parsed.absences && parsed.absences.length > 0) ||
                                (parsed.evenements && parsed.evenements.length > 0);
                if (!hasData) return;

                const input = doc.querySelector('input[aria-label="ls_bridge"]');
                if (input && input.value !== saved) {
                    const nativeSetter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set;
                    nativeSetter.call(input, saved);
                    input.dispatchEvent(new Event("input", { bubbles: true }));
                    input.dispatchEvent(new Event("change", { bubbles: true }));
                    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
                }
            } catch (e) {}
        }
        setTimeout(transmettreBrouillon, 150);
    </script>
    """, height=0, width=0)

    if brouillon_recu:
        with st.container(border=True):
            c_txt, c_ok, c_no = st.columns([3.5, 1.2, 0.8])
            with c_txt:
                st.markdown("💾 **Brouillon détecté dans ce navigateur** — veux-tu reprendre là où tu t'étais arrêté ?")
            with c_ok:
                if st.button("Restaurer", key="btn_natif_restore", use_container_width=True):
                    if restaurer_etat_depuis_json(brouillon_recu):
                        st.toast("Brouillon restauré !")
                        st.rerun()
            with c_no:
                if st.button("Ignorer", key="btn_natif_ignore", use_container_width=True):
                    st.session_state.brouillon_ignore = True
                    st.rerun()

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

            with st.form("formulaire_connexion", border=False):
                mdp_saisi = st.text_input("Mot de passe", type="password", placeholder="••••••••")
                b1, b2 = st.columns(2)
                with b1:
                    valider = st.form_submit_button("Se connecter", use_container_width=True)
                with b2:
                    invite = st.form_submit_button("Liste vierge", use_container_width=True)

            if valider:
                mdp_attendu = str(st.secrets.get("MOT_DE_PASSE", "")).strip()
                if not mdp_attendu:
                    st.error("Aucun mot de passe configuré dans les Secrets Streamlit Cloud.")
                elif mdp_saisi.strip() == mdp_attendu:
                    st.session_state.authentifie = True
                    st.session_state.lecteurs = sorted(list(st.secrets.get("LECTEURS_PRIVES", [])))
                    st.rerun()
                else:
                    st.error("Mot de passe incorrect.")

            if invite:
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
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

injecter_recuperation_localstorage()

# ==========================================
# LAYOUT ASYMÉTRIQUE
# ==========================================
col_gauche, col_droite = st.columns([1.85, 1], gap="large")

with col_gauche:
    # 1. BLOC SUPÉRIEUR : Période & Horaires + Sauvegarde/Reprise Projet (.json)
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
            mois_debut = st.selectbox(
                "Mois de début",
                options=list(mois_noms.keys()),
                format_func=lambda x: mois_noms[x],
                index=st.session_state.get("cfg_mois_debut", 1) - 1,
                key="cfg_mois_debut"
            )
        with p2:
            annee = st.number_input(
                "Année",
                min_value=2026,
                max_value=2035,
                value=st.session_state.get("cfg_annee", 2027),
                key="cfg_annee"
            )
        with p3:
            duree_mois = st.slider(
                "Durée (mois)",
                min_value=1,
                max_value=6,
                value=st.session_state.get("cfg_duree_mois", 4),
                key="cfg_duree_mois"
            )

        h1, h2, h3, h4 = st.columns(4)
        with h1:
            jour_eba = st.selectbox(
                "Jour réunion semaine",
                options=list(JOURS_SEMAINE.keys()),
                format_func=lambda x: JOURS_SEMAINE[x],
                index=st.session_state.get("cfg_jour_eba", 1),
                key="cfg_jour_eba"
            )
        with h2:
            heure_eba = st.text_input("Horaire semaine", value=st.session_state.get("cfg_heure_eba", "19h30"), key="cfg_heure_eba")
        with h3:
            jour_tdg = st.selectbox(
                "Jour réunion week-end",
                options=list(JOURS_SEMAINE.keys()),
                format_func=lambda x: JOURS_SEMAINE[x],
                index=st.session_state.get("cfg_jour_tdg", 6),
                key="cfg_jour_tdg"
            )
        with h4:
            heure_tdg = st.text_input("Horaire week-end", value=st.session_state.get("cfg_heure_tdg", "10h00"), key="cfg_heure_tdg")

        # Tiroir dédié au projet complet (.json iCloud) — indépendant de l'effectif et disponible à tout moment
        with st.expander("📂 sauvegarde & reprise du projet complet (.json iCloud)", expanded=False):
            col_imp, col_exp = st.columns([1.4, 1], gap="medium")
            with col_imp:
                fichier_projet = st.file_uploader(
                    "Importer un projet sauvegardé (.json)",
                    type=["json"],
                    key=f"uploader_projet_{st.session_state.uploader_key}"
                )
                if fichier_projet is not None:
                    contenu_projet = fichier_projet.read().decode("utf-8")
                    if restaurer_etat_depuis_json(contenu_projet):
                        st.session_state.uploader_key += 1
                        st.toast("Projet complet restauré !")
                        st.rerun()
                    else:
                        st.error("Ce fichier n'est pas une sauvegarde de projet valide (utilise l'import dans « effectif » pour une simple liste de noms).")

            with col_exp:
                st.caption("Enregistre tout ton travail actuel (effectif, exceptions, absences, événements et planning) dans un fichier réouvrable plus tard.")
                projet_json_bytes = serialiser_etat().encode("utf-8")
                st.download_button(
                    label="💾 Exporter le projet (.json)",
                    data=projet_json_bytes,
                    file_name=f"Projet_Lectures_{annee}_{mois_debut:02d}.json",
                    mime="application/json",
                    use_container_width=True,
                    key="btn_export_projet_haut"
                )

    premier_lundi = premiere_semaine_complete(mois_debut, annee)

    # 2. BLOC CENTRAL ASYMÉTRIQUE
    sub_gauche, sub_droite = st.columns([1, 1.5], gap="medium")

    with sub_gauche:
        with st.container(border=True):
            st.subheader("exceptions & effectif")
            pas_tdg = st.multiselect(
                f"Jamais le {JOURS_SEMAINE[jour_tdg]} :",
                options=st.session_state.lecteurs,
                default=[n for n in st.session_state.get("cfg_pas_tdg", []) if n in st.session_state.lecteurs],
                key="cfg_pas_tdg"
            )
            pas_eba = st.multiselect(
                f"Jamais le {JOURS_SEMAINE[jour_eba]} :",
                options=st.session_state.lecteurs,
                default=[n for n in st.session_state.get("cfg_pas_eba", []) if n in st.session_state.lecteurs],
                key="cfg_pas_eba"
            )
            
            st.divider()
            with st.expander(f"effectif ({len(st.session_state.lecteurs)})", expanded=(len(st.session_state.lecteurs) == 0)):
                fichier_importe = st.file_uploader(
                    "Importer uniquement une liste de noms (.txt ou .json)",
                    type=["txt", "json"],
                    help="Un nom par ligne (.txt) ou tableau JSON [\"Nom 1\", \"Nom 2\"]",
                    key=f"uploader_liste_{st.session_state.uploader_key}"
                )
                if fichier_importe is not None:
                    contenu = fichier_importe.read().decode("utf-8")
                    if fichier_importe.name.endswith(".json"):
                        donnees = json.loads(contenu)
                        if isinstance(donnees, list):
                            nouvelle_liste = [str(n).strip() for n in donnees if str(n).strip()]
                        else:
                            nouvelle_liste = []
                            st.error("Pour importer un projet complet, utilise le tiroir « sauvegarde & reprise du projet » en haut.")
                    else:
                        nouvelle_liste = [ligne.strip() for ligne in contenu.splitlines() if ligne.strip()]
                    
                    if nouvelle_liste:
                        st.session_state.lecteurs = sorted(list(set(nouvelle_liste)))
                        st.session_state.uploader_key += 1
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

                    export_liste = json.dumps(st.session_state.lecteurs, ensure_ascii=False, indent=2).encode("utf-8")
                    st.download_button(
                        label="Exporter la liste seule (.json)",
                        data=export_liste,
                        file_name="liste_lecteurs.json",
                        mime="application/json",
                        use_container_width=True,
                        key="btn_export_liste_seule"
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
                        df_abs = pd.DataFrame(st.session_state.absences)[["Lecteur", "Du", "Au"]]
                        st.dataframe(df_abs, use_container_width=True, hide_index=True, height=130)

                        options_abs = [
                            f"{i + 1}. {item['Lecteur']} ({item['Du']} → {item['Au']})"
                            for i, item in enumerate(st.session_state.absences)
                        ]
                        c_sel, c_btn = st.columns([2.2, 1])
                        with c_sel:
                            choix_suppr_abs = st.selectbox(
                                "Supprimer une absence",
                                options=range(len(options_abs)),
                                format_func=lambda idx: options_abs[idx],
                                label_visibility="collapsed",
                                key="sel_suppr_abs"
                            )
                        with c_btn:
                            if st.button("Retirer", key="btn_suppr_abs", use_container_width=True):
                                st.session_state.absences.pop(choix_suppr_abs)
                                st.rerun()

                        if st.button("Tout vider", key="vider_abs", use_container_width=True):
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
                    df_evt = pd.DataFrame(st.session_state.evenements)[["Événement", "Du", "Au"]]
                    st.dataframe(df_evt, use_container_width=True, hide_index=True, height=130)

                    options_evt = [
                        f"{i + 1}. {item['Événement']} ({item['Du']} → {item['Au']})"
                        for i, item in enumerate(st.session_state.evenements)
                    ]
                    c_sel_e, c_btn_e = st.columns([2.2, 1])
                    with c_sel_e:
                        choix_suppr_evt = st.selectbox(
                            "Supprimer un événement",
                            options=range(len(options_evt)),
                            format_func=lambda idx: options_evt[idx],
                            label_visibility="collapsed",
                            key="sel_suppr_evt"
                        )
                    with c_btn_e:
                        if st.button("Retirer", key="btn_suppr_evt", use_container_width=True):
                            st.session_state.evenements.pop(choix_suppr_evt)
                            st.rerun()

                    if st.button("Tout vider", key="vider_evt", use_container_width=True):
                        st.session_state.evenements = []
                        st.rerun()

    # 3. BLOC INFÉRIEUR : Génération + Tableau Modifiable + Export PDF / CSV / Projet JSON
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

            synchroniser_localstorage(planning_mis_a_jour)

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
                    label="PDF",
                    data=pdf_bytes,
                    file_name=f"Pgm_Lectures_{annee}_{mois_debut:02d}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )

            with b_csv:
                csv = df_edite.to_csv(index=False, sep=";").encode("utf-8-sig")
                st.download_button(
                    label="CSV / Excel",
                    data=csv,
                    file_name=f"Pgm_Lectures_{annee}_{mois_debut:02d}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            projet_json_bytes = serialiser_etat(planning_mis_a_jour).encode("utf-8")
            st.download_button(
                label="💾 Sauvegarder le projet complet (.json pour iCloud)",
                data=projet_json_bytes,
                file_name=f"Projet_Lectures_{annee}_{mois_debut:02d}.json",
                mime="application/json",
                use_container_width=True,
                key="btn_export_projet_bas"
            )
        else:
            # Synchronise automatiquement même avant génération (absences, événements, effectif, horaires)
            if st.session_state.absences or st.session_state.evenements or st.session_state.lecteurs:
                synchroniser_localstorage([])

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