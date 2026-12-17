"""
Invarian skema yang dipegang tiga repo (dol-parser, dol-n8n, dol-bast-compiler).

Tes ini menjaga hal-hal yang tidak boleh rusak diam-diam saat model.py diubah: rujukan FK
selalu ke tabel yang ada, kolom milik PM tidak bisa diisi mesin, judul NocoDB berbahasa
Indonesia dan aman dipakai di API, tabel usulan tidak bocor ke NocoDB, dan artefak generated/
selalu sesuai model.
"""

import re

import pytest

from dol_schema import (
    ALL_TABLES,
    SCHEMA_VERSION,
    from_nocodb_record,
    generate_ddl,
    generate_ddl_usulan,
    insert_order,
    natural_key,
    table,
    tables_with_status,
    to_nocodb_fields,
    to_nocodb_record,
    to_schema_dict,
    validate_payload,
)
from dol_schema.__main__ import _artifacts
from dol_schema.model import DOMAINS, OWNERS, STATUSES

# Judul kolom dipakai sebagai kunci JSON dan di klausa where NocoDB: koma dan kurung adalah
# sintaks where, titik dipakai untuk field bersarang. Cukup huruf, angka, dan spasi.
_JUDUL_AMAN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ]*$")
_JUDUL_SISTEM_NOCODB = {"Id", "CreatedAt", "UpdatedAt", "nc_order"}


# struktur
def test_setiap_fk_menunjuk_tabel_dan_kolom_yang_ada():
    for t in ALL_TABLES:
        for c in t.columns:
            if c.fk:
                parent, col = c.fk.split(".")
                assert col == "id", f"{t.name}.{c.name} harus menunjuk id"
                table(parent)  # KeyError bila tabel induk tidak ada


def test_urutan_insert_menempatkan_induk_lebih_dulu():
    order = insert_order()
    for t in ALL_TABLES:
        for c in t.columns:
            if c.fk and c.fk.split(".")[0] != t.name:
                assert order.index(c.fk.split(".")[0]) < order.index(t.name)


def test_nama_tabel_dan_kolom_unik():
    names = [t.name for t in ALL_TABLES]
    assert len(names) == len(set(names))
    for t in ALL_TABLES:
        cols = [c.name for c in t.columns]
        assert len(cols) == len(set(cols)), t.name


def test_pemilik_domain_status_dan_judul_baris_valid():
    for t in ALL_TABLES:
        assert t.owner in OWNERS and t.domain in DOMAINS and t.status in STATUSES, t.name
        if t.in_nocodb:
            assert t.display and t.column(t.display), f"{t.name}: judul baris NocoDB"


def test_tabel_berlaku_tidak_bergantung_pada_usulan():
    """Tabel berlaku harus bisa dibuat sendiri, tanpa menunggu usulan disepakati."""
    ditunda = {t.name for t in tables_with_status("ditunda")}
    for t in tables_with_status("berlaku"):
        for c in t.columns:
            if c.fk:
                assert c.fk.split(".")[0] not in ditunda, f"{t.name}.{c.name} -> usulan"


def test_tabel_yang_disinkron_ulang_punya_kunci_anti_dobel():
    """Tanpa kunci alami, sinkron ulang menggandakan baris -- atau, dengan strategi hapus-isi
    ulang, menghapus kolom yang sudah diisi PM."""
    for t in tables_with_status("berlaku"):
        if t.written_by == "machine" and t.nocodb:
            assert natural_key(t), t.name


# bahasa Indonesia
def test_setiap_tabel_dan_kolom_punya_label_indonesia():
    for t in ALL_TABLES:
        assert t.label, t.name
        for c in t.columns:
            assert c.label, f"{t.name}.{c.name}"


def test_judul_nocodb_unik_dan_aman_untuk_api():
    judul_tabel = [t.label for t in ALL_TABLES]
    assert len(judul_tabel) == len(set(judul_tabel))
    for t in ALL_TABLES:
        labels = [c.label for c in t.columns]
        assert len(labels) == len(set(labels)), t.name
        for c in t.columns:
            assert _JUDUL_AMAN.match(c.label), f"{t.name}.{c.name}: '{c.label}'"
            assert c.label not in _JUDUL_SISTEM_NOCODB, f"{t.name}.{c.name}"


def test_status_sistem_tidak_menyebut_terverifikasi():
    """Sistem hanya memeriksa keberadaan nilai di dokumen; kata 'verified/terverifikasi'
    membuat PM melewati field yang tetap wajib dicek (briefing hlm. 20)."""
    for v in table("extracted_field").column("system_status").enum:
        assert "verif" not in v


def test_terjemahan_judul_bolak_balik():
    baris = {"contract_number": "K/1", "work_title": "Pengadaan", "Id": 7}
    rekaman = to_nocodb_record("contract", baris)
    assert rekaman == {"Nomor Kontrak": "K/1", "Nama Pekerjaan": "Pengadaan", "Id": 7}
    assert from_nocodb_record("contract", dict(rekaman, CreatedAt="x")) == baris


# tabel usulan
def test_tabel_usulan_tidak_dibuat_di_nocodb_maupun_schema_sql():
    usulan = {t.name for t in tables_with_status("ditunda")}
    assert {"bast", "bast_draft"} <= usulan
    # 2026.11.1: tabel evidence & pengadaan sudah BERLAKU, tidak lagi usulan.
    assert {"site_visit", "evidence_unit", "evidence_file", "spph"}.isdisjoint(usulan)
    assert usulan.isdisjoint(to_nocodb_fields()["tables"])
    sql, sql_usulan = generate_ddl(), generate_ddl_usulan()
    for n in usulan:
        assert f"CREATE TABLE IF NOT EXISTS {n} (" not in sql
        assert f"CREATE TABLE IF NOT EXISTS {n} (" in sql_usulan


def test_rincian_bast_parsial_memakai_volume_yang_diserahkan():
    assert "COALESCE(bi.quantity, ci.quantity)" in generate_ddl_usulan()


def test_status_dokumen_tidak_menghitung_keputusan_basi():
    sql = generate_ddl()
    assert "stale_count" in sql and "CREATE OR REPLACE VIEW nilai_terverifikasi" in sql


def test_keputusan_per_baris_ikut_dibaca_view_verifikasi():
    # Keputusan dari grid per baris (Nama Field "Daftar Penawaran Harga[2]") tidak cocok
    # dengan Nama Field sel mana pun; tanpa keputusan_baris, baris yang sudah disetujui PM
    # tidak pernah terhitung terverifikasi (evaluasi 2 Nov 2026).
    sql = generate_ddl()
    assert sql.index("CREATE OR REPLACE VIEW keputusan_baris") < sql.index(
        "CREATE OR REPLACE VIEW field_review_stale"
    )
    for view in ("field_review_stale", "document_review_status", "nilai_terverifikasi"):
        isi = sql.split(f"CREATE OR REPLACE VIEW {view} AS")[1].split(";")[0]
        assert "keputusan_baris" in isi, view


# kolom milik PM
def test_payload_mesin_tidak_boleh_mengisi_kolom_pm():
    payload = {
        "evidence_unit": [
            {
                "_site_visit_ref": "uuid:1",
                "odk_row_id": "uuid:1/unit[1]",
                "component_label": "Switch 24 port",
                "review_status": "diterima",
            }
        ]
    }
    masalah = validate_payload(payload)
    assert any("review_status" in m and "milik PM" in m for m in masalah)


def test_pipeline_tidak_boleh_menulis_keputusan_pm():
    masalah = validate_payload({"field_review": [{"field_path": "x", "decision": "benar"}]})
    assert any("milik manusia" in m for m in masalah)


# artefak untuk tim lain
def test_schema_json_memuat_kontrak_untuk_n8n():
    d = to_schema_dict()
    assert d["schema_version"] == SCHEMA_VERSION and d["conventions"]
    assert "judul_nocodb" in d["conventions"]
    assert all(table(n).status == "berlaku" for n in d["insert_order"])
    kontrak = next(t for t in d["tables"] if t["name"] == "contract")
    assert kontrak["label"] == "Kontrak" and kontrak["upsert_key"] == ["document_id"]
    assert (
        next(c for c in kontrak["columns"] if c["name"] == "contract_number")["label"]
        == "Nomor Kontrak"
    )


def test_nocodb_fields_judul_indonesia_tanpa_tabel_audit():
    tables = to_nocodb_fields()["tables"]
    assert "extraction_run" not in tables
    ef = tables["extracted_field"]
    assert ef["title"] == "Hasil Ekstraksi"
    skor = next(f for f in ef["columns"] if f["column_name"] == "evidence_score")
    assert skor["title"] == "Skor Bukti" and skor["uidt"] == "Decimal"
    assert sum(1 for f in tables["contract"]["columns"] if f.get("pv")) == 1


def test_artefak_generated_sesuai_model():
    basi = [
        p.name
        for p, isi in _artifacts().items()
        if not p.exists() or p.read_text(encoding="utf-8") != isi
    ]
    assert basi == [], f"jalankan `python -m dol_schema --emit`: {basi}"


def test_npwp_tidak_disimpan():
    """Keputusan 2026.10.3: NPWP tidak dipakai BAST maupun verifikasi PM, jadi tidak disimpan.
    Menambahkannya lagi harus disengaja (ubah tes ini), bukan terbawa diam-diam."""
    for t in ALL_TABLES:
        for c in t.columns:
            assert "npwp" not in c.name.lower(), f"{t.name}.{c.name}"


def test_payload_schema_json_standar_menerima_payload_mesin_dan_menolak_kolom_pm():
    """
    `generated/payload.schema.json` adalah JSON Schema draft 2020-12 supaya n8n (ajv) dan
    compiler BAST bisa memvalidasi payload tanpa Python. Kolom milik PM tidak boleh ada di
    payload mesin, dan tabel milik PM (field_review) tidak punya `$defs` sama sekali.
    """
    import json

    from dol_schema import to_json_schema

    s = to_json_schema()
    assert s["$schema"].endswith("2020-12/schema")
    assert "field_review" not in s["$defs"] and "field_review" not in s["properties"]
    assert s["$defs"]["extraction_run"]["x-in-nocodb"] is False
    sph_item = s["$defs"]["sph_item"]
    assert "review_status" not in sph_item["properties"]  # milik PM (grid per baris)
    assert "_sph_ref" in sph_item["required"] and "sph_id" not in sph_item["required"]
    status = s["$defs"]["extracted_field"]["properties"]["system_status"]
    assert "bukti_kuat" in status["enum"] and None not in status["enum"]
    json.dumps(s)  # serialisable

    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator.check_schema(s)
    v = jsonschema.Draft202012Validator(s)
    baik = {
        "document": [
            {
                "content_hash": "doc-abc",
                "doc_type": "sph",
                "source_filename": "x.pdf",
                "page_count": 1,
            }
        ],
        "sph": [{"_document_ref": "doc-abc", "sph_number": "1/2026"}],
    }
    assert list(v.iter_errors(baik)) == []
    buruk = {"extracted_field": [{"_document_ref": "d", "field_path": "A", "system_status": "ok"}]}
    assert any("system_status" in str(e.path) for e in v.iter_errors(buruk))


# companion-2026.11.1: pengadaan (RPA) dan evidence (Network) berlaku


def test_tabel_pengadaan_dan_evidence_berlaku_dengan_pemilik_yang_benar():
    pemilik = {t.name: t.owner for t in ALL_TABLES if t.status == "berlaku"}
    assert pemilik["procurement_request"] == pemilik["spph"] == pemilik["negotiation"] == "rpa"
    assert (
        pemilik["site_visit"] == pemilik["evidence_file"] == pemilik["evidence_rule"] == "network"
    )
    assert pemilik["contract_procurement_allocation"] == "pm"
    assert table("evidence_rule").written_by == "human"
    assert table("contract_procurement_allocation").written_by == "human"


def test_kolom_pencocokan_dan_review_evidence_milik_manusia():
    """Proses ulang parser/ODK tidak boleh menimpa keputusan orang."""
    assert "procurement_item_id" in table("sph_item").human_columns()
    assert "evidence_kind" in table("contract_item").human_columns()
    for n in ("evidence_unit", "evidence_file"):
        assert {"review_status", "reviewed_by", "reviewed_at", "review_note"} <= set(
            table(n).human_columns()
        ), n


def test_sph_punya_arah_dan_revisi():
    sph = table("sph")
    assert sph.column("direction").enum == ("masuk_dari_vendor", "keluar_ke_pelanggan")
    assert sph.column("revision_no").default == "1"
    assert sph.column("supersedes_sph_id").fk == "sph.id"
    assert sph.column("spph_id").fk == "spph.id"


def test_view_gerbang_bast_dan_evidence_ada_di_schema_sql():
    sql = generate_ddl()
    for v in ("kesiapan_bast", "kelengkapan_unit", "checklist_gabungan", "evidence_siap_lampiran"):
        assert f"CREATE OR REPLACE VIEW {v} AS" in sql, v
    assert "evidence_photo" not in sql and "evidence_photo" not in generate_ddl_usulan()
    assert "WHEN drs.review_status IS DISTINCT FROM 'terverifikasi_pm'" in sql


def test_satu_kiriman_odk_boleh_punya_banyak_berkas():
    """ERD v1.1 membuat odk_submission_id UNIQUE per foto: foto kedua dari kiriman yang sama
    ditolak. Di sini kiriman = site_visit (unik), berkas unik per (kiriman, nama lampiran)."""
    assert table("site_visit").column("odk_instance_id").unique
    assert not table("evidence_file").column("site_visit_id").unique
    assert ("site_visit_id", "odk_attachment_name") in table("evidence_file").unique_together


# perapian & kontrak integrasi (Batch 1)
def test_versi_pyproject_dan_changelog_sesuai_schema_version():
    import tomllib
    from pathlib import Path

    akar = Path(__file__).resolve().parent.parent
    pyproject = tomllib.loads((akar / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == SCHEMA_VERSION.removeprefix("companion-")
    changelog = (akar / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{SCHEMA_VERSION}]" in changelog


def test_payload_schema_json_tidak_membocorkan_ref_kolom_pm_dan_memuat_batas_angka():
    from dol_schema import to_json_schema

    s = to_json_schema()
    assert "evidence_rule" not in s["$defs"]
    assert "_procurement_item_ref" not in s["$defs"]["sph_item"]["properties"]
    assert s["$defs"]["document"]["properties"]["page_count"]["exclusiveMinimum"] == 0
    assert s["$defs"]["contract_item"]["properties"]["quantity"]["minimum"] == 0

    jsonschema = pytest.importorskip("jsonschema")
    v = jsonschema.Draft202012Validator(s)
    bocor_pm = {
        "document": [
            {
                "content_hash": "doc-1",
                "doc_type": "sph",
                "source_filename": "a.pdf",
                "page_count": 0,
            }
        ],
        "sph_item": [{"_sph_ref": "doc-1", "_procurement_item_ref": "p1", "line_no": 1}],
    }
    galat = [str(e.message) for e in v.iter_errors(bocor_pm)]
    assert len(galat) >= 2


def test_validate_payload_menolak_ref_tak_dikenal_tanggal_palsu_dan_duplikat_unik():
    masalah = validate_payload(
        {
            "document": [
                {
                    "content_hash": "doc-1",
                    "doc_type": "kontrak",
                    "source_filename": "k1.pdf",
                    "page_count": 1,
                },
                {
                    "content_hash": "doc-1",
                    "doc_type": "kontrak",
                    "source_filename": "k2.pdf",
                    "page_count": 1,
                },
            ],
            "contract": [
                {"_document_ref": "doc-1", "_dokumen_ref": "salah", "contract_date": "2026-02-30"}
            ],
            "sph_item": [{"_sph_ref": "s1", "_procurement_item_ref": "pm-1", "line_no": 1}],
            "extraction_run": [{"_document_ref": "doc-1", "started_at": "bukan-waktu"}],
        }
    )
    teks = "\n".join(masalah)
    assert "duplikat pada UNIQUE = 'doc-1'" in teks
    assert "_dokumen_ref: rujukan tidak dikenal" in teks
    assert "_procurement_item_ref: rujukan kolom milik PM" in teks
    assert "contract_date: tipe date" in teks
    assert "started_at: tipe timestamptz" in teks

    # Dua kontrak di satu payload dengan line_no=1 masing-masing harus sah,
    # sedangkan line_no=1 dua kali di kontrak yang sama ditolak.
    dua_kontrak_sah = validate_payload(
        {
            "contract_item": [
                {"_contract_ref": "k1", "line_no": 1, "description": "Item A"},
                {"_contract_ref": "k2", "line_no": 1, "description": "Item B"},
            ]
        }
    )
    assert dua_kontrak_sah == []
    satu_kontrak_dobel = validate_payload(
        {
            "contract_item": [
                {"_contract_ref": "k1", "line_no": 1, "description": "Item A"},
                {"_contract_ref": "k1", "line_no": 1, "description": "Item B"},
            ]
        }
    )
    assert any("duplikat pada UNIQUE ('contract_id', 'line_no')" in m for m in satu_kontrak_dobel)


def test_export_nocodb_kolom_prosa_amount_dan_pemilik_evidence_rule():
    tables = to_nocodb_fields()["tables"]
    termin = {c["column_name"]: c for c in tables["contract_payment_term"]["columns"]}
    assert termin["term_text"]["uidt"] == "LongText"
    assert termin["amount"]["uidt"] == "Currency"

    nego = {c["column_name"]: c for c in tables["negotiation"]["columns"]}
    assert nego["agreed_terms"]["uidt"] == "LongText"
    assert nego["decision_note"]["uidt"] == "LongText"

    alokasi = {c["column_name"]: c for c in tables["contract_procurement_allocation"]["columns"]}
    assert alokasi["note"]["uidt"] == "LongText"
    assert (
        next(c for c in tables["sph"]["columns"] if c["column_name"] == "vendor_address_text")[
            "uidt"
        ]
        == "LongText"
    )

    aturan = {c["column_name"]: c for c in tables["evidence_rule"]["columns"]}
    assert aturan["guidance"]["uidt"] == "LongText"
    assert aturan["shot_type"]["description"].startswith("Diisi Network Engineer")


def test_view_kelengkapan_lokasi_dan_gerbang_kesiapan_bast_di_ddl():
    sql = generate_ddl()
    assert "CREATE OR REPLACE VIEW kelengkapan_lokasi AS" in sql
    assert "UNIQUE NULLS NOT DISTINCT (activity_type, evidence_kind, shot_type)" in sql
    assert "Ditulis oleh: MANUSIA (Network Engineer)" in sql
    isi_gerbang = sql.split("CREATE OR REPLACE VIEW kesiapan_bast AS")[1].split(";")[0]
    assert "nilai_terverifikasi" in isi_gerbang
    assert "kelengkapan_lokasi" in isi_gerbang


def test_integrasi_postgresql_view_gerbang_bast():
    import os
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path

    psql = shutil.which("psql")
    if not psql:
        pytest.skip("psql tidak terpasang")

    akar = Path(__file__).resolve().parent.parent
    dsn = os.getenv("PG_TEST_DSN")
    tmp_ctx = None
    sock_dir = None

    def jalankan_sql(target_dsn: str, sql: str, cek: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(
            [psql, target_dsn, "-X", "-t", "-A", "-v", "ON_ERROR_STOP=1", "-c", sql],
            capture_output=True,
            text=True,
            check=cek,
        )

    try:
        if not dsn:
            initdb, pg_ctl = shutil.which("initdb"), shutil.which("pg_ctl")
            if not (initdb and pg_ctl):
                pytest.skip("PG_TEST_DSN kosong dan initdb/pg_ctl tidak tersedia")
            tmp_ctx = tempfile.TemporaryDirectory(dir="/tmp", prefix="dolpg-")
            base = Path(tmp_ctx.name)
            data_dir, sock_dir = base / "data", base / "sock"
            sock_dir.mkdir()
            r_init = subprocess.run(
                [initdb, "-D", str(data_dir), "-U", "postgres", "-A", "trust"],
                capture_output=True,
                text=True,
            )
            if r_init.returncode != 0:
                pytest.skip(f"initdb tidak dapat dijalankan: {r_init.stderr[:120]}")
            r_start = subprocess.run(
                [
                    pg_ctl,
                    "-D",
                    str(data_dir),
                    "-l",
                    str(base / "pg.log"),
                    "-o",
                    f"-k {sock_dir} -h ''",
                    "start",
                ],
                capture_output=True,
                text=True,
            )
            if r_start.returncode != 0:
                pytest.skip(f"pg_ctl start gagal di lingkungan ini: {r_start.stderr[:120]}")
            dsn = f"postgresql://postgres@localhost/postgres?host={sock_dir}"

        for ddl_path in (
            akar / "generated" / "schema.sql",
            akar / "generated" / "schema_usulan.sql",
        ):
            subprocess.run(
                [psql, dsn, "-X", "-v", "ON_ERROR_STOP=1", "-f", str(ddl_path)],
                capture_output=True,
                text=True,
                check=True,
            )

        # Bersihkan data uji jika memakai DB CI yang dipakai bersama, lalu muat skenario uji.
        jalankan_sql(
            dsn,
            """
            TRUNCATE field_review, extracted_field, evidence_file, evidence_unit,
                     evidence_rule, site_visit, contract_requirement, contract_item,
                     contract, document RESTART IDENTITY CASCADE;
            INSERT INTO document(content_hash, doc_type, source_filename, page_count)
            VALUES ('doc-pg-1', 'kontrak', 'spk.pdf', 3);
            INSERT INTO contract(document_id, contract_number) VALUES (1, 'K/001/2026');
            INSERT INTO extracted_field(document_id, field_path, ai_value_text, system_status)
            VALUES (1, 'Nomor Kontrak', 'K/001/2026', 'bukti_kuat'),
                   (1, 'Nama Pekerjaan', 'Instalasi Jasa', 'perlu_dicek');
            INSERT INTO field_review(
                document_id, field_path, decision, reviewed_ai_value_text, reviewed_by, reviewed_at
            )
            VALUES (1, 'Nomor Kontrak', 'benar', 'K/001/2026', 'PM', now()),
                   (1, 'Nama Pekerjaan', 'ditolak', 'Instalasi Jasa', 'PM', now());
            """,
        )
        assert (
            jalankan_sql(
                dsn,
                "SELECT status || ':' || field_belum_final FROM kesiapan_bast WHERE contract_id=1;",
            ).stdout.strip()
            == "kontrak_belum_diverifikasi:1"
        )

        # Koreksi field yang ditolak -> kontrak terverifikasi, tapi item belum punya evidence_kind.
        jalankan_sql(
            dsn,
            """
            UPDATE field_review
               SET decision = 'dikoreksi', final_value_text = 'Instalasi Jasa Baru'
             WHERE document_id = 1 AND field_path = 'Nama Pekerjaan';
            INSERT INTO contract_item(contract_id, line_no, description)
            VALUES (1, 1, 'Jasa Instalasi');
            INSERT INTO site_visit(
                odk_instance_id, mybhakti_project_ref, contract_id, activity_type,
                site_name, visited_at
            )
            VALUES ('uuid-1', 'PRJ-TEST-01', 1, 'instalasi', 'Lokasi A', '2026-11-15T10:00:00Z');
            INSERT INTO evidence_unit(site_visit_id, odk_row_id, contract_item_id, review_status)
            VALUES (1, 'uuid-1/u1', 1, 'diterima');
            """,
        )
        assert (
            jalankan_sql(
                dsn, "SELECT status FROM kesiapan_bast WHERE contract_id=1;"
            ).stdout.strip()
            == "evidence_belum_lengkap"
        )
        assert (
            jalankan_sql(
                dsn, "SELECT terpenuhi FROM kelengkapan_unit WHERE evidence_unit_id=1;"
            ).stdout.strip()
            == "f"
        )

        # Aturan lokasi dengan evidence_kind NULL tidak boleh bisa dimasukkan ganda.
        jalankan_sql(
            dsn,
            """
            INSERT INTO evidence_rule(activity_type, evidence_kind, shot_type, scope, min_count)
            VALUES ('instalasi', NULL, 'bersama_pic', 'lokasi', 1);
            """,
        )
        duplikat = jalankan_sql(
            dsn,
            """
            INSERT INTO evidence_rule(activity_type, evidence_kind, shot_type, scope, min_count)
            VALUES ('instalasi', NULL, 'bersama_pic', 'lokasi', 1);
            """,
            cek=False,
        )
        assert duplikat.returncode != 0

        # Ubah item menjadi 'jasa': belum ada berkas lokasi diterima -> evidence_belum_lengkap;
        # setelah berkas lokasi diterima -> status menjadi 'siap'.
        jalankan_sql(
            dsn,
            "UPDATE contract_item SET evidence_kind = 'jasa' WHERE id = 1;",
        )
        assert (
            jalankan_sql(
                dsn, "SELECT status FROM kesiapan_bast WHERE contract_id=1;"
            ).stdout.strip()
            == "evidence_belum_lengkap"
        )
        jalankan_sql(
            dsn,
            """
            INSERT INTO evidence_file(
                site_visit_id, evidence_unit_id, odk_attachment_name,
                shot_type, file_url, review_status
            )
            VALUES (1, NULL, 'foto_pic.jpg', 'bersama_pic', 's3://b/1.jpg', 'diterima');
            """,
        )
        assert (
            jalankan_sql(
                dsn, "SELECT status FROM kesiapan_bast WHERE contract_id=1;"
            ).stdout.strip()
            == "siap"
        )
    finally:
        if not os.getenv("PG_TEST_DSN") and sock_dir and sock_dir.parent.joinpath("data").exists():
            pg_ctl = shutil.which("pg_ctl")
            if pg_ctl:
                subprocess.run(
                    [pg_ctl, "-D", str(sock_dir.parent / "data"), "stop", "-m", "immediate"],
                    capture_output=True,
                )
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


def test_kontrak_mendukung_dua_arah_pelanggan_dan_vendor():
    arah = table("contract").column("direction")
    assert arah is not None
    assert arah.label == "Arah"
    assert arah.enum == ("dari_pelanggan", "ke_vendor")

    for nilai in ("dari_pelanggan", "ke_vendor", None):
        galat = validate_payload({"contract": [{"_document_ref": "doc-1", "direction": nilai}]})
        assert galat == []

    galat_asing = validate_payload(
        {"contract": [{"_document_ref": "doc-1", "direction": "internal"}]}
    )
    assert any("direction" in g for g in galat_asing)

    isi_gerbang = generate_ddl().split("CREATE OR REPLACE VIEW kesiapan_bast AS")[1].split(";")[0]
    assert "c.direction" in isi_gerbang


def test_kolom_lokasi_pelaksanaan_batas_delivery_dan_doc_kind():
    from dol_schema.model import REQUIREMENT_DOC_KINDS

    assert SCHEMA_VERSION >= "companion-2026.11.3"

    kontrak = table("contract")
    assert kontrak.column("work_location_text").label == "Lokasi Pelaksanaan"
    assert kontrak.column("delivery_deadline_text").label == "Batas Delivery Tertulis"
    assert kontrak.column("delivery_deadline").label == "Batas Delivery"

    syarat = table("contract_requirement")
    doc_kind = syarat.column("doc_kind")
    assert doc_kind.label == "Jenis Dokumen"
    assert doc_kind.enum == REQUIREMENT_DOC_KINDS

    assert (
        validate_payload(
            {
                "contract": [
                    {
                        "_document_ref": "doc-1",
                        "work_location_text": "Kampus UIN Bukittinggi",
                        "delivery_deadline_text": "05 Januari 2025",
                        "delivery_deadline": "2025-01-05",
                    }
                ],
                "contract_requirement": [
                    {
                        "_contract_ref": "doc-1",
                        "line_no": 51,
                        "requirement_type": "lampiran_wajib",
                        "doc_kind": "baut",
                        "requirement_text": "Berita Acara Uji Terima (BAUT)",
                    }
                ],
            }
        )
        == []
    )
    galat = validate_payload(
        {
            "contract_requirement": [
                {
                    "_contract_ref": "doc-1",
                    "line_no": 1,
                    "requirement_type": "lampiran_wajib",
                    "doc_kind": "dokumen_asing",
                    "requirement_text": "X",
                }
            ]
        }
    )
    assert any("doc_kind" in g for g in galat)
    checklist_sql = (
        generate_ddl().split("CREATE OR REPLACE VIEW checklist_gabungan AS")[1].split(";")[0]
    )
    assert "cr.doc_kind" in checklist_sql


def test_label_penulis_evidence_rule_menyebut_network_engineer():
    from dol_schema.dbml import to_dbml
    from dol_schema.kamus import to_kamus

    kamus = to_kamus()
    baris_ringkas = next(ln for ln in kamus.splitlines() if "`evidence_rule`" in ln)
    assert "Network Engineer" in baris_ringkas and "| PM |" not in baris_ringkas
    bagian = kamus.split("### Aturan Evidence (`evidence_rule`)")[1].split("\n### ")[0]
    assert "- **Diisi oleh:** Network Engineer (manusia)" in bagian

    blok_dbml = to_dbml().split("Table evidence_rule ")[1].split("\nTable ")[0]
    assert "MANUSIA (Network Engineer)" in blok_dbml

    galat = validate_payload({"evidence_rule": [{"activity_type": "x"}]})
    assert any("Network Engineer" in g for g in galat)


def test_kolom_saran_tautan_sph_ditulis_mesin_bukan_fk_dan_tidak_menggantikan_keputusan_pm():
    """Saran price matching (Bulan 5) ditulis dol-parser, tetapi tautan resmi tetap milik PM.
    Kolom Id saran sengaja bukan FK: NocoDB hanya membuat satu relasi per pasangan tabel."""
    sph_item = table("sph_item")
    saran = (
        "suggested_procurement_item_id",
        "suggestion_label",
        "suggestion_score",
        "suggestion_reason",
    )
    for nama in saran:
        assert sph_item.column(nama) is not None, nama
        assert nama not in sph_item.human_columns(), nama
    assert sph_item.column("suggested_procurement_item_id").fk is None
    assert sph_item.column("suggestion_label").label == "Saran BoQ Permintaan"
    assert "procurement_item_id" in sph_item.human_columns()
    assert "suggestion_score <= 1" in generate_ddl()


def test_erd_mermaid_menggambar_setiap_tabel_dan_relasi_tanpa_rujukan_mybhakti():
    """generated/PETA_RELASI.md dibaca orang di GitHub; diagram yang kehilangan tabel atau relasi
    menyesatkan sama seperti DDL yang basi. Kolom mybhakti_*_ref bukan FK, jadi tidak boleh
    muncul sebagai garis."""
    from dol_schema.mermaid import to_mermaid_erd

    erd = to_mermaid_erd()
    berlaku, ditunda = erd.split("## Tabel usulan, ditunda")
    for t in ALL_TABLES:
        bagian = berlaku if t.status == "berlaku" else ditunda
        assert f"    {t.name} {{" in bagian, t.name
        for c in t.columns:
            if c.fk:
                assert f"{t.name} " in bagian and f' {c.fk.split(".")[0]} : "{c.name}"' in bagian
    assert "mybhakti_" not in erd.split("```mermaid", 1)[1]
