"""
mrz_parser.py — Lecture de la zone MRZ (Machine Readable Zone), norme ICAO 9303 TD1.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

WEIGHTS = [7, 3, 1]

# Confusions OCR classiques (O/0, I/1...) : corrigées selon le type de zone attendu.
_DIGIT_TO_LETTER = {"0": "O", "1": "I", "5": "S", "8": "B", "2": "Z"}
_LETTER_TO_DIGIT = {v: k for k, v in _DIGIT_TO_LETTER.items()}


def char_value(c: str) -> int:
    if c == "<":
        return 0
    if c.isdigit():
        return int(c)
    if c.isalpha():
        return ord(c.upper()) - ord("A") + 10
    raise ValueError(f"Caractère MRZ invalide : {c!r}")


def compute_check_digit(data: str) -> int:
    total = 0
    for i, c in enumerate(data):
        total += char_value(c) * WEIGHTS[i % 3]
    return total % 10


def verify_check_digit(data: str, check_digit: str) -> bool:
    if not check_digit.isdigit():
        return False
    return compute_check_digit(data) == int(check_digit)


def parse_mrz_date(yymmdd: str) -> Optional[date]:
    if len(yymmdd) != 6 or not yymmdd.isdigit():
        return None
    yy, mm, dd = int(yymmdd[0:2]), int(yymmdd[2:4]), int(yymmdd[4:6])
    century = 2000 if yy <= 30 else 1900
    try:
        return date(century + yy, mm, dd)
    except ValueError:
        return None


def fix_alpha_zone(text: str) -> str:
    """Corrige les chiffres injectés par erreur dans une zone censée être alphabétique."""
    return "".join(_DIGIT_TO_LETTER.get(c, c) for c in text)


def fix_numeric_zone(text: str) -> str:
    """Corrige les lettres injectées par erreur dans une zone censée être numérique."""
    return "".join(_LETTER_TO_DIGIT.get(c, c) for c in text)


def pad_mrz_line(line: str, length: int = 30) -> str:
    """
    Complète une ligne MRZ tronquée. Le dernier caractère d'une ligne MRZ
    est TOUJOURS un chiffre de contrôle (jamais du padding) : on insère
    donc les '<' manquants juste AVANT ce dernier caractère, pas après.
    """
    if len(line) >= length:
        return line[:length]
    if len(line) == 0:
        return "<" * length
    return line[:-1] + "<" * (length - len(line)) + line[-1]


@dataclass
class MRZResult:
    document_type: str
    country_code: str
    document_number: str
    document_number_valid: bool
    birth_date: Optional[date]
    birth_date_valid: bool
    sex: str
    expiry_date: Optional[date]
    expiry_date_valid: bool
    nationality: str
    surname: str
    given_names: str
    composite_valid: bool
    raw_lines: list[str] = field(default_factory=list)

    @property
    def is_fully_valid(self) -> bool:
        return all([
            self.document_number_valid,
            self.birth_date_valid,
            self.expiry_date_valid,
            self.composite_valid,
        ])


def parse_td1(line1: str, line2: str, line3: str) -> MRZResult:
    for i, line in enumerate([line1, line2, line3], start=1):
        if len(line) != 30:
            raise ValueError(f"Ligne MRZ {i} invalide : longueur {len(line)} (attendu 30)")

    document_type = line1[0:2].replace("<", "")
    country_code = line1[2:5]
    doc_number_field = line1[5:14]
    doc_number_check = line1[14]
    document_number = doc_number_field.replace("<", "")
    document_number_valid = verify_check_digit(doc_number_field, doc_number_check)

    birth_field = line2[0:6]
    birth_check = line2[6]
    sex = line2[7]
    expiry_field = line2[8:14]
    expiry_check = line2[14]
    nationality = line2[15:18]
    composite_check = line2[29]

    birth_date = parse_mrz_date(birth_field)
    birth_date_valid = verify_check_digit(birth_field, birth_check)
    expiry_date = parse_mrz_date(expiry_field)
    expiry_date_valid = verify_check_digit(expiry_field, expiry_check)

    optional_l1 = line1[15:30]
    optional_l2 = line2[18:29]
    composite_data = (
        doc_number_field + doc_number_check + optional_l1
        + birth_field + birth_check + expiry_field + expiry_check + optional_l2
    )
    composite_valid = verify_check_digit(composite_data, composite_check)

    name_stripped = line3.rstrip("<")
    if "<<" in name_stripped:
        surname_part, given_part = name_stripped.split("<<", 1)
    else:
        surname_part, given_part = name_stripped, ""
    surname = surname_part.replace("<", " ").strip()
    given_names = given_part.replace("<", " ").strip()

    return MRZResult(
        document_type=document_type,
        country_code=country_code,
        document_number=document_number,
        document_number_valid=document_number_valid,
        birth_date=birth_date,
        birth_date_valid=birth_date_valid,
        sex=sex,
        expiry_date=expiry_date,
        expiry_date_valid=expiry_date_valid,
        nationality=nationality,
        surname=surname,
        given_names=given_names,
        composite_valid=composite_valid,
        raw_lines=[line1, line2, line3],
    )


def parse_td1_from_ocr(raw_line1: str, raw_line2: str, raw_line3: str) -> MRZResult:
    """Point d'entrée pour des lignes venant directement de Tesseract (potentiellement tronquées/mal lues)."""
    line1 = pad_mrz_line(raw_line1)
    line2 = pad_mrz_line(raw_line2)
    line3 = pad_mrz_line(raw_line3)

    line2 = (
        fix_numeric_zone(line2[0:6])
        + line2[6:8]
        + fix_numeric_zone(line2[8:14])
        + line2[14:]
    )
    line3 = fix_alpha_zone(line3)

    return parse_td1(line1, line2, line3)