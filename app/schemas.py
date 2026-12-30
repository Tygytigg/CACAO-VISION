from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class LotIn(BaseModel):
    origine: str = Field(min_length=1, max_length=120)
    cooperative: str = ""
    poids_kg: float | None = Field(default=None, ge=0)
    humidite_pct: float | None = Field(default=None, ge=0, le=100)
    date_reception: date | None = None
    source: Literal["reel", "demo"] = "reel"
    notes: str = ""


class AnalyseIn(BaseModel):
    """Contrat M2/M3 -> plateforme. normales+moisies+ardoisees+cassees+incertaines == n_feves."""
    station_id: str = "station-1"
    n_feves: int = Field(gt=0)
    n_normales: int = Field(ge=0)
    n_moisies: int = Field(ge=0)
    n_ardoisees: int = Field(ge=0)
    n_cassees: int = Field(default=0, ge=0)
    n_incertaines: int = Field(default=0, ge=0)
    n_etrangeres: int = Field(default=0, ge=0)
    modele_version: str = ""

    @model_validator(mode="after")
    def somme(self):
        total = self.n_normales + self.n_moisies + self.n_ardoisees + self.n_cassees + self.n_incertaines
        if total != self.n_feves:
            raise ValueError(f"la somme des classes ({total}) doit egaler n_feves ({self.n_feves})")
        return self


class ValidationIn(BaseModel):
    valideur: str = Field(min_length=1, max_length=80)
    decision: Literal["confirme", "corrige"]
    n_normales: int | None = Field(default=None, ge=0)
    n_moisies: int | None = Field(default=None, ge=0)
    n_ardoisees: int | None = Field(default=None, ge=0)
    n_cassees: int | None = Field(default=None, ge=0)
    n_incertaines: int | None = Field(default=None, ge=0)
    commentaire: str = ""


class ValidationOut(BaseModel):
    id: int
    valideur: str
    decision: str
    n_normales: int
    n_moisies: int
    n_ardoisees: int
    n_cassees: int
    n_incertaines: int
    grade_final: str
    commentaire: str
    created_at: datetime
    model_config = {"from_attributes": True}


class AnalyseOut(BaseModel):
    id: int
    created_at: datetime
    station_id: str
    n_feves: int
    n_normales: int
    n_moisies: int
    n_ardoisees: int
    n_cassees: int
    n_incertaines: int
    n_etrangeres: int
    modele_version: str
    image_url: str | None = None
    statut: str
    grade_propose: str
    raisons: list[str] = []
    pct_moisies: float = 0
    pct_ardoisees: float = 0
    pct_incertaines: float = 0
    validations: list[ValidationOut] = []


class EvenementOut(BaseModel):
    id: int
    type: str
    acteur: str
    detail: str
    created_at: datetime
    model_config = {"from_attributes": True}


class LotOut(BaseModel):
    code: str
    origine: str
    cooperative: str
    poids_kg: float | None
    humidite_pct: float | None
    date_reception: date
    source: str
    notes: str
    created_at: datetime
    statut: str = "sans_analyse"
    grade: str = ""
    nb_analyses: int = 0


class LotDetail(LotOut):
    analyses: list[AnalyseOut] = []
    evenements: list[EvenementOut] = []
