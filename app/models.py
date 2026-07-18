"""models.py — Modèles ORM SQLAlchemy."""

from sqlalchemy import Column, Integer, String, Numeric, Date, Text, Boolean, ForeignKey, TIMESTAMP, func
from sqlalchemy.orm import relationship
from app.database import Base


class CniRecto(Base):
    __tablename__ = "cni_recto"

    id = Column(Integer, primary_key=True)
    numero_cni = Column(String(20), unique=True, nullable=False, index=True)
    prenom = Column(String(100))
    nom = Column(String(100))
    sexe = Column(String(1))
    taille = Column(Numeric(3, 2))
    lieu_naissance = Column(String(150))
    date_delivrance = Column(Date)
    date_expiration = Column(Date)
    centre_enregistrement = Column(String(150))
    adresse_domicile = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())

    verso = relationship("CniVerso", back_populates="recto", uselist=False, cascade="all, delete-orphan")


class CniVerso(Base):
    __tablename__ = "cni_verso"

    id = Column(Integer, primary_key=True)
    numero_cni = Column(String(20), ForeignKey("cni_recto.numero_cni", ondelete="CASCADE"), nullable=False)
    code_pays = Column(String(3))
    numero_electeur = Column(String(30))
    region = Column(String(100))
    departement = Column(String(100))
    arrondissement = Column(String(100))
    commune = Column(String(100))
    lieu_vote = Column(String(150))
    bureau = Column(String(150))
    nin = Column(String(20))
    mrz_ligne1 = Column(String(44))
    mrz_ligne2 = Column(String(44))
    mrz_ligne3 = Column(String(44))
    mrz_valide = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    recto = relationship("CniRecto", back_populates="verso")