"""Genere schema_postgresql.sql (DDL PostgreSQL) a partir des modeles."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sqlalchemy.dialects import postgresql  # noqa: E402
from sqlalchemy.schema import CreateIndex, CreateTable  # noqa: E402

from app import models  # noqa: E402,F401
from app.db import Base  # noqa: E402

out = ["-- Schema PostgreSQL CACAO-VISION (genere par scripts/export_schema.py)\n"]
for t in Base.metadata.sorted_tables:
    out.append(str(CreateTable(t).compile(dialect=postgresql.dialect())).strip() + ";\n")
    for ix in t.indexes:
        out.append(str(CreateIndex(ix).compile(dialect=postgresql.dialect())).strip() + ";\n")
path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schema_postgresql.sql")
open(path, "w", encoding="utf-8").write("\n".join(out))
print("ecrit :", path)
