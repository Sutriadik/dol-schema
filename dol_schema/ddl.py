"""
Pembangkit DDL PostgreSQL dari dol_schema/model.py.

Dua berkas, sesuai status tabel:

- `generate_ddl()`         -> tabel yang BERLAKU + view-nya          (generated/schema.sql)
- `generate_ddl_usulan()`  -> tabel yang DITUNDA + view-nya, untuk dibahas di workshop
                              (generated/schema_usulan.sql). Dijalankan SETELAH schema.sql.

Kenapa DDL di PostgreSQL, bukan hanya membuat tabel lewat UI NocoDB: tabel yang dibuat lewat
API NocoDB tidak punya UNIQUE, CHECK, foreign key, maupun view. Integritas di bawah ini hanya
berlaku bila PostgreSQL ini yang dipakai (NocoDB sebagai tampilan di atasnya).
"""

from __future__ import annotations

from dol_schema.model import (
    ALL_TABLES,
    OWNERS,
    SCHEMA_VERSION,
    Table,
    insert_order,
    tables_with_status,
)

_PG_TYPE = {
    "text": "text",
    "int": "integer",
    "numeric": "numeric(18,2)",
    "coord": "numeric(9,6)",  # GPS: 6 desimal ~ 11 cm; numeric(18,2) akan memotongnya
    "date": "date",
    "timestamptz": "timestamptz",
    "char3": "char(3)",
}

_UPDATED_AT_FN = """-- Menjaga updated_at tetap benar tanpa bergantung pada aplikasi yang menulis.
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;"""


def _sql_str(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _column_sql(t: Table, c) -> str:
    parts = [f"    {c.name:26} {_PG_TYPE[c.type]}"]
    if c.name in ("created_at", "updated_at"):
        parts.append("NOT NULL DEFAULT now()")
    else:
        if not c.null:
            parts.append("NOT NULL")
        if c.default:
            parts.append(f"DEFAULT {c.default}")
    if c.unique:
        parts.append("UNIQUE")
    if c.fk:
        ref_table, ref_col = c.fk.split(".")
        parts.append(f"REFERENCES {ref_table}({ref_col}) ON DELETE {c.fk_on_delete}")
    return " ".join(parts)


def _table_sql(t: Table) -> str:
    lines: list[str] = [f"-- {t.label}"]
    if t.note:
        for ln in t.note.split(". "):
            if ln.strip():
                lines.append(f"-- {ln.strip().rstrip('.')}.")
    penulis = f"MANUSIA ({OWNERS[t.owner]})" if t.written_by == "human" else "mesin (pipeline)"
    lines.append(f"-- Ditulis oleh: {penulis} · pemilik: {OWNERS[t.owner]}")
    if t.human_columns() and t.written_by != "human":
        lines.append(f"-- Kolom yang HANYA diisi PM: {', '.join(t.human_columns())}")
    lines.append(f"CREATE TABLE IF NOT EXISTS {t.name} (")

    body = ["    id                         bigserial PRIMARY KEY"]
    for c in t.columns:
        body.append(_column_sql(t, c))
    for cols in t.unique_together:
        has_nullable = any((col := t.column(n)) and col.null for n in cols)
        nulls_clause = " NULLS NOT DISTINCT" if has_nullable else ""
        body.append(f"    UNIQUE{nulls_clause} ({', '.join(cols)})")
    for c in t.columns:
        if c.enum:
            allowed = ", ".join(f"'{v}'" for v in c.enum)
            body.append(f"    CONSTRAINT {t.name}_{c.name}_valid CHECK ({c.name} IN ({allowed}))")
        if c.check:
            body.append(f"    CONSTRAINT {t.name}_{c.name}_check CHECK ({c.check})")
    lines.append(",\n".join(body))
    lines.append(");")

    # Index untuk kolom FK: NocoDB & n8n sering memfilter baris anak berdasarkan induknya.
    for c in t.columns:
        if c.fk and not c.unique:
            lines.append(f"CREATE INDEX IF NOT EXISTS idx_{t.name}_{c.name} ON {t.name}({c.name});")
    lines.append(
        f"DROP TRIGGER IF EXISTS trg_{t.name}_updated_at ON {t.name};\n"
        f"CREATE TRIGGER trg_{t.name}_updated_at BEFORE UPDATE ON {t.name}\n"
        f"    FOR EACH ROW EXECUTE FUNCTION set_updated_at();"
    )
    # Label Indonesia ikut tersimpan di database: alat apa pun yang membaca katalog
    # PostgreSQL (NocoDB sebagai sumber eksternal, DBeaver) melihat nama yang sama.
    lines.append(f"COMMENT ON TABLE {t.name} IS {_sql_str(t.label + ' -- ' + t.note)};")
    for c in t.columns:
        teks = f"{c.label} -- {c.note}" if c.note else c.label
        lines.append(f"COMMENT ON COLUMN {t.name}.{c.name} IS {_sql_str(teks)};")
    return "\n".join(lines)


_VIEWS_BERLAKU = """-- ---------------------------------------------------------------- verifikasi PM
-- Status verifikasi TIDAK disimpan sebagai kolom: ia turunan dari field_review.
-- Menyimpannya berarti ada dua sumber kebenaran yang bisa berbeda.

-- Keputusan per baris rincian (grid verifikasi SPH/kontrak, hlm. 14; tombol Cek Baris).
-- Nama Field menunjuk barisnya ("Daftar Penawaran Harga[2]"), jadi tidak cocok dengan Nama
-- Field sel mana pun. Nilai Sistem Saat Diperiksa = "Volume Satuan x Harga Satuan = Jumlah
-- Harga". Basi bila salah satunya kini berbeda dari baris rincian, atau bila tidak bisa
-- dibaca: keputusan lama tidak berlaku untuk nilai yang tidak pernah dilihat PM. Angka
-- dibandingkan sebagai angka (NocoDB bisa menulis 5000000 sebagai 5000000.00). Pola yang
-- sama dipakai dol-parser untuk jalur tanpa view (app/companion/generator.py).
CREATE OR REPLACE VIEW keputusan_baris AS
SELECT k.id, k.document_id, k.field_path, k.decision, k.final_value_text,
       k.reviewed_ai_value_text, k.reviewed_by, k.reviewed_at,
       concat(k.quantity, ' ', k.unit, ' x ', k.unit_price, ' = ', k.line_total)
                                                    AS value_sekarang,
       NOT coalesce(k.m IS NOT NULL
                    AND k.m[1]::numeric IS NOT DISTINCT FROM k.quantity
                    AND nullif(btrim(k.m[2]), '') IS NOT DISTINCT FROM nullif(btrim(k.unit), '')
                    AND k.m[3]::numeric IS NOT DISTINCT FROM k.unit_price
                    AND k.m[4]::numeric IS NOT DISTINCT FROM k.line_total, false)
                                                    AS basi
FROM (
    SELECT fr.id, fr.document_id, fr.field_path, fr.decision, fr.final_value_text,
           fr.reviewed_ai_value_text, fr.reviewed_by, fr.reviewed_at,
           regexp_match(fr.reviewed_ai_value_text,
                        '^\\s*(-?[0-9]+(?:\\.[0-9]+)?)?\\s(.*)\\sx\\s+(-?[0-9]+(?:\\.[0-9]+)?)?'
                        '\\s*=\\s*(-?[0-9]+(?:\\.[0-9]+)?)?\\s*$') AS m,
           CASE WHEN fr.sph_item_id IS NOT NULL THEN si.quantity   ELSE ci.quantity   END
                                                    AS quantity,
           CASE WHEN fr.sph_item_id IS NOT NULL THEN si.unit       ELSE ci.unit       END
                                                    AS unit,
           CASE WHEN fr.sph_item_id IS NOT NULL THEN si.unit_price ELSE ci.unit_price END
                                                    AS unit_price,
           CASE WHEN fr.sph_item_id IS NOT NULL THEN si.line_total ELSE ci.line_total END
                                                    AS line_total
    FROM field_review fr
    LEFT JOIN sph_item      si ON si.id = fr.sph_item_id
    LEFT JOIN contract_item ci ON ci.id = fr.contract_item_id
    WHERE fr.sph_item_id IS NOT NULL OR fr.contract_item_id IS NOT NULL
) k;

-- Keputusan PM yang basi: nilai sistem berubah setelah PM memutuskan.
CREATE OR REPLACE VIEW field_review_stale AS
SELECT fr.document_id, fr.field_path,
       fr.reviewed_ai_value_text AS value_saat_dikonfirmasi,
       ef.ai_value_text          AS value_sekarang,
       fr.reviewed_by, fr.reviewed_at
FROM field_review fr
JOIN extracted_field ef
  ON ef.document_id = fr.document_id AND ef.field_path = fr.field_path
WHERE ef.ai_value_text IS DISTINCT FROM fr.reviewed_ai_value_text
UNION ALL
SELECT kb.document_id, kb.field_path, kb.reviewed_ai_value_text, kb.value_sekarang,
       kb.reviewed_by, kb.reviewed_at
FROM keputusan_baris kb
WHERE kb.basi;

-- Status per dokumen, dihitung per sel Hasil Ekstraksi. Keputusan yang berlaku untuk sebuah
-- sel: keputusannya sendiri, atau keputusan baris yang memuatnya. Keputusan yang basi TIDAK
-- dihitung: dokumen yang nilainya berubah setelah dikonfirmasi kembali menjadi
-- 'sedang_direview', bukan tetap 'terverifikasi_pm'.
CREATE OR REPLACE VIEW document_review_status AS
SELECT
    d.id                                            AS document_id,
    d.source_filename,
    d.doc_type,
    count(s.id)                                     AS field_count,
    count(s.id) FILTER (WHERE s.decision = 'benar' AND NOT s.basi)
                                                    AS confirmed_count,
    count(s.id) FILTER (WHERE s.decision = 'dikoreksi' AND NOT s.basi)
                                                    AS corrected_count,
    count(s.id) FILTER (WHERE s.basi)               AS stale_count,
    CASE
        WHEN count(s.id) = 0 THEN 'belum_ada_field'
        WHEN count(s.decision) = 0 THEN 'draf_sistem'
        WHEN count(s.id) FILTER (WHERE s.decision IS NOT NULL AND NOT s.basi) < count(s.id)
             THEN 'sedang_direview'
        ELSE 'terverifikasi_pm'
    END                                             AS review_status
FROM document d
LEFT JOIN (
    SELECT ef.id, ef.document_id,
           coalesce(fr.decision, kb.decision) AS decision,
           CASE WHEN fr.id IS NOT NULL
                THEN ef.ai_value_text IS DISTINCT FROM fr.reviewed_ai_value_text
                ELSE kb.basi END              AS basi
    FROM extracted_field ef
    LEFT JOIN field_review fr
      ON fr.document_id = ef.document_id AND fr.field_path = ef.field_path
    LEFT JOIN keputusan_baris kb
      ON fr.id IS NULL AND kb.document_id = ef.document_id
     AND left(ef.field_path, length(kb.field_path) + 1) = kb.field_path || '.'
) s ON s.document_id = d.id
GROUP BY d.id, d.source_filename, d.doc_type;

-- Satu-satunya sumber nilai untuk dokumen hilir (mis. penyusunan BAST): hanya field yang
-- sudah diputuskan PM dan keputusannya belum basi. Field yang ditolak atau belum diperiksa
-- TIDAK muncul -- konsumen harus menganggapnya kosong, bukan memakai nilai sistem.
CREATE OR REPLACE VIEW nilai_terverifikasi AS
SELECT fr.document_id, fr.field_path,
       CASE fr.decision WHEN 'dikoreksi' THEN fr.final_value_text
                        ELSE ef.ai_value_text END AS nilai,
       fr.decision, fr.reviewed_by, fr.reviewed_at
FROM field_review fr
JOIN extracted_field ef
  ON ef.document_id = fr.document_id AND ef.field_path = fr.field_path
WHERE fr.decision IN ('benar', 'dikoreksi')
  AND ef.ai_value_text IS NOT DISTINCT FROM fr.reviewed_ai_value_text
UNION ALL
-- Keputusan baris `benar` berlaku untuk setiap sel baris itu yang tidak punya keputusan
-- sendiri. `dikoreksi` per baris tidak dipecah ke sel: Nilai Finalnya teks bebas, dan
-- menebak sel mana yang dikoreksi sama dengan mengarang nilai.
SELECT kb.document_id, ef.field_path, ef.ai_value_text,
       kb.decision, kb.reviewed_by, kb.reviewed_at
FROM keputusan_baris kb
JOIN extracted_field ef
  ON ef.document_id = kb.document_id
 AND left(ef.field_path, length(kb.field_path) + 1) = kb.field_path || '.'
WHERE kb.decision = 'benar' AND NOT kb.basi
  AND NOT EXISTS (SELECT 1 FROM field_review sendiri
                  WHERE sendiri.document_id = ef.document_id
                    AND sendiri.field_path = ef.field_path);

-- ---------------------------------------------------------------- evidence & kesiapan BAST
-- Bukti yang boleh dilampirkan: HANYA berkas yang unitnya DAN berkasnya diterima PM
-- (berkas per lokasi tanpa unit cukup berkasnya). Dikelompokkan per baris BoQ kontrak.
CREATE OR REPLACE VIEW evidence_siap_lampiran AS
SELECT sv.mybhakti_project_ref, sv.contract_id, sv.activity_type, sv.site_name,
       eu.contract_item_id, eu.procurement_item_id, eu.component_label, eu.serial_number,
       ef.id AS evidence_file_id, ef.shot_type, ef.file_url, ef.file_sha256, ef.taken_at,
       sv.gps_lat, sv.gps_lon, ef.requirement_id
FROM evidence_file ef
JOIN site_visit sv          ON sv.id = ef.site_visit_id
LEFT JOIN evidence_unit eu  ON eu.id = ef.evidence_unit_id
WHERE ef.review_status = 'diterima'
  AND (eu.id IS NULL OR eu.review_status = 'diterima');

-- Kelengkapan foto per unit menurut Aturan Evidence yang aktif: berapa yang wajib, berapa
-- yang sudah diterima. Mesin hanya menandai; PM memutuskan di kolom Status Review.
CREATE OR REPLACE VIEW kelengkapan_unit AS
SELECT eu.id AS evidence_unit_id, sv.contract_id, sv.activity_type,
       coalesce(ci.evidence_kind, pi.evidence_kind) AS evidence_kind,
       er.shot_type, er.min_count,
       count(ef.id) FILTER (WHERE ef.review_status = 'diterima') AS diterima,
       count(ef.id) FILTER (WHERE ef.review_status = 'menunggu') AS menunggu,
       count(ef.id) FILTER (WHERE ef.review_status = 'ditolak')  AS ditolak,
       CASE
           WHEN coalesce(ci.evidence_kind, pi.evidence_kind) IS NULL THEN false
           WHEN er.shot_type IS NULL THEN coalesce(ci.evidence_kind, pi.evidence_kind) = 'jasa'
           ELSE count(ef.id) FILTER (WHERE ef.review_status = 'diterima') >= er.min_count
       END AS terpenuhi
FROM evidence_unit eu
JOIN site_visit sv            ON sv.id = eu.site_visit_id
LEFT JOIN contract_item ci    ON ci.id = eu.contract_item_id
LEFT JOIN procurement_item pi ON pi.id = eu.procurement_item_id
LEFT JOIN evidence_rule er
  ON er.active = 1 AND er.scope IN ('unit', 'periode')
 AND er.activity_type = sv.activity_type
 AND er.evidence_kind = coalesce(ci.evidence_kind, pi.evidence_kind)
LEFT JOIN evidence_file ef    ON ef.evidence_unit_id = eu.id AND ef.shot_type = er.shot_type
GROUP BY eu.id, sv.contract_id, sv.activity_type, ci.evidence_kind, pi.evidence_kind,
         er.shot_type, er.min_count;

-- Kelengkapan berkas per lokasi kunjungan menurut Aturan Evidence aktif (scope = 'lokasi').
-- Aturan dengan evidence_kind kosong berlaku untuk semua kunjungan; yang menyebut
-- evidence_kind (mis. 'jasa') berlaku bila kontrak memiliki baris BoQ berjenis itu.
CREATE OR REPLACE VIEW kelengkapan_lokasi AS
SELECT sv.id AS site_visit_id, sv.contract_id, sv.activity_type,
       er.evidence_kind, er.shot_type, er.min_count,
       count(ef.id) FILTER (WHERE ef.review_status = 'diterima') AS diterima,
       count(ef.id) FILTER (WHERE ef.review_status = 'menunggu') AS menunggu,
       count(ef.id) FILTER (WHERE ef.review_status = 'ditolak')  AS ditolak,
       count(ef.id) FILTER (WHERE ef.review_status = 'diterima') >= er.min_count AS terpenuhi
FROM site_visit sv
JOIN evidence_rule er
  ON er.active = 1 AND er.scope = 'lokasi' AND er.activity_type = sv.activity_type
 AND (er.evidence_kind IS NULL
      OR EXISTS (SELECT 1 FROM contract_item ci
                  WHERE ci.contract_id = sv.contract_id
                    AND ci.evidence_kind = er.evidence_kind))
LEFT JOIN evidence_file ef
  ON ef.site_visit_id = sv.id AND ef.evidence_unit_id IS NULL AND ef.shot_type = er.shot_type
WHERE sv.contract_id IS NOT NULL
GROUP BY sv.id, sv.contract_id, sv.activity_type, er.evidence_kind, er.shot_type, er.min_count;

-- Checklist gabungan (hlm. 15): tiap lampiran wajib kontrak + status buktinya. Lampiran
-- bisa dipenuhi berkas lapangan (laporan, BA uji terima yang difoto/diunggah) yang menunjuk
-- Syarat Kontrak itu.
CREATE OR REPLACE VIEW checklist_gabungan AS
SELECT cr.contract_id, cr.line_no, cr.doc_kind, cr.requirement_text, cr.clause_ref,
       count(ef.id) FILTER (WHERE ef.review_status = 'diterima') AS bukti_diterima,
       count(ef.id) FILTER (WHERE ef.review_status = 'menunggu') AS bukti_menunggu,
       CASE WHEN count(ef.id) FILTER (WHERE ef.review_status = 'diterima') > 0
            THEN 'terpenuhi' ELSE 'belum' END                     AS status
FROM contract_requirement cr
LEFT JOIN evidence_file ef ON ef.requirement_id = cr.id
WHERE cr.requirement_type = 'lampiran_wajib'
GROUP BY cr.contract_id, cr.line_no, cr.doc_kind, cr.requirement_text, cr.clause_ref;

-- Gerbang kesiapan BAST (kontrak pelanggan maupun mitra), satu baris per kontrak. BAST hanya
-- boleh dirender bila status = 'siap'. Tiap angka menunjuk apa yang masih menahan: field kontrak
-- yang belum diputuskan PM, baris BoQ tanpa unit evidence yang diterima, unit/lokasi yang fotonya
-- belum lengkap, lampiran wajib yang belum terpenuhi. Mesin menghitung; PM yang memicu render.
CREATE OR REPLACE VIEW kesiapan_bast AS
SELECT c.id AS contract_id, c.contract_number, c.direction, c.mybhakti_project_ref,
       drs.review_status                                   AS status_review_kontrak,
       (SELECT count(*) FROM extracted_field ef
         WHERE ef.document_id = c.document_id
           AND NOT EXISTS (SELECT 1 FROM nilai_terverifikasi nv
                            WHERE nv.document_id = ef.document_id
                              AND nv.field_path = ef.field_path))
                                                           AS field_belum_final,
       drs.stale_count                                     AS field_basi,
       (SELECT count(*) FROM contract_item ci
         WHERE ci.contract_id = c.id
           AND (ci.evidence_kind IS NULL
                OR (ci.evidence_kind = 'jasa'
                    AND NOT EXISTS (SELECT 1 FROM site_visit sv
                                    JOIN evidence_file ef ON ef.site_visit_id = sv.id
                                    WHERE sv.contract_id = c.id
                                      AND ef.evidence_unit_id IS NULL
                                      AND ef.review_status = 'diterima'))
                OR (ci.evidence_kind <> 'jasa'
                    AND NOT EXISTS (SELECT 1 FROM evidence_unit eu
                                    WHERE eu.contract_item_id = ci.id
                                      AND eu.review_status = 'diterima'))))
                                                           AS boq_tanpa_unit_diterima,
       (SELECT count(*) FROM kelengkapan_unit ku
         WHERE ku.contract_id = c.id AND NOT ku.terpenuhi)
     + (SELECT count(*) FROM kelengkapan_lokasi kl
         WHERE kl.contract_id = c.id AND NOT kl.terpenuhi)
                                                           AS unit_foto_belum_lengkap,
       (SELECT count(*) FROM checklist_gabungan cg
         WHERE cg.contract_id = c.id AND cg.status = 'belum')
                                                           AS lampiran_wajib_belum,
       CASE
         WHEN drs.review_status IS DISTINCT FROM 'terverifikasi_pm'
           OR EXISTS (SELECT 1 FROM extracted_field ef
                       WHERE ef.document_id = c.document_id
                         AND NOT EXISTS (SELECT 1 FROM nilai_terverifikasi nv
                                          WHERE nv.document_id = ef.document_id
                                            AND nv.field_path = ef.field_path))
              THEN 'kontrak_belum_diverifikasi'
         WHEN NOT EXISTS (SELECT 1 FROM contract_item ci WHERE ci.contract_id = c.id)
           OR EXISTS (SELECT 1 FROM contract_item ci
                       WHERE ci.contract_id = c.id
                         AND (ci.evidence_kind IS NULL
                              OR (ci.evidence_kind = 'jasa'
                                  AND NOT EXISTS (SELECT 1 FROM site_visit sv
                                                  JOIN evidence_file ef ON ef.site_visit_id = sv.id
                                                  WHERE sv.contract_id = c.id
                                                    AND ef.evidence_unit_id IS NULL
                                                    AND ef.review_status = 'diterima'))
                              OR (ci.evidence_kind <> 'jasa'
                                  AND NOT EXISTS (SELECT 1 FROM evidence_unit eu
                                                  WHERE eu.contract_item_id = ci.id
                                                    AND eu.review_status = 'diterima'))))
              THEN 'evidence_belum_lengkap'
         WHEN EXISTS (SELECT 1 FROM kelengkapan_unit ku
                      WHERE ku.contract_id = c.id AND NOT ku.terpenuhi)
           OR EXISTS (SELECT 1 FROM kelengkapan_lokasi kl
                      WHERE kl.contract_id = c.id AND NOT kl.terpenuhi)
              THEN 'foto_belum_lengkap'
         WHEN EXISTS (SELECT 1 FROM checklist_gabungan cg
                      WHERE cg.contract_id = c.id AND cg.status = 'belum')
              THEN 'lampiran_wajib_belum'
         ELSE 'siap'
       END AS status
FROM contract c
LEFT JOIN document_review_status drs ON drs.document_id = c.document_id;"""  # noqa: E501 (SQL apa adanya)


_VIEWS_USULAN = """-- ---------------------------------------------------------------- penyusunan BAST (usulan)
-- Rincian BAST: uraian, spesifikasi, harga DARI KONTRAK bila baris BAST menunjuk
-- contract_item. Volume diambil dari BAST lebih dulu: serah terima parsial menyerahkan
-- volume yang lebih kecil dari kontrak.
CREATE OR REPLACE VIEW bast_rincian AS
SELECT bi.bast_id, b.contract_id, bi.line_no,
       COALESCE(ci.description, bi.description) AS description,
       ci.specification,
       COALESCE(bi.quantity, ci.quantity)       AS quantity,
       COALESCE(ci.unit, bi.unit)               AS unit,
       COALESCE(ci.unit_price, bi.unit_price)   AS unit_price,
       bi.activation_date, bi.service_order_ref, bi.service_id, bi.location, bi.test_result
FROM bast_item bi
JOIN bast b                ON b.id = bi.bast_id
LEFT JOIN contract_item ci ON ci.id = bi.contract_item_id;

"""  # noqa: E501 (SQL apa adanya)


def _ordered(tables: list[Table]) -> list[Table]:
    order = insert_order()
    return sorted(tables, key=lambda t: order.index(t.name))


def generate_ddl() -> str:
    out = [
        "-- Delivery Ops Layer: skema companion (tabel yang BERLAKU)",
        f"-- Dibangkitkan dari dol_schema/model.py (versi {SCHEMA_VERSION}).",
        "-- JANGAN diedit tangan: ubah model.py lalu bangkitkan ulang.",
        "",
        _UPDATED_AT_FN,
        "",
    ]
    for t in _ordered(tables_with_status("berlaku")):
        out.append(_table_sql(t))
        out.append("")
    out.append(_VIEWS_BERLAKU)
    return "\n".join(out) + "\n"


def generate_ddl_usulan() -> str:
    usulan = tables_with_status("ditunda")
    out = [
        "-- Delivery Ops Layer: tabel USULAN (status: ditunda)",
        f"-- Dibangkitkan dari dol_schema/model.py (versi {SCHEMA_VERSION}).",
        "-- Untuk dibahas bersama RPA & Network Engineer. Jalankan SETELAH schema.sql.",
        f"-- Tabel: {', '.join(t.name for t in _ordered(usulan))}",
        "",
    ]
    for t in _ordered(usulan):
        out.append(_table_sql(t))
        out.append("")
    out.append(_VIEWS_USULAN)
    return "\n".join(out) + "\n"


__all__ = ["generate_ddl", "generate_ddl_usulan", "ALL_TABLES"]
