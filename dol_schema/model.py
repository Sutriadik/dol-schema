"""
dol-schema: definisi model data companion Delivery Ops Layer (SATU sumber kebenaran).

Semua yang lain dibangkitkan dari file ini: DDL PostgreSQL, schema.json untuk n8n & compiler
BAST, spesifikasi kolom NocoDB, diagram DBML, dan kamus data. Nama kolom hanya ditulis di sini.

Dua lapis nama, sengaja dipisah:

- **Nama teknis** (`name`, bahasa Inggris, snake_case) dipakai kode, SQL, dan n8n. Tidak
  pernah diubah demi tampilan, karena mengubahnya memutus setiap konsumen.
- **Label** (`label`, bahasa Indonesia) adalah yang dilihat orang kantor: judul kolom di
  NocoDB, kamus data, diagram. Pilihan nilai (enum) yang tampil di sel NocoDB juga bahasa
  Indonesia, karena NocoDB menyimpan dan menampilkan nilai yang sama.

Status tabel:

- **berlaku**: disepakati & dipakai sekarang; dibuat di NocoDB.
- **ditunda**: usulan yang menunggu kesepakatan tim (tabel BAST bersama RPA: nomor, render,
  checker). Tetap didefinisikan di sini supaya bisa dibahas, tapi TIDAK dibuat di NocoDB dan
  DDL-nya terpisah (`generated/schema_usulan.sql`). Tabel pengadaan (RPA) dan evidence
  (Network) berlaku sejak 2026.11.1 dari usulan WORKSHOP_SKEMA bagian 2-3 dan 5, supaya
  base NocoDB bisa disiapkan tanpa menunggu; tim pemilik boleh mengubahnya lewat PR.

Prinsip yang ditegakkan struktur, bukan kedisiplinan:

- **Satu penulis per kolom.** Kolom milik manusia ditandai `written_by="human"` (per kolom)
  atau seluruh tabel (`Table.written_by`). Validator menolak payload mesin yang mengisinya.
- **Mentah vs terparse.** Nilai apa adanya di dokumen di kolom `*_text`; hasil parse di kolom
  tanpa akhiran dan boleh NULL. Kolom yang bisa tidak terbaca dari dokumen boleh NULL, supaya
  pengirim tidak terdorong mengarang nilai pengisi.
- **Batas kepemilikan data (hlm. 7).** Klien, vendor, proyek, PO milik MyBhakti: di sini hanya
  kolom rujukan `mybhakti_*_ref` yang diisi n8n, dan sengaja BUKAN foreign key.
"""

from __future__ import annotations

from dataclasses import dataclass

SCHEMA_VERSION = "companion-2026.12.2"

# Pemilik tabel menurut briefing hlm. 12-15. Yang merancang & memelihara isi tabelnya.
OWNERS = {
    "ai": "AI Engineer",
    "network": "Network Engineer",
    "rpa": "RPA Engineer",
    "pm": "PM",
}
DOMAINS = ("dokumen", "kontrak", "pengadaan", "sph", "bast", "evidence", "verifikasi", "audit")
STATUSES = ("berlaku", "ditunda")


@dataclass(frozen=True)
class Column:
    name: str
    type: str  # text | int | numeric | coord | date | timestamptz | char3
    label: str = ""  # judul berbahasa Indonesia (NocoDB, kamus, diagram)
    null: bool = True
    unique: bool = False  # UNIQUE satu kolom
    fk: str | None = None  # "tabel.kolom"
    fk_on_delete: str = "CASCADE"  # RESTRICT untuk baris yang dirujuk keputusan manusia
    enum: tuple | None = None  # nilai yang diizinkan -> CHECK di DB, SingleSelect di NocoDB
    check: str | None = None  # ekspresi CHECK tambahan
    default: str | None = None  # nilai bawaan (literal SQL), mis. "'IDR'"
    written_by: str | None = None  # "human" = hanya PM; None = ikut tabel
    note: str = ""


@dataclass(frozen=True)
class Table:
    name: str
    columns: list[Column]
    domain: str
    owner: str
    label: str = ""  # nama tabel berbahasa Indonesia
    unique_together: tuple = ()  # ((kolom, kolom), ...)
    note: str = ""
    written_by: str = "machine"  # machine | human
    nocodb: bool = True  # False = hanya PostgreSQL, tidak pernah dikirim ke NocoDB
    status: str = "berlaku"  # berlaku | ditunda
    display: str | None = None  # kolom yang dipakai NocoDB sebagai judul baris

    def column(self, name: str) -> Column | None:
        return next((c for c in self.columns if c.name == name), None)

    def human_columns(self) -> list[str]:
        """Kolom yang hanya boleh ditulis manusia (seluruh kolom bila tabelnya milik manusia)."""
        if self.written_by == "human":
            return [c.name for c in self.columns if c.name not in AUDIT_COLUMNS]
        return [c.name for c in self.columns if c.written_by == "human"]

    @property
    def in_nocodb(self) -> bool:
        """Dibuat & diisi di NocoDB: hanya tabel yang berlaku dan bukan khusus PostgreSQL."""
        return self.nocodb and self.status == "berlaku"


# Kolom audit yang dimiliki semua tabel. Waktu selalu UTC.
AUDIT_COLUMNS = ("created_at", "updated_at")
_AUDIT = [
    Column("created_at", "timestamptz", "Dibuat", null=False, note="UTC"),
    Column("updated_at", "timestamptz", "Diperbarui", null=False, note="UTC, diperbarui trigger"),
]

# pilihan nilai
# Yang tampil di NocoDB: bahasa Indonesia, huruf kecil, garis bawah sebagai spasi.
# spph & ba_nego: dokumen yang dibuat BUT sendiri (RPA), didaftarkan agar punya sidik berkas.
DOC_TYPES = ("kontrak", "sph", "bast", "spph", "ba_nego")
CONTRACT_TYPES = ("nota_pesanan", "surat_pesanan", "spk", "kontrak_kerja_sama", "pks", "lainnya")
CONTRACT_DIRECTIONS = ("dari_pelanggan", "ke_vendor")
CONTRACT_PARTY_ROLES = ("pemberi_kerja", "pelaksana")
REQUIREMENT_TYPES = ("lampiran_wajib", "syarat_serah_terima", "boleh_parsial")
REQUIREMENT_DOC_KINDS = (
    "baut",
    "bard",
    "bapp",
    "bapb",
    "bast_vendor",
    "surat_jalan",
    "sertifikat_garansi",
    "jaminan_pelaksanaan",
    "laporan_pekerjaan",
    "pemberitahuan_serah_terima",
    "lainnya",
)
# Istilah kontrak layanan Telkom, dipakai apa adanya karena itu yang dikenal PM.
# otc = One Time Charge (sekali bayar), mrc = Monthly Recurring Charge (per bulan).
CHARGE_TYPES = ("otc", "mrc", "otc_dan_mrc")
_CHARGE_TYPE_NOTE = (
    "dari judul kolom tabel tempat harganya tertulis, bukan tebakan. mrc = Harga Satuan "
    "adalah harga PER BULAN, jadi Jumlah Harga biasanya harga x volume x periode. Kosong "
    "bila tabel tidak menyebut OTC/MRC atau judulnya tidak jelas"
)
# Status bukti dari sistem. Sengaja TIDAK memakai kata "terverifikasi": yang diperiksa sistem
# hanya apakah nilainya ada di dokumen, bukan apakah nilainya benar (briefing hlm. 20).
SYSTEM_STATUSES = (
    "bukti_kuat",
    "bukti_cukup",
    "perlu_dicek",
    "tidak_ada_di_dokumen",
    "bertentangan",
    "kosong",
)
REVIEW_DECISIONS = ("benar", "dikoreksi", "ditolak")
# Nilai mutu konversi dari mesin pembaca (Docling: poor/fair/good/excellent). Yang disimpan
# nilai hurufnya, bukan angkanya: Docling menyatakan angka skornya hanya informatif dan cara
# hitungnya bisa berubah antar-versi.
PARSE_QUALITIES = ("buruk", "cukup", "baik", "sangat_baik")

# Pilihan nilai tabel yang DITUNDA belum diterjemahkan: diputuskan bersama saat disepakati.
BAST_DIRECTIONS = ("customer", "vendor", "unknown")
BAST_DRAFT_STATUSES = ("draft", "pending_review", "approved", "generated", "rejected")
PARTY_ROLES = ("handover", "receiver")
BASIS_DOC_TYPES = ("contract", "pks", "spk", "order_note", "purchase_order", "other")
VAT_MODES = ("included", "excluded", "unstated")
CONDITION_TYPES = (
    "progress_percent",
    "service_active_since",
    "acceptance_test_ref",
    "delivery_reconciliation_ref",
    "supporting_document",
    "amount_in_words",
)

# Pengadaan (rantai hulu, milik RPA; briefing hlm. 3 & 7). Barang yang DIBELI (procurement
# item) dipisah dari barang yang DIJUAL (contract item): satu baris kontrak bisa butuh beberapa
# barang beli, dan pengadaan bisa berjalan SEBELUM kontrak terbit (tender / indicative offer).
SOURCING_STAGES = ("pra_kontrak", "pasca_kontrak")
PROCUREMENT_STATUSES = (
    "draf",
    "spph_terkirim",
    "penawaran_masuk",
    "negosiasi",
    "po_terbit",
    "batal",
)
SPPH_STATUSES = ("draf", "terkirim", "dibalas", "tidak_dibalas", "ditutup")
# Arah SPH: 2 dari 3 SPH di golden set adalah SPH terbitan BUT ke pelanggan. Tanpa pembeda, SPH
# BUT sendiri ikut masuk tabel banding harga vendor (workshop 5a).
SPH_DIRECTIONS = ("masuk_dari_vendor", "keluar_ke_pelanggan")
NEGOTIATION_STATUSES = ("berjalan", "disepakati", "gagal")
# Jenis bukti per baris BoQ: menentukan aturan foto (Aturan Evidence). Diputuskan PM bersama
# Network, bukan dibaca parser (workshop 1.5).
EVIDENCE_KINDS = ("perangkat_ber_sn", "material", "lisensi", "jasa", "layanan_berkala")

# Evidence lapangan (milik Network Engineer; hlm. 15). Satu kunjungan = satu kiriman ODK;
# satu unit = satu perangkat/roll/lisensi/periode; satu berkas = satu foto atau dokumen.
# Aturan fotonya DATA (tabel Aturan Evidence), bukan struktur tabel: jumlah dan jenis foto
# berbeda per jenis barang dan kegiatan (temuan 14 BAST nyata, WORKSHOP_SKEMA bagian 2).
ACTIVITY_TYPES = ("pengadaan", "instalasi", "pemeliharaan")
SHOT_TYPES = (
    "label_kardus",
    "label_sn",
    "kelengkapan",
    "terpasang",
    "proses_pasang",
    "hasil_uji",
    "lokasi_luas",
    "bersama_pic",
    "screenshot",
    "laporan",
    "dokumen",
)
RULE_SCOPES = ("unit", "lokasi", "periode")
EVIDENCE_REVIEW_STATUSES = ("menunggu", "diterima", "ditolak")


# 1. DOKUMEN
DOCUMENT = Table(
    "document",
    [
        Column(
            "content_hash",
            "text",
            "Sidik Berkas",
            null=False,
            unique=True,
            note="sha256 isi berkas -- kunci anti-dobel; berkas yang sama diproses ulang "
            "memperbarui baris yang sama",
        ),
        Column("doc_type", "text", "Jenis Dokumen", null=False, enum=DOC_TYPES),
        Column("source_filename", "text", "Nama Berkas", null=False),
        Column("page_count", "int", "Jumlah Halaman", check="page_count > 0"),
        Column(
            "markdown",
            "text",
            "Isi Dokumen",
            note="teks hasil pembacaan sistem, agar PM bisa membaca tanpa membuka PDF. "
            "Bagian yang rusak OCR bisa sudah dipoles mesin: PDF asli tetap acuan",
        ),
        Column(
            "validation_notes",
            "text",
            "Catatan Validasi",
            note="peringatan tingkat dokumen, mis. salinan ganda atau jumlah item tidak "
            "sama dengan total",
        ),
        Column(
            "parse_quality",
            "text",
            "Mutu Pembacaan",
            enum=PARSE_QUALITIES,
            note="nilai mutu rata-rata dari mesin pembaca atas layout, OCR, dan teks. Ikut "
            "menilai layout: PDF digital yang teksnya utuh pun bisa bernilai cukup, jadi ini "
            "petunjuk, bukan ukuran salah baca. Kosong bila mesin tidak melaporkannya",
        ),
        *_AUDIT,
    ],
    domain="dokumen",
    owner="ai",
    label="Dokumen",
    display="source_filename",
    note="Setiap berkas yang masuk, apa pun jenisnya.",
)

# 2. KONTRAK
CONTRACT = Table(
    "contract",
    [
        Column(
            "document_id",
            "int",
            "ID Dokumen",
            null=False,
            unique=True,
            fk="document.id",
            note="satu kontrak = satu dokumen",
        ),
        Column(
            "mybhakti_project_ref",
            "text",
            "Rujukan Proyek MyBhakti",
            note="proyek/deal di MyBhakti, diisi n8n -- pengikat semua dokumen satu proyek; "
            "sengaja bukan relasi (hlm. 7)",
        ),
        Column(
            "direction",
            "text",
            "Arah",
            enum=CONTRACT_DIRECTIONS,
            note="dari_pelanggan = kontrak/SPK dari klien ke BUT (BUT pelaksana); "
            "ke_vendor = PKS/SPK dari BUT ke vendor/mitra (BUT pemberi kerja)",
        ),
        Column(
            "contract_type",
            "text",
            "Jenis Kontrak",
            enum=CONTRACT_TYPES,
            note="bentuk dokumen dasar",
        ),
        Column("contract_number", "text", "Nomor Kontrak", note="nomor resmi kontrak / SPK / PKS"),
        Column(
            "contract_number_internal",
            "text",
            "Nomor Registrasi Internal",
            note="nomor registrasi internal BUT",
        ),
        Column("work_title", "text", "Nama Pekerjaan", note="judul pengadaan / lingkup pekerjaan"),
        Column(
            "location_text",
            "text",
            "Lokasi",
            note="kota/lokasi seperti tertulis di kontrak (tempat dibuat atau pelaksanaan)",
        ),
        Column(
            "work_location_text",
            "text",
            "Lokasi Pelaksanaan",
            note="lokasi instalasi/pelaksanaan pekerjaan di lapangan (acuan ODK); "
            "terpisah dari kota penandatanganan",
        ),
        Column(
            "contract_date_text", "text", "Tanggal Kontrak Tertulis", note="apa adanya di dokumen"
        ),
        Column("contract_date", "date", "Tanggal Kontrak", note="hasil baca; kosong bila ragu"),
        Column("start_date_text", "text", "Tanggal Mulai Tertulis"),
        Column("start_date", "date", "Tanggal Mulai"),
        Column("end_date_text", "text", "Tanggal Selesai Tertulis"),
        Column("end_date", "date", "Tanggal Selesai"),
        Column(
            "delivery_deadline_text",
            "text",
            "Batas Delivery Tertulis",
            note="tenggat penyerahan/delivery pekerjaan apa adanya di kontrak",
        ),
        Column(
            "delivery_deadline",
            "date",
            "Batas Delivery",
            note="hasil baca tanggal batas delivery; terpisah dari Tanggal Selesai "
            "masa layanan/MRC",
        ),
        Column("duration_text", "text", "Jangka Waktu", note="mis. '30 hari kalender'"),
        Column(
            "contract_value",
            "numeric",
            "Nilai Kontrak",
            check="contract_value >= 0",
            note="total termasuk PPN bila dokumen menyebutnya begitu",
        ),
        Column("subtotal_value", "numeric", "Subtotal", check="subtotal_value >= 0"),
        Column("vat_value", "numeric", "Nilai PPN", check="vat_value >= 0"),
        Column("vat_percentage", "text", "Persentase PPN", note="apa adanya di dokumen"),
        Column("currency", "char3", "Mata Uang", null=False, default="'IDR'"),
        Column("payment_mechanism", "text", "Cara Pembayaran"),
        Column("penalty_terms", "text", "Ketentuan Denda"),
        Column(
            "bast_terms",
            "text",
            "Syarat Lampiran BAST",
            note="ringkasan; rincian per syarat ada di tabel Syarat Kontrak",
        ),
        Column("bank_name", "text", "Nama Bank"),
        Column("bank_account_number", "text", "Nomor Rekening"),
        Column("bank_account_name", "text", "Nama Pemilik Rekening"),
        *_AUDIT,
    ],
    domain="kontrak",
    owner="ai",
    label="Kontrak",
    display="contract_number",
    note="Kontrak, SPK, atau PKS dua arah: dari pelanggan ke BUT maupun dari BUT ke vendor/mitra "
    "-- dibaca sekali, dipakai sepanjang proyek (hlm. 11).",
)

CONTRACT_PARTY = Table(
    "contract_party",
    [
        Column("contract_id", "int", "ID Kontrak", null=False, fk="contract.id"),
        Column(
            "role",
            "text",
            "Peran",
            null=False,
            enum=CONTRACT_PARTY_ROLES,
            note="pemberi_kerja = pihak yang memberi pekerjaan/membayar; pelaksana = pihak "
            "yang melaksanakan pekerjaan. Ditentukan dari bukti rekening/penunjukan dan "
            "identitas pihak, bukan sekadar sebutan 'Pihak Pertama/Kedua'",
        ),
        Column(
            "party_label_text",
            "text",
            "Sebutan di Dokumen",
            note="mis. 'PIHAK PERTAMA' -- sebutan ini bisa terbalik antar-format kontrak, "
            "karena itu disimpan terpisah dari peran",
        ),
        Column("org_name_text", "text", "Nama Instansi", null=False),
        Column("signer_name", "text", "Nama Penandatangan", note="kosong bila tidak terbaca"),
        Column("signer_title", "text", "Jabatan Penandatangan"),
        Column("org_address_text", "text", "Alamat"),
        Column("mybhakti_party_ref", "text", "Rujukan Pihak MyBhakti", note="diisi n8n"),
        *_AUDIT,
    ],
    domain="kontrak",
    owner="ai",
    label="Pihak Kontrak",
    display="org_name_text",
    unique_together=(("contract_id", "role"),),
    note="Pihak penandatangan kontrak seperti tertulis saat diteken -- bukan data master. "
    "Satu orang bisa muncul di banyak baris karena menandatangani banyak dokumen.",
)

CONTRACT_ITEM = Table(
    "contract_item",
    [
        Column("contract_id", "int", "ID Kontrak", null=False, fk="contract.id"),
        Column(
            "line_no",
            "int",
            "No Urut",
            null=False,
            check="line_no > 0",
            note="urutan baca di dokumen",
        ),
        Column("category", "text", "Kelompok"),
        Column("description", "text", "Uraian", null=False),
        Column("specification", "text", "Spesifikasi"),
        Column("quantity", "numeric", "Volume", check="quantity >= 0"),
        Column("unit", "text", "Satuan"),
        Column("period", "text", "Periode"),
        Column(
            "unit_price",
            "numeric",
            "Harga Satuan",
            check="unit_price >= 0",
            note="selalu dikonfirmasi PM (hlm. 20)",
        ),
        Column("line_total", "numeric", "Jumlah Harga", check="line_total >= 0"),
        Column("charge_type", "text", "Jenis Biaya", enum=CHARGE_TYPES, note=_CHARGE_TYPE_NOTE),
        Column("remarks", "text", "Keterangan"),
        Column(
            "evidence_kind",
            "text",
            "Jenis Bukti",
            enum=EVIDENCE_KINDS,
            written_by="human",
            note="diputuskan PM bersama Network: menentukan foto apa yang wajib (Aturan "
            "Evidence). Parser tidak mengisinya",
        ),
        *_AUDIT,
    ],
    domain="kontrak",
    owner="ai",
    label="Rincian Kontrak",
    display="description",
    unique_together=(("contract_id", "line_no"),),
    note="BoQ kontrak/PKS: kewajiban ke pelanggan (arah dari_pelanggan) atau lingkup pekerjaan "
    "vendor/mitra (arah ke_vendor). Sumber tunggal rincian pekerjaan untuk BAST.",
)

CONTRACT_REQUIREMENT = Table(
    "contract_requirement",
    [
        Column("contract_id", "int", "ID Kontrak", null=False, fk="contract.id"),
        Column("line_no", "int", "No Urut", null=False, check="line_no > 0"),
        Column(
            "requirement_type",
            "text",
            "Jenis Syarat",
            null=False,
            enum=REQUIREMENT_TYPES,
            note="lampiran wajib / syarat serah terima / boleh parsial",
        ),
        Column(
            "doc_kind",
            "text",
            "Jenis Dokumen",
            enum=REQUIREMENT_DOC_KINDS,
            note="kategori baku untuk baris lampiran_wajib; kosong untuk syarat non-dokumen "
            "seperti boleh_parsial",
        ),
        Column(
            "requirement_text",
            "text",
            "Isi Syarat",
            null=False,
            note="mis. 'Berita Acara Uji Terima'",
        ),
        Column("clause_ref", "text", "Pasal Rujukan", note="mis. 'Pasal 9 ayat 2'"),
        Column("evidence_page", "int", "Halaman", note="halaman tempat syarat ini ditemukan"),
        Column(
            "evidence_quote",
            "text",
            "Kutipan Dokumen",
            note="kutipan pendek agar PM tidak perlu membaca ulang kontrak (hlm. 11)",
        ),
        *_AUDIT,
    ],
    domain="kontrak",
    owner="ai",
    label="Syarat Kontrak",
    display="requirement_text",
    unique_together=(("contract_id", "line_no"),),
    note="Aturan dari kontrak, bukan angka: lampiran wajib, syarat serah terima, boleh parsial "
    "(hlm. 11). Baris lampiran wajib adalah separuh checklist gabungan BAST.",
)

CONTRACT_PAYMENT_TERM = Table(
    "contract_payment_term",
    [
        Column("contract_id", "int", "ID Kontrak", null=False, fk="contract.id"),
        Column(
            "line_no",
            "int",
            "No Urut",
            null=False,
            check="line_no > 0",
            note="urutan di daftar Ketentuan Pembayaran dokumen",
        ),
        Column("term_text", "text", "Isi Ketentuan", null=False, note="kalimat apa adanya"),
        Column(
            "term_label_text",
            "text",
            "Termin",
            note="sebutan termin seperti tertulis ('Termin I', 'Uang Muka', 'Pelunasan'); "
            "kosong bila baris ini bukan satu termin tertentu",
        ),
        Column(
            "amount",
            "numeric",
            "Nilai Termin",
            check="amount >= 0",
            note="hanya bila baris menyebut satu termin dengan tepat satu nominal Rp. Tidak "
            "pernah dihitung dari persentase atau dibagi dari total",
        ),
        Column("percentage_text", "text", "Persentase", note="apa adanya, mis. '30%'"),
        Column("evidence_page", "int", "Halaman", note="halaman tempat ketentuan ini ditemukan"),
        Column("evidence_quote", "text", "Kutipan Dokumen"),
        *_AUDIT,
    ],
    domain="kontrak",
    owner="ai",
    label="Ketentuan Pembayaran",
    display="term_text",
    unique_together=(("contract_id", "line_no"),),
    note="Termin dan syarat pembayaran kontrak. BAST sering per termin (WORKSHOP_SKEMA: "
    "kontrak -> BAST 1:N), jadi termin perlu ada sebelum skema BAST disepakati. Baris tanpa "
    "Termin adalah syarat pembayaran umum (lampiran tagihan, rekening, back to back).",
)

# 3. SPH VENDOR
SPH = Table(
    "sph",
    [
        Column("document_id", "int", "ID Dokumen", null=False, unique=True, fk="document.id"),
        Column("mybhakti_project_ref", "text", "Rujukan Proyek MyBhakti", note="diisi n8n"),
        Column("mybhakti_vendor_ref", "text", "Rujukan Vendor MyBhakti", note="diisi n8n"),
        Column(
            "spph_id",
            "int",
            "ID SPPH",
            fk="spph.id",
            fk_on_delete="RESTRICT",
            note="diisi n8n dari thread email balasan; kosong bila SPH datang tanpa SPPH",
        ),
        Column(
            "spph_number_ref_text",
            "text",
            "Nomor SPPH Dirujuk",
            note="dibaca parser dari kalimat 'Merujuk Surat Permintaan ... Nomor ...'. Bila "
            "berbeda dari SPPH yang ditautkan n8n -> tanda untuk PM",
        ),
        Column(
            "direction",
            "text",
            "Arah",
            enum=SPH_DIRECTIONS,
            note="masuk_dari_vendor = penawaran ke BUT (bahan banding harga); "
            "keluar_ke_pelanggan = SPH terbitan BUT sendiri. Parser menandai bila penerbitnya "
            "BUT; n8n menimpa bila tahu lebih pasti",
        ),
        Column(
            "revision_no",
            "int",
            "Revisi Ke",
            null=False,
            default="1",
            check="revision_no > 0",
            note="1 = penawaran pertama; naik tiap vendor mengirim revisi (setelah negosiasi)",
        ),
        Column(
            "supersedes_sph_id",
            "int",
            "Menggantikan SPH",
            fk="sph.id",
            fk_on_delete="RESTRICT",
            note="SPH revisi menunjuk penawaran sebelumnya; diisi n8n",
        ),
        Column("sph_number", "text", "Nomor SPH"),
        Column("sph_date_text", "text", "Tanggal SPH Tertulis"),
        Column("sph_date", "date", "Tanggal SPH"),
        Column("project_name", "text", "Perihal", note="perihal / nama pekerjaan yang ditawarkan"),
        Column("client_name", "text", "Ditujukan Kepada", note="instansi yang dituju surat"),
        Column("vendor_name", "text", "Nama Vendor", note="penerbit SPH seperti tertulis"),
        Column("vendor_address_text", "text", "Alamat Vendor", note="dari kop surat, apa adanya"),
        Column("vendor_contact_text", "text", "Kontak Vendor", note="telepon/email dari kop surat"),
        Column("subtotal_value", "numeric", "Subtotal", check="subtotal_value >= 0"),
        Column("vat_percentage", "text", "Persentase PPN", note="apa adanya di dokumen"),
        Column("vat_value", "numeric", "Nilai PPN", check="vat_value >= 0"),
        Column(
            "total_price",
            "numeric",
            "Total Penawaran",
            check="total_price >= 0",
            note="grand total",
        ),
        Column("validity_text", "text", "Masa Berlaku", note="masa berlaku penawaran"),
        Column("payment_mechanism", "text", "Cara Pembayaran"),
        Column("currency", "char3", "Mata Uang", null=False, default="'IDR'"),
        *_AUDIT,
    ],
    domain="sph",
    owner="ai",
    label="SPH Vendor",
    display="sph_number",
    note="Surat penawaran harga (rantai hulu). Satu baris per dokumen; revisi vendor adalah "
    "baris baru yang menunjuk pendahulunya.",
)

SPH_ITEM = Table(
    "sph_item",
    [
        Column("sph_id", "int", "ID SPH", null=False, fk="sph.id"),
        Column(
            "line_no",
            "int",
            "No Urut",
            null=False,
            check="line_no > 0",
            note="urutan baca, bukan kolom 'No' di dokumen",
        ),
        Column("category", "text", "Kelompok"),
        Column("description", "text", "Uraian", null=False),
        Column("specification", "text", "Spesifikasi"),
        Column("brand", "text", "Merek"),
        Column("part_number", "text", "Nomor Part"),
        Column("quantity", "numeric", "Volume", check="quantity >= 0"),
        Column("unit", "text", "Satuan"),
        Column("period", "text", "Periode"),
        Column(
            "unit_price",
            "numeric",
            "Harga Satuan",
            check="unit_price >= 0",
            note="selalu dikonfirmasi PM (hlm. 20)",
        ),
        Column("line_total", "numeric", "Jumlah Harga", check="line_total >= 0"),
        Column("charge_type", "text", "Jenis Biaya", enum=CHARGE_TYPES, note=_CHARGE_TYPE_NOTE),
        Column("remarks", "text", "Keterangan"),
        Column(
            "procurement_item_id",
            "int",
            "ID BoQ Permintaan",
            fk="procurement_item.id",
            fk_on_delete="RESTRICT",
            written_by="human",
            note="barang permintaan yang ditawar baris ini; dasar tabel banding harga antar-"
            "vendor. Dicocokkan PM (nama item vendor jarang sama dengan nama permintaan); "
            "proses ulang parser tidak menyentuhnya",
        ),
        # Saran mesin untuk kolom di atas (Bulan 5, price matching). Bukan keputusan: PM tetap
        # memilih tautan resmi. Sengaja BUKAN foreign key: NocoDB hanya membuat satu relasi
        # Link per pasangan tabel, jadi FK kedua ke procurement_item akan dilewati setup.
        Column(
            "suggested_procurement_item_id",
            "int",
            "ID Saran BoQ Permintaan",
            note="Id BoQ Permintaan yang disarankan endpoint saran-tautan dol-parser; kosong "
            "bila tidak ada kandidat yang cukup mirip",
        ),
        Column(
            "suggestion_label",
            "text",
            "Saran BoQ Permintaan",
            note="'No <urut> · <nama barang>' supaya PM bisa membaca saran tanpa membuka "
            "tabel lain",
        ),
        Column(
            "suggestion_score",
            "numeric",
            "Skor Saran",
            check="suggestion_score >= 0 AND suggestion_score <= 1",
            note="0-1; kemiripan, bukan peluang benar",
        ),
        Column(
            "suggestion_reason",
            "text",
            "Alasan Saran",
            note="sinyal yang cocok, mis. 'part number sama; uraian 82% mirip'",
        ),
        *_AUDIT,
    ],
    domain="sph",
    owner="ai",
    label="Rincian SPH",
    display="description",
    unique_together=(("sph_id", "line_no"),),
    note="Baris penawaran vendor. Banding harga = Rincian SPH dari beberapa vendor yang "
    "menunjuk BoQ Permintaan yang sama.",
)

# 3b. PENGADAAN (milik RPA): permintaan -> SPPH ke vendor -> SPH -> negosiasi -> PO (MyBhakti)
PROCUREMENT_REQUEST = Table(
    "procurement_request",
    [
        Column(
            "request_number",
            "text",
            "Nomor Permintaan",
            null=False,
            unique=True,
            note="dari numbering service (dol-numbering); kunci anti-dobel",
        ),
        Column(
            "mybhakti_project_ref",
            "text",
            "Rujukan Proyek MyBhakti",
            null=False,
            note="poros konteks: pengadaan bisa ada sebelum kontrak terbit",
        ),
        Column(
            "contract_id",
            "int",
            "ID Kontrak",
            fk="contract.id",
            fk_on_delete="RESTRICT",
            note="kosong pada tahap pra-kontrak; diisi n8n/PM setelah kontrak terbit",
        ),
        Column("title", "text", "Judul Permintaan", null=False),
        Column("sourcing_stage", "text", "Tahap", null=False, enum=SOURCING_STAGES),
        Column(
            "status",
            "text",
            "Status",
            null=False,
            enum=PROCUREMENT_STATUSES,
            default="'draf'",
            note="digerakkan n8n; satu-satunya pengubah status",
        ),
        Column("requested_by", "text", "Diminta Oleh"),
        Column(
            "mybhakti_po_ref", "text", "Rujukan PO MyBhakti", note="diisi n8n setelah PO terbit"
        ),
        *_AUDIT,
    ],
    domain="pengadaan",
    owner="rpa",
    label="Permintaan Pengadaan",
    display="request_number",
    note="Satu paket kebutuhan barang/jasa yang dimintakan penawaran ke vendor. Lahir dari "
    "BoQ kontrak (pasca kontrak) atau dari estimasi tender (pra kontrak).",
)

PROCUREMENT_ITEM = Table(
    "procurement_item",
    [
        Column(
            "procurement_request_id",
            "int",
            "ID Permintaan",
            null=False,
            fk="procurement_request.id",
        ),
        Column("line_no", "int", "No Urut", null=False, check="line_no > 0"),
        Column("item_name", "text", "Nama Barang atau Jasa", null=False),
        Column("specification", "text", "Spesifikasi"),
        Column("quantity", "numeric", "Volume", check="quantity >= 0"),
        Column("unit", "text", "Satuan"),
        Column(
            "budget_unit_price",
            "numeric",
            "HPS Satuan",
            check="budget_unit_price >= 0",
            note="harga perkiraan sendiri per satuan; pembanding penawaran vendor",
        ),
        Column(
            "evidence_kind",
            "text",
            "Jenis Bukti",
            enum=EVIDENCE_KINDS,
            written_by="human",
            note="diputuskan PM bersama Network; menentukan Aturan Evidence saat barang diterima",
        ),
        *_AUDIT,
    ],
    domain="pengadaan",
    owner="rpa",
    label="BoQ Permintaan",
    display="item_name",
    unique_together=(("procurement_request_id", "line_no"),),
    note="Barang yang DIBELI (hlm. 7), dipisah dari Rincian Kontrak (barang yang dijual). "
    "Isi SPPH dan acuan banding harga.",
)

CONTRACT_PROCUREMENT_ALLOCATION = Table(
    "contract_procurement_allocation",
    [
        Column(
            "contract_item_id",
            "int",
            "ID Rincian Kontrak",
            null=False,
            fk="contract_item.id",
            fk_on_delete="RESTRICT",
        ),
        Column(
            "procurement_item_id",
            "int",
            "ID BoQ Permintaan",
            null=False,
            fk="procurement_item.id",
            fk_on_delete="RESTRICT",
        ),
        Column(
            "allocated_quantity",
            "numeric",
            "Volume Dialokasikan",
            null=False,
            check="allocated_quantity > 0",
        ),
        Column("linked_by", "text", "Ditautkan Oleh"),
        Column("note", "text", "Catatan"),
        *_AUDIT,
    ],
    domain="pengadaan",
    owner="pm",
    label="Alokasi Kontrak Permintaan",
    written_by="human",
    display="allocated_quantity",
    unique_together=(("contract_item_id", "procurement_item_id"),),
    note="Rekonsiliasi BoQ: barang beli mana yang memenuhi baris kontrak mana, berapa volume. "
    "Satu baris kontrak '1 Paket' bisa dipenuhi 5 jenis barang beli (temuan BAST A). Ditautkan "
    "PM; mesin hanya membaca.",
)

SPPH = Table(
    "spph",
    [
        Column(
            "spph_number",
            "text",
            "Nomor SPPH",
            null=False,
            unique=True,
            note="dari numbering service; satu surat = satu vendor = satu nomor (template E)",
        ),
        Column(
            "procurement_request_id",
            "int",
            "ID Permintaan",
            null=False,
            fk="procurement_request.id",
            fk_on_delete="RESTRICT",
        ),
        Column(
            "document_id",
            "int",
            "ID Dokumen",
            fk="document.id",
            note="PDF SPPH hasil render, didaftarkan sebagai dokumen (doc_type spph) agar "
            "isi yang terkirim bisa direkonstruksi; snapshot, bukan tautan ke data hidup",
        ),
        Column("mybhakti_vendor_ref", "text", "Rujukan Vendor MyBhakti", note="diisi n8n"),
        Column("vendor_name", "text", "Nama Vendor", null=False),
        Column("vendor_email", "text", "Email Vendor", null=False),
        Column("issue_date", "date", "Tanggal Surat", null=False),
        Column("response_deadline", "date", "Batas Balasan"),
        Column(
            "email_thread_id",
            "text",
            "ID Thread Email",
            unique=True,
            note="Gmail threadId pengiriman; balasan di thread ini = calon SPH untuk SPPH ini. "
            "Thread hanya PETUNJUK relasi: n8n tetap mencocokkan vendor & nomor SPPH dirujuk",
        ),
        Column("email_message_id", "text", "ID Pesan Email"),
        Column("sent_at", "timestamptz", "Waktu Kirim"),
        Column(
            "status",
            "text",
            "Status",
            null=False,
            enum=SPPH_STATUSES,
            default="'draf'",
        ),
        Column("approved_by", "text", "Disetujui Oleh", written_by="human"),
        Column("approved_at", "timestamptz", "Waktu Disetujui", written_by="human"),
        *_AUDIT,
    ],
    domain="pengadaan",
    owner="rpa",
    label="SPPH",
    display="spph_number",
    note="Surat Permintaan Penawaran Harga ke SATU vendor. Isi redaksinya dicek PM sebelum "
    "dikirim (Disetujui Oleh); setelah terkirim tidak diubah, revisi = SPPH baru.",
)

NEGOTIATION = Table(
    "negotiation",
    [
        Column("sph_id", "int", "ID SPH", null=False, fk="sph.id", fk_on_delete="RESTRICT"),
        Column("round_no", "int", "Ronde", null=False, check="round_no > 0"),
        Column(
            "document_id",
            "int",
            "ID Dokumen",
            fk="document.id",
            note="BA Negosiasi (doc_type ba_nego) bila ada",
        ),
        Column("ba_nego_number", "text", "Nomor BA Nego", unique=True),
        Column("negotiation_date", "date", "Tanggal Negosiasi"),
        Column("initial_total", "numeric", "Nilai Awal", check="initial_total >= 0"),
        Column("agreed_total", "numeric", "Nilai Disepakati", check="agreed_total >= 0"),
        Column("agreed_terms", "text", "Ketentuan Disepakati"),
        Column(
            "status", "text", "Status", null=False, enum=NEGOTIATION_STATUSES, default="'berjalan'"
        ),
        Column("decided_by", "text", "Diputuskan Oleh", written_by="human"),
        Column("decided_at", "timestamptz", "Waktu Diputuskan", written_by="human"),
        Column("decision_note", "text", "Catatan Keputusan", written_by="human"),
        *_AUDIT,
    ],
    domain="pengadaan",
    owner="rpa",
    label="Negosiasi",
    display="ba_nego_number",
    unique_together=(("sph_id", "round_no"),),
    note="Satu ronde negosiasi atas satu penawaran. Hasilnya biasanya SPH revisi (baris sph "
    "baru dengan revision_no + 1) lalu PO di MyBhakti.",
)

# Aturan cek konsistensi kontrak pelanggan terhadap dokumen hulunya (briefing hlm. 11 & 14,
# Bulan 5): kontrak dibaca sekali lalu dipakai sebagai acuan validasi BoQ, SPH, dan nego.
FINDING_RULES = (
    "item_kontrak_belum_diadakan",
    "volume_alokasi_kurang",
    "volume_alokasi_lebih",
    "boq_belum_ada_penawaran",
    "volume_sph_kurang",
    "harga_beli_di_atas_harga_jual",
    "harga_di_atas_hps",
    "nego_di_atas_penawaran",
    "mata_uang_berbeda",
)
FINDING_SEVERITIES = ("galat", "peringatan", "informasi")

CONSISTENCY_FINDING = Table(
    "consistency_finding",
    [
        Column("contract_id", "int", "ID Kontrak", null=False, fk="contract.id"),
        Column(
            "finding_key",
            "text",
            "Kunci Temuan",
            null=False,
            note="aturan + Id baris yang diperiksa, mis. 'volume_sph_kurang:sph_item=45'. "
            "Tetap sama di setiap pemeriksaan ulang, jadi temuan yang sudah beres terhapus",
        ),
        Column("rule", "text", "Aturan", null=False, enum=FINDING_RULES),
        Column("severity", "text", "Tingkat", null=False, enum=FINDING_SEVERITIES),
        Column(
            "subject_text",
            "text",
            "Yang Diperiksa",
            note="baris yang ditemukan bermasalah, mis. 'Rincian SPH No 2 · Switch 24 port'",
        ),
        Column("message", "text", "Temuan", null=False),
        Column("expected_text", "text", "Acuan", note="nilai di sisi kontrak / BoQ / SPH acuan"),
        Column("actual_text", "text", "Nilai Diperiksa", note="nilai di dokumen yang diperiksa"),
        Column("rule_version", "text", "Versi Aturan"),
        *_AUDIT,
    ],
    domain="verifikasi",
    owner="ai",
    label="Temuan Konsistensi",
    display="message",
    unique_together=(("contract_id", "finding_key"),),
    note="Hasil cek konsistensi satu kontrak pelanggan terhadap BoQ Permintaan, SPH vendor, dan "
    "BA Nego yang sudah DITAUTKAN (tautan PM, bukan saran mesin). Ditulis mesin setiap kali "
    "pemeriksaan dipicu; temuan yang tidak muncul lagi dihapus. Temuan bukan keputusan: PM "
    "yang menilai apakah selisihnya wajar.",
)

# 4. BAST (DITUNDA)
_DITUNDA_BAST = (
    "DITUNDA: dirancang bersama RPA (nomor & render) dan Network Engineer "
    "(lampiran) di workshop skema. "
)

BAST = Table(
    "bast",
    [
        Column("document_id", "int", "ID Dokumen", null=False, unique=True, fk="document.id"),
        Column(
            "direction",
            "text",
            "Arah",
            null=False,
            enum=BAST_DIRECTIONS,
            note="customer = kita->pelanggan (acuan: kontrak); vendor = vendor->kita "
            "(acuan: PO) -- hlm. 10",
        ),
        Column(
            "contract_id",
            "int",
            "ID Kontrak",
            fk="contract.id",
            fk_on_delete="RESTRICT",
            note="hanya untuk BAST pelanggan",
        ),
        Column("mybhakti_po_ref", "text", "Rujukan PO MyBhakti", note="diisi n8n; bukan relasi"),
        Column("bast_number_customer", "text", "Nomor BAST Pelanggan"),
        Column(
            "bast_number_internal",
            "text",
            "Nomor BAST Internal",
            note="dari numbering service milik RPA (hlm. 20)",
        ),
        Column("handover_date_text", "text", "Tanggal Serah Terima Tertulis"),
        Column("handover_date", "date", "Tanggal Serah Terima"),
        Column("handover_city", "text", "Kota Serah Terima"),
        Column("work_title", "text", "Nama Pekerjaan"),
        Column("basis_doc_type", "text", "Jenis Dokumen Dasar", enum=BASIS_DOC_TYPES),
        Column("basis_doc_number", "text", "Nomor Dokumen Dasar"),
        Column("basis_doc_date_text", "text", "Tanggal Dokumen Dasar Tertulis"),
        Column("basis_doc_date", "date", "Tanggal Dokumen Dasar"),
        Column("basis_doc_value", "numeric", "Nilai Dokumen Dasar", check="basis_doc_value >= 0"),
        Column("basis_doc_value_vat", "text", "PPN Nilai Dasar", enum=VAT_MODES),
        Column("currency", "char3", "Mata Uang", null=False, default="'IDR'"),
        Column("acceptance_statement", "text", "Pernyataan Penerimaan"),
        *_AUDIT,
    ],
    domain="bast",
    owner="ai",
    label="BAST",
    display="bast_number_customer",
    status="ditunda",
    note=_DITUNDA_BAST + "BAST hasil ekstraksi dokumen lama atau hasil susunan sistem.",
)

BAST_PARTY = Table(
    "bast_party",
    [
        Column("bast_id", "int", "ID BAST", null=False, fk="bast.id"),
        Column(
            "role",
            "text",
            "Peran",
            null=False,
            enum=PARTY_ROLES,
            note="peran, BUKAN 'Pihak Pertama/Kedua' -- label itu terbalik antar-format",
        ),
        Column("org_name_text", "text", "Nama Instansi", null=False),
        Column("signer_name", "text", "Nama Penandatangan", note="kosong bila tidak terbaca"),
        Column("signer_title", "text", "Jabatan Penandatangan"),
        Column("org_address_text", "text", "Alamat"),
        Column("mybhakti_party_ref", "text", "Rujukan Pihak MyBhakti"),
        *_AUDIT,
    ],
    domain="bast",
    owner="ai",
    label="Pihak BAST",
    display="org_name_text",
    status="ditunda",
    unique_together=(("bast_id", "role"),),
    note=_DITUNDA_BAST + "Tepat 2 baris per BAST: penyerah dan penerima.",
)

BAST_ITEM = Table(
    "bast_item",
    [
        Column("bast_id", "int", "ID BAST", null=False, fk="bast.id"),
        Column("line_no", "int", "No Urut", null=False, check="line_no > 0"),
        Column(
            "contract_item_id",
            "int",
            "ID Rincian Kontrak",
            fk="contract_item.id",
            fk_on_delete="RESTRICT",
            note="baris BoQ kontrak yang diserahkan; uraian & harga dibaca dari kontrak",
        ),
        Column("description", "text", "Uraian", null=False),
        Column(
            "quantity",
            "numeric",
            "Volume",
            check="quantity >= 0",
            note="volume yang DISERAHKAN -- bisa lebih kecil dari kontrak bila parsial",
        ),
        Column("unit", "text", "Satuan"),
        Column("unit_price", "numeric", "Harga Satuan", check="unit_price >= 0"),
        Column("line_total", "numeric", "Jumlah Harga", check="line_total >= 0"),
        Column("test_result", "text", "Hasil Uji", note="diisi setelah uji, bukan sebelumnya"),
        Column("activation_date_text", "text", "Tanggal Aktif Tertulis"),
        Column("activation_date", "date", "Tanggal Aktif"),
        Column("service_order_ref", "text", "Nomor AO"),
        Column("service_id", "text", "SID"),
        Column("location", "text", "Lokasi"),
        Column("remarks", "text", "Keterangan"),
        *_AUDIT,
    ],
    domain="bast",
    owner="ai",
    label="Rincian BAST",
    display="description",
    status="ditunda",
    unique_together=(("bast_id", "line_no"),),
    note=_DITUNDA_BAST + "Baris serah terima.",
)

BAST_CONDITION = Table(
    "bast_condition",
    [
        Column("bast_id", "int", "ID BAST", null=False, fk="bast.id"),
        Column("condition_type", "text", "Jenis Kondisi", null=False, enum=CONDITION_TYPES),
        Column("value_text", "text", "Nilai Teks"),
        Column("value_number", "numeric", "Nilai Angka"),
        Column("value_date", "date", "Nilai Tanggal"),
        *_AUDIT,
    ],
    domain="bast",
    owner="ai",
    label="Kondisi BAST",
    display="condition_type",
    status="ditunda",
    note=_DITUNDA_BAST + "Fakta tambahan BAST sebagai baris, bukan kolom baru.",
)

BAST_DRAFT = Table(
    "bast_draft",
    [
        Column("contract_id", "int", "ID Kontrak", null=False, fk="contract.id"),
        Column("draft_bast_number", "text", "Nomor Draf"),
        Column("work_title", "text", "Nama Pekerjaan", null=False),
        Column("handover_date_text", "text", "Tanggal Serah Terima Tertulis"),
        Column("handover_date", "date", "Tanggal Serah Terima"),
        Column("handover_city", "text", "Kota Serah Terima"),
        Column("status", "text", "Status", null=False, enum=BAST_DRAFT_STATUSES),
        Column("template_name", "text", "Template"),
        Column("acceptance_statement", "text", "Pernyataan Penerimaan"),
        Column("generated_doc_url", "text", "Tautan Dokumen"),
        Column(
            "generated_bast_id", "int", "ID BAST Tercetak", fk="bast.id", fk_on_delete="RESTRICT"
        ),
        Column("approved_by", "text", "Disetujui Oleh", written_by="human"),
        Column("approved_at", "timestamptz", "Waktu Disetujui", written_by="human"),
        *_AUDIT,
    ],
    domain="bast",
    owner="rpa",
    label="Draf BAST",
    display="work_title",
    status="ditunda",
    note=_DITUNDA_BAST + "Belum punya kunci anti-dobel: wajib diputuskan sebelum berlaku, "
    "karena tanpa kunci, pengiriman ulang menghapus persetujuan PM.",
)

# 5. EVIDENCE (milik Network Engineer)
_HUMAN_REVIEW = [
    Column(
        "review_status",
        "text",
        "Status Review",
        null=False,
        enum=EVIDENCE_REVIEW_STATUSES,
        default="'menunggu'",
        written_by="human",
        note="ditolak = teknisi harus mengulang; alasannya di Catatan Review",
    ),
    Column("reviewed_by", "text", "Diperiksa Oleh", written_by="human"),
    Column("reviewed_at", "timestamptz", "Waktu Diperiksa", written_by="human"),
    Column("review_note", "text", "Catatan Review", written_by="human"),
]

SITE_VISIT = Table(
    "site_visit",
    [
        Column(
            "odk_instance_id",
            "text",
            "ID Kiriman ODK",
            null=False,
            unique=True,
            note="instanceID kiriman ODK Central; sinkron ulang memperbarui baris yang sama",
        ),
        Column(
            "mybhakti_project_ref",
            "text",
            "Rujukan Proyek MyBhakti",
            null=False,
            note="dipilih teknisi dari daftar (Entity ODK yang diunggah n8n), bukan diketik",
        ),
        Column(
            "contract_id",
            "int",
            "ID Kontrak",
            fk="contract.id",
            fk_on_delete="RESTRICT",
            note="kosong bila kontrak belum ada (pengadaan pra-kontrak)",
        ),
        Column("activity_type", "text", "Jenis Kegiatan", null=False, enum=ACTIVITY_TYPES),
        Column("site_name", "text", "Nama Lokasi", note="BAST B mengelompokkan bukti per OPD"),
        Column("gps_lat", "coord", "Lintang", note="geopoint ODK saat kirim, bukan stempel foto"),
        Column("gps_lon", "coord", "Bujur"),
        Column("gps_accuracy_m", "numeric", "Akurasi GPS Meter", check="gps_accuracy_m >= 0"),
        Column("visited_at", "timestamptz", "Waktu Kunjungan", null=False),
        Column("technician_name", "text", "Teknisi"),
        Column("pic_name", "text", "PIC Lokasi"),
        Column("technician_signature_url", "text", "TTD Teknisi"),
        Column("pic_signature_url", "text", "TTD PIC"),
        Column("odk_form_id", "text", "ID Formulir ODK"),
        Column(
            "odk_form_version",
            "text",
            "Versi Formulir ODK",
            note="versi XLSForm saat kiriman dibuat; aturan evidence yang berlaku saat itu",
        ),
        Column("auto_check_notes", "text", "Catatan Cek Otomatis"),
        *_AUDIT,
    ],
    domain="evidence",
    owner="network",
    label="Kunjungan Lapangan",
    display="site_name",
    note="Satu kiriman ODK = satu lokasi per kunjungan. Induk semua unit dan berkas bukti.",
)

EVIDENCE_UNIT = Table(
    "evidence_unit",
    [
        Column("site_visit_id", "int", "ID Kunjungan", null=False, fk="site_visit.id"),
        Column(
            "odk_row_id",
            "text",
            "ID Baris ODK",
            null=False,
            unique=True,
            note="id baris repeat-group di ODK; kunci anti-dobel",
        ),
        Column(
            "procurement_item_id",
            "int",
            "ID BoQ Permintaan",
            fk="procurement_item.id",
            fk_on_delete="RESTRICT",
            note="barang yang diterima (BAST vendor)",
        ),
        Column(
            "contract_item_id",
            "int",
            "ID Rincian Kontrak",
            fk="contract_item.id",
            fk_on_delete="RESTRICT",
            note="baris kontrak yang dibuktikan (BAST pelanggan); minimal satu dari dua "
            "rujukan terisi, kecuali jasa tanpa BoQ",
        ),
        Column("component_label", "text", "Komponen", note="mis. 'Switch 24 port'"),
        Column(
            "serial_number",
            "text",
            "Nomor Seri",
            note="hasil scan barcode di ODK, bukan ketikan; diperiksa unik lintas proyek",
        ),
        Column("mac_address", "text", "Alamat MAC"),
        Column("brand_model", "text", "Merek Model"),
        Column(
            "service_period",
            "text",
            "Periode Layanan",
            note="untuk layanan berkala, mis. '2026-03'",
        ),
        Column("auto_check_notes", "text", "Catatan Cek Otomatis"),
        *_HUMAN_REVIEW,
        *_AUDIT,
    ],
    domain="evidence",
    owner="network",
    label="Unit Evidence",
    display="component_label",
    note="Satu unit yang dibuktikan: satu perangkat, satu roll, satu lisensi, satu periode. "
    "Verifikasi PM per unit, bukan per foto.",
)

EVIDENCE_FILE = Table(
    "evidence_file",
    [
        Column("site_visit_id", "int", "ID Kunjungan", null=False, fk="site_visit.id"),
        Column(
            "evidence_unit_id",
            "int",
            "ID Unit Evidence",
            fk="evidence_unit.id",
            note="kosong untuk foto kegiatan per lokasi (jasa instalasi)",
        ),
        Column(
            "requirement_id",
            "int",
            "ID Syarat Kontrak",
            fk="contract_requirement.id",
            fk_on_delete="RESTRICT",
            note="lampiran wajib kontrak yang dipenuhi berkas ini (BA uji terima, surat jalan)",
        ),
        Column(
            "odk_attachment_name",
            "text",
            "Nama Lampiran ODK",
            null=False,
            note="kunci anti-dobel bersama ID Kunjungan",
        ),
        Column("shot_type", "text", "Jenis Berkas", null=False, enum=SHOT_TYPES),
        Column(
            "file_url",
            "text",
            "Tautan Berkas",
            null=False,
            note="object storage (S3/MinIO/Drive), bukan lampiran NocoDB; URL tidak publik",
        ),
        Column("file_sha256", "text", "Sidik Berkas", note="berkas yang sama di dua unit terlihat"),
        Column("mime_type", "text", "Tipe Berkas"),
        Column("file_size_bytes", "int", "Ukuran Byte", check="file_size_bytes >= 0"),
        Column("taken_at", "timestamptz", "Waktu Ambil", note="EXIF bila ada, else waktu kirim"),
        Column(
            "exif_lat", "coord", "Lintang EXIF", note="sering kosong: aplikasi pesan membuang EXIF"
        ),
        Column("exif_lon", "coord", "Bujur EXIF"),
        Column(
            "decoded_sn",
            "text",
            "SN Terbaca dari Foto",
            note="hasil decode barcode, dibandingkan dengan Nomor Seri unit (deterministik)",
        ),
        Column(
            "sharpness_score",
            "numeric",
            "Skor Ketajaman",
            check="sharpness_score >= 0",
            note="variance of Laplacian; rendah = calon buram, PM yang memutuskan",
        ),
        Column("auto_check_notes", "text", "Catatan Cek Otomatis"),
        *_HUMAN_REVIEW,
        *_AUDIT,
    ],
    domain="evidence",
    owner="network",
    label="Berkas Evidence",
    display="odk_attachment_name",
    unique_together=(("site_visit_id", "odk_attachment_name"),),
    note="Satu foto atau dokumen dari lapangan. Lampiran wajib kontrak yang berupa dokumen "
    "(laporan bulanan, BA uji terima) masuk ke sini dengan Jenis Berkas dokumen/laporan.",
)

EVIDENCE_RULE = Table(
    "evidence_rule",
    [
        Column("activity_type", "text", "Jenis Kegiatan", null=False, enum=ACTIVITY_TYPES),
        Column(
            "evidence_kind",
            "text",
            "Jenis Bukti",
            enum=EVIDENCE_KINDS,
            note="kosong = aturan per lokasi yang berlaku untuk semua jenis barang",
        ),
        Column("shot_type", "text", "Jenis Berkas", null=False, enum=SHOT_TYPES),
        Column("scope", "text", "Berlaku Per", null=False, enum=RULE_SCOPES),
        Column(
            "min_count", "int", "Jumlah Minimal", null=False, default="1", check="min_count > 0"
        ),
        Column("guidance", "text", "Panduan", note="kalimat untuk teknisi di formulir ODK"),
        Column("active", "int", "Aktif", null=False, default="1", check="active IN (0, 1)"),
        *_AUDIT,
    ],
    domain="evidence",
    owner="network",
    label="Aturan Evidence",
    written_by="human",
    display="shot_type",
    unique_together=(("activity_type", "evidence_kind", "shot_type"),),
    note="Foto apa yang wajib, berapa, per apa -- sebagai DATA yang dirawat Network Engineer. "
    "Dipakai n8n/compiler untuk cek kelengkapan dan oleh XLSForm sebagai pilihan.",
)

# 6. VERIFIKASI
EXTRACTED_FIELD = Table(
    "extracted_field",
    [
        Column("document_id", "int", "ID Dokumen", null=False, fk="document.id"),
        Column(
            "field_path",
            "text",
            "Nama Field",
            null=False,
            note="mis. 'Nomor Kontrak Kerja' atau 'List Item/Barang[0].Harga Satuan'",
        ),
        Column("ai_value_text", "text", "Nilai Terbaca Sistem"),
        Column("evidence_page", "int", "Halaman Bukti", note="dihitung sistem, bukan ditulis LLM"),
        Column(
            "evidence_quote",
            "text",
            "Kutipan Bukti",
            note="potongan teks dokumen tempat nilai ditemukan",
        ),
        Column(
            "evidence_score",
            "numeric",
            "Skor Bukti",
            note="0-1: seberapa persis nilai ditemukan di teks dokumen",
        ),
        Column(
            "confidence",
            "numeric",
            "Skor Keyakinan",
            note="0-1: gabungan Skor Bukti, mutu teks sumber, dan hasil aturan validasi. "
            "Untuk mengurutkan antrean PM dari yang paling berisiko; BUKAN persetujuan",
        ),
        Column(
            "system_status",
            "text",
            "Status Bukti",
            null=False,
            enum=SYSTEM_STATUSES,
            note="saran sistem, BUKAN persetujuan. Yang diperiksa sistem hanya apakah nilai "
            "ada di dokumen, bukan apakah perannya benar",
        ),
        Column(
            "status_reason",
            "text",
            "Alasan Status",
            note="kenapa sistem memberi Status Bukti ini, mis. aturan validasi yang dilanggar "
            "atau bacaan OCR kedua yang berbeda. Kosong bila tidak ada catatan",
        ),
        *_AUDIT,
    ],
    domain="verifikasi",
    owner="ai",
    label="Hasil Ekstraksi",
    display="field_path",
    unique_together=(("document_id", "field_path"),),
    note="Satu baris per field: nilai terbaca + bukti. Antrean kerja PM. Ditulis mesin saja; "
    "dokumen yang sudah mulai diperiksa PM tidak ditimpa otomatis.",
)

FIELD_REVIEW = Table(
    "field_review",
    [
        Column(
            "document_id",
            "int",
            "ID Dokumen",
            null=False,
            fk="document.id",
            fk_on_delete="RESTRICT",
            note="dokumen dengan keputusan PM tidak boleh terhapus diam-diam",
        ),
        Column("field_path", "text", "Nama Field", null=False),
        # Rujukan ke baris yang diputuskan. Kunci keputusan tetap dokumen + Nama Field; relasi
        # ini yang membuat NocoDB bisa menampilkan keputusan di sebelah nilai sistem dan
        # menyembunyikan baris yang sudah diputuskan dari antrean PM. Diisi NocoDB saat PM
        # mencatat keputusan dari baris itu, bukan oleh pipeline.
        Column(
            "extracted_field_id",
            "int",
            "ID Hasil Ekstraksi",
            fk="extracted_field.id",
            fk_on_delete="RESTRICT",
            note="keputusan per field; kosong untuk keputusan per baris rincian",
        ),
        Column(
            "sph_item_id",
            "int",
            "ID Rincian SPH",
            fk="sph_item.id",
            fk_on_delete="RESTRICT",
            note="keputusan satu baris penawaran di grid verifikasi SPH; Nama Field menunjuk "
            "barisnya, mis. 'Daftar Penawaran Harga[2]'",
        ),
        Column(
            "contract_item_id",
            "int",
            "ID Rincian Kontrak",
            fk="contract_item.id",
            fk_on_delete="RESTRICT",
            note="keputusan satu baris BoQ kontrak; Nama Field menunjuk barisnya, mis. "
            "'List Item/Barang[2]'",
        ),
        Column(
            "reviewed_ai_value_text",
            "text",
            "Nilai Sistem Saat Diperiksa",
            note="nilai yang DILIHAT PM saat memutuskan; bila nilai sistem berubah, "
            "keputusan lama tidak berlaku untuk nilai baru",
        ),
        Column("decision", "text", "Keputusan", null=False, enum=REVIEW_DECISIONS),
        Column("final_value_text", "text", "Nilai Final", note="wajib diisi bila dikoreksi"),
        Column("reviewed_by", "text", "Diperiksa Oleh", null=False),
        Column("reviewed_at", "timestamptz", "Waktu Diperiksa", null=False),
        Column("reviewer_note", "text", "Catatan PM"),
        *_AUDIT,
    ],
    domain="verifikasi",
    owner="pm",
    label="Keputusan PM",
    display="field_path",
    written_by="human",
    unique_together=(("document_id", "field_path"),),
    note="Keputusan PM per field (hlm. 11 & 20). Pipeline tidak pernah menulis ke sini. "
    "Nilai yang boleh dipakai dokumen hilir hanya yang ada keputusannya di sini.",
)

# 7. AUDIT
EXTRACTION_RUN = Table(
    "extraction_run",
    [
        Column("document_id", "int", "ID Dokumen", null=False, fk="document.id"),
        Column("ocr_engine", "text", "Mesin OCR"),
        Column("llm_model", "text", "Model LLM"),
        Column("prompt_version", "text", "Versi Prompt"),
        Column("schema_version", "text", "Versi Skema"),
        Column("llm_call_count", "int", "Jumlah Panggilan LLM"),
        Column("parse_seconds", "numeric", "Detik Pembacaan"),
        Column("extract_seconds", "numeric", "Detik Ekstraksi"),
        Column("validation_status", "text", "Status Validasi"),
        Column("started_at", "timestamptz", "Mulai"),
        *_AUDIT,
    ],
    domain="audit",
    owner="ai",
    label="Riwayat Pemrosesan",
    nocodb=False,
    note="Jejak tiap pemrosesan -- dasar bukti 'Terukur' (hlm. 21). Hanya di PostgreSQL.",
)

# Urutan alur bisnis. Urutan INSERT (induk dulu) dihitung terpisah oleh insert_order().
ALL_TABLES: list[Table] = [
    DOCUMENT,
    CONTRACT,
    CONTRACT_PARTY,
    CONTRACT_ITEM,
    CONTRACT_REQUIREMENT,
    CONTRACT_PAYMENT_TERM,
    PROCUREMENT_REQUEST,
    PROCUREMENT_ITEM,
    CONTRACT_PROCUREMENT_ALLOCATION,
    SPPH,
    SPH,
    SPH_ITEM,
    NEGOTIATION,
    CONSISTENCY_FINDING,
    BAST,
    BAST_PARTY,
    BAST_ITEM,
    BAST_CONDITION,
    BAST_DRAFT,
    SITE_VISIT,
    EVIDENCE_UNIT,
    EVIDENCE_FILE,
    EVIDENCE_RULE,
    EXTRACTED_FIELD,
    FIELD_REVIEW,
    EXTRACTION_RUN,
]


def table(name: str) -> Table:
    t = next((t for t in ALL_TABLES if t.name == name), None)
    if t is None:
        raise KeyError(f"Tabel '{name}' tidak ada di model. Ada: {[t.name for t in ALL_TABLES]}")
    return t


def tables_with_status(status: str) -> list[Table]:
    return [t for t in ALL_TABLES if t.status == status]


def insert_order() -> list[str]:
    """Urutan aman untuk insert: induk sebelum anak (topological sort atas FK)."""
    done, order = set(), []
    remaining = list(ALL_TABLES)
    while remaining:
        maju = False
        for t in list(remaining):
            deps = {c.fk.split(".")[0] for c in t.columns if c.fk} - {t.name}
            if deps <= done:
                order.append(t.name)
                done.add(t.name)
                remaining.remove(t)
                maju = True
        if not maju:
            raise ValueError(f"Siklus FK terdeteksi pada: {[t.name for t in remaining]}")
    return order


def natural_key(t: Table) -> tuple[str, ...] | None:
    """Kunci upsert: UNIQUE gabungan, atau satu kolom UNIQUE. None = tabel tanpa kunci alami."""
    if t.unique_together:
        return tuple(t.unique_together[0])
    uniq = [c.name for c in t.columns if c.unique]
    return (uniq[0],) if uniq else None


def parent_refs(t: Table) -> list[dict]:
    """
    Cara mengisi kolom FK saat mengirim payload: baris anak membawa `_<induk>_ref` (nilai kunci
    induk), lalu pengirim menukarnya dengan Id baris induk yang baru dibuat.
    """
    return [
        {
            "column": c.name,
            "references": c.fk,
            "placeholder": f"_{c.fk.split('.')[0]}_ref",
            "required": not c.null,
            "on_delete": c.fk_on_delete,
        }
        for c in t.columns
        if c.fk
    ]
