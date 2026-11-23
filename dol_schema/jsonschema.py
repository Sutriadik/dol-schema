"""
JSON Schema standar (draft 2020-12) untuk payload companion: {nama_tabel: [baris, ...]}.

Kenapa ada: `schema.json` berbentuk kustom (upsert_key, human_columns, label) dan hanya bisa
divalidasi lewat Python (`validate_payload`). n8n, compiler BAST, atau alat apa pun yang punya
pustaka JSON Schema (ajv di Node, jsonschema di Python) bisa memvalidasi payload dengan berkas
ini tanpa menginstal dol_schema. Satu berkas, satu `$defs` per tabel berlaku yang ditulis
mesin (tabel milik PM tidak pernah ada di payload).

Aturan penerjemahan tipe (sama dengan `validate.py`):

- text, char3 -> string (char3: panjang tepat 3)
- int -> integer; numeric, coord -> number
- date -> string format `date`; timestamptz -> string format `date-time`
- enum -> `enum`; kolom boleh NULL -> `type: [..., "null"]`
- kolom berdefault (mis. currency) tidak diwajibkan; kolom FK (`*_id`) juga tidak: baris
  anak membawa `_<induk>_ref` (string) yang ditukar pengirim dengan Id induk
- kolom milik manusia tidak ada di skema dan `additionalProperties` false, jadi payload mesin
  yang menyertakannya ditolak
"""

from __future__ import annotations

import re
from typing import Any

from dol_schema.model import ALL_TABLES, AUDIT_COLUMNS, SCHEMA_VERSION, Column, Table, parent_refs

SCHEMA_ID = "https://github.com/Sutriadik/dol-schema/generated/payload.schema.json"


def _json_type(col: Column) -> dict[str, Any]:
    if col.type in ("text", "char3"):
        out: dict[str, Any] = {"type": "string"}
        if col.type == "char3":
            out["minLength"] = out["maxLength"] = 3
    elif col.type == "int":
        out = {"type": "integer"}
    elif col.type in ("numeric", "coord"):
        out = {"type": "number"}
    elif col.type == "date":
        out = {"type": "string", "format": "date"}
    elif col.type == "timestamptz":
        out = {"type": "string", "format": "date-time"}
    else:
        raise ValueError(f"Tipe tak dikenal '{col.type}' pada kolom {col.name}")
    if col.enum:
        out = {"enum": list(col.enum)}
    if col.check:
        if re.fullmatch(r"\w+\s*>\s*0", col.check):
            out["exclusiveMinimum"] = 0
        elif re.fullmatch(r"\w+\s*>=\s*0", col.check):
            out["minimum"] = 0
        elif re.fullmatch(r"\w+\s+IN\s*\(\s*0\s*,\s*1\s*\)", col.check, re.IGNORECASE):
            out = {"enum": [0, 1]}
    if col.null:
        if "enum" in out:
            out["enum"] = [*out["enum"], None]
        else:
            out["type"] = [out["type"], "null"]
    judul = col.label or col.name
    out["title"] = judul
    if col.note:
        out["description"] = col.note
    return out


def _row_schema(t: Table) -> dict[str, Any]:
    props: dict[str, Any] = {}
    required: list[str] = []
    human = set(t.human_columns())
    fk_cols = {r["column"] for r in parent_refs(t)}
    for c in t.columns:
        if c.name in AUDIT_COLUMNS or c.name in human:
            continue
        props[c.name] = _json_type(c)
        # Kolom berdefault (mis. currency 'IDR') diisi DB bila tidak dikirim: tidak wajib.
        if not c.null and c.name not in fk_cols and not c.default:
            required.append(c.name)
    for r in parent_refs(t):
        if r["column"] in human:
            continue
        props[r["placeholder"]] = {
            "type": "string",
            "title": f"Rujukan {r['references'].split('.')[0]}",
            "description": f"Nilai kunci induk; pengirim menukarnya dengan Id {r['references']}.",
        }
        if r["required"]:
            required.append(r["placeholder"])
    out: dict[str, Any] = {
        "type": "object",
        "title": t.label or t.name,
        "properties": props,
        "required": required,
        "additionalProperties": False,
    }
    if human:
        out["description"] = (
            f"{t.note} Kolom milik PM tidak boleh ada di payload mesin: {', '.join(sorted(human))}."
        ).strip()
    elif t.note:
        out["description"] = t.note
    if not t.nocodb:
        out["x-in-nocodb"] = False  # hanya PostgreSQL; pengirim ke NocoDB membuangnya
    return out


def to_json_schema() -> dict[str, Any]:
    """JSON Schema payload companion: satu `$defs` per tabel yang dikirim ke NocoDB."""
    # Semua tabel berlaku yang ditulis mesin, termasuk yang hanya PostgreSQL (extraction_run):
    # payload dol-parser memuatnya; pengirim ke NocoDB membuang yang `in_nocodb` false.
    tables = [t for t in ALL_TABLES if t.status == "berlaku" and t.written_by != "human"]
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": SCHEMA_ID,
        "title": f"Payload companion Delivery Ops Layer ({SCHEMA_VERSION})",
        "description": (
            "Bentuk {nama_tabel: [baris, ...]} yang dikirim dol-parser atau n8n ke NocoDB. "
            "Dibangkitkan dari dol_schema/model.py; jangan diedit tangan."
        ),
        "x-schema-version": SCHEMA_VERSION,
        "type": "object",
        "properties": {
            t.name: {"type": "array", "items": {"$ref": f"#/$defs/{t.name}"}} for t in tables
        },
        "additionalProperties": False,
        "$defs": {t.name: _row_schema(t) for t in tables},
    }
