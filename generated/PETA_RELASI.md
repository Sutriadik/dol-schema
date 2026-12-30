# Peta relasi tabel (ERD)

Dibangkitkan dari `dol_schema/model.py` (versi `companion-2026.12.2`). JANGAN diedit tangan: ubah model lalu jalankan `python -m dol_schema --emit`.

Hanya kolom kunci yang digambar (PK, FK, UK = unik). Arti setiap kolom ada di [KAMUS_DATA.md](KAMUS_DATA.md); bentuk lengkap di `schema.dbml`. Kolom `*_ref` MyBhakti sengaja bukan foreign key, jadi tidak tampil sebagai garis.

## Tabel berlaku (21)

```mermaid
erDiagram
    contract o|--|| document : "document_id"
    contract_party }o--|| contract : "contract_id"
    contract_item }o--|| contract : "contract_id"
    contract_requirement }o--|| contract : "contract_id"
    contract_payment_term }o--|| contract : "contract_id"
    procurement_request }o--o| contract : "contract_id"
    procurement_item }o--|| procurement_request : "procurement_request_id"
    contract_procurement_allocation }o--|| contract_item : "contract_item_id"
    contract_procurement_allocation }o--|| procurement_item : "procurement_item_id"
    spph }o--|| procurement_request : "procurement_request_id"
    spph }o--o| document : "document_id"
    sph o|--|| document : "document_id"
    sph }o--o| spph : "spph_id"
    sph }o--o| sph : "supersedes_sph_id"
    sph_item }o--|| sph : "sph_id"
    sph_item }o--o| procurement_item : "procurement_item_id"
    negotiation }o--|| sph : "sph_id"
    negotiation }o--o| document : "document_id"
    consistency_finding }o--|| contract : "contract_id"
    site_visit }o--o| contract : "contract_id"
    evidence_unit }o--|| site_visit : "site_visit_id"
    evidence_unit }o--o| procurement_item : "procurement_item_id"
    evidence_unit }o--o| contract_item : "contract_item_id"
    evidence_file }o--|| site_visit : "site_visit_id"
    evidence_file }o--o| evidence_unit : "evidence_unit_id"
    evidence_file }o--o| contract_requirement : "requirement_id"
    extracted_field }o--|| document : "document_id"
    field_review }o--|| document : "document_id"
    field_review }o--o| extracted_field : "extracted_field_id"
    field_review }o--o| sph_item : "sph_item_id"
    field_review }o--o| contract_item : "contract_item_id"
    extraction_run }o--|| document : "document_id"
    document {
        int id PK
        text content_hash UK "Sidik Berkas"
    }
    contract {
        int id PK
        int document_id FK, UK "ID Dokumen"
    }
    contract_party {
        int id PK
        int contract_id FK "ID Kontrak"
    }
    contract_item {
        int id PK
        int contract_id FK "ID Kontrak"
    }
    contract_requirement {
        int id PK
        int contract_id FK "ID Kontrak"
    }
    contract_payment_term {
        int id PK
        int contract_id FK "ID Kontrak"
    }
    procurement_request {
        int id PK
        text request_number UK "Nomor Permintaan"
        int contract_id FK "ID Kontrak"
    }
    procurement_item {
        int id PK
        int procurement_request_id FK "ID Permintaan"
    }
    contract_procurement_allocation {
        int id PK
        int contract_item_id FK "ID Rincian Kontrak"
        int procurement_item_id FK "ID BoQ Permintaan"
    }
    spph {
        int id PK
        text spph_number UK "Nomor SPPH"
        int procurement_request_id FK "ID Permintaan"
        int document_id FK "ID Dokumen"
        text email_thread_id UK "ID Thread Email"
    }
    sph {
        int id PK
        int document_id FK, UK "ID Dokumen"
        int spph_id FK "ID SPPH"
        int supersedes_sph_id FK "Menggantikan SPH"
    }
    sph_item {
        int id PK
        int sph_id FK "ID SPH"
        int procurement_item_id FK "ID BoQ Permintaan"
    }
    negotiation {
        int id PK
        int sph_id FK "ID SPH"
        int document_id FK "ID Dokumen"
        text ba_nego_number UK "Nomor BA Nego"
    }
    consistency_finding {
        int id PK
        int contract_id FK "ID Kontrak"
    }
    site_visit {
        int id PK
        text odk_instance_id UK "ID Kiriman ODK"
        int contract_id FK "ID Kontrak"
    }
    evidence_unit {
        int id PK
        int site_visit_id FK "ID Kunjungan"
        text odk_row_id UK "ID Baris ODK"
        int procurement_item_id FK "ID BoQ Permintaan"
        int contract_item_id FK "ID Rincian Kontrak"
    }
    evidence_file {
        int id PK
        int site_visit_id FK "ID Kunjungan"
        int evidence_unit_id FK "ID Unit Evidence"
        int requirement_id FK "ID Syarat Kontrak"
    }
    evidence_rule {
        int id PK
    }
    extracted_field {
        int id PK
        int document_id FK "ID Dokumen"
    }
    field_review {
        int id PK
        int document_id FK "ID Dokumen"
        int extracted_field_id FK "ID Hasil Ekstraksi"
        int sph_item_id FK "ID Rincian SPH"
        int contract_item_id FK "ID Rincian Kontrak"
    }
    extraction_run {
        int id PK
        int document_id FK "ID Dokumen"
    }
```

| Tabel | Nama | Pemilik | Ditulis oleh |
|---|---|---|---|
| `document` | Dokumen | AI Engineer | mesin |
| `contract` | Kontrak | AI Engineer | mesin |
| `contract_party` | Pihak Kontrak | AI Engineer | mesin |
| `contract_item` | Rincian Kontrak | AI Engineer | mesin |
| `contract_requirement` | Syarat Kontrak | AI Engineer | mesin |
| `contract_payment_term` | Ketentuan Pembayaran | AI Engineer | mesin |
| `procurement_request` | Permintaan Pengadaan | RPA Engineer | mesin |
| `procurement_item` | BoQ Permintaan | RPA Engineer | mesin |
| `contract_procurement_allocation` | Alokasi Kontrak Permintaan | PM | manusia |
| `spph` | SPPH | RPA Engineer | mesin |
| `sph` | SPH Vendor | AI Engineer | mesin |
| `sph_item` | Rincian SPH | AI Engineer | mesin |
| `negotiation` | Negosiasi | RPA Engineer | mesin |
| `consistency_finding` | Temuan Konsistensi | AI Engineer | mesin |
| `site_visit` | Kunjungan Lapangan | Network Engineer | mesin |
| `evidence_unit` | Unit Evidence | Network Engineer | mesin |
| `evidence_file` | Berkas Evidence | Network Engineer | mesin |
| `evidence_rule` | Aturan Evidence | Network Engineer | manusia |
| `extracted_field` | Hasil Ekstraksi | AI Engineer | mesin |
| `field_review` | Keputusan PM | PM | manusia |
| `extraction_run` | Riwayat Pemrosesan | AI Engineer | mesin, hanya PostgreSQL |

## Tabel usulan, ditunda (5)

Belum disepakati di workshop skema dan belum dibuat di NocoDB. Garis ke tabel berlaku menunjukkan rujukan yang akan dipakai bila usulan ini disetujui.

```mermaid
erDiagram
    bast o|--|| document : "document_id"
    bast }o--o| contract : "contract_id"
    bast_party }o--|| bast : "bast_id"
    bast_item }o--|| bast : "bast_id"
    bast_item }o--o| contract_item : "contract_item_id"
    bast_condition }o--|| bast : "bast_id"
    bast_draft }o--|| contract : "contract_id"
    bast_draft }o--o| bast : "generated_bast_id"
    bast {
        int id PK
        int document_id FK, UK "ID Dokumen"
        int contract_id FK "ID Kontrak"
    }
    bast_party {
        int id PK
        int bast_id FK "ID BAST"
    }
    bast_item {
        int id PK
        int bast_id FK "ID BAST"
        int contract_item_id FK "ID Rincian Kontrak"
    }
    bast_condition {
        int id PK
        int bast_id FK "ID BAST"
    }
    bast_draft {
        int id PK
        int contract_id FK "ID Kontrak"
        int generated_bast_id FK "ID BAST Tercetak"
    }
```

| Tabel | Nama | Pemilik | Ditulis oleh |
|---|---|---|---|
| `bast` | BAST | AI Engineer | mesin |
| `bast_party` | Pihak BAST | AI Engineer | mesin |
| `bast_item` | Rincian BAST | AI Engineer | mesin |
| `bast_condition` | Kondisi BAST | AI Engineer | mesin |
| `bast_draft` | Draf BAST | RPA Engineer | mesin |
