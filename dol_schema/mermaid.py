"""
Peta relasi tabel dalam Mermaid -> generated/PETA_RELASI.md.

Kenapa ada selain schema.dbml: DBML butuh dbdiagram.io atau ekstensi editor, sedangkan blok
Mermaid langsung tergambar saat berkas dibuka di GitHub. RPA, Network Engineer, dan mentor
bisa melihat relasinya tanpa memasang apa pun. Seperti artefak lain, berkas ini dibangkitkan
dari model, jadi `python -m dol_schema --check` gagal bila diagramnya basi.

Sengaja hanya memuat kolom kunci (PK, FK, UNIQUE): 25 tabel dengan ~350 kolom tidak terbaca
dalam satu gambar. Arti setiap kolom ada di KAMUS_DATA.md, bentuk lengkapnya di schema.dbml.
Kolom `*_ref` MyBhakti tidak digambar sebagai relasi karena memang bukan foreign key.
"""

from __future__ import annotations

from dol_schema.model import ALL_TABLES, OWNERS, SCHEMA_VERSION, Column, Table


def _key(c: Column) -> str:
    keys = (["FK"] if c.fk else []) + (["UK"] if c.unique else [])
    return " " + ", ".join(keys) if keys else ""


def _entity(t: Table) -> str:
    lines = [f"    {t.name} {{", "        int id PK"]
    for c in t.columns:
        if c.fk or c.unique:
            label = c.label.replace('"', "'")
            lines.append(f'        {c.type} {c.name}{_key(c)} "{label}"')
    lines.append("    }")
    return "\n".join(lines)


def _relation(t: Table, c: Column) -> str:
    induk = c.fk.split(".")[0]
    # Sisi induk: wajib (||) bila kolom FK NOT NULL, opsional (o|) bila boleh kosong.
    # Sisi anak: satu (o|) bila FK juga UNIQUE (1:1, mis. bast.document_id), selain itu banyak.
    sisi_induk = "||" if not c.null else "o|"
    sisi_anak = "o|" if c.unique else "}o"
    return f'    {t.name} {sisi_anak}--{sisi_induk} {induk} : "{c.name}"'


def _diagram(tables: list[Table]) -> str:
    out = ["```mermaid", "erDiagram"]
    # Induk dari luar kelompok ini (mis. tabel usulan merujuk tabel berlaku) cukup disebut
    # namanya lewat relasi; entitasnya digambar di diagram kelompoknya sendiri.
    out += [_relation(t, c) for t in tables for c in t.columns if c.fk]
    out += [_entity(t) for t in tables]
    out.append("```")
    return "\n".join(out)


def _tabel_ringkas(tables: list[Table]) -> str:
    rows = ["| Tabel | Nama | Pemilik | Ditulis oleh |", "|---|---|---|---|"]
    for t in tables:
        if t.written_by == "human":
            penulis = "manusia"
        elif not t.nocodb:
            penulis = "mesin, hanya PostgreSQL"
        else:
            penulis = "mesin"
        rows.append(f"| `{t.name}` | {t.label} | {OWNERS[t.owner]} | {penulis} |")
    return "\n".join(rows)


def to_mermaid_erd() -> str:
    berlaku = [t for t in ALL_TABLES if t.status == "berlaku"]
    ditunda = [t for t in ALL_TABLES if t.status == "ditunda"]
    parts = [
        "# Peta relasi tabel (ERD)",
        "",
        f"Dibangkitkan dari `dol_schema/model.py` (versi `{SCHEMA_VERSION}`). JANGAN diedit "
        "tangan: ubah model lalu jalankan `python -m dol_schema --emit`.",
        "",
        "Hanya kolom kunci yang digambar (PK, FK, UK = unik). Arti setiap kolom ada di "
        "[KAMUS_DATA.md](KAMUS_DATA.md); bentuk lengkap di `schema.dbml`. Kolom `*_ref` "
        "MyBhakti sengaja bukan foreign key, jadi tidak tampil sebagai garis.",
        "",
        f"## Tabel berlaku ({len(berlaku)})",
        "",
        _diagram(berlaku),
        "",
        _tabel_ringkas(berlaku),
        "",
    ]
    if ditunda:
        parts += [
            f"## Tabel usulan, ditunda ({len(ditunda)})",
            "",
            "Belum disepakati di workshop skema dan belum dibuat di NocoDB. Garis ke tabel "
            "berlaku menunjukkan rujukan yang akan dipakai bila usulan ini disetujui.",
            "",
            _diagram(ditunda),
            "",
            _tabel_ringkas(ditunda),
            "",
        ]
    return "\n".join(parts)
