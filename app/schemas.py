"""schemas.py — Schémas Pydantic (contrats API)."""

from datetime import date
from typing import Optional
from pydantic import BaseModel, ConfigDict


class CniRectoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    numero_cni: str
    prenom: Optional[str] = None
    nom: Optional[str] = None
    sexe: Optional[str] = None
    taille: Optional[float] = None
    lieu_naissance: Optional[str] = None
    date_delivrance: Optional[date] = None
    date_expiration: Optional[date] = None
    centre_enregistrement: Optional[str] = None
    adresse_domicile: Optional[str] = None


class ExtractionResult(BaseModel):
    recto: dict
    verso: dict
    coherence_check: dict