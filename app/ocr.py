"""ocr.py — Orchestration complète : image -> champs structurés + MRZ validée."""

import pytesseract
from app.preprocessing import preprocess_pipeline
from app.extractor import extract_fields_by_label, validate_recto_fields, RECTO_LABELS, VERSO_LABELS
from app.mrz_parser import parse_td1_from_ocr

MRZ_ZONE_HEIGHT = 220
MRZ_CONFIG = "--psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"


def process_recto(image_path: str) -> dict:
    processed = preprocess_pipeline(image_path)
    
    raw_text = pytesseract.image_to_string(
        processed,
        lang="fra",
        config="--psm 6"
    )
    
    print("================")
    print(raw_text)
    print("================")
    
    raw = extract_fields_by_label(processed, RECTO_LABELS, lang="fra")
    return validate_recto_fields(raw)


def process_verso(image_path: str) -> dict:
    processed = preprocess_pipeline(image_path)
    h, w = processed.shape
    raw_fields = extract_fields_by_label(processed, VERSO_LABELS, lang="fra")

    mrz_zone = processed[max(0, h - MRZ_ZONE_HEIGHT):h, 0:w]
    mrz_text = pytesseract.image_to_string(mrz_zone, lang="eng", config=MRZ_CONFIG)
    mrz_lines = [l.strip() for l in mrz_text.strip().split("\n") if len(l.strip()) >= 20]

    result = {"fields": raw_fields, "mrz_raw_lines": mrz_lines}

    if len(mrz_lines) >= 3:
        try:
            mrz = parse_td1_from_ocr(mrz_lines[0],mrz_lines[1],mrz_lines[2],)
            result["mrz"] = {
                "document_number": mrz.document_number,
                "birth_date": mrz.birth_date.isoformat() if mrz.birth_date else None,
                "expiry_date": mrz.expiry_date.isoformat() if mrz.expiry_date else None,
                "sex": mrz.sex,
                "nationality": mrz.nationality,
                "surname": mrz.surname,
                "given_names": mrz.given_names,
                "is_fully_valid": mrz.is_fully_valid,
            }
        except ValueError as e:
            result["mrz"] = None
            result["mrz_error"] = str(e)
    else:
        result["mrz"] = None
        result["mrz_error"] = f"Attendu 3 lignes MRZ, {len(mrz_lines)} détectées"

    return result


def extract_cni(recto_path: str, verso_path: str) -> dict:
    recto = process_recto(recto_path)
    verso = process_verso(verso_path)
    numero_cni = recto.get("numero_cni")
    return {
        "recto": recto,
        "verso": verso,
        "coherence_check": {
            "numero_cni_recto": numero_cni,
            "nin_verso": verso["fields"].get("nin"),
            "match": numero_cni is not None and numero_cni == verso["fields"].get("nin"),
        },
    }