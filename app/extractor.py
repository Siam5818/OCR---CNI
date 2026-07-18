"""extractor.py — OCR positionnel : regroupement par ligne + association label/valeur + validation."""

import re
from datetime import datetime
from typing import Optional

import pytesseract
from pytesseract import Output

ROW_TOLERANCE = 20


def get_words_with_positions(image, lang: str = "fra") -> list[dict]:
    data = pytesseract.image_to_data(image, lang=lang, config="--psm 6", output_type=Output.DICT)
    words = []
    for i in range(len(data["text"])):
        text = data["text"][i].strip()
        conf = int(data["conf"][i]) if data["conf"][i] != "-1" else -1
        if text and conf > 0:
            words.append({
                "text": text,
                "left": data["left"][i],
                "top": data["top"][i],
                "conf": conf,
            })
    return words


def group_into_rows(words: list[dict], tolerance: int = ROW_TOLERANCE) -> list[list[dict]]:
    if not words:
        return []
    sorted_words = sorted(words, key=lambda w: w["top"])
    rows = [[sorted_words[0]]]
    row_top = sorted_words[0]["top"]

    for w in sorted_words[1:]:
        if abs(w["top"] - row_top) <= tolerance:
            rows[-1].append(w)
        else:
            rows.append([w])
            row_top = w["top"]

    for row in rows:
        row.sort(key=lambda w: w["left"])
    return rows


RECTO_LABELS = {
    "numero_cni": r"n°\s*de\s*la\s*carte|num[eé]ro.*carte",
    "nom": r"^nom\s+sexe",
    "prenom": r"^pr[eé]noms",
    "sexe": r"sexe",
    "taille": r"taille",
    "lieu_naissance": r"^lieu\s+de\s+naissance",
    "date_delivrance": r"date\s+de\s+delivrance",
    "centre_enregistrement": r"^centre\s+d['e]nli|^centre.*enregistrement",
    "adresse_domicile": r"adresse\s+du\s+domicile",
}

VERSO_LABELS = {
    "code_pays": r"code\s*pays",
    "numero_electeur": r"num[eé]ro.*[eé]lecteur",
    "region": r"r[eé]gion",
    "departement": r"d[eé]partement",
    "arrondissement": r"arrondissement",
    "commune": r"commune",
    "lieu_vote": r"lieu.*vote",
    "bureau": r"bureau",
    "nin": r"nin",
}


def extract_fields_by_label(image, label_dict: dict, lang: str = "fra") -> dict:
    words = get_words_with_positions(image, lang=lang)
    rows = group_into_rows(words)
    
    text_lines = []
    for row in rows:
        line_text = " ".join([w["text"] for w in row])
        text_lines.append(line_text.strip())
    
    result = {}
    
    for i, line in enumerate(text_lines):
        normalized_line = line.lower().strip()
        
        for field_name, pattern in label_dict.items():
            if re.search(pattern, normalized_line):
                # Récupération standard sur la ligne suivante
                if i + 1 < len(text_lines):
                    next_line = text_lines[i + 1].strip()
                    
                    # --- CAS DU RECTO ---
                    if field_name == "nom":
                        parts = next_line.split()
                        if parts:
                            result["nom"] = parts[0]
                            for p in parts[1:]:
                                if p in ("M", "F"): result["sexe"] = p
                                elif "cm" in p: result["taille"] = p
                    elif field_name == "lieu_naissance":
                        parts = next_line.split()
                        if parts:
                            result["lieu_naissance"] = parts[0]
                            if len(parts) > 1: result["date_delivrance"] = parts[1]
                    
                    # --- CAS DU VERSO (NIN, ÉLECTEUR, REGION, ETC.) ---
                    elif field_name == "nin":
                        # Nettoie les espaces pour capturer le NIN électoral à 15 chiffres
                        result["nin"] = re.sub(r"\s+", "", next_line)
                    elif field_name in ("numero_electeur", "bureau", "lieu_vote"):
                        # Nettoie les caractères résiduels de l'OCR
                        result[field_name] = re.sub(r"^[:;,\-\s\.]+", "", next_line).strip()
                    else:
                        result[field_name] = next_line

    # Extraction directe du numéro de carte s'il est isolé sur sa ligne (Recto)
    for line in text_lines:
        cleaned = re.sub(r"\s+", "", line)
        if cleaned.isdigit() and len(cleaned) >= 13:
            result["numero_cni"] = line

    return result


def normalize_date(value: str) -> Optional[str]:
    match = re.search(r"(\d{2}/\d{2}/\d{4})", value)
    if not match:
        return None
    cleaned_date = match.group(1)
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(cleaned_date, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def validate_sexe(value: str) -> Optional[str]:
    match = re.search(r"\b(M|F)\b", value.upper())
    return match.group(1) if match else None


def validate_taille(value: str) -> Optional[float]:
    match = re.search(r"(\d{3})cm", value)
    if match:
        return float(match.group(1)) / 100.0
    match_num = re.search(r"(\d[\.,]\d{2})", value)
    if match_num:
        return float(match_num.group(1).replace(",", "."))
    return None


def validate_numero_cni(value: str) -> Optional[str]:
    digits = re.sub(r"\D", "", value)
    return digits if len(digits) >= 8 else None


def validate_recto_fields(raw: dict) -> dict:
    validated = {}
    errors = []

    if "numero_cni" in raw:
        v = validate_numero_cni(raw["numero_cni"])
        validated["numero_cni"] = v
        if v is None:
            errors.append("numero_cni: format invalide")
    else:
        validated["numero_cni"] = None

    for key in ("nom", "prenom", "lieu_naissance", "centre_enregistrement", "adresse_domicile"):
        validated[key] = raw.get(key, "").strip() or None

    validated["sexe"] = validate_sexe(raw.get("sexe", "")) or validate_sexe(raw.get("nom", ""))
    validated["taille"] = validate_taille(str(raw.get("taille", ""))) or validate_taille(str(raw.get("nom", "")))

    for key in ("date_delivrance", "date_expiration"):
        if raw.get(key):
            v = normalize_date(raw[key])
            validated[key] = v
        else:
            validated[key] = None

    validated["_errors"] = errors
    return validated
