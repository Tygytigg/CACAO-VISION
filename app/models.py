from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Lot(Base):
    __tablename__ = "lots"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    origine: Mapped[str] = mapped_column(String(120))          # village / zone / parcelle
    cooperative: Mapped[str] = mapped_column(String(120), default="")
    poids_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidite_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    date_reception: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(10), default="reel")   # 'reel' | 'demo'
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    analyses: Mapped[list["Analyse"]] = relationship(
        back_populates="lot", order_by="Analyse.id", cascade="all, delete-orphan")
    evenements: Mapped[list["Evenement"]] = relationship(
        back_populates="lot", order_by="Evenement.id", cascade="all, delete-orphan")


class Analyse(Base):
    __tablename__ = "analyses"
    id: Mapped[int] = mapped_column(primary_key=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("lots.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    station_id: Mapped[str] = mapped_column(String(40), default="station-1")
    n_feves: Mapped[int] = mapped_column(Integer)
    n_normales: Mapped[int] = mapped_column(Integer, default=0)
    n_moisies: Mapped[int] = mapped_column(Integer, default=0)
    n_ardoisees: Mapped[int] = mapped_column(Integer, default=0)
    n_cassees: Mapped[int] = mapped_column(Integer, default=0)
    n_incertaines: Mapped[int] = mapped_column(Integer, default=0)
    n_etrangeres: Mapped[int] = mapped_column(Integer, default=0)   # comptees a part
    modele_version: Mapped[str] = mapped_column(String(40), default="")
    image_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    statut: Mapped[str] = mapped_column(String(12), default="auto")  # auto|a_verifier|valide
    grade_propose: Mapped[str] = mapped_column(String(60), default="")
    raisons: Mapped[str] = mapped_column(Text, default="")           # separees par ' | '
    lot: Mapped[Lot] = relationship(back_populates="analyses")
    validations: Mapped[list["Validation"]] = relationship(
        back_populates="analyse", order_by="Validation.id", cascade="all, delete-orphan")


class Validation(Base):
    __tablename__ = "validations"
    id: Mapped[int] = mapped_column(primary_key=True)
    analyse_id: Mapped[int] = mapped_column(ForeignKey("analyses.id"), index=True)
    valideur: Mapped[str] = mapped_column(String(80))
    decision: Mapped[str] = mapped_column(String(10))                # confirme | corrige
    n_normales: Mapped[int] = mapped_column(Integer)
    n_moisies: Mapped[int] = mapped_column(Integer)
    n_ardoisees: Mapped[int] = mapped_column(Integer)
    n_cassees: Mapped[int] = mapped_column(Integer)
    n_incertaines: Mapped[int] = mapped_column(Integer, default=0)
    grade_final: Mapped[str] = mapped_column(String(60), default="")
    commentaire: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    analyse: Mapped[Analyse] = relationship(back_populates="validations")


class Evenement(Base):
    __tablename__ = "evenements"
    id: Mapped[int] = mapped_column(primary_key=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("lots.id"), index=True)
    type: Mapped[str] = mapped_column(String(30))
    acteur: Mapped[str] = mapped_column(String(80), default="")
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    lot: Mapped[Lot] = relationship(back_populates="evenements")
