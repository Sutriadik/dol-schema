-- Delivery Ops Layer: skema companion (tabel yang BERLAKU)
-- Dibangkitkan dari dol_schema/model.py (versi companion-2026.12.2).
-- JANGAN diedit tangan: ubah model.py lalu bangkitkan ulang.

-- Menjaga updated_at tetap benar tanpa bergantung pada aplikasi yang menulis.
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Dokumen
-- Setiap berkas yang masuk, apa pun jenisnya.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS document (
    id                         bigserial PRIMARY KEY,
    content_hash               text NOT NULL UNIQUE,
    doc_type                   text NOT NULL,
    source_filename            text NOT NULL,
    page_count                 integer,
    markdown                   text,
    validation_notes           text,
    parse_quality              text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT document_doc_type_valid CHECK (doc_type IN ('kontrak', 'sph', 'bast', 'spph', 'ba_nego')),
    CONSTRAINT document_page_count_check CHECK (page_count > 0),
    CONSTRAINT document_parse_quality_valid CHECK (parse_quality IN ('buruk', 'cukup', 'baik', 'sangat_baik'))
);
DROP TRIGGER IF EXISTS trg_document_updated_at ON document;
CREATE TRIGGER trg_document_updated_at BEFORE UPDATE ON document
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE document IS 'Dokumen -- Setiap berkas yang masuk, apa pun jenisnya.';
COMMENT ON COLUMN document.content_hash IS 'Sidik Berkas -- sha256 isi berkas -- kunci anti-dobel; berkas yang sama diproses ulang memperbarui baris yang sama';
COMMENT ON COLUMN document.doc_type IS 'Jenis Dokumen';
COMMENT ON COLUMN document.source_filename IS 'Nama Berkas';
COMMENT ON COLUMN document.page_count IS 'Jumlah Halaman';
COMMENT ON COLUMN document.markdown IS 'Isi Dokumen -- teks hasil pembacaan sistem, agar PM bisa membaca tanpa membuka PDF. Bagian yang rusak OCR bisa sudah dipoles mesin: PDF asli tetap acuan';
COMMENT ON COLUMN document.validation_notes IS 'Catatan Validasi -- peringatan tingkat dokumen, mis. salinan ganda atau jumlah item tidak sama dengan total';
COMMENT ON COLUMN document.parse_quality IS 'Mutu Pembacaan -- nilai mutu rata-rata dari mesin pembaca atas layout, OCR, dan teks. Ikut menilai layout: PDF digital yang teksnya utuh pun bisa bernilai cukup, jadi ini petunjuk, bukan ukuran salah baca. Kosong bila mesin tidak melaporkannya';
COMMENT ON COLUMN document.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN document.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Kontrak
-- Kontrak, SPK, atau PKS dua arah: dari pelanggan ke BUT maupun dari BUT ke vendor/mitra -- dibaca sekali, dipakai sepanjang proyek (hlm.
-- 11).
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS contract (
    id                         bigserial PRIMARY KEY,
    document_id                integer NOT NULL UNIQUE REFERENCES document(id) ON DELETE CASCADE,
    mybhakti_project_ref       text,
    direction                  text,
    contract_type              text,
    contract_number            text,
    contract_number_internal   text,
    work_title                 text,
    location_text              text,
    work_location_text         text,
    contract_date_text         text,
    contract_date              date,
    start_date_text            text,
    start_date                 date,
    end_date_text              text,
    end_date                   date,
    delivery_deadline_text     text,
    delivery_deadline          date,
    duration_text              text,
    contract_value             numeric(18,2),
    subtotal_value             numeric(18,2),
    vat_value                  numeric(18,2),
    vat_percentage             text,
    currency                   char(3) NOT NULL DEFAULT 'IDR',
    payment_mechanism          text,
    penalty_terms              text,
    bast_terms                 text,
    bank_name                  text,
    bank_account_number        text,
    bank_account_name          text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT contract_direction_valid CHECK (direction IN ('dari_pelanggan', 'ke_vendor')),
    CONSTRAINT contract_contract_type_valid CHECK (contract_type IN ('nota_pesanan', 'surat_pesanan', 'spk', 'kontrak_kerja_sama', 'pks', 'lainnya')),
    CONSTRAINT contract_contract_value_check CHECK (contract_value >= 0),
    CONSTRAINT contract_subtotal_value_check CHECK (subtotal_value >= 0),
    CONSTRAINT contract_vat_value_check CHECK (vat_value >= 0)
);
DROP TRIGGER IF EXISTS trg_contract_updated_at ON contract;
CREATE TRIGGER trg_contract_updated_at BEFORE UPDATE ON contract
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE contract IS 'Kontrak -- Kontrak, SPK, atau PKS dua arah: dari pelanggan ke BUT maupun dari BUT ke vendor/mitra -- dibaca sekali, dipakai sepanjang proyek (hlm. 11).';
COMMENT ON COLUMN contract.document_id IS 'ID Dokumen -- satu kontrak = satu dokumen';
COMMENT ON COLUMN contract.mybhakti_project_ref IS 'Rujukan Proyek MyBhakti -- proyek/deal di MyBhakti, diisi n8n -- pengikat semua dokumen satu proyek; sengaja bukan relasi (hlm. 7)';
COMMENT ON COLUMN contract.direction IS 'Arah -- dari_pelanggan = kontrak/SPK dari klien ke BUT (BUT pelaksana); ke_vendor = PKS/SPK dari BUT ke vendor/mitra (BUT pemberi kerja)';
COMMENT ON COLUMN contract.contract_type IS 'Jenis Kontrak -- bentuk dokumen dasar';
COMMENT ON COLUMN contract.contract_number IS 'Nomor Kontrak -- nomor resmi kontrak / SPK / PKS';
COMMENT ON COLUMN contract.contract_number_internal IS 'Nomor Registrasi Internal -- nomor registrasi internal BUT';
COMMENT ON COLUMN contract.work_title IS 'Nama Pekerjaan -- judul pengadaan / lingkup pekerjaan';
COMMENT ON COLUMN contract.location_text IS 'Lokasi -- kota/lokasi seperti tertulis di kontrak (tempat dibuat atau pelaksanaan)';
COMMENT ON COLUMN contract.work_location_text IS 'Lokasi Pelaksanaan -- lokasi instalasi/pelaksanaan pekerjaan di lapangan (acuan ODK); terpisah dari kota penandatanganan';
COMMENT ON COLUMN contract.contract_date_text IS 'Tanggal Kontrak Tertulis -- apa adanya di dokumen';
COMMENT ON COLUMN contract.contract_date IS 'Tanggal Kontrak -- hasil baca; kosong bila ragu';
COMMENT ON COLUMN contract.start_date_text IS 'Tanggal Mulai Tertulis';
COMMENT ON COLUMN contract.start_date IS 'Tanggal Mulai';
COMMENT ON COLUMN contract.end_date_text IS 'Tanggal Selesai Tertulis';
COMMENT ON COLUMN contract.end_date IS 'Tanggal Selesai';
COMMENT ON COLUMN contract.delivery_deadline_text IS 'Batas Delivery Tertulis -- tenggat penyerahan/delivery pekerjaan apa adanya di kontrak';
COMMENT ON COLUMN contract.delivery_deadline IS 'Batas Delivery -- hasil baca tanggal batas delivery; terpisah dari Tanggal Selesai masa layanan/MRC';
COMMENT ON COLUMN contract.duration_text IS 'Jangka Waktu -- mis. ''30 hari kalender''';
COMMENT ON COLUMN contract.contract_value IS 'Nilai Kontrak -- total termasuk PPN bila dokumen menyebutnya begitu';
COMMENT ON COLUMN contract.subtotal_value IS 'Subtotal';
COMMENT ON COLUMN contract.vat_value IS 'Nilai PPN';
COMMENT ON COLUMN contract.vat_percentage IS 'Persentase PPN -- apa adanya di dokumen';
COMMENT ON COLUMN contract.currency IS 'Mata Uang';
COMMENT ON COLUMN contract.payment_mechanism IS 'Cara Pembayaran';
COMMENT ON COLUMN contract.penalty_terms IS 'Ketentuan Denda';
COMMENT ON COLUMN contract.bast_terms IS 'Syarat Lampiran BAST -- ringkasan; rincian per syarat ada di tabel Syarat Kontrak';
COMMENT ON COLUMN contract.bank_name IS 'Nama Bank';
COMMENT ON COLUMN contract.bank_account_number IS 'Nomor Rekening';
COMMENT ON COLUMN contract.bank_account_name IS 'Nama Pemilik Rekening';
COMMENT ON COLUMN contract.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN contract.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Pihak Kontrak
-- Pihak penandatangan kontrak seperti tertulis saat diteken -- bukan data master.
-- Satu orang bisa muncul di banyak baris karena menandatangani banyak dokumen.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS contract_party (
    id                         bigserial PRIMARY KEY,
    contract_id                integer NOT NULL REFERENCES contract(id) ON DELETE CASCADE,
    role                       text NOT NULL,
    party_label_text           text,
    org_name_text              text NOT NULL,
    signer_name                text,
    signer_title               text,
    org_address_text           text,
    mybhakti_party_ref         text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (contract_id, role),
    CONSTRAINT contract_party_role_valid CHECK (role IN ('pemberi_kerja', 'pelaksana'))
);
CREATE INDEX IF NOT EXISTS idx_contract_party_contract_id ON contract_party(contract_id);
DROP TRIGGER IF EXISTS trg_contract_party_updated_at ON contract_party;
CREATE TRIGGER trg_contract_party_updated_at BEFORE UPDATE ON contract_party
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE contract_party IS 'Pihak Kontrak -- Pihak penandatangan kontrak seperti tertulis saat diteken -- bukan data master. Satu orang bisa muncul di banyak baris karena menandatangani banyak dokumen.';
COMMENT ON COLUMN contract_party.contract_id IS 'ID Kontrak';
COMMENT ON COLUMN contract_party.role IS 'Peran -- pemberi_kerja = pihak yang memberi pekerjaan/membayar; pelaksana = pihak yang melaksanakan pekerjaan. Ditentukan dari bukti rekening/penunjukan dan identitas pihak, bukan sekadar sebutan ''Pihak Pertama/Kedua''';
COMMENT ON COLUMN contract_party.party_label_text IS 'Sebutan di Dokumen -- mis. ''PIHAK PERTAMA'' -- sebutan ini bisa terbalik antar-format kontrak, karena itu disimpan terpisah dari peran';
COMMENT ON COLUMN contract_party.org_name_text IS 'Nama Instansi';
COMMENT ON COLUMN contract_party.signer_name IS 'Nama Penandatangan -- kosong bila tidak terbaca';
COMMENT ON COLUMN contract_party.signer_title IS 'Jabatan Penandatangan';
COMMENT ON COLUMN contract_party.org_address_text IS 'Alamat';
COMMENT ON COLUMN contract_party.mybhakti_party_ref IS 'Rujukan Pihak MyBhakti -- diisi n8n';
COMMENT ON COLUMN contract_party.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN contract_party.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Rincian Kontrak
-- BoQ kontrak/PKS: kewajiban ke pelanggan (arah dari_pelanggan) atau lingkup pekerjaan vendor/mitra (arah ke_vendor).
-- Sumber tunggal rincian pekerjaan untuk BAST.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
-- Kolom yang HANYA diisi PM: evidence_kind
CREATE TABLE IF NOT EXISTS contract_item (
    id                         bigserial PRIMARY KEY,
    contract_id                integer NOT NULL REFERENCES contract(id) ON DELETE CASCADE,
    line_no                    integer NOT NULL,
    category                   text,
    description                text NOT NULL,
    specification              text,
    quantity                   numeric(18,2),
    unit                       text,
    period                     text,
    unit_price                 numeric(18,2),
    line_total                 numeric(18,2),
    charge_type                text,
    remarks                    text,
    evidence_kind              text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (contract_id, line_no),
    CONSTRAINT contract_item_line_no_check CHECK (line_no > 0),
    CONSTRAINT contract_item_quantity_check CHECK (quantity >= 0),
    CONSTRAINT contract_item_unit_price_check CHECK (unit_price >= 0),
    CONSTRAINT contract_item_line_total_check CHECK (line_total >= 0),
    CONSTRAINT contract_item_charge_type_valid CHECK (charge_type IN ('otc', 'mrc', 'otc_dan_mrc')),
    CONSTRAINT contract_item_evidence_kind_valid CHECK (evidence_kind IN ('perangkat_ber_sn', 'material', 'lisensi', 'jasa', 'layanan_berkala'))
);
CREATE INDEX IF NOT EXISTS idx_contract_item_contract_id ON contract_item(contract_id);
DROP TRIGGER IF EXISTS trg_contract_item_updated_at ON contract_item;
CREATE TRIGGER trg_contract_item_updated_at BEFORE UPDATE ON contract_item
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE contract_item IS 'Rincian Kontrak -- BoQ kontrak/PKS: kewajiban ke pelanggan (arah dari_pelanggan) atau lingkup pekerjaan vendor/mitra (arah ke_vendor). Sumber tunggal rincian pekerjaan untuk BAST.';
COMMENT ON COLUMN contract_item.contract_id IS 'ID Kontrak';
COMMENT ON COLUMN contract_item.line_no IS 'No Urut -- urutan baca di dokumen';
COMMENT ON COLUMN contract_item.category IS 'Kelompok';
COMMENT ON COLUMN contract_item.description IS 'Uraian';
COMMENT ON COLUMN contract_item.specification IS 'Spesifikasi';
COMMENT ON COLUMN contract_item.quantity IS 'Volume';
COMMENT ON COLUMN contract_item.unit IS 'Satuan';
COMMENT ON COLUMN contract_item.period IS 'Periode';
COMMENT ON COLUMN contract_item.unit_price IS 'Harga Satuan -- selalu dikonfirmasi PM (hlm. 20)';
COMMENT ON COLUMN contract_item.line_total IS 'Jumlah Harga';
COMMENT ON COLUMN contract_item.charge_type IS 'Jenis Biaya -- dari judul kolom tabel tempat harganya tertulis, bukan tebakan. mrc = Harga Satuan adalah harga PER BULAN, jadi Jumlah Harga biasanya harga x volume x periode. Kosong bila tabel tidak menyebut OTC/MRC atau judulnya tidak jelas';
COMMENT ON COLUMN contract_item.remarks IS 'Keterangan';
COMMENT ON COLUMN contract_item.evidence_kind IS 'Jenis Bukti -- diputuskan PM bersama Network: menentukan foto apa yang wajib (Aturan Evidence). Parser tidak mengisinya';
COMMENT ON COLUMN contract_item.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN contract_item.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Syarat Kontrak
-- Aturan dari kontrak, bukan angka: lampiran wajib, syarat serah terima, boleh parsial (hlm.
-- 11).
-- Baris lampiran wajib adalah separuh checklist gabungan BAST.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS contract_requirement (
    id                         bigserial PRIMARY KEY,
    contract_id                integer NOT NULL REFERENCES contract(id) ON DELETE CASCADE,
    line_no                    integer NOT NULL,
    requirement_type           text NOT NULL,
    doc_kind                   text,
    requirement_text           text NOT NULL,
    clause_ref                 text,
    evidence_page              integer,
    evidence_quote             text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (contract_id, line_no),
    CONSTRAINT contract_requirement_line_no_check CHECK (line_no > 0),
    CONSTRAINT contract_requirement_requirement_type_valid CHECK (requirement_type IN ('lampiran_wajib', 'syarat_serah_terima', 'boleh_parsial')),
    CONSTRAINT contract_requirement_doc_kind_valid CHECK (doc_kind IN ('baut', 'bard', 'bapp', 'bapb', 'bast_vendor', 'surat_jalan', 'sertifikat_garansi', 'jaminan_pelaksanaan', 'laporan_pekerjaan', 'pemberitahuan_serah_terima', 'lainnya'))
);
CREATE INDEX IF NOT EXISTS idx_contract_requirement_contract_id ON contract_requirement(contract_id);
DROP TRIGGER IF EXISTS trg_contract_requirement_updated_at ON contract_requirement;
CREATE TRIGGER trg_contract_requirement_updated_at BEFORE UPDATE ON contract_requirement
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE contract_requirement IS 'Syarat Kontrak -- Aturan dari kontrak, bukan angka: lampiran wajib, syarat serah terima, boleh parsial (hlm. 11). Baris lampiran wajib adalah separuh checklist gabungan BAST.';
COMMENT ON COLUMN contract_requirement.contract_id IS 'ID Kontrak';
COMMENT ON COLUMN contract_requirement.line_no IS 'No Urut';
COMMENT ON COLUMN contract_requirement.requirement_type IS 'Jenis Syarat -- lampiran wajib / syarat serah terima / boleh parsial';
COMMENT ON COLUMN contract_requirement.doc_kind IS 'Jenis Dokumen -- kategori baku untuk baris lampiran_wajib; kosong untuk syarat non-dokumen seperti boleh_parsial';
COMMENT ON COLUMN contract_requirement.requirement_text IS 'Isi Syarat -- mis. ''Berita Acara Uji Terima''';
COMMENT ON COLUMN contract_requirement.clause_ref IS 'Pasal Rujukan -- mis. ''Pasal 9 ayat 2''';
COMMENT ON COLUMN contract_requirement.evidence_page IS 'Halaman -- halaman tempat syarat ini ditemukan';
COMMENT ON COLUMN contract_requirement.evidence_quote IS 'Kutipan Dokumen -- kutipan pendek agar PM tidak perlu membaca ulang kontrak (hlm. 11)';
COMMENT ON COLUMN contract_requirement.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN contract_requirement.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Ketentuan Pembayaran
-- Termin dan syarat pembayaran kontrak.
-- BAST sering per termin (WORKSHOP_SKEMA: kontrak -> BAST 1:N), jadi termin perlu ada sebelum skema BAST disepakati.
-- Baris tanpa Termin adalah syarat pembayaran umum (lampiran tagihan, rekening, back to back).
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS contract_payment_term (
    id                         bigserial PRIMARY KEY,
    contract_id                integer NOT NULL REFERENCES contract(id) ON DELETE CASCADE,
    line_no                    integer NOT NULL,
    term_text                  text NOT NULL,
    term_label_text            text,
    amount                     numeric(18,2),
    percentage_text            text,
    evidence_page              integer,
    evidence_quote             text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (contract_id, line_no),
    CONSTRAINT contract_payment_term_line_no_check CHECK (line_no > 0),
    CONSTRAINT contract_payment_term_amount_check CHECK (amount >= 0)
);
CREATE INDEX IF NOT EXISTS idx_contract_payment_term_contract_id ON contract_payment_term(contract_id);
DROP TRIGGER IF EXISTS trg_contract_payment_term_updated_at ON contract_payment_term;
CREATE TRIGGER trg_contract_payment_term_updated_at BEFORE UPDATE ON contract_payment_term
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE contract_payment_term IS 'Ketentuan Pembayaran -- Termin dan syarat pembayaran kontrak. BAST sering per termin (WORKSHOP_SKEMA: kontrak -> BAST 1:N), jadi termin perlu ada sebelum skema BAST disepakati. Baris tanpa Termin adalah syarat pembayaran umum (lampiran tagihan, rekening, back to back).';
COMMENT ON COLUMN contract_payment_term.contract_id IS 'ID Kontrak';
COMMENT ON COLUMN contract_payment_term.line_no IS 'No Urut -- urutan di daftar Ketentuan Pembayaran dokumen';
COMMENT ON COLUMN contract_payment_term.term_text IS 'Isi Ketentuan -- kalimat apa adanya';
COMMENT ON COLUMN contract_payment_term.term_label_text IS 'Termin -- sebutan termin seperti tertulis (''Termin I'', ''Uang Muka'', ''Pelunasan''); kosong bila baris ini bukan satu termin tertentu';
COMMENT ON COLUMN contract_payment_term.amount IS 'Nilai Termin -- hanya bila baris menyebut satu termin dengan tepat satu nominal Rp. Tidak pernah dihitung dari persentase atau dibagi dari total';
COMMENT ON COLUMN contract_payment_term.percentage_text IS 'Persentase -- apa adanya, mis. ''30%''';
COMMENT ON COLUMN contract_payment_term.evidence_page IS 'Halaman -- halaman tempat ketentuan ini ditemukan';
COMMENT ON COLUMN contract_payment_term.evidence_quote IS 'Kutipan Dokumen';
COMMENT ON COLUMN contract_payment_term.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN contract_payment_term.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Permintaan Pengadaan
-- Satu paket kebutuhan barang/jasa yang dimintakan penawaran ke vendor.
-- Lahir dari BoQ kontrak (pasca kontrak) atau dari estimasi tender (pra kontrak).
-- Ditulis oleh: mesin (pipeline) · pemilik: RPA Engineer
CREATE TABLE IF NOT EXISTS procurement_request (
    id                         bigserial PRIMARY KEY,
    request_number             text NOT NULL UNIQUE,
    mybhakti_project_ref       text NOT NULL,
    contract_id                integer REFERENCES contract(id) ON DELETE RESTRICT,
    title                      text NOT NULL,
    sourcing_stage             text NOT NULL,
    status                     text NOT NULL DEFAULT 'draf',
    requested_by               text,
    mybhakti_po_ref            text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT procurement_request_sourcing_stage_valid CHECK (sourcing_stage IN ('pra_kontrak', 'pasca_kontrak')),
    CONSTRAINT procurement_request_status_valid CHECK (status IN ('draf', 'spph_terkirim', 'penawaran_masuk', 'negosiasi', 'po_terbit', 'batal'))
);
CREATE INDEX IF NOT EXISTS idx_procurement_request_contract_id ON procurement_request(contract_id);
DROP TRIGGER IF EXISTS trg_procurement_request_updated_at ON procurement_request;
CREATE TRIGGER trg_procurement_request_updated_at BEFORE UPDATE ON procurement_request
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE procurement_request IS 'Permintaan Pengadaan -- Satu paket kebutuhan barang/jasa yang dimintakan penawaran ke vendor. Lahir dari BoQ kontrak (pasca kontrak) atau dari estimasi tender (pra kontrak).';
COMMENT ON COLUMN procurement_request.request_number IS 'Nomor Permintaan -- dari numbering service (dol-numbering); kunci anti-dobel';
COMMENT ON COLUMN procurement_request.mybhakti_project_ref IS 'Rujukan Proyek MyBhakti -- poros konteks: pengadaan bisa ada sebelum kontrak terbit';
COMMENT ON COLUMN procurement_request.contract_id IS 'ID Kontrak -- kosong pada tahap pra-kontrak; diisi n8n/PM setelah kontrak terbit';
COMMENT ON COLUMN procurement_request.title IS 'Judul Permintaan';
COMMENT ON COLUMN procurement_request.sourcing_stage IS 'Tahap';
COMMENT ON COLUMN procurement_request.status IS 'Status -- digerakkan n8n; satu-satunya pengubah status';
COMMENT ON COLUMN procurement_request.requested_by IS 'Diminta Oleh';
COMMENT ON COLUMN procurement_request.mybhakti_po_ref IS 'Rujukan PO MyBhakti -- diisi n8n setelah PO terbit';
COMMENT ON COLUMN procurement_request.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN procurement_request.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- BoQ Permintaan
-- Barang yang DIBELI (hlm.
-- 7), dipisah dari Rincian Kontrak (barang yang dijual).
-- Isi SPPH dan acuan banding harga.
-- Ditulis oleh: mesin (pipeline) · pemilik: RPA Engineer
-- Kolom yang HANYA diisi PM: evidence_kind
CREATE TABLE IF NOT EXISTS procurement_item (
    id                         bigserial PRIMARY KEY,
    procurement_request_id     integer NOT NULL REFERENCES procurement_request(id) ON DELETE CASCADE,
    line_no                    integer NOT NULL,
    item_name                  text NOT NULL,
    specification              text,
    quantity                   numeric(18,2),
    unit                       text,
    budget_unit_price          numeric(18,2),
    evidence_kind              text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (procurement_request_id, line_no),
    CONSTRAINT procurement_item_line_no_check CHECK (line_no > 0),
    CONSTRAINT procurement_item_quantity_check CHECK (quantity >= 0),
    CONSTRAINT procurement_item_budget_unit_price_check CHECK (budget_unit_price >= 0),
    CONSTRAINT procurement_item_evidence_kind_valid CHECK (evidence_kind IN ('perangkat_ber_sn', 'material', 'lisensi', 'jasa', 'layanan_berkala'))
);
CREATE INDEX IF NOT EXISTS idx_procurement_item_procurement_request_id ON procurement_item(procurement_request_id);
DROP TRIGGER IF EXISTS trg_procurement_item_updated_at ON procurement_item;
CREATE TRIGGER trg_procurement_item_updated_at BEFORE UPDATE ON procurement_item
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE procurement_item IS 'BoQ Permintaan -- Barang yang DIBELI (hlm. 7), dipisah dari Rincian Kontrak (barang yang dijual). Isi SPPH dan acuan banding harga.';
COMMENT ON COLUMN procurement_item.procurement_request_id IS 'ID Permintaan';
COMMENT ON COLUMN procurement_item.line_no IS 'No Urut';
COMMENT ON COLUMN procurement_item.item_name IS 'Nama Barang atau Jasa';
COMMENT ON COLUMN procurement_item.specification IS 'Spesifikasi';
COMMENT ON COLUMN procurement_item.quantity IS 'Volume';
COMMENT ON COLUMN procurement_item.unit IS 'Satuan';
COMMENT ON COLUMN procurement_item.budget_unit_price IS 'HPS Satuan -- harga perkiraan sendiri per satuan; pembanding penawaran vendor';
COMMENT ON COLUMN procurement_item.evidence_kind IS 'Jenis Bukti -- diputuskan PM bersama Network; menentukan Aturan Evidence saat barang diterima';
COMMENT ON COLUMN procurement_item.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN procurement_item.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Alokasi Kontrak Permintaan
-- Rekonsiliasi BoQ: barang beli mana yang memenuhi baris kontrak mana, berapa volume.
-- Satu baris kontrak '1 Paket' bisa dipenuhi 5 jenis barang beli (temuan BAST A).
-- Ditautkan PM; mesin hanya membaca.
-- Ditulis oleh: MANUSIA (PM) · pemilik: PM
CREATE TABLE IF NOT EXISTS contract_procurement_allocation (
    id                         bigserial PRIMARY KEY,
    contract_item_id           integer NOT NULL REFERENCES contract_item(id) ON DELETE RESTRICT,
    procurement_item_id        integer NOT NULL REFERENCES procurement_item(id) ON DELETE RESTRICT,
    allocated_quantity         numeric(18,2) NOT NULL,
    linked_by                  text,
    note                       text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (contract_item_id, procurement_item_id),
    CONSTRAINT contract_procurement_allocation_allocated_quantity_check CHECK (allocated_quantity > 0)
);
CREATE INDEX IF NOT EXISTS idx_contract_procurement_allocation_contract_item_id ON contract_procurement_allocation(contract_item_id);
CREATE INDEX IF NOT EXISTS idx_contract_procurement_allocation_procurement_item_id ON contract_procurement_allocation(procurement_item_id);
DROP TRIGGER IF EXISTS trg_contract_procurement_allocation_updated_at ON contract_procurement_allocation;
CREATE TRIGGER trg_contract_procurement_allocation_updated_at BEFORE UPDATE ON contract_procurement_allocation
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE contract_procurement_allocation IS 'Alokasi Kontrak Permintaan -- Rekonsiliasi BoQ: barang beli mana yang memenuhi baris kontrak mana, berapa volume. Satu baris kontrak ''1 Paket'' bisa dipenuhi 5 jenis barang beli (temuan BAST A). Ditautkan PM; mesin hanya membaca.';
COMMENT ON COLUMN contract_procurement_allocation.contract_item_id IS 'ID Rincian Kontrak';
COMMENT ON COLUMN contract_procurement_allocation.procurement_item_id IS 'ID BoQ Permintaan';
COMMENT ON COLUMN contract_procurement_allocation.allocated_quantity IS 'Volume Dialokasikan';
COMMENT ON COLUMN contract_procurement_allocation.linked_by IS 'Ditautkan Oleh';
COMMENT ON COLUMN contract_procurement_allocation.note IS 'Catatan';
COMMENT ON COLUMN contract_procurement_allocation.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN contract_procurement_allocation.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- SPPH
-- Surat Permintaan Penawaran Harga ke SATU vendor.
-- Isi redaksinya dicek PM sebelum dikirim (Disetujui Oleh); setelah terkirim tidak diubah, revisi = SPPH baru.
-- Ditulis oleh: mesin (pipeline) · pemilik: RPA Engineer
-- Kolom yang HANYA diisi PM: approved_by, approved_at
CREATE TABLE IF NOT EXISTS spph (
    id                         bigserial PRIMARY KEY,
    spph_number                text NOT NULL UNIQUE,
    procurement_request_id     integer NOT NULL REFERENCES procurement_request(id) ON DELETE RESTRICT,
    document_id                integer REFERENCES document(id) ON DELETE CASCADE,
    mybhakti_vendor_ref        text,
    vendor_name                text NOT NULL,
    vendor_email               text NOT NULL,
    issue_date                 date NOT NULL,
    response_deadline          date,
    email_thread_id            text UNIQUE,
    email_message_id           text,
    sent_at                    timestamptz,
    status                     text NOT NULL DEFAULT 'draf',
    approved_by                text,
    approved_at                timestamptz,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT spph_status_valid CHECK (status IN ('draf', 'terkirim', 'dibalas', 'tidak_dibalas', 'ditutup'))
);
CREATE INDEX IF NOT EXISTS idx_spph_procurement_request_id ON spph(procurement_request_id);
CREATE INDEX IF NOT EXISTS idx_spph_document_id ON spph(document_id);
DROP TRIGGER IF EXISTS trg_spph_updated_at ON spph;
CREATE TRIGGER trg_spph_updated_at BEFORE UPDATE ON spph
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE spph IS 'SPPH -- Surat Permintaan Penawaran Harga ke SATU vendor. Isi redaksinya dicek PM sebelum dikirim (Disetujui Oleh); setelah terkirim tidak diubah, revisi = SPPH baru.';
COMMENT ON COLUMN spph.spph_number IS 'Nomor SPPH -- dari numbering service; satu surat = satu vendor = satu nomor (template E)';
COMMENT ON COLUMN spph.procurement_request_id IS 'ID Permintaan';
COMMENT ON COLUMN spph.document_id IS 'ID Dokumen -- PDF SPPH hasil render, didaftarkan sebagai dokumen (doc_type spph) agar isi yang terkirim bisa direkonstruksi; snapshot, bukan tautan ke data hidup';
COMMENT ON COLUMN spph.mybhakti_vendor_ref IS 'Rujukan Vendor MyBhakti -- diisi n8n';
COMMENT ON COLUMN spph.vendor_name IS 'Nama Vendor';
COMMENT ON COLUMN spph.vendor_email IS 'Email Vendor';
COMMENT ON COLUMN spph.issue_date IS 'Tanggal Surat';
COMMENT ON COLUMN spph.response_deadline IS 'Batas Balasan';
COMMENT ON COLUMN spph.email_thread_id IS 'ID Thread Email -- Gmail threadId pengiriman; balasan di thread ini = calon SPH untuk SPPH ini. Thread hanya PETUNJUK relasi: n8n tetap mencocokkan vendor & nomor SPPH dirujuk';
COMMENT ON COLUMN spph.email_message_id IS 'ID Pesan Email';
COMMENT ON COLUMN spph.sent_at IS 'Waktu Kirim';
COMMENT ON COLUMN spph.status IS 'Status';
COMMENT ON COLUMN spph.approved_by IS 'Disetujui Oleh';
COMMENT ON COLUMN spph.approved_at IS 'Waktu Disetujui';
COMMENT ON COLUMN spph.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN spph.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- SPH Vendor
-- Surat penawaran harga (rantai hulu).
-- Satu baris per dokumen; revisi vendor adalah baris baru yang menunjuk pendahulunya.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS sph (
    id                         bigserial PRIMARY KEY,
    document_id                integer NOT NULL UNIQUE REFERENCES document(id) ON DELETE CASCADE,
    mybhakti_project_ref       text,
    mybhakti_vendor_ref        text,
    spph_id                    integer REFERENCES spph(id) ON DELETE RESTRICT,
    spph_number_ref_text       text,
    direction                  text,
    revision_no                integer NOT NULL DEFAULT 1,
    supersedes_sph_id          integer REFERENCES sph(id) ON DELETE RESTRICT,
    sph_number                 text,
    sph_date_text              text,
    sph_date                   date,
    project_name               text,
    client_name                text,
    vendor_name                text,
    vendor_address_text        text,
    vendor_contact_text        text,
    subtotal_value             numeric(18,2),
    vat_percentage             text,
    vat_value                  numeric(18,2),
    total_price                numeric(18,2),
    validity_text              text,
    payment_mechanism          text,
    currency                   char(3) NOT NULL DEFAULT 'IDR',
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT sph_direction_valid CHECK (direction IN ('masuk_dari_vendor', 'keluar_ke_pelanggan')),
    CONSTRAINT sph_revision_no_check CHECK (revision_no > 0),
    CONSTRAINT sph_subtotal_value_check CHECK (subtotal_value >= 0),
    CONSTRAINT sph_vat_value_check CHECK (vat_value >= 0),
    CONSTRAINT sph_total_price_check CHECK (total_price >= 0)
);
CREATE INDEX IF NOT EXISTS idx_sph_spph_id ON sph(spph_id);
CREATE INDEX IF NOT EXISTS idx_sph_supersedes_sph_id ON sph(supersedes_sph_id);
DROP TRIGGER IF EXISTS trg_sph_updated_at ON sph;
CREATE TRIGGER trg_sph_updated_at BEFORE UPDATE ON sph
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE sph IS 'SPH Vendor -- Surat penawaran harga (rantai hulu). Satu baris per dokumen; revisi vendor adalah baris baru yang menunjuk pendahulunya.';
COMMENT ON COLUMN sph.document_id IS 'ID Dokumen';
COMMENT ON COLUMN sph.mybhakti_project_ref IS 'Rujukan Proyek MyBhakti -- diisi n8n';
COMMENT ON COLUMN sph.mybhakti_vendor_ref IS 'Rujukan Vendor MyBhakti -- diisi n8n';
COMMENT ON COLUMN sph.spph_id IS 'ID SPPH -- diisi n8n dari thread email balasan; kosong bila SPH datang tanpa SPPH';
COMMENT ON COLUMN sph.spph_number_ref_text IS 'Nomor SPPH Dirujuk -- dibaca parser dari kalimat ''Merujuk Surat Permintaan ... Nomor ...''. Bila berbeda dari SPPH yang ditautkan n8n -> tanda untuk PM';
COMMENT ON COLUMN sph.direction IS 'Arah -- masuk_dari_vendor = penawaran ke BUT (bahan banding harga); keluar_ke_pelanggan = SPH terbitan BUT sendiri. Parser menandai bila penerbitnya BUT; n8n menimpa bila tahu lebih pasti';
COMMENT ON COLUMN sph.revision_no IS 'Revisi Ke -- 1 = penawaran pertama; naik tiap vendor mengirim revisi (setelah negosiasi)';
COMMENT ON COLUMN sph.supersedes_sph_id IS 'Menggantikan SPH -- SPH revisi menunjuk penawaran sebelumnya; diisi n8n';
COMMENT ON COLUMN sph.sph_number IS 'Nomor SPH';
COMMENT ON COLUMN sph.sph_date_text IS 'Tanggal SPH Tertulis';
COMMENT ON COLUMN sph.sph_date IS 'Tanggal SPH';
COMMENT ON COLUMN sph.project_name IS 'Perihal -- perihal / nama pekerjaan yang ditawarkan';
COMMENT ON COLUMN sph.client_name IS 'Ditujukan Kepada -- instansi yang dituju surat';
COMMENT ON COLUMN sph.vendor_name IS 'Nama Vendor -- penerbit SPH seperti tertulis';
COMMENT ON COLUMN sph.vendor_address_text IS 'Alamat Vendor -- dari kop surat, apa adanya';
COMMENT ON COLUMN sph.vendor_contact_text IS 'Kontak Vendor -- telepon/email dari kop surat';
COMMENT ON COLUMN sph.subtotal_value IS 'Subtotal';
COMMENT ON COLUMN sph.vat_percentage IS 'Persentase PPN -- apa adanya di dokumen';
COMMENT ON COLUMN sph.vat_value IS 'Nilai PPN';
COMMENT ON COLUMN sph.total_price IS 'Total Penawaran -- grand total';
COMMENT ON COLUMN sph.validity_text IS 'Masa Berlaku -- masa berlaku penawaran';
COMMENT ON COLUMN sph.payment_mechanism IS 'Cara Pembayaran';
COMMENT ON COLUMN sph.currency IS 'Mata Uang';
COMMENT ON COLUMN sph.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN sph.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Rincian SPH
-- Baris penawaran vendor.
-- Banding harga = Rincian SPH dari beberapa vendor yang menunjuk BoQ Permintaan yang sama.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
-- Kolom yang HANYA diisi PM: procurement_item_id
CREATE TABLE IF NOT EXISTS sph_item (
    id                         bigserial PRIMARY KEY,
    sph_id                     integer NOT NULL REFERENCES sph(id) ON DELETE CASCADE,
    line_no                    integer NOT NULL,
    category                   text,
    description                text NOT NULL,
    specification              text,
    brand                      text,
    part_number                text,
    quantity                   numeric(18,2),
    unit                       text,
    period                     text,
    unit_price                 numeric(18,2),
    line_total                 numeric(18,2),
    charge_type                text,
    remarks                    text,
    procurement_item_id        integer REFERENCES procurement_item(id) ON DELETE RESTRICT,
    suggested_procurement_item_id integer,
    suggestion_label           text,
    suggestion_score           numeric(18,2),
    suggestion_reason          text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (sph_id, line_no),
    CONSTRAINT sph_item_line_no_check CHECK (line_no > 0),
    CONSTRAINT sph_item_quantity_check CHECK (quantity >= 0),
    CONSTRAINT sph_item_unit_price_check CHECK (unit_price >= 0),
    CONSTRAINT sph_item_line_total_check CHECK (line_total >= 0),
    CONSTRAINT sph_item_charge_type_valid CHECK (charge_type IN ('otc', 'mrc', 'otc_dan_mrc')),
    CONSTRAINT sph_item_suggestion_score_check CHECK (suggestion_score >= 0 AND suggestion_score <= 1)
);
CREATE INDEX IF NOT EXISTS idx_sph_item_sph_id ON sph_item(sph_id);
CREATE INDEX IF NOT EXISTS idx_sph_item_procurement_item_id ON sph_item(procurement_item_id);
DROP TRIGGER IF EXISTS trg_sph_item_updated_at ON sph_item;
CREATE TRIGGER trg_sph_item_updated_at BEFORE UPDATE ON sph_item
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE sph_item IS 'Rincian SPH -- Baris penawaran vendor. Banding harga = Rincian SPH dari beberapa vendor yang menunjuk BoQ Permintaan yang sama.';
COMMENT ON COLUMN sph_item.sph_id IS 'ID SPH';
COMMENT ON COLUMN sph_item.line_no IS 'No Urut -- urutan baca, bukan kolom ''No'' di dokumen';
COMMENT ON COLUMN sph_item.category IS 'Kelompok';
COMMENT ON COLUMN sph_item.description IS 'Uraian';
COMMENT ON COLUMN sph_item.specification IS 'Spesifikasi';
COMMENT ON COLUMN sph_item.brand IS 'Merek';
COMMENT ON COLUMN sph_item.part_number IS 'Nomor Part';
COMMENT ON COLUMN sph_item.quantity IS 'Volume';
COMMENT ON COLUMN sph_item.unit IS 'Satuan';
COMMENT ON COLUMN sph_item.period IS 'Periode';
COMMENT ON COLUMN sph_item.unit_price IS 'Harga Satuan -- selalu dikonfirmasi PM (hlm. 20)';
COMMENT ON COLUMN sph_item.line_total IS 'Jumlah Harga';
COMMENT ON COLUMN sph_item.charge_type IS 'Jenis Biaya -- dari judul kolom tabel tempat harganya tertulis, bukan tebakan. mrc = Harga Satuan adalah harga PER BULAN, jadi Jumlah Harga biasanya harga x volume x periode. Kosong bila tabel tidak menyebut OTC/MRC atau judulnya tidak jelas';
COMMENT ON COLUMN sph_item.remarks IS 'Keterangan';
COMMENT ON COLUMN sph_item.procurement_item_id IS 'ID BoQ Permintaan -- barang permintaan yang ditawar baris ini; dasar tabel banding harga antar-vendor. Dicocokkan PM (nama item vendor jarang sama dengan nama permintaan); proses ulang parser tidak menyentuhnya';
COMMENT ON COLUMN sph_item.suggested_procurement_item_id IS 'ID Saran BoQ Permintaan -- Id BoQ Permintaan yang disarankan endpoint saran-tautan dol-parser; kosong bila tidak ada kandidat yang cukup mirip';
COMMENT ON COLUMN sph_item.suggestion_label IS 'Saran BoQ Permintaan -- ''No <urut> · <nama barang>'' supaya PM bisa membaca saran tanpa membuka tabel lain';
COMMENT ON COLUMN sph_item.suggestion_score IS 'Skor Saran -- 0-1; kemiripan, bukan peluang benar';
COMMENT ON COLUMN sph_item.suggestion_reason IS 'Alasan Saran -- sinyal yang cocok, mis. ''part number sama; uraian 82% mirip''';
COMMENT ON COLUMN sph_item.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN sph_item.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Negosiasi
-- Satu ronde negosiasi atas satu penawaran.
-- Hasilnya biasanya SPH revisi (baris sph baru dengan revision_no + 1) lalu PO di MyBhakti.
-- Ditulis oleh: mesin (pipeline) · pemilik: RPA Engineer
-- Kolom yang HANYA diisi PM: decided_by, decided_at, decision_note
CREATE TABLE IF NOT EXISTS negotiation (
    id                         bigserial PRIMARY KEY,
    sph_id                     integer NOT NULL REFERENCES sph(id) ON DELETE RESTRICT,
    round_no                   integer NOT NULL,
    document_id                integer REFERENCES document(id) ON DELETE CASCADE,
    ba_nego_number             text UNIQUE,
    negotiation_date           date,
    initial_total              numeric(18,2),
    agreed_total               numeric(18,2),
    agreed_terms               text,
    status                     text NOT NULL DEFAULT 'berjalan',
    decided_by                 text,
    decided_at                 timestamptz,
    decision_note              text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (sph_id, round_no),
    CONSTRAINT negotiation_round_no_check CHECK (round_no > 0),
    CONSTRAINT negotiation_initial_total_check CHECK (initial_total >= 0),
    CONSTRAINT negotiation_agreed_total_check CHECK (agreed_total >= 0),
    CONSTRAINT negotiation_status_valid CHECK (status IN ('berjalan', 'disepakati', 'gagal'))
);
CREATE INDEX IF NOT EXISTS idx_negotiation_sph_id ON negotiation(sph_id);
CREATE INDEX IF NOT EXISTS idx_negotiation_document_id ON negotiation(document_id);
DROP TRIGGER IF EXISTS trg_negotiation_updated_at ON negotiation;
CREATE TRIGGER trg_negotiation_updated_at BEFORE UPDATE ON negotiation
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE negotiation IS 'Negosiasi -- Satu ronde negosiasi atas satu penawaran. Hasilnya biasanya SPH revisi (baris sph baru dengan revision_no + 1) lalu PO di MyBhakti.';
COMMENT ON COLUMN negotiation.sph_id IS 'ID SPH';
COMMENT ON COLUMN negotiation.round_no IS 'Ronde';
COMMENT ON COLUMN negotiation.document_id IS 'ID Dokumen -- BA Negosiasi (doc_type ba_nego) bila ada';
COMMENT ON COLUMN negotiation.ba_nego_number IS 'Nomor BA Nego';
COMMENT ON COLUMN negotiation.negotiation_date IS 'Tanggal Negosiasi';
COMMENT ON COLUMN negotiation.initial_total IS 'Nilai Awal';
COMMENT ON COLUMN negotiation.agreed_total IS 'Nilai Disepakati';
COMMENT ON COLUMN negotiation.agreed_terms IS 'Ketentuan Disepakati';
COMMENT ON COLUMN negotiation.status IS 'Status';
COMMENT ON COLUMN negotiation.decided_by IS 'Diputuskan Oleh';
COMMENT ON COLUMN negotiation.decided_at IS 'Waktu Diputuskan';
COMMENT ON COLUMN negotiation.decision_note IS 'Catatan Keputusan';
COMMENT ON COLUMN negotiation.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN negotiation.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Temuan Konsistensi
-- Hasil cek konsistensi satu kontrak pelanggan terhadap BoQ Permintaan, SPH vendor, dan BA Nego yang sudah DITAUTKAN (tautan PM, bukan saran mesin).
-- Ditulis mesin setiap kali pemeriksaan dipicu; temuan yang tidak muncul lagi dihapus.
-- Temuan bukan keputusan: PM yang menilai apakah selisihnya wajar.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS consistency_finding (
    id                         bigserial PRIMARY KEY,
    contract_id                integer NOT NULL REFERENCES contract(id) ON DELETE CASCADE,
    finding_key                text NOT NULL,
    rule                       text NOT NULL,
    severity                   text NOT NULL,
    subject_text               text,
    message                    text NOT NULL,
    expected_text              text,
    actual_text                text,
    rule_version               text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (contract_id, finding_key),
    CONSTRAINT consistency_finding_rule_valid CHECK (rule IN ('item_kontrak_belum_diadakan', 'volume_alokasi_kurang', 'volume_alokasi_lebih', 'boq_belum_ada_penawaran', 'volume_sph_kurang', 'harga_beli_di_atas_harga_jual', 'harga_di_atas_hps', 'nego_di_atas_penawaran', 'mata_uang_berbeda')),
    CONSTRAINT consistency_finding_severity_valid CHECK (severity IN ('galat', 'peringatan', 'informasi'))
);
CREATE INDEX IF NOT EXISTS idx_consistency_finding_contract_id ON consistency_finding(contract_id);
DROP TRIGGER IF EXISTS trg_consistency_finding_updated_at ON consistency_finding;
CREATE TRIGGER trg_consistency_finding_updated_at BEFORE UPDATE ON consistency_finding
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE consistency_finding IS 'Temuan Konsistensi -- Hasil cek konsistensi satu kontrak pelanggan terhadap BoQ Permintaan, SPH vendor, dan BA Nego yang sudah DITAUTKAN (tautan PM, bukan saran mesin). Ditulis mesin setiap kali pemeriksaan dipicu; temuan yang tidak muncul lagi dihapus. Temuan bukan keputusan: PM yang menilai apakah selisihnya wajar.';
COMMENT ON COLUMN consistency_finding.contract_id IS 'ID Kontrak';
COMMENT ON COLUMN consistency_finding.finding_key IS 'Kunci Temuan -- aturan + Id baris yang diperiksa, mis. ''volume_sph_kurang:sph_item=45''. Tetap sama di setiap pemeriksaan ulang, jadi temuan yang sudah beres terhapus';
COMMENT ON COLUMN consistency_finding.rule IS 'Aturan';
COMMENT ON COLUMN consistency_finding.severity IS 'Tingkat';
COMMENT ON COLUMN consistency_finding.subject_text IS 'Yang Diperiksa -- baris yang ditemukan bermasalah, mis. ''Rincian SPH No 2 · Switch 24 port''';
COMMENT ON COLUMN consistency_finding.message IS 'Temuan';
COMMENT ON COLUMN consistency_finding.expected_text IS 'Acuan -- nilai di sisi kontrak / BoQ / SPH acuan';
COMMENT ON COLUMN consistency_finding.actual_text IS 'Nilai Diperiksa -- nilai di dokumen yang diperiksa';
COMMENT ON COLUMN consistency_finding.rule_version IS 'Versi Aturan';
COMMENT ON COLUMN consistency_finding.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN consistency_finding.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Kunjungan Lapangan
-- Satu kiriman ODK = satu lokasi per kunjungan.
-- Induk semua unit dan berkas bukti.
-- Ditulis oleh: mesin (pipeline) · pemilik: Network Engineer
CREATE TABLE IF NOT EXISTS site_visit (
    id                         bigserial PRIMARY KEY,
    odk_instance_id            text NOT NULL UNIQUE,
    mybhakti_project_ref       text NOT NULL,
    contract_id                integer REFERENCES contract(id) ON DELETE RESTRICT,
    activity_type              text NOT NULL,
    site_name                  text,
    gps_lat                    numeric(9,6),
    gps_lon                    numeric(9,6),
    gps_accuracy_m             numeric(18,2),
    visited_at                 timestamptz NOT NULL,
    technician_name            text,
    pic_name                   text,
    technician_signature_url   text,
    pic_signature_url          text,
    odk_form_id                text,
    odk_form_version           text,
    auto_check_notes           text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT site_visit_activity_type_valid CHECK (activity_type IN ('pengadaan', 'instalasi', 'pemeliharaan')),
    CONSTRAINT site_visit_gps_accuracy_m_check CHECK (gps_accuracy_m >= 0)
);
CREATE INDEX IF NOT EXISTS idx_site_visit_contract_id ON site_visit(contract_id);
DROP TRIGGER IF EXISTS trg_site_visit_updated_at ON site_visit;
CREATE TRIGGER trg_site_visit_updated_at BEFORE UPDATE ON site_visit
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE site_visit IS 'Kunjungan Lapangan -- Satu kiriman ODK = satu lokasi per kunjungan. Induk semua unit dan berkas bukti.';
COMMENT ON COLUMN site_visit.odk_instance_id IS 'ID Kiriman ODK -- instanceID kiriman ODK Central; sinkron ulang memperbarui baris yang sama';
COMMENT ON COLUMN site_visit.mybhakti_project_ref IS 'Rujukan Proyek MyBhakti -- dipilih teknisi dari daftar (Entity ODK yang diunggah n8n), bukan diketik';
COMMENT ON COLUMN site_visit.contract_id IS 'ID Kontrak -- kosong bila kontrak belum ada (pengadaan pra-kontrak)';
COMMENT ON COLUMN site_visit.activity_type IS 'Jenis Kegiatan';
COMMENT ON COLUMN site_visit.site_name IS 'Nama Lokasi -- BAST B mengelompokkan bukti per OPD';
COMMENT ON COLUMN site_visit.gps_lat IS 'Lintang -- geopoint ODK saat kirim, bukan stempel foto';
COMMENT ON COLUMN site_visit.gps_lon IS 'Bujur';
COMMENT ON COLUMN site_visit.gps_accuracy_m IS 'Akurasi GPS Meter';
COMMENT ON COLUMN site_visit.visited_at IS 'Waktu Kunjungan';
COMMENT ON COLUMN site_visit.technician_name IS 'Teknisi';
COMMENT ON COLUMN site_visit.pic_name IS 'PIC Lokasi';
COMMENT ON COLUMN site_visit.technician_signature_url IS 'TTD Teknisi';
COMMENT ON COLUMN site_visit.pic_signature_url IS 'TTD PIC';
COMMENT ON COLUMN site_visit.odk_form_id IS 'ID Formulir ODK';
COMMENT ON COLUMN site_visit.odk_form_version IS 'Versi Formulir ODK -- versi XLSForm saat kiriman dibuat; aturan evidence yang berlaku saat itu';
COMMENT ON COLUMN site_visit.auto_check_notes IS 'Catatan Cek Otomatis';
COMMENT ON COLUMN site_visit.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN site_visit.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Unit Evidence
-- Satu unit yang dibuktikan: satu perangkat, satu roll, satu lisensi, satu periode.
-- Verifikasi PM per unit, bukan per foto.
-- Ditulis oleh: mesin (pipeline) · pemilik: Network Engineer
-- Kolom yang HANYA diisi PM: review_status, reviewed_by, reviewed_at, review_note
CREATE TABLE IF NOT EXISTS evidence_unit (
    id                         bigserial PRIMARY KEY,
    site_visit_id              integer NOT NULL REFERENCES site_visit(id) ON DELETE CASCADE,
    odk_row_id                 text NOT NULL UNIQUE,
    procurement_item_id        integer REFERENCES procurement_item(id) ON DELETE RESTRICT,
    contract_item_id           integer REFERENCES contract_item(id) ON DELETE RESTRICT,
    component_label            text,
    serial_number              text,
    mac_address                text,
    brand_model                text,
    service_period             text,
    auto_check_notes           text,
    review_status              text NOT NULL DEFAULT 'menunggu',
    reviewed_by                text,
    reviewed_at                timestamptz,
    review_note                text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT evidence_unit_review_status_valid CHECK (review_status IN ('menunggu', 'diterima', 'ditolak'))
);
CREATE INDEX IF NOT EXISTS idx_evidence_unit_site_visit_id ON evidence_unit(site_visit_id);
CREATE INDEX IF NOT EXISTS idx_evidence_unit_procurement_item_id ON evidence_unit(procurement_item_id);
CREATE INDEX IF NOT EXISTS idx_evidence_unit_contract_item_id ON evidence_unit(contract_item_id);
DROP TRIGGER IF EXISTS trg_evidence_unit_updated_at ON evidence_unit;
CREATE TRIGGER trg_evidence_unit_updated_at BEFORE UPDATE ON evidence_unit
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE evidence_unit IS 'Unit Evidence -- Satu unit yang dibuktikan: satu perangkat, satu roll, satu lisensi, satu periode. Verifikasi PM per unit, bukan per foto.';
COMMENT ON COLUMN evidence_unit.site_visit_id IS 'ID Kunjungan';
COMMENT ON COLUMN evidence_unit.odk_row_id IS 'ID Baris ODK -- id baris repeat-group di ODK; kunci anti-dobel';
COMMENT ON COLUMN evidence_unit.procurement_item_id IS 'ID BoQ Permintaan -- barang yang diterima (BAST vendor)';
COMMENT ON COLUMN evidence_unit.contract_item_id IS 'ID Rincian Kontrak -- baris kontrak yang dibuktikan (BAST pelanggan); minimal satu dari dua rujukan terisi, kecuali jasa tanpa BoQ';
COMMENT ON COLUMN evidence_unit.component_label IS 'Komponen -- mis. ''Switch 24 port''';
COMMENT ON COLUMN evidence_unit.serial_number IS 'Nomor Seri -- hasil scan barcode di ODK, bukan ketikan; diperiksa unik lintas proyek';
COMMENT ON COLUMN evidence_unit.mac_address IS 'Alamat MAC';
COMMENT ON COLUMN evidence_unit.brand_model IS 'Merek Model';
COMMENT ON COLUMN evidence_unit.service_period IS 'Periode Layanan -- untuk layanan berkala, mis. ''2026-03''';
COMMENT ON COLUMN evidence_unit.auto_check_notes IS 'Catatan Cek Otomatis';
COMMENT ON COLUMN evidence_unit.review_status IS 'Status Review -- ditolak = teknisi harus mengulang; alasannya di Catatan Review';
COMMENT ON COLUMN evidence_unit.reviewed_by IS 'Diperiksa Oleh';
COMMENT ON COLUMN evidence_unit.reviewed_at IS 'Waktu Diperiksa';
COMMENT ON COLUMN evidence_unit.review_note IS 'Catatan Review';
COMMENT ON COLUMN evidence_unit.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN evidence_unit.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Berkas Evidence
-- Satu foto atau dokumen dari lapangan.
-- Lampiran wajib kontrak yang berupa dokumen (laporan bulanan, BA uji terima) masuk ke sini dengan Jenis Berkas dokumen/laporan.
-- Ditulis oleh: mesin (pipeline) · pemilik: Network Engineer
-- Kolom yang HANYA diisi PM: review_status, reviewed_by, reviewed_at, review_note
CREATE TABLE IF NOT EXISTS evidence_file (
    id                         bigserial PRIMARY KEY,
    site_visit_id              integer NOT NULL REFERENCES site_visit(id) ON DELETE CASCADE,
    evidence_unit_id           integer REFERENCES evidence_unit(id) ON DELETE CASCADE,
    requirement_id             integer REFERENCES contract_requirement(id) ON DELETE RESTRICT,
    odk_attachment_name        text NOT NULL,
    shot_type                  text NOT NULL,
    file_url                   text NOT NULL,
    file_sha256                text,
    mime_type                  text,
    file_size_bytes            integer,
    taken_at                   timestamptz,
    exif_lat                   numeric(9,6),
    exif_lon                   numeric(9,6),
    decoded_sn                 text,
    sharpness_score            numeric(18,2),
    auto_check_notes           text,
    review_status              text NOT NULL DEFAULT 'menunggu',
    reviewed_by                text,
    reviewed_at                timestamptz,
    review_note                text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (site_visit_id, odk_attachment_name),
    CONSTRAINT evidence_file_shot_type_valid CHECK (shot_type IN ('label_kardus', 'label_sn', 'kelengkapan', 'terpasang', 'proses_pasang', 'hasil_uji', 'lokasi_luas', 'bersama_pic', 'screenshot', 'laporan', 'dokumen')),
    CONSTRAINT evidence_file_file_size_bytes_check CHECK (file_size_bytes >= 0),
    CONSTRAINT evidence_file_sharpness_score_check CHECK (sharpness_score >= 0),
    CONSTRAINT evidence_file_review_status_valid CHECK (review_status IN ('menunggu', 'diterima', 'ditolak'))
);
CREATE INDEX IF NOT EXISTS idx_evidence_file_site_visit_id ON evidence_file(site_visit_id);
CREATE INDEX IF NOT EXISTS idx_evidence_file_evidence_unit_id ON evidence_file(evidence_unit_id);
CREATE INDEX IF NOT EXISTS idx_evidence_file_requirement_id ON evidence_file(requirement_id);
DROP TRIGGER IF EXISTS trg_evidence_file_updated_at ON evidence_file;
CREATE TRIGGER trg_evidence_file_updated_at BEFORE UPDATE ON evidence_file
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE evidence_file IS 'Berkas Evidence -- Satu foto atau dokumen dari lapangan. Lampiran wajib kontrak yang berupa dokumen (laporan bulanan, BA uji terima) masuk ke sini dengan Jenis Berkas dokumen/laporan.';
COMMENT ON COLUMN evidence_file.site_visit_id IS 'ID Kunjungan';
COMMENT ON COLUMN evidence_file.evidence_unit_id IS 'ID Unit Evidence -- kosong untuk foto kegiatan per lokasi (jasa instalasi)';
COMMENT ON COLUMN evidence_file.requirement_id IS 'ID Syarat Kontrak -- lampiran wajib kontrak yang dipenuhi berkas ini (BA uji terima, surat jalan)';
COMMENT ON COLUMN evidence_file.odk_attachment_name IS 'Nama Lampiran ODK -- kunci anti-dobel bersama ID Kunjungan';
COMMENT ON COLUMN evidence_file.shot_type IS 'Jenis Berkas';
COMMENT ON COLUMN evidence_file.file_url IS 'Tautan Berkas -- object storage (S3/MinIO/Drive), bukan lampiran NocoDB; URL tidak publik';
COMMENT ON COLUMN evidence_file.file_sha256 IS 'Sidik Berkas -- berkas yang sama di dua unit terlihat';
COMMENT ON COLUMN evidence_file.mime_type IS 'Tipe Berkas';
COMMENT ON COLUMN evidence_file.file_size_bytes IS 'Ukuran Byte';
COMMENT ON COLUMN evidence_file.taken_at IS 'Waktu Ambil -- EXIF bila ada, else waktu kirim';
COMMENT ON COLUMN evidence_file.exif_lat IS 'Lintang EXIF -- sering kosong: aplikasi pesan membuang EXIF';
COMMENT ON COLUMN evidence_file.exif_lon IS 'Bujur EXIF';
COMMENT ON COLUMN evidence_file.decoded_sn IS 'SN Terbaca dari Foto -- hasil decode barcode, dibandingkan dengan Nomor Seri unit (deterministik)';
COMMENT ON COLUMN evidence_file.sharpness_score IS 'Skor Ketajaman -- variance of Laplacian; rendah = calon buram, PM yang memutuskan';
COMMENT ON COLUMN evidence_file.auto_check_notes IS 'Catatan Cek Otomatis';
COMMENT ON COLUMN evidence_file.review_status IS 'Status Review -- ditolak = teknisi harus mengulang; alasannya di Catatan Review';
COMMENT ON COLUMN evidence_file.reviewed_by IS 'Diperiksa Oleh';
COMMENT ON COLUMN evidence_file.reviewed_at IS 'Waktu Diperiksa';
COMMENT ON COLUMN evidence_file.review_note IS 'Catatan Review';
COMMENT ON COLUMN evidence_file.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN evidence_file.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Aturan Evidence
-- Foto apa yang wajib, berapa, per apa -- sebagai DATA yang dirawat Network Engineer.
-- Dipakai n8n/compiler untuk cek kelengkapan dan oleh XLSForm sebagai pilihan.
-- Ditulis oleh: MANUSIA (Network Engineer) · pemilik: Network Engineer
CREATE TABLE IF NOT EXISTS evidence_rule (
    id                         bigserial PRIMARY KEY,
    activity_type              text NOT NULL,
    evidence_kind              text,
    shot_type                  text NOT NULL,
    scope                      text NOT NULL,
    min_count                  integer NOT NULL DEFAULT 1,
    guidance                   text,
    active                     integer NOT NULL DEFAULT 1,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE NULLS NOT DISTINCT (activity_type, evidence_kind, shot_type),
    CONSTRAINT evidence_rule_activity_type_valid CHECK (activity_type IN ('pengadaan', 'instalasi', 'pemeliharaan')),
    CONSTRAINT evidence_rule_evidence_kind_valid CHECK (evidence_kind IN ('perangkat_ber_sn', 'material', 'lisensi', 'jasa', 'layanan_berkala')),
    CONSTRAINT evidence_rule_shot_type_valid CHECK (shot_type IN ('label_kardus', 'label_sn', 'kelengkapan', 'terpasang', 'proses_pasang', 'hasil_uji', 'lokasi_luas', 'bersama_pic', 'screenshot', 'laporan', 'dokumen')),
    CONSTRAINT evidence_rule_scope_valid CHECK (scope IN ('unit', 'lokasi', 'periode')),
    CONSTRAINT evidence_rule_min_count_check CHECK (min_count > 0),
    CONSTRAINT evidence_rule_active_check CHECK (active IN (0, 1))
);
DROP TRIGGER IF EXISTS trg_evidence_rule_updated_at ON evidence_rule;
CREATE TRIGGER trg_evidence_rule_updated_at BEFORE UPDATE ON evidence_rule
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE evidence_rule IS 'Aturan Evidence -- Foto apa yang wajib, berapa, per apa -- sebagai DATA yang dirawat Network Engineer. Dipakai n8n/compiler untuk cek kelengkapan dan oleh XLSForm sebagai pilihan.';
COMMENT ON COLUMN evidence_rule.activity_type IS 'Jenis Kegiatan';
COMMENT ON COLUMN evidence_rule.evidence_kind IS 'Jenis Bukti -- kosong = aturan per lokasi yang berlaku untuk semua jenis barang';
COMMENT ON COLUMN evidence_rule.shot_type IS 'Jenis Berkas';
COMMENT ON COLUMN evidence_rule.scope IS 'Berlaku Per';
COMMENT ON COLUMN evidence_rule.min_count IS 'Jumlah Minimal';
COMMENT ON COLUMN evidence_rule.guidance IS 'Panduan -- kalimat untuk teknisi di formulir ODK';
COMMENT ON COLUMN evidence_rule.active IS 'Aktif';
COMMENT ON COLUMN evidence_rule.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN evidence_rule.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Hasil Ekstraksi
-- Satu baris per field: nilai terbaca + bukti.
-- Antrean kerja PM.
-- Ditulis mesin saja; dokumen yang sudah mulai diperiksa PM tidak ditimpa otomatis.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS extracted_field (
    id                         bigserial PRIMARY KEY,
    document_id                integer NOT NULL REFERENCES document(id) ON DELETE CASCADE,
    field_path                 text NOT NULL,
    ai_value_text              text,
    evidence_page              integer,
    evidence_quote             text,
    evidence_score             numeric(18,2),
    confidence                 numeric(18,2),
    system_status              text NOT NULL,
    status_reason              text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (document_id, field_path),
    CONSTRAINT extracted_field_system_status_valid CHECK (system_status IN ('bukti_kuat', 'bukti_cukup', 'perlu_dicek', 'tidak_ada_di_dokumen', 'bertentangan', 'kosong'))
);
CREATE INDEX IF NOT EXISTS idx_extracted_field_document_id ON extracted_field(document_id);
DROP TRIGGER IF EXISTS trg_extracted_field_updated_at ON extracted_field;
CREATE TRIGGER trg_extracted_field_updated_at BEFORE UPDATE ON extracted_field
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE extracted_field IS 'Hasil Ekstraksi -- Satu baris per field: nilai terbaca + bukti. Antrean kerja PM. Ditulis mesin saja; dokumen yang sudah mulai diperiksa PM tidak ditimpa otomatis.';
COMMENT ON COLUMN extracted_field.document_id IS 'ID Dokumen';
COMMENT ON COLUMN extracted_field.field_path IS 'Nama Field -- mis. ''Nomor Kontrak Kerja'' atau ''List Item/Barang[0].Harga Satuan''';
COMMENT ON COLUMN extracted_field.ai_value_text IS 'Nilai Terbaca Sistem';
COMMENT ON COLUMN extracted_field.evidence_page IS 'Halaman Bukti -- dihitung sistem, bukan ditulis LLM';
COMMENT ON COLUMN extracted_field.evidence_quote IS 'Kutipan Bukti -- potongan teks dokumen tempat nilai ditemukan';
COMMENT ON COLUMN extracted_field.evidence_score IS 'Skor Bukti -- 0-1: seberapa persis nilai ditemukan di teks dokumen';
COMMENT ON COLUMN extracted_field.confidence IS 'Skor Keyakinan -- 0-1: gabungan Skor Bukti, mutu teks sumber, dan hasil aturan validasi. Untuk mengurutkan antrean PM dari yang paling berisiko; BUKAN persetujuan';
COMMENT ON COLUMN extracted_field.system_status IS 'Status Bukti -- saran sistem, BUKAN persetujuan. Yang diperiksa sistem hanya apakah nilai ada di dokumen, bukan apakah perannya benar';
COMMENT ON COLUMN extracted_field.status_reason IS 'Alasan Status -- kenapa sistem memberi Status Bukti ini, mis. aturan validasi yang dilanggar atau bacaan OCR kedua yang berbeda. Kosong bila tidak ada catatan';
COMMENT ON COLUMN extracted_field.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN extracted_field.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Keputusan PM
-- Keputusan PM per field (hlm.
-- 11 & 20).
-- Pipeline tidak pernah menulis ke sini.
-- Nilai yang boleh dipakai dokumen hilir hanya yang ada keputusannya di sini.
-- Ditulis oleh: MANUSIA (PM) · pemilik: PM
CREATE TABLE IF NOT EXISTS field_review (
    id                         bigserial PRIMARY KEY,
    document_id                integer NOT NULL REFERENCES document(id) ON DELETE RESTRICT,
    field_path                 text NOT NULL,
    extracted_field_id         integer REFERENCES extracted_field(id) ON DELETE RESTRICT,
    sph_item_id                integer REFERENCES sph_item(id) ON DELETE RESTRICT,
    contract_item_id           integer REFERENCES contract_item(id) ON DELETE RESTRICT,
    reviewed_ai_value_text     text,
    decision                   text NOT NULL,
    final_value_text           text,
    reviewed_by                text NOT NULL,
    reviewed_at                timestamptz NOT NULL,
    reviewer_note              text,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now(),
    UNIQUE (document_id, field_path),
    CONSTRAINT field_review_decision_valid CHECK (decision IN ('benar', 'dikoreksi', 'ditolak'))
);
CREATE INDEX IF NOT EXISTS idx_field_review_document_id ON field_review(document_id);
CREATE INDEX IF NOT EXISTS idx_field_review_extracted_field_id ON field_review(extracted_field_id);
CREATE INDEX IF NOT EXISTS idx_field_review_sph_item_id ON field_review(sph_item_id);
CREATE INDEX IF NOT EXISTS idx_field_review_contract_item_id ON field_review(contract_item_id);
DROP TRIGGER IF EXISTS trg_field_review_updated_at ON field_review;
CREATE TRIGGER trg_field_review_updated_at BEFORE UPDATE ON field_review
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE field_review IS 'Keputusan PM -- Keputusan PM per field (hlm. 11 & 20). Pipeline tidak pernah menulis ke sini. Nilai yang boleh dipakai dokumen hilir hanya yang ada keputusannya di sini.';
COMMENT ON COLUMN field_review.document_id IS 'ID Dokumen -- dokumen dengan keputusan PM tidak boleh terhapus diam-diam';
COMMENT ON COLUMN field_review.field_path IS 'Nama Field';
COMMENT ON COLUMN field_review.extracted_field_id IS 'ID Hasil Ekstraksi -- keputusan per field; kosong untuk keputusan per baris rincian';
COMMENT ON COLUMN field_review.sph_item_id IS 'ID Rincian SPH -- keputusan satu baris penawaran di grid verifikasi SPH; Nama Field menunjuk barisnya, mis. ''Daftar Penawaran Harga[2]''';
COMMENT ON COLUMN field_review.contract_item_id IS 'ID Rincian Kontrak -- keputusan satu baris BoQ kontrak; Nama Field menunjuk barisnya, mis. ''List Item/Barang[2]''';
COMMENT ON COLUMN field_review.reviewed_ai_value_text IS 'Nilai Sistem Saat Diperiksa -- nilai yang DILIHAT PM saat memutuskan; bila nilai sistem berubah, keputusan lama tidak berlaku untuk nilai baru';
COMMENT ON COLUMN field_review.decision IS 'Keputusan';
COMMENT ON COLUMN field_review.final_value_text IS 'Nilai Final -- wajib diisi bila dikoreksi';
COMMENT ON COLUMN field_review.reviewed_by IS 'Diperiksa Oleh';
COMMENT ON COLUMN field_review.reviewed_at IS 'Waktu Diperiksa';
COMMENT ON COLUMN field_review.reviewer_note IS 'Catatan PM';
COMMENT ON COLUMN field_review.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN field_review.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- Riwayat Pemrosesan
-- Jejak tiap pemrosesan -- dasar bukti 'Terukur' (hlm.
-- 21).
-- Hanya di PostgreSQL.
-- Ditulis oleh: mesin (pipeline) · pemilik: AI Engineer
CREATE TABLE IF NOT EXISTS extraction_run (
    id                         bigserial PRIMARY KEY,
    document_id                integer NOT NULL REFERENCES document(id) ON DELETE CASCADE,
    ocr_engine                 text,
    llm_model                  text,
    prompt_version             text,
    schema_version             text,
    llm_call_count             integer,
    parse_seconds              numeric(18,2),
    extract_seconds            numeric(18,2),
    validation_status          text,
    started_at                 timestamptz,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    updated_at                 timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_extraction_run_document_id ON extraction_run(document_id);
DROP TRIGGER IF EXISTS trg_extraction_run_updated_at ON extraction_run;
CREATE TRIGGER trg_extraction_run_updated_at BEFORE UPDATE ON extraction_run
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE extraction_run IS 'Riwayat Pemrosesan -- Jejak tiap pemrosesan -- dasar bukti ''Terukur'' (hlm. 21). Hanya di PostgreSQL.';
COMMENT ON COLUMN extraction_run.document_id IS 'ID Dokumen';
COMMENT ON COLUMN extraction_run.ocr_engine IS 'Mesin OCR';
COMMENT ON COLUMN extraction_run.llm_model IS 'Model LLM';
COMMENT ON COLUMN extraction_run.prompt_version IS 'Versi Prompt';
COMMENT ON COLUMN extraction_run.schema_version IS 'Versi Skema';
COMMENT ON COLUMN extraction_run.llm_call_count IS 'Jumlah Panggilan LLM';
COMMENT ON COLUMN extraction_run.parse_seconds IS 'Detik Pembacaan';
COMMENT ON COLUMN extraction_run.extract_seconds IS 'Detik Ekstraksi';
COMMENT ON COLUMN extraction_run.validation_status IS 'Status Validasi';
COMMENT ON COLUMN extraction_run.started_at IS 'Mulai';
COMMENT ON COLUMN extraction_run.created_at IS 'Dibuat -- UTC';
COMMENT ON COLUMN extraction_run.updated_at IS 'Diperbarui -- UTC, diperbarui trigger';

-- ---------------------------------------------------------------- verifikasi PM
-- Status verifikasi TIDAK disimpan sebagai kolom: ia turunan dari field_review.
-- Menyimpannya berarti ada dua sumber kebenaran yang bisa berbeda.

-- Keputusan per baris rincian (grid verifikasi SPH/kontrak, hlm. 14; tombol Cek Baris).
-- Nama Field menunjuk barisnya ("Daftar Penawaran Harga[2]"), jadi tidak cocok dengan Nama
-- Field sel mana pun. Nilai Sistem Saat Diperiksa = "Volume Satuan x Harga Satuan = Jumlah
-- Harga". Basi bila salah satunya kini berbeda dari baris rincian, atau bila tidak bisa
-- dibaca: keputusan lama tidak berlaku untuk nilai yang tidak pernah dilihat PM. Angka
-- dibandingkan sebagai angka (NocoDB bisa menulis 5000000 sebagai 5000000.00).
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
                        '^\s*(-?[0-9]+(?:\.[0-9]+)?)?\s(.*)\sx\s+(-?[0-9]+(?:\.[0-9]+)?)?'
                        '\s*=\s*(-?[0-9]+(?:\.[0-9]+)?)?\s*$') AS m,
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
LEFT JOIN document_review_status drs ON drs.document_id = c.document_id;
