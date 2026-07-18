"""api.py — API FastAPI : upload -> extraction -> persistance PostgreSQL."""

import shutil, uuid
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db, engine, Base
from app import models
from app.ocr import extract_cni
from app.schemas import ExtractionResult, CniRectoOut

app = FastAPI(title="OCR CNI Sénégal", version="1.0")

UPLOAD_DIR = Path("images")
(UPLOAD_DIR / "recto").mkdir(parents=True, exist_ok=True)
(UPLOAD_DIR / "verso").mkdir(parents=True, exist_ok=True)


@app.on_event("startup")
def on_startup():
    #Base.metadata.create_all(bind=engine)
    pass


def _save_upload(file: UploadFile, subdir: str) -> str:
    ext = Path(file.filename).suffix or ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    dest = UPLOAD_DIR / subdir / filename
    with dest.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return str(dest)

@app.post("/extract", response_model=ExtractionResult)
async def extract(recto: UploadFile = File(...), verso: UploadFile = File(...)):
    recto_path = _save_upload(recto, "recto")
    verso_path = _save_upload(verso, "verso")
    try:
        return extract_cni(recto_path, verso_path)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Échec de l'extraction : {e}")


@app.post("/extract-and-save", response_model=CniRectoOut)
async def extract_and_save(
    recto: UploadFile = File(...), verso: UploadFile = File(...), db: Session = Depends(get_db)
):
    recto_path = _save_upload(recto, "recto")
    verso_path = _save_upload(verso, "verso")
    result = extract_cni(recto_path, verso_path)

    recto_data = result["recto"]
    verso_data = result["verso"]["fields"]
    mrz = result["verso"].get("mrz")

    if recto_data.get("_errors"):
        raise HTTPException(status_code=422, detail=f"Champs invalides : {recto_data['_errors']}")
    numero_cni = recto_data.get("numero_cni")
    if not numero_cni:
        raise HTTPException(status_code=422, detail="Numéro de CNI introuvable")

    if db.query(models.CniRecto).filter_by(numero_cni=numero_cni).first():
        raise HTTPException(status_code=409, detail=f"CNI {numero_cni} déjà enregistrée")

    db_recto = models.CniRecto(
        numero_cni=numero_cni, prenom=recto_data.get("prenom"), nom=recto_data.get("nom"),
        sexe=recto_data.get("sexe"), taille=recto_data.get("taille"),
        lieu_naissance=recto_data.get("lieu_naissance"),
        date_delivrance=recto_data.get("date_delivrance"),
        date_expiration=recto_data.get("date_expiration"),
        centre_enregistrement=recto_data.get("centre_enregistrement"),
        adresse_domicile=recto_data.get("adresse_domicile"),
    )
    db.add(db_recto)

    mrz_lines = result["verso"].get("mrz_raw_lines", ["", "", ""])
    db_verso = models.CniVerso(
        numero_cni=numero_cni, code_pays=verso_data.get("code_pays"),
        numero_electeur=verso_data.get("numero_electeur"), region=verso_data.get("region"),
        departement=verso_data.get("departement"), arrondissement=verso_data.get("arrondissement"),
        commune=verso_data.get("commune"), lieu_vote=verso_data.get("lieu_vote"),
        bureau=verso_data.get("bureau"), nin=verso_data.get("nin"),
        mrz_ligne1=mrz_lines[0] if len(mrz_lines) > 0 else None,
        mrz_ligne2=mrz_lines[1] if len(mrz_lines) > 1 else None,
        mrz_ligne3=mrz_lines[2] if len(mrz_lines) > 2 else None,
        mrz_valide=bool(mrz and mrz.get("is_fully_valid")),
    )
    db.add(db_verso)
    db.commit()
    db.refresh(db_recto)
    return db_recto