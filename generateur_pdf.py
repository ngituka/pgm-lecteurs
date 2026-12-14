from fpdf import FPDF
from moteur import JOURS_SEMAINE
from io import BytesIO

def _est_evenement_special(val: str) -> bool:
    """Détecte si la cellule contient un événement spécial plutôt qu'un lecteur."""
    if not val or val.strip() in ["-", "AUCUN LECTEUR"]:
        return True
    mots_speciaux = ["assemblée", "mémorial", "spéciale", "visite", "congrès", "circonscription"]
    return any(m in val.lower() for m in mots_speciaux)

def creer_pdf_planning(
    planning_hebdo: list[dict],
    jour_eba: int,
    heure_eba: str,
    jour_tdg: int,
    heure_tdg: str,
    titre_tableau: str
) -> bytes:
    """Génère un PDF A4 sobre, compact, avec titres en majuscules et typographie gras/italique."""
    
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Palette sobre
    BLANC = (255, 255, 255)
    ZEBRA = (249, 248, 251)      # Très léger tinté pour une ligne sur deux
    VIOLET = (112, 48, 160)      # Violet sobre (#7030A0)
    GRIS_EVT = (232, 232, 236)   # Gris doux pour les événements spéciaux
    NOIR_TEXTE = (30, 30, 35)
    GRIS_TEXTE = (90, 90, 100)
    BORDURE = (190, 190, 200)

    marge_x = 18
    col_widths = [48, 63, 63]  # Total = 174 mm (centré sur A4 210mm)
    largeur_totale = sum(col_widths)

    # ==========================================
    # 1. TITRE PRINCIPAL EN MAJUSCULES
    # ==========================================
    pdf.set_xy(marge_x, 18)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(*VIOLET)
    pdf.cell(largeur_totale, 8, titre_tableau.upper(), align="L")
    pdf.ln(7)

    # Sous-titre en italique discret
    pdf.set_x(marge_x)
    pdf.set_font("Helvetica", "I", 9.5)
    pdf.set_text_color(*GRIS_TEXTE)
    sous_titre = f"Réunions : {JOURS_SEMAINE[jour_eba]} ({heure_eba}) et {JOURS_SEMAINE[jour_tdg]} ({heure_tdg})"
    pdf.cell(largeur_totale, 6, sous_titre, align="L")
    pdf.ln(10)

    # ==========================================
    # 2. EN-TÊTES DU TABLEAU EN MAJUSCULES
    # ==========================================
    pdf.set_x(marge_x)
    pdf.set_fill_color(*VIOLET)
    pdf.set_text_color(*BLANC)
    pdf.set_draw_color(*VIOLET)
    pdf.set_line_width(0.3)
    pdf.set_font("Helvetica", "B", 9.5)

    entete_eba = f"LECTEUR EBA ({JOURS_SEMAINE[jour_eba].upper()} {heure_eba.upper()})"
    entete_tdg = f"LECTEUR TDG ({JOURS_SEMAINE[jour_tdg].upper()} {heure_tdg.upper()})"
    entetes = ["DATE", entete_eba, entete_tdg]

    hauteur_entete = 10
    for i, texte in enumerate(entetes):
        align = "L" if i == 0 else "C"
        pdf.cell(col_widths[i], hauteur_entete, f"  {texte}" if i == 0 else texte, border=1, align=align, fill=True)
    pdf.ln(hauteur_entete)

    # ==========================================
    # 3. LIGNES COMPACTES (Gras + Italique)
    # ==========================================
    hauteur_ligne = 9.5  # Hauteur compacte naturelle (ne force pas toute la page)
    pdf.set_draw_color(*BORDURE)
    pdf.set_line_width(0.2)

    for idx, ligne in enumerate(planning_hebdo):
        pdf.set_x(marge_x)
        fond_ligne = BLANC if idx % 2 == 0 else ZEBRA

        # Colonne 1 : "semaine du " en italique + "JJ/MM" en gras
        semaine_str = str(ligne["Semaine"])  # ex: "semaine du 04/01"
        pdf.set_fill_color(*fond_ligne)
        pdf.set_text_color(*NOIR_TEXTE)
        
        # Dessin de la bordure et du fond de la cellule Date
        x_depart = pdf.get_x()
        y_depart = pdf.get_y()
        pdf.cell(col_widths[0], hauteur_ligne, "", border=1, fill=True)
        
        # Texte composé : "semaine du " (italique) + date (gras)
        pdf.set_xy(x_depart + 3, y_depart)
        if semaine_str.lower().startswith("semaine du "):
            date_seule = semaine_str[11:]
            pdf.set_font("Helvetica", "I", 9.5)
            pdf.set_text_color(*GRIS_TEXTE)
            pdf.write(hauteur_ligne, "semaine du ")
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(*NOIR_TEXTE)
            pdf.write(hauteur_ligne, date_seule)
        else:
            pdf.set_font("Helvetica", "B", 9.5)
            pdf.write(hauteur_ligne, semaine_str)

        # On replace le curseur au début de la colonne 2
        pdf.set_xy(x_depart + col_widths[0], y_depart)

        val_eba = str(ligne["EBA"]).strip()
        val_tdg = str(ligne["TdG"]).strip()

        # Cas 1 : Événement spécial sur toute la semaine -> Case grise fusionnée en Gras Italique
        if _est_evenement_special(val_eba) and val_eba == val_tdg:
            pdf.set_fill_color(*GRIS_EVT)
            pdf.set_text_color(*NOIR_TEXTE)
            pdf.set_font("Helvetica", "BI", 10)
            pdf.cell(col_widths[1] + col_widths[2], hauteur_ligne, val_eba, border=1, align="C", fill=True)
        
        # Cas 2 : Lecteurs normaux (ou événement sur un seul des deux jours)
        else:
            for idx_col, valeur in enumerate([val_eba, val_tdg], start=1):
                if _est_evenement_special(valeur):
                    pdf.set_fill_color(*GRIS_EVT)
                    pdf.set_text_color(*NOIR_TEXTE)
                    pdf.set_font("Helvetica", "BI", 9.5)
                else:
                    pdf.set_fill_color(*fond_ligne)
                    pdf.set_text_color(*NOIR_TEXTE)
                    pdf.set_font("Helvetica", "", 10)
                pdf.cell(col_widths[idx_col], hauteur_ligne, valeur, border=1, align="C", fill=True)

        pdf.ln(hauteur_ligne)

    # ==========================================
    # 4. NOTE DISCRÈTE EN BAS DU TABLEAU
    # ==========================================
    pdf.ln(4)
    pdf.set_x(marge_x)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(*GRIS_TEXTE)

    return bytes(pdf.output())