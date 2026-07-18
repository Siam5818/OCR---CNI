"""Génère une CNI 100% FICTIVE (recto + verso) pour servir de jeu de test."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PIL import Image, ImageDraw, ImageFont
from app.mrz_parser import compute_check_digit

W, H = 1600, 1000
FONT_PATH = "C:/Windows/Fonts/arial.ttf"
FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"
MONO_FONT = "C:/Windows/Fonts/consolab.ttf"


def build_mrz_lines(doc_number, birth_yymmdd, sex, expiry_yymmdd, surname, given_names):
    doc_check = compute_check_digit(doc_number)
    optional_l1 = "".ljust(15, "<")
    line1 = f"IDSEN{doc_number}{doc_check}{optional_l1}"

    birth_check = compute_check_digit(birth_yymmdd)
    expiry_check = compute_check_digit(expiry_yymmdd)
    optional_l2 = "".ljust(11, "<")
    composite_data = (doc_number + str(doc_check) + optional_l1
        + birth_yymmdd + str(birth_check) + expiry_yymmdd + str(expiry_check) + optional_l2)
    composite_check = compute_check_digit(composite_data)
    line2 = f"{birth_yymmdd}{birth_check}{sex}{expiry_yymmdd}{expiry_check}SEN{optional_l2}{composite_check}"

    name_core = f"{surname}<<{given_names}".upper()
    line3 = name_core.ljust(30, "<")[:30]
    return line1, line2, line3


def draw_recto(path, data):
    img = Image.new("RGB", (W, H), color=(235, 240, 245))
    draw = ImageDraw.Draw(img)
    title_font = ImageFont.truetype(FONT_BOLD, 42)
    label_font = ImageFont.truetype(FONT_PATH, 26)
    value_font = ImageFont.truetype(FONT_BOLD, 32)

    draw.rectangle([0, 0, W, 110], fill=(0, 60, 120))
    draw.text((40, 25), "REPUBLIQUE DU SENEGAL - CARTE NATIONALE D'IDENTITE", font=title_font, fill="white")

    y = 150
    fields = [
        ("Numero de la carte", data["numero_cni"]), ("Nom", data["nom"]),
        ("Prenom", data["prenom"]), ("Sexe", data["sexe"]), ("Taille", data["taille"]),
        ("Lieu de naissance", data["lieu_naissance"]),
        ("Date de delivrance", data["date_delivrance"]),
        ("Date d'expiration", data["date_expiration"]),
        ("Centre d'enregistrement", data["centre_enregistrement"]),
        ("Adresse du domicile", data["adresse_domicile"]),
    ]
    for label, value in fields:
        draw.text((40, y), f"{label} :", font=label_font, fill=(60, 60, 60))
        draw.text((450, y - 4), str(value), font=value_font, fill=(10, 10, 10))
        y += 70
    img.save(path)


def draw_verso(path, data, mrz_lines):
    img = Image.new("RGB", (W, H), color=(235, 240, 245))
    draw = ImageDraw.Draw(img)
    label_font = ImageFont.truetype(FONT_PATH, 26)
    value_font = ImageFont.truetype(FONT_BOLD, 30)
    mrz_font = ImageFont.truetype(MONO_FONT, 34)

    y = 40
    fields = [
        ("Code Pays", data["code_pays"]), ("Numero d'electeur", data["numero_electeur"]),
        ("Region", data["region"]), ("Departement", data["departement"]),
        ("Arrondissement", data["arrondissement"]), ("Commune", data["commune"]),
        ("Lieu de vote", data["lieu_vote"]), ("Bureau", data["bureau"]), ("NIN", data["nin"]),
    ]
    for label, value in fields:
        draw.text((40, y), f"{label} :", font=label_font, fill=(60, 60, 60))
        draw.text((450, y - 4), str(value), font=value_font, fill=(10, 10, 10))
        y += 65

    mrz_top = H - 200
    draw.rectangle([0, mrz_top, W, H], fill=(220, 225, 230))
    for i, line in enumerate(mrz_lines):
        draw.text((40, mrz_top + 20 + i * 55), line, font=mrz_font, fill=(0, 0, 0))
    img.save(path)


if __name__ == "__main__":
    os.makedirs("images/recto", exist_ok=True)
    os.makedirs("images/verso", exist_ok=True)

    recto_data = {"numero_cni": "1198501234567", "nom": "NDIAYE", "prenom": "FATOU",
        "sexe": "F", "taille": "1.65", "lieu_naissance": "DAKAR",
        "date_delivrance": "12/03/2020", "date_expiration": "12/05/2030",
        "centre_enregistrement": "DAKAR PLATEAU", "adresse_domicile": "SICAP LIBERTE 6, DAKAR"}
    verso_data = {"code_pays": "SEN", "numero_electeur": "SN12345678901",
        "region": "DAKAR", "departement": "DAKAR", "arrondissement": "PLATEAU",
        "commune": "DAKAR PLATEAU", "lieu_vote": "ECOLE MERMOZ", "bureau": "003",
        "nin": "1198501234567"}

    line1, line2, line3 = build_mrz_lines("SN1234567", "990512", "F", "300512", "NDIAYE", "FATOU")
    draw_recto("images/recto/test1_recto.png", recto_data)
    draw_verso("images/verso/test1_verso.png", verso_data, [line1, line2, line3])
    print("CNI fictive generee.")