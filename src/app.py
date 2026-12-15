import re
import io
import csv
import json
from html import escape
from datetime import datetime
import streamlit as st
import fitz  # PyMuPDF

# ---------------------------------------------------------------------------
# Configuration de la page
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Extraction de factures",
    page_icon="📄",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Thème : encre bleu nuit, fond gris très clair, un seul accent vert profond
# ---------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@500&display=swap');

:root {
  --ink: #1B2437;
  --muted: #667085;
  --line: #E3E6EC;
  --paper: #FFFFFF;
  --canvas: #F5F6F8;
  --accent: #1F5F5B;
  --accent-soft: #E6F0EF;
  --warn: #9A5B00;
  --warn-soft: #FDF3E1;
}

html, body, [class*="css"], .stApp {
  font-family: 'IBM Plex Sans', system-ui, sans-serif;
  color: var(--ink);
}
.stApp { background: var(--canvas); }
#MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }
.block-container { max-width: 820px; padding-top: 2.5rem; padding-bottom: 4rem; }

/* En-tête */
.app-header { display: flex; align-items: center; gap: 14px; margin-bottom: 6px; }
.app-mark {
  width: 40px; height: 40px; border-radius: 10px; background: var(--ink);
  display: grid; place-items: center; font-size: 20px;
}
.app-title { font-size: 1.6rem; font-weight: 600; letter-spacing: -0.01em; margin: 0; }
.app-lead { color: var(--muted); margin: 0 0 1.6rem 54px; font-size: 0.95rem; }

/* Zone de dépôt */
[data-testid="stFileUploader"] section {
  background: var(--paper); border: 1.5px dashed #C3C9D5; border-radius: 12px; padding: 1.4rem;
}
[data-testid="stFileUploader"] section:hover { border-color: var(--accent); }
[data-testid="stFileUploader"] label p { font-weight: 500; }
[data-testid="stFileUploader"] button {
  border-radius: 8px; border: 1px solid var(--ink); color: var(--ink); background: var(--paper);
}
[data-testid="stFileUploader"] button:hover { background: var(--ink); color: #fff; }

/* Bandeau de résumé */
.summary {
  display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
  background: var(--paper); border: 1px solid var(--line); border-radius: 12px;
  padding: 14px 18px; margin: 1.4rem 0 1rem;
}
.summary .file { font-weight: 600; word-break: break-all; }
.summary .meta { color: var(--muted); font-size: 0.85rem; }
.pill {
  display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 0.82rem; font-weight: 500;
  background: var(--accent-soft); color: var(--accent);
}
.pill.warn { background: var(--warn-soft); color: var(--warn); }

/* Montants */
.amounts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 1rem; }
@media (max-width: 640px) { .amounts { grid-template-columns: 1fr; } }
.amount {
  background: var(--paper); border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px;
}
.amount.main { background: var(--ink); border-color: var(--ink); color: #fff; }
.amount .label { font-size: 0.85rem; color: var(--muted); margin-bottom: 6px; }
.amount.main .label { color: #B8C0D0; }
.amount .value {
  font-family: 'IBM Plex Mono', monospace; font-size: 1.45rem; font-weight: 500;
  font-variant-numeric: tabular-nums; letter-spacing: -0.02em;
}
.amount .value.empty { font-family: 'IBM Plex Sans', sans-serif; font-size: 1rem; color: var(--warn); }
.amount .note { font-size: 0.75rem; color: var(--muted); margin-top: 4px; }

/* Fiche d'identification */
.card { background: var(--paper); border: 1px solid var(--line); border-radius: 12px; padding: 4px 18px; }
.row {
  display: flex; justify-content: space-between; align-items: center; gap: 16px;
  padding: 14px 0; border-bottom: 1px solid var(--line);
}
.row:last-child { border-bottom: none; }
.row .k { color: var(--muted); font-size: 0.9rem; flex: 0 0 38%; }
.row .v { font-weight: 500; flex: 1; text-align: right; word-break: break-word; }
.row .v.empty { color: var(--warn); font-weight: 400; }

.section-title { font-size: 1.05rem; font-weight: 600; margin: 1.6rem 0 0.7rem; }

/* Boutons d'export */
.stDownloadButton button {
  border-radius: 8px; border: 1px solid var(--ink); background: var(--paper); color: var(--ink); font-weight: 500;
}
.stDownloadButton button:hover { background: var(--ink); color: #fff; border-color: var(--ink); }
.stDownloadButton button:focus-visible, [data-testid="stFileUploader"] button:focus-visible {
  outline: 2px solid var(--accent); outline-offset: 2px;
}

/* Etat initial */
.empty-state {
  text-align: center; color: var(--muted); font-size: 0.9rem; margin-top: 1.2rem;
}
.formats { display: flex; justify-content: center; gap: 8px; margin-top: 8px; }
.formats span {
  border: 1px solid var(--line); background: var(--paper); border-radius: 6px;
  padding: 2px 10px; font-size: 0.8rem; color: var(--ink);
}
.footer-note { color: var(--muted); font-size: 0.8rem; margin-top: 2.5rem; text-align: center; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Fonctions d'extraction : logique reprise des cellules finales du notebook TALN2
# (inchangée)
# ---------------------------------------------------------------------------
def extraire_fournisseur(texte):
    lignes = [ligne.strip() for ligne in texte.splitlines() if ligne.strip()]
    if not lignes:
        return None
    premiere_ligne = lignes[0]
    if re.fullmatch(r"[A-Z]{1,3}", premiere_ligne):
        if len(lignes) > 1:
            premiere_ligne = lignes[1]
    premiere_ligne = re.split(
        r"TAX\s+INVOICE|INVOICE|CREDIT\s+MEMO|CREDIT\s+NOTE",
        premiere_ligne,
        flags=re.IGNORECASE
    )[0].strip()
    return premiere_ligne if premiere_ligne else None


def extraire_numero(texte):
    motifs = [
        r"(?:Invoice|Credit Memo|Credit Note)\s*(?:Number|No\.?|#)\s*:?\s*([A-Za-z0-9/-]+)",
        r"NdC\s*No\.?\s*:?\s*([A-Za-z0-9/-]+)",
        r"Document\s*No\.?\s*:?\s*([A-Za-z0-9/-]+)"
    ]
    for motif in motifs:
        resultat = re.search(motif, texte, re.IGNORECASE)
        if resultat:
            return resultat.group(1)
    resultat = re.search(r"Our Reference\s*:\s*([A-Za-z0-9/-]+)", texte, re.IGNORECASE)
    return resultat.group(1) if resultat else None


def extraire_date_brute(texte):
    lignes = texte.splitlines()
    for i, ligne in enumerate(lignes):
        resultat = re.search(r"^\s*(?:Credit\s+Date|Date)\s*:?\s*(.*?)\s*$", ligne, re.IGNORECASE)
        if resultat:
            date = resultat.group(1).strip()
            if date:
                return date
            if i + 1 < len(lignes):
                return lignes[i + 1].strip()
    return None


def identifier_pays(texte):
    texte = texte.lower()
    if re.search(r"\b(ein|tax id)\b", texte) or re.search(r"\b[A-Z]{2}\s+\d{5}\b", texte, re.IGNORECASE):
        return "USA"
    if "+44" in texte or ".co.uk" in texte or "vat reg no: gb" in texte:
        return "UK"
    if "+27" in texte or ".co.za" in texte or "vat no:" in texte:
        return "South Africa"
    if "+260" in texte or ".co.zm" in texte or "tpin:" in texte:
        return "Zambia"
    if "+264" in texte or ".com.na" in texte or ".co.na" in texte:
        return "Namibia"
    if "+33" in texte or ".fr" in texte or "tva:" in texte:
        return "France"
    return "Unknown"


def normaliser_date(date, pays):
    if not date:
        return None
    date = date.strip()
    formats = [
        "%d %B %Y", "%d %b %Y", "%d-%b-%Y", "%B %d, %Y",
        "%b %d, %Y", "%Y/%m/%d"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    formats_numeriques = ["%m/%d/%Y" if pays == "USA" else "%d/%m/%Y", "%d.%m.%Y"]
    for fmt in formats_numeriques:
        try:
            return datetime.strptime(date, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return date  # conserver la date brute si le notebook ne peut pas la normaliser


def convertir_montant(texte_ligne):
    resultat = re.search(r"[-+]?\s*\d[\d\s.,]*\d|[-+]?\s*\d", texte_ligne)
    if resultat is None:
        return None
    montant = resultat.group().replace(" ", "").replace("\u00a0", "")
    if "," in montant and "." in montant:
        if montant.rfind(",") > montant.rfind("."):
            montant = montant.replace(".", "").replace(",", ".")
        else:
            montant = montant.replace(",", "")
    elif "," in montant:
        if len(montant.split(",")[-1]) == 2:
            montant = montant.replace(",", ".")
        else:
            montant = montant.replace(",", "")
    elif "." in montant:
        if len(montant.split(".")[-1]) != 2:
            montant = montant.replace(".", "")
    return abs(float(montant))


def extraire_montant_subtotal(texte):
    lignes = texte.splitlines()
    for i, ligne in enumerate(lignes):
        if re.fullmatch(r"\s*Subtotal\s*:?\s*", ligne, re.IGNORECASE):
            if i + 1 < len(lignes):
                return convertir_montant(lignes[i + 1])
    return None


def montant_apres_libelle(texte, motif):
    lignes = texte.splitlines()
    for i, ligne in enumerate(lignes):
        if re.search(motif, ligne, re.IGNORECASE):
            for j in range(i + 1, min(i + 3, len(lignes))):
                montant = convertir_montant(lignes[j])
                if montant is not None:
                    return montant
    return None


def extraire_subtotal_final(texte):
    if re.search(r"Total Exclusive", texte, re.IGNORECASE):
        return montant_apres_libelle(texte, r"^\s*Total Exclusive\s*$")
    if re.search(r"TOTAL \(VAT inclusive\)", texte, re.IGNORECASE):
        total = montant_apres_libelle(texte, r"^\s*TOTAL \(VAT inclusive\)\s*$")
        tva = montant_apres_libelle(texte, r"^\s*VAT 15% included in total\s*$")
        if total is not None and tva is not None:
            return round(total - tva, 2)
    if re.search(r"VAT 15% \(included\)", texte, re.IGNORECASE):
        total = montant_apres_libelle(texte, r"^\s*Sub Total\s*$")
        tva = montant_apres_libelle(texte, r"^\s*VAT 15% \(included\)\s*$")
        if total is not None and tva is not None:
            return round(total - tva, 2)
    resultat_taux = re.search(r"Exchange rate:\s*1\s+\w+\s*=\s*([\d.]+)", texte, re.IGNORECASE)
    if resultat_taux:
        montant_etranger = montant_apres_libelle(texte, r"^\s*Subtotal\s*$")
        if montant_etranger is not None:
            taux = float(resultat_taux.group(1))
            return round(montant_etranger * taux, 2)
    return extraire_montant_subtotal(texte)


def extraire_total_final(texte):
    lignes = texte.splitlines()
    if re.search(r"Total Exclusive", texte, re.IGNORECASE):
        return montant_apres_libelle(texte, r"^\s*Sub Total\s*$")
    for i, ligne in enumerate(lignes):
        if re.search(r"TOTAL INVOICE AMOUNT PAYABLE", ligne, re.IGNORECASE):
            for j in range(i + 1, min(i + 5, len(lignes))):
                montant = convertir_montant(lignes[j])
                if montant is not None:
                    return montant
    for i, ligne in enumerate(lignes):
        if re.fullmatch(r"\s*TOTAL\s*\(VAT inclusive\)\s*", ligne, re.IGNORECASE):
            for j in range(i + 1, min(i + 4, len(lignes))):
                montant = convertir_montant(lignes[j])
                if montant is not None:
                    return montant
    for i, ligne in enumerate(lignes):
        if re.fullmatch(r"\s*TOTAL(?:\s+CREDIT)?\s*", ligne):
            for j in range(i + 1, min(i + 4, len(lignes))):
                montant = convertir_montant(lignes[j])
                if montant is not None:
                    return montant
    return None


def extraire_facture(texte):
    date_brute = extraire_date_brute(texte)
    pays = identifier_pays(texte)
    return {
        "Fournisseur": extraire_fournisseur(texte),
        "Numéro de facture": extraire_numero(texte),
        "Date": normaliser_date(date_brute, pays),
        "Subtotal HT": extraire_subtotal_final(texte),
        "Total TTC": extraire_total_final(texte),
    }


def extraire_depuis_json(obj):
    # JSON de dataset/annotation : lire les champs de référence explicitement
    # (expected) ou les champs équivalents à la racine.
    source = obj.get("expected", obj) if isinstance(obj, dict) else obj
    if not isinstance(source, dict):
        return None
    correspondances = {
        "Fournisseur": ["vendor_name", "supplier", "fournisseur"],
        "Numéro de facture": ["invoice_number", "invoice_no", "numero_facture"],
        "Date": ["invoice_date", "date"],
        "Subtotal HT": ["subtotal", "subtotal_ht", "sub_total"],
        "Total TTC": ["total", "total_ttc", "invoice_total"],
    }
    informations = {}
    for champ_affichage, cles in correspondances.items():
        valeur = next((source[k] for k in cles if k in source and source[k] is not None), None)
        if champ_affichage in ["Subtotal HT", "Total TTC"] and valeur is not None:
            try:
                valeur = float(valeur)
            except (TypeError, ValueError):
                pass
        informations[champ_affichage] = valeur
    return informations


# ---------------------------------------------------------------------------
# Fonctions d'affichage
# ---------------------------------------------------------------------------
def formater_montant(valeur):
    """12345.6 -> '12 345,60' (format français, lisible dans un tableau comptable)."""
    if isinstance(valeur, (int, float)):
        return f"{valeur:,.2f}".replace(",", " ").replace(".", ",")
    return str(valeur)


def carte_montant(libelle, valeur, principal=False, note=""):
    classe = "amount main" if principal else "amount"
    if valeur is None:
        corps = '<div class="value empty">Non détecté</div>'
    else:
        corps = f'<div class="value">{escape(formater_montant(valeur))}</div>'
    note_html = f'<div class="note">{escape(note)}</div>' if note else ""
    return f'<div class="{classe}"><div class="label">{escape(libelle)}</div>{corps}{note_html}</div>'


def ligne_info(libelle, valeur):
    if valeur is None or str(valeur).strip() == "":
        return f'<div class="row"><span class="k">{escape(libelle)}</span><span class="v empty">Non détecté</span></div>'
    return f'<div class="row"><span class="k">{escape(libelle)}</span><span class="v">{escape(str(valeur))}</span></div>'


def exporter_csv(informations):
    flux = io.StringIO()
    writer = csv.writer(flux, delimiter=";")
    writer.writerow(["Champ", "Valeur"])
    for champ, valeur in informations.items():
        writer.writerow([champ, "" if valeur is None else valeur])
    return flux.getvalue().encode("utf-8-sig")


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="app-header">
      <div class="app-mark">📄</div>
      <h1 class="app-title">Extraction de factures</h1>
    </div>
    <p class="app-lead">Déposez une facture pour récupérer le fournisseur, le numéro, la date et les montants.</p>
    """,
    unsafe_allow_html=True,
)

fichier = st.file_uploader(
    "Facture à analyser",
    type=["pdf", "txt", "json"],
    help="Formats acceptés : PDF, TXT ou JSON (annotation).",
)

if fichier is None:
    st.markdown(
        """
        <div class="empty-state">
          Glissez un fichier ci-dessus ou cliquez sur « Browse files ».
          <div class="formats"><span>PDF</span><span>TXT</span><span>JSON</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    try:
        extension = fichier.name.lower().rsplit(".", 1)[-1]
        texte = None
        with st.spinner("Analyse du document en cours…"):
            if extension == "pdf":
                with fitz.open(stream=fichier.getvalue(), filetype="pdf") as doc:
                    nb_pages = len(doc)
                    texte = "\n".join(page.get_text() for page in doc)
                informations = extraire_facture(texte)
                meta = f"PDF · {nb_pages} page{'s' if nb_pages > 1 else ''}"
            elif extension == "txt":
                texte = fichier.getvalue().decode("utf-8", errors="replace")
                informations = extraire_facture(texte)
                meta = "Texte brut"
            elif extension == "json":
                contenu_json = json.loads(fichier.getvalue().decode("utf-8-sig"))
                informations = extraire_depuis_json(contenu_json)
                meta = "Annotation JSON"
                if informations is None:
                    st.warning("Ce JSON ne contient pas de structure de facture reconnue. "
                               "Vérifiez qu'il comporte des champs comme invoice_number, date ou total.")
                    st.stop()
            else:
                st.error("Format non pris en charge. Utilisez un fichier PDF, TXT ou JSON.")
                st.stop()

        detectes = sum(1 for v in informations.values() if v is not None and str(v).strip() != "")
        total_champs = len(informations)
        complet = detectes == total_champs
        pastille = (
            f'<span class="pill">{detectes}/{total_champs} champs détectés</span>'
            if complet
            else f'<span class="pill warn">{detectes}/{total_champs} champs détectés</span>'
        )

        st.markdown(
            f"""
            <div class="summary">
              <div>
                <div class="file">{escape(fichier.name)}</div>
                <div class="meta">{escape(meta)}</div>
              </div>
              {pastille}
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Montants
        subtotal = informations.get("Subtotal HT")
        total = informations.get("Total TTC")
        tva = None
        if isinstance(subtotal, (int, float)) and isinstance(total, (int, float)):
            tva = round(total - subtotal, 2)

        st.markdown(
            '<div class="amounts">'
            + carte_montant("Subtotal HT", subtotal)
            + carte_montant("Total TTC", total, principal=True)
            + carte_montant("TVA estimée", tva, note="Total TTC − Subtotal HT")
            + "</div>",
            unsafe_allow_html=True,
        )

        # Identification
        st.markdown('<div class="section-title">Identification du document</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="card">'
            + ligne_info("Fournisseur", informations.get("Fournisseur"))
            + ligne_info("Numéro de facture", informations.get("Numéro de facture"))
            + ligne_info("Date", informations.get("Date"))
            + "</div>",
            unsafe_allow_html=True,
        )

        if not complet:
            st.caption("Les champs non détectés peuvent venir d'une mise en page non prévue. "
                       "Consultez le texte source ci-dessous pour vérifier.")

        # Exports
        st.markdown('<div class="section-title">Exporter</div>', unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        nom_base = fichier.name.rsplit(".", 1)[0]
        with col1:
            st.download_button(
                "Télécharger en JSON",
                data=json.dumps(informations, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name=f"{nom_base}_extraction.json",
                mime="application/json",
                use_container_width=True,
            )
        with col2:
            st.download_button(
                "Télécharger en CSV",
                data=exporter_csv(informations),
                file_name=f"{nom_base}_extraction.csv",
                mime="text/csv",
                use_container_width=True,
            )

        # Texte source (PDF / TXT)
        if texte is not None:
            with st.expander("Voir le texte source analysé"):
                st.code(texte if texte.strip() else "(Aucun texte extrait : le PDF est peut-être un scan.)",
                        language=None)

    except json.JSONDecodeError:
        st.error("Le fichier JSON est invalide. Vérifiez qu'il est bien formé (virgules, accolades, guillemets).")
    except Exception as e:
        st.error(f"Impossible de traiter ce fichier : {e}")

st.markdown(
    '<div class="footer-note">Les fichiers sont traités en mémoire et ne sont pas conservés.</div>',
    unsafe_allow_html=True,
)
