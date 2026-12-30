# Kamus Data Delivery Ops Layer

Versi skema **companion-2026.12.2**. Dibangkitkan dari `dol_schema/model.py`, jadi jangan diedit tangan; ubah model lalu jalankan `python -m dol_schema --emit`.

Setiap tabel punya dua nama: **judul** berbahasa Indonesia (yang tampil di NocoDB) dan
**nama teknis** (dipakai kode, SQL, dan n8n). Setiap tabel juga punya kolom `id`,
`created_at`, `updated_at` yang diisi otomatis.

Data master klien, vendor, proyek, dan PO **tidak** ada di sini. Sumbernya MyBhakti
(briefing hlm. 7); yang disimpan hanya kolom rujukan `mybhakti_*_ref`.

## Daftar tabel

| Tabel | Nama teknis | Status | Pemilik | Diisi oleh | Di NocoDB |
|---|---|---|---|---|---|
| **Dokumen** | `document` | berlaku | AI Engineer | sistem | ya |
| **Kontrak** | `contract` | berlaku | AI Engineer | sistem | ya |
| **Pihak Kontrak** | `contract_party` | berlaku | AI Engineer | sistem | ya |
| **Rincian Kontrak** | `contract_item` | berlaku | AI Engineer | sistem | ya |
| **Syarat Kontrak** | `contract_requirement` | berlaku | AI Engineer | sistem | ya |
| **Ketentuan Pembayaran** | `contract_payment_term` | berlaku | AI Engineer | sistem | ya |
| **Permintaan Pengadaan** | `procurement_request` | berlaku | RPA Engineer | sistem | ya |
| **BoQ Permintaan** | `procurement_item` | berlaku | RPA Engineer | sistem | ya |
| **Alokasi Kontrak Permintaan** | `contract_procurement_allocation` | berlaku | PM | PM | ya |
| **SPPH** | `spph` | berlaku | RPA Engineer | sistem | ya |
| **SPH Vendor** | `sph` | berlaku | AI Engineer | sistem | ya |
| **Rincian SPH** | `sph_item` | berlaku | AI Engineer | sistem | ya |
| **Negosiasi** | `negotiation` | berlaku | RPA Engineer | sistem | ya |
| **Temuan Konsistensi** | `consistency_finding` | berlaku | AI Engineer | sistem | ya |
| **BAST** | `bast` | ditunda | AI Engineer | sistem | tidak |
| **Pihak BAST** | `bast_party` | ditunda | AI Engineer | sistem | tidak |
| **Rincian BAST** | `bast_item` | ditunda | AI Engineer | sistem | tidak |
| **Kondisi BAST** | `bast_condition` | ditunda | AI Engineer | sistem | tidak |
| **Draf BAST** | `bast_draft` | ditunda | RPA Engineer | sistem | tidak |
| **Kunjungan Lapangan** | `site_visit` | berlaku | Network Engineer | sistem | ya |
| **Unit Evidence** | `evidence_unit` | berlaku | Network Engineer | sistem | ya |
| **Berkas Evidence** | `evidence_file` | berlaku | Network Engineer | sistem | ya |
| **Aturan Evidence** | `evidence_rule` | berlaku | Network Engineer | Network Engineer | ya |
| **Hasil Ekstraksi** | `extracted_field` | berlaku | AI Engineer | sistem | ya |
| **Keputusan PM** | `field_review` | berlaku | PM | PM | ya |
| **Riwayat Pemrosesan** | `extraction_run` | berlaku | AI Engineer | sistem | tidak |

Urutan pengisian tabel yang berlaku (induk dulu): Dokumen → Kontrak → Pihak Kontrak → Rincian Kontrak → Syarat Kontrak → Ketentuan Pembayaran → Permintaan Pengadaan → BoQ Permintaan → Alokasi Kontrak Permintaan → SPPH → SPH Vendor → Rincian SPH → Negosiasi → Temuan Konsistensi → Kunjungan Lapangan → Unit Evidence → Berkas Evidence → Aturan Evidence → Hasil Ekstraksi → Keputusan PM → Riwayat Pemrosesan

## Cara PM memakai tabel ini di NocoDB

1. Buka **Hasil Ekstraksi**, saring per dokumen. Urutkan **Status Bukti**: kerjakan
   `bertentangan`, `tidak_ada_di_dokumen`, dan `perlu_dicek` lebih dulu. Kolom
   **Alasan Status** menyebut kenapa baris itu ditandai.
2. `bukti_kuat` artinya nilai itu **ditemukan** di dokumen, bukan berarti benar. Nomor
   kontrak yang salah bisa tetap `bukti_kuat` bila nomor lain di dokumen kebetulan sama.
   Harga dan klausul tetap wajib diperiksa (briefing hlm. 20).
3. Catat setiap keputusan di **Keputusan PM**: `benar`, `dikoreksi` (isi **Nilai Final**),
   atau `ditolak`. Isi **Nilai Sistem Saat Diperiksa** dengan nilai yang Anda lihat.
4. Begitu sebuah dokumen punya Keputusan PM, sistem tidak lagi menimpanya otomatis.

## Nilai yang boleh dipakai dokumen hilir

Penyusunan BAST (nanti) hanya membaca nilai yang sudah diputuskan PM `benar` atau
`dikoreksi` dan belum basi. Di PostgreSQL tersedia view `nilai_terverifikasi` untuk itu;
field yang belum diperiksa dianggap kosong, bukan diambil dari nilai sistem.

Keputusan **Cek Baris** di grid verifikasi berlaku untuk semua sel baris itu, kecuali sel
yang diputuskan sendiri. Koreksi per baris tidak dipakai untuk mengisi sel. Bila satu angka di
baris salah, koreksi sel itu sendiri.

## Tabel yang berlaku

### Kelompok: dokumen

Setiap berkas PDF yang masuk.

### Dokumen (`document`)

Setiap berkas yang masuk, apa pun jenisnya.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Nama Berkas**
- **Kunci anti-dobel:** Sidik Berkas
- **Induk:** -

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **Sidik Berkas** | `content_hash` | teks | ya | sistem | unik. sha256 isi berkas -- kunci anti-dobel; berkas yang sama diproses ulang memperbarui baris yang sama |
| **Jenis Dokumen** | `doc_type` | teks | ya | sistem | Pilihan: `kontrak`, `sph`, `bast`, `spph`, `ba_nego`. |
| **Nama Berkas** | `source_filename` | teks | ya | sistem |  |
| **Jumlah Halaman** | `page_count` | angka bulat |  | sistem |  |
| **Isi Dokumen** | `markdown` | teks |  | sistem | teks hasil pembacaan sistem, agar PM bisa membaca tanpa membuka PDF. Bagian yang rusak OCR bisa sudah dipoles mesin: PDF asli tetap acuan |
| **Catatan Validasi** | `validation_notes` | teks |  | sistem | peringatan tingkat dokumen, mis. salinan ganda atau jumlah item tidak sama dengan total |
| **Mutu Pembacaan** | `parse_quality` | teks |  | sistem | nilai mutu rata-rata dari mesin pembaca atas layout, OCR, dan teks. Ikut menilai layout: PDF digital yang teksnya utuh pun bisa bernilai cukup, jadi ini petunjuk, bukan ukuran salah baca. Kosong bila mesin tidak melaporkannya Pilihan: `buruk`, `cukup`, `baik`, `sangat_baik`. |

### Kelompok: kontrak

Kontrak/SPK dua arah (dari pelanggan maupun ke vendor/mitra), sumber semua BoQ dan aturan serah terima (briefing hlm. 3 & 11).

### Kontrak (`contract`)

Kontrak, SPK, atau PKS dua arah: dari pelanggan ke BUT maupun dari BUT ke vendor/mitra -- dibaca sekali, dipakai sepanjang proyek (hlm. 11).

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Nomor Kontrak**
- **Kunci anti-dobel:** ID Dokumen
- **Induk:** Dokumen

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Dokumen** | `document_id` | angka bulat | ya | sistem | unik. → Dokumen. satu kontrak = satu dokumen |
| **Rujukan Proyek MyBhakti** | `mybhakti_project_ref` | teks |  | sistem | proyek/deal di MyBhakti, diisi n8n -- pengikat semua dokumen satu proyek; sengaja bukan relasi (hlm. 7) |
| **Arah** | `direction` | teks |  | sistem | dari_pelanggan = kontrak/SPK dari klien ke BUT (BUT pelaksana); ke_vendor = PKS/SPK dari BUT ke vendor/mitra (BUT pemberi kerja) Pilihan: `dari_pelanggan`, `ke_vendor`. |
| **Jenis Kontrak** | `contract_type` | teks |  | sistem | bentuk dokumen dasar Pilihan: `nota_pesanan`, `surat_pesanan`, `spk`, `kontrak_kerja_sama`, `pks`, `lainnya`. |
| **Nomor Kontrak** | `contract_number` | teks |  | sistem | nomor resmi kontrak / SPK / PKS |
| **Nomor Registrasi Internal** | `contract_number_internal` | teks |  | sistem | nomor registrasi internal BUT |
| **Nama Pekerjaan** | `work_title` | teks |  | sistem | judul pengadaan / lingkup pekerjaan |
| **Lokasi** | `location_text` | teks |  | sistem | kota/lokasi seperti tertulis di kontrak (tempat dibuat atau pelaksanaan) |
| **Lokasi Pelaksanaan** | `work_location_text` | teks |  | sistem | lokasi instalasi/pelaksanaan pekerjaan di lapangan (acuan ODK); terpisah dari kota penandatanganan |
| **Tanggal Kontrak Tertulis** | `contract_date_text` | teks |  | sistem | apa adanya di dokumen |
| **Tanggal Kontrak** | `contract_date` | tanggal |  | sistem | hasil baca; kosong bila ragu |
| **Tanggal Mulai Tertulis** | `start_date_text` | teks |  | sistem |  |
| **Tanggal Mulai** | `start_date` | tanggal |  | sistem |  |
| **Tanggal Selesai Tertulis** | `end_date_text` | teks |  | sistem |  |
| **Tanggal Selesai** | `end_date` | tanggal |  | sistem |  |
| **Batas Delivery Tertulis** | `delivery_deadline_text` | teks |  | sistem | tenggat penyerahan/delivery pekerjaan apa adanya di kontrak |
| **Batas Delivery** | `delivery_deadline` | tanggal |  | sistem | hasil baca tanggal batas delivery; terpisah dari Tanggal Selesai masa layanan/MRC |
| **Jangka Waktu** | `duration_text` | teks |  | sistem | mis. '30 hari kalender' |
| **Nilai Kontrak** | `contract_value` | angka |  | sistem | total termasuk PPN bila dokumen menyebutnya begitu |
| **Subtotal** | `subtotal_value` | angka |  | sistem |  |
| **Nilai PPN** | `vat_value` | angka |  | sistem |  |
| **Persentase PPN** | `vat_percentage` | teks |  | sistem | apa adanya di dokumen |
| **Mata Uang** | `currency` | kode 3 huruf | ya | sistem |  |
| **Cara Pembayaran** | `payment_mechanism` | teks |  | sistem |  |
| **Ketentuan Denda** | `penalty_terms` | teks |  | sistem |  |
| **Syarat Lampiran BAST** | `bast_terms` | teks |  | sistem | ringkasan; rincian per syarat ada di tabel Syarat Kontrak |
| **Nama Bank** | `bank_name` | teks |  | sistem |  |
| **Nomor Rekening** | `bank_account_number` | teks |  | sistem |  |
| **Nama Pemilik Rekening** | `bank_account_name` | teks |  | sistem |  |

### Pihak Kontrak (`contract_party`)

Pihak penandatangan kontrak seperti tertulis saat diteken -- bukan data master. Satu orang bisa muncul di banyak baris karena menandatangani banyak dokumen.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Nama Instansi**
- **Kunci anti-dobel:** ID Kontrak + Peran
- **Induk:** Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kontrak** | `contract_id` | angka bulat | ya | sistem | → Kontrak. |
| **Peran** | `role` | teks | ya | sistem | pemberi_kerja = pihak yang memberi pekerjaan/membayar; pelaksana = pihak yang melaksanakan pekerjaan. Ditentukan dari bukti rekening/penunjukan dan identitas pihak, bukan sekadar sebutan 'Pihak Pertama/Kedua' Pilihan: `pemberi_kerja`, `pelaksana`. |
| **Sebutan di Dokumen** | `party_label_text` | teks |  | sistem | mis. 'PIHAK PERTAMA' -- sebutan ini bisa terbalik antar-format kontrak, karena itu disimpan terpisah dari peran |
| **Nama Instansi** | `org_name_text` | teks | ya | sistem |  |
| **Nama Penandatangan** | `signer_name` | teks |  | sistem | kosong bila tidak terbaca |
| **Jabatan Penandatangan** | `signer_title` | teks |  | sistem |  |
| **Alamat** | `org_address_text` | teks |  | sistem |  |
| **Rujukan Pihak MyBhakti** | `mybhakti_party_ref` | teks |  | sistem | diisi n8n |

### Rincian Kontrak (`contract_item`)

BoQ kontrak/PKS: kewajiban ke pelanggan (arah dari_pelanggan) atau lingkup pekerjaan vendor/mitra (arah ke_vendor). Sumber tunggal rincian pekerjaan untuk BAST.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem; kolom milik PM: Jenis Bukti
- **Tampil di NocoDB:** ya, judul baris = **Uraian**
- **Kunci anti-dobel:** ID Kontrak + No Urut
- **Induk:** Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kontrak** | `contract_id` | angka bulat | ya | sistem | → Kontrak. |
| **No Urut** | `line_no` | angka bulat | ya | sistem | urutan baca di dokumen |
| **Kelompok** | `category` | teks |  | sistem |  |
| **Uraian** | `description` | teks | ya | sistem |  |
| **Spesifikasi** | `specification` | teks |  | sistem |  |
| **Volume** | `quantity` | angka |  | sistem |  |
| **Satuan** | `unit` | teks |  | sistem |  |
| **Periode** | `period` | teks |  | sistem |  |
| **Harga Satuan** | `unit_price` | angka |  | sistem | selalu dikonfirmasi PM (hlm. 20) |
| **Jumlah Harga** | `line_total` | angka |  | sistem |  |
| **Jenis Biaya** | `charge_type` | teks |  | sistem | dari judul kolom tabel tempat harganya tertulis, bukan tebakan. mrc = Harga Satuan adalah harga PER BULAN, jadi Jumlah Harga biasanya harga x volume x periode. Kosong bila tabel tidak menyebut OTC/MRC atau judulnya tidak jelas Pilihan: `otc`, `mrc`, `otc_dan_mrc`. |
| **Keterangan** | `remarks` | teks |  | sistem |  |
| **Jenis Bukti** | `evidence_kind` | teks |  | PM | diputuskan PM bersama Network: menentukan foto apa yang wajib (Aturan Evidence). Parser tidak mengisinya Pilihan: `perangkat_ber_sn`, `material`, `lisensi`, `jasa`, `layanan_berkala`. |

### Syarat Kontrak (`contract_requirement`)

Aturan dari kontrak, bukan angka: lampiran wajib, syarat serah terima, boleh parsial (hlm. 11). Baris lampiran wajib adalah separuh checklist gabungan BAST.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Isi Syarat**
- **Kunci anti-dobel:** ID Kontrak + No Urut
- **Induk:** Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kontrak** | `contract_id` | angka bulat | ya | sistem | → Kontrak. |
| **No Urut** | `line_no` | angka bulat | ya | sistem |  |
| **Jenis Syarat** | `requirement_type` | teks | ya | sistem | lampiran wajib / syarat serah terima / boleh parsial Pilihan: `lampiran_wajib`, `syarat_serah_terima`, `boleh_parsial`. |
| **Jenis Dokumen** | `doc_kind` | teks |  | sistem | kategori baku untuk baris lampiran_wajib; kosong untuk syarat non-dokumen seperti boleh_parsial Pilihan: `baut`, `bard`, `bapp`, `bapb`, `bast_vendor`, `surat_jalan`, `sertifikat_garansi`, `jaminan_pelaksanaan`, `laporan_pekerjaan`, `pemberitahuan_serah_terima`, `lainnya`. |
| **Isi Syarat** | `requirement_text` | teks | ya | sistem | mis. 'Berita Acara Uji Terima' |
| **Pasal Rujukan** | `clause_ref` | teks |  | sistem | mis. 'Pasal 9 ayat 2' |
| **Halaman** | `evidence_page` | angka bulat |  | sistem | halaman tempat syarat ini ditemukan |
| **Kutipan Dokumen** | `evidence_quote` | teks |  | sistem | kutipan pendek agar PM tidak perlu membaca ulang kontrak (hlm. 11) |

### Ketentuan Pembayaran (`contract_payment_term`)

Termin dan syarat pembayaran kontrak. BAST sering per termin (WORKSHOP_SKEMA: kontrak -> BAST 1:N), jadi termin perlu ada sebelum skema BAST disepakati. Baris tanpa Termin adalah syarat pembayaran umum (lampiran tagihan, rekening, back to back).

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Isi Ketentuan**
- **Kunci anti-dobel:** ID Kontrak + No Urut
- **Induk:** Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kontrak** | `contract_id` | angka bulat | ya | sistem | → Kontrak. |
| **No Urut** | `line_no` | angka bulat | ya | sistem | urutan di daftar Ketentuan Pembayaran dokumen |
| **Isi Ketentuan** | `term_text` | teks | ya | sistem | kalimat apa adanya |
| **Termin** | `term_label_text` | teks |  | sistem | sebutan termin seperti tertulis ('Termin I', 'Uang Muka', 'Pelunasan'); kosong bila baris ini bukan satu termin tertentu |
| **Nilai Termin** | `amount` | angka |  | sistem | hanya bila baris menyebut satu termin dengan tepat satu nominal Rp. Tidak pernah dihitung dari persentase atau dibagi dari total |
| **Persentase** | `percentage_text` | teks |  | sistem | apa adanya, mis. '30%' |
| **Halaman** | `evidence_page` | angka bulat |  | sistem | halaman tempat ketentuan ini ditemukan |
| **Kutipan Dokumen** | `evidence_quote` | teks |  | sistem |  |

### Kelompok: pengadaan

Rantai hulu milik RPA: permintaan barang (BoQ Permintaan) -> SPPH ke vendor -> negosiasi -> PO di MyBhakti. Bisa berjalan sebelum kontrak terbit.

### Permintaan Pengadaan (`procurement_request`)

Satu paket kebutuhan barang/jasa yang dimintakan penawaran ke vendor. Lahir dari BoQ kontrak (pasca kontrak) atau dari estimasi tender (pra kontrak).

- **Status:** berlaku
- **Pemilik:** RPA Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Nomor Permintaan**
- **Kunci anti-dobel:** Nomor Permintaan
- **Induk:** Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **Nomor Permintaan** | `request_number` | teks | ya | sistem | unik. dari numbering service (dol-numbering); kunci anti-dobel |
| **Rujukan Proyek MyBhakti** | `mybhakti_project_ref` | teks | ya | sistem | poros konteks: pengadaan bisa ada sebelum kontrak terbit |
| **ID Kontrak** | `contract_id` | angka bulat |  | sistem | → Kontrak. kosong pada tahap pra-kontrak; diisi n8n/PM setelah kontrak terbit |
| **Judul Permintaan** | `title` | teks | ya | sistem |  |
| **Tahap** | `sourcing_stage` | teks | ya | sistem | Pilihan: `pra_kontrak`, `pasca_kontrak`. |
| **Status** | `status` | teks | ya | sistem | digerakkan n8n; satu-satunya pengubah status Pilihan: `draf`, `spph_terkirim`, `penawaran_masuk`, `negosiasi`, `po_terbit`, `batal`. |
| **Diminta Oleh** | `requested_by` | teks |  | sistem |  |
| **Rujukan PO MyBhakti** | `mybhakti_po_ref` | teks |  | sistem | diisi n8n setelah PO terbit |

### BoQ Permintaan (`procurement_item`)

Barang yang DIBELI (hlm. 7), dipisah dari Rincian Kontrak (barang yang dijual). Isi SPPH dan acuan banding harga.

- **Status:** berlaku
- **Pemilik:** RPA Engineer
- **Diisi oleh:** sistem; kolom milik PM: Jenis Bukti
- **Tampil di NocoDB:** ya, judul baris = **Nama Barang atau Jasa**
- **Kunci anti-dobel:** ID Permintaan + No Urut
- **Induk:** Permintaan Pengadaan

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Permintaan** | `procurement_request_id` | angka bulat | ya | sistem | → Permintaan Pengadaan. |
| **No Urut** | `line_no` | angka bulat | ya | sistem |  |
| **Nama Barang atau Jasa** | `item_name` | teks | ya | sistem |  |
| **Spesifikasi** | `specification` | teks |  | sistem |  |
| **Volume** | `quantity` | angka |  | sistem |  |
| **Satuan** | `unit` | teks |  | sistem |  |
| **HPS Satuan** | `budget_unit_price` | angka |  | sistem | harga perkiraan sendiri per satuan; pembanding penawaran vendor |
| **Jenis Bukti** | `evidence_kind` | teks |  | PM | diputuskan PM bersama Network; menentukan Aturan Evidence saat barang diterima Pilihan: `perangkat_ber_sn`, `material`, `lisensi`, `jasa`, `layanan_berkala`. |

### Alokasi Kontrak Permintaan (`contract_procurement_allocation`)

Rekonsiliasi BoQ: barang beli mana yang memenuhi baris kontrak mana, berapa volume. Satu baris kontrak '1 Paket' bisa dipenuhi 5 jenis barang beli (temuan BAST A). Ditautkan PM; mesin hanya membaca.

- **Status:** berlaku
- **Pemilik:** PM
- **Diisi oleh:** PM (manusia)
- **Tampil di NocoDB:** ya, judul baris = **Volume Dialokasikan**
- **Kunci anti-dobel:** ID Rincian Kontrak + ID BoQ Permintaan
- **Induk:** Rincian Kontrak, BoQ Permintaan

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Rincian Kontrak** | `contract_item_id` | angka bulat | ya | PM | → Rincian Kontrak. |
| **ID BoQ Permintaan** | `procurement_item_id` | angka bulat | ya | PM | → BoQ Permintaan. |
| **Volume Dialokasikan** | `allocated_quantity` | angka | ya | PM |  |
| **Ditautkan Oleh** | `linked_by` | teks |  | PM |  |
| **Catatan** | `note` | teks |  | PM |  |

### SPPH (`spph`)

Surat Permintaan Penawaran Harga ke SATU vendor. Isi redaksinya dicek PM sebelum dikirim (Disetujui Oleh); setelah terkirim tidak diubah, revisi = SPPH baru.

- **Status:** berlaku
- **Pemilik:** RPA Engineer
- **Diisi oleh:** sistem; kolom milik PM: Disetujui Oleh, Waktu Disetujui
- **Tampil di NocoDB:** ya, judul baris = **Nomor SPPH**
- **Kunci anti-dobel:** Nomor SPPH
- **Induk:** Dokumen, Permintaan Pengadaan

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **Nomor SPPH** | `spph_number` | teks | ya | sistem | unik. dari numbering service; satu surat = satu vendor = satu nomor (template E) |
| **ID Permintaan** | `procurement_request_id` | angka bulat | ya | sistem | → Permintaan Pengadaan. |
| **ID Dokumen** | `document_id` | angka bulat |  | sistem | → Dokumen. PDF SPPH hasil render, didaftarkan sebagai dokumen (doc_type spph) agar isi yang terkirim bisa direkonstruksi; snapshot, bukan tautan ke data hidup |
| **Rujukan Vendor MyBhakti** | `mybhakti_vendor_ref` | teks |  | sistem | diisi n8n |
| **Nama Vendor** | `vendor_name` | teks | ya | sistem |  |
| **Email Vendor** | `vendor_email` | teks | ya | sistem |  |
| **Tanggal Surat** | `issue_date` | tanggal | ya | sistem |  |
| **Batas Balasan** | `response_deadline` | tanggal |  | sistem |  |
| **ID Thread Email** | `email_thread_id` | teks |  | sistem | unik. Gmail threadId pengiriman; balasan di thread ini = calon SPH untuk SPPH ini. Thread hanya PETUNJUK relasi: n8n tetap mencocokkan vendor & nomor SPPH dirujuk |
| **ID Pesan Email** | `email_message_id` | teks |  | sistem |  |
| **Waktu Kirim** | `sent_at` | tanggal & jam |  | sistem |  |
| **Status** | `status` | teks | ya | sistem | Pilihan: `draf`, `terkirim`, `dibalas`, `tidak_dibalas`, `ditutup`. |
| **Disetujui Oleh** | `approved_by` | teks |  | PM |  |
| **Waktu Disetujui** | `approved_at` | tanggal & jam |  | PM |  |

### Negosiasi (`negotiation`)

Satu ronde negosiasi atas satu penawaran. Hasilnya biasanya SPH revisi (baris sph baru dengan revision_no + 1) lalu PO di MyBhakti.

- **Status:** berlaku
- **Pemilik:** RPA Engineer
- **Diisi oleh:** sistem; kolom milik PM: Diputuskan Oleh, Waktu Diputuskan, Catatan Keputusan
- **Tampil di NocoDB:** ya, judul baris = **Nomor BA Nego**
- **Kunci anti-dobel:** ID SPH + Ronde
- **Induk:** Dokumen, SPH Vendor

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID SPH** | `sph_id` | angka bulat | ya | sistem | → SPH Vendor. |
| **Ronde** | `round_no` | angka bulat | ya | sistem |  |
| **ID Dokumen** | `document_id` | angka bulat |  | sistem | → Dokumen. BA Negosiasi (doc_type ba_nego) bila ada |
| **Nomor BA Nego** | `ba_nego_number` | teks |  | sistem | unik. |
| **Tanggal Negosiasi** | `negotiation_date` | tanggal |  | sistem |  |
| **Nilai Awal** | `initial_total` | angka |  | sistem |  |
| **Nilai Disepakati** | `agreed_total` | angka |  | sistem |  |
| **Ketentuan Disepakati** | `agreed_terms` | teks |  | sistem |  |
| **Status** | `status` | teks | ya | sistem | Pilihan: `berjalan`, `disepakati`, `gagal`. |
| **Diputuskan Oleh** | `decided_by` | teks |  | PM |  |
| **Waktu Diputuskan** | `decided_at` | tanggal & jam |  | PM |  |
| **Catatan Keputusan** | `decision_note` | teks |  | PM |  |

### Kelompok: sph

Penawaran vendor atas BoQ Permintaan; banding harga lewat ID BoQ Permintaan.

### SPH Vendor (`sph`)

Surat penawaran harga (rantai hulu). Satu baris per dokumen; revisi vendor adalah baris baru yang menunjuk pendahulunya.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Nomor SPH**
- **Kunci anti-dobel:** ID Dokumen
- **Induk:** Dokumen, SPH Vendor, SPPH

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Dokumen** | `document_id` | angka bulat | ya | sistem | unik. → Dokumen. |
| **Rujukan Proyek MyBhakti** | `mybhakti_project_ref` | teks |  | sistem | diisi n8n |
| **Rujukan Vendor MyBhakti** | `mybhakti_vendor_ref` | teks |  | sistem | diisi n8n |
| **ID SPPH** | `spph_id` | angka bulat |  | sistem | → SPPH. diisi n8n dari thread email balasan; kosong bila SPH datang tanpa SPPH |
| **Nomor SPPH Dirujuk** | `spph_number_ref_text` | teks |  | sistem | dibaca parser dari kalimat 'Merujuk Surat Permintaan ... Nomor ...'. Bila berbeda dari SPPH yang ditautkan n8n -> tanda untuk PM |
| **Arah** | `direction` | teks |  | sistem | masuk_dari_vendor = penawaran ke BUT (bahan banding harga); keluar_ke_pelanggan = SPH terbitan BUT sendiri. Parser menandai bila penerbitnya BUT; n8n menimpa bila tahu lebih pasti Pilihan: `masuk_dari_vendor`, `keluar_ke_pelanggan`. |
| **Revisi Ke** | `revision_no` | angka bulat | ya | sistem | 1 = penawaran pertama; naik tiap vendor mengirim revisi (setelah negosiasi) |
| **Menggantikan SPH** | `supersedes_sph_id` | angka bulat |  | sistem | → SPH Vendor. SPH revisi menunjuk penawaran sebelumnya; diisi n8n |
| **Nomor SPH** | `sph_number` | teks |  | sistem |  |
| **Tanggal SPH Tertulis** | `sph_date_text` | teks |  | sistem |  |
| **Tanggal SPH** | `sph_date` | tanggal |  | sistem |  |
| **Perihal** | `project_name` | teks |  | sistem | perihal / nama pekerjaan yang ditawarkan |
| **Ditujukan Kepada** | `client_name` | teks |  | sistem | instansi yang dituju surat |
| **Nama Vendor** | `vendor_name` | teks |  | sistem | penerbit SPH seperti tertulis |
| **Alamat Vendor** | `vendor_address_text` | teks |  | sistem | dari kop surat, apa adanya |
| **Kontak Vendor** | `vendor_contact_text` | teks |  | sistem | telepon/email dari kop surat |
| **Subtotal** | `subtotal_value` | angka |  | sistem |  |
| **Persentase PPN** | `vat_percentage` | teks |  | sistem | apa adanya di dokumen |
| **Nilai PPN** | `vat_value` | angka |  | sistem |  |
| **Total Penawaran** | `total_price` | angka |  | sistem | grand total |
| **Masa Berlaku** | `validity_text` | teks |  | sistem | masa berlaku penawaran |
| **Cara Pembayaran** | `payment_mechanism` | teks |  | sistem |  |
| **Mata Uang** | `currency` | kode 3 huruf | ya | sistem |  |

### Rincian SPH (`sph_item`)

Baris penawaran vendor. Banding harga = Rincian SPH dari beberapa vendor yang menunjuk BoQ Permintaan yang sama.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem; kolom milik PM: ID BoQ Permintaan
- **Tampil di NocoDB:** ya, judul baris = **Uraian**
- **Kunci anti-dobel:** ID SPH + No Urut
- **Induk:** BoQ Permintaan, SPH Vendor

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID SPH** | `sph_id` | angka bulat | ya | sistem | → SPH Vendor. |
| **No Urut** | `line_no` | angka bulat | ya | sistem | urutan baca, bukan kolom 'No' di dokumen |
| **Kelompok** | `category` | teks |  | sistem |  |
| **Uraian** | `description` | teks | ya | sistem |  |
| **Spesifikasi** | `specification` | teks |  | sistem |  |
| **Merek** | `brand` | teks |  | sistem |  |
| **Nomor Part** | `part_number` | teks |  | sistem |  |
| **Volume** | `quantity` | angka |  | sistem |  |
| **Satuan** | `unit` | teks |  | sistem |  |
| **Periode** | `period` | teks |  | sistem |  |
| **Harga Satuan** | `unit_price` | angka |  | sistem | selalu dikonfirmasi PM (hlm. 20) |
| **Jumlah Harga** | `line_total` | angka |  | sistem |  |
| **Jenis Biaya** | `charge_type` | teks |  | sistem | dari judul kolom tabel tempat harganya tertulis, bukan tebakan. mrc = Harga Satuan adalah harga PER BULAN, jadi Jumlah Harga biasanya harga x volume x periode. Kosong bila tabel tidak menyebut OTC/MRC atau judulnya tidak jelas Pilihan: `otc`, `mrc`, `otc_dan_mrc`. |
| **Keterangan** | `remarks` | teks |  | sistem |  |
| **ID BoQ Permintaan** | `procurement_item_id` | angka bulat |  | PM | → BoQ Permintaan. barang permintaan yang ditawar baris ini; dasar tabel banding harga antar-vendor. Dicocokkan PM (nama item vendor jarang sama dengan nama permintaan); proses ulang parser tidak menyentuhnya |
| **ID Saran BoQ Permintaan** | `suggested_procurement_item_id` | angka bulat |  | sistem | Id BoQ Permintaan yang disarankan endpoint saran-tautan dol-parser; kosong bila tidak ada kandidat yang cukup mirip |
| **Saran BoQ Permintaan** | `suggestion_label` | teks |  | sistem | 'No <urut> · <nama barang>' supaya PM bisa membaca saran tanpa membuka tabel lain |
| **Skor Saran** | `suggestion_score` | angka |  | sistem | 0-1; kemiripan, bukan peluang benar |
| **Alasan Saran** | `suggestion_reason` | teks |  | sistem | sinyal yang cocok, mis. 'part number sama; uraian 82% mirip' |

### Kelompok: evidence

Bukti lapangan dari ODK Central (wilayah Network Engineer): kunjungan -> unit -> berkas; aturan foto sebagai data (Aturan Evidence). View kesiapan_bast menjadi gerbang.

### Kunjungan Lapangan (`site_visit`)

Satu kiriman ODK = satu lokasi per kunjungan. Induk semua unit dan berkas bukti.

- **Status:** berlaku
- **Pemilik:** Network Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Nama Lokasi**
- **Kunci anti-dobel:** ID Kiriman ODK
- **Induk:** Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kiriman ODK** | `odk_instance_id` | teks | ya | sistem | unik. instanceID kiriman ODK Central; sinkron ulang memperbarui baris yang sama |
| **Rujukan Proyek MyBhakti** | `mybhakti_project_ref` | teks | ya | sistem | dipilih teknisi dari daftar (Entity ODK yang diunggah n8n), bukan diketik |
| **ID Kontrak** | `contract_id` | angka bulat |  | sistem | → Kontrak. kosong bila kontrak belum ada (pengadaan pra-kontrak) |
| **Jenis Kegiatan** | `activity_type` | teks | ya | sistem | Pilihan: `pengadaan`, `instalasi`, `pemeliharaan`. |
| **Nama Lokasi** | `site_name` | teks |  | sistem | BAST B mengelompokkan bukti per OPD |
| **Lintang** | `gps_lat` | koordinat GPS |  | sistem | geopoint ODK saat kirim, bukan stempel foto |
| **Bujur** | `gps_lon` | koordinat GPS |  | sistem |  |
| **Akurasi GPS Meter** | `gps_accuracy_m` | angka |  | sistem |  |
| **Waktu Kunjungan** | `visited_at` | tanggal & jam | ya | sistem |  |
| **Teknisi** | `technician_name` | teks |  | sistem |  |
| **PIC Lokasi** | `pic_name` | teks |  | sistem |  |
| **TTD Teknisi** | `technician_signature_url` | teks |  | sistem |  |
| **TTD PIC** | `pic_signature_url` | teks |  | sistem |  |
| **ID Formulir ODK** | `odk_form_id` | teks |  | sistem |  |
| **Versi Formulir ODK** | `odk_form_version` | teks |  | sistem | versi XLSForm saat kiriman dibuat; aturan evidence yang berlaku saat itu |
| **Catatan Cek Otomatis** | `auto_check_notes` | teks |  | sistem |  |

### Unit Evidence (`evidence_unit`)

Satu unit yang dibuktikan: satu perangkat, satu roll, satu lisensi, satu periode. Verifikasi PM per unit, bukan per foto.

- **Status:** berlaku
- **Pemilik:** Network Engineer
- **Diisi oleh:** sistem; kolom milik PM: Status Review, Diperiksa Oleh, Waktu Diperiksa, Catatan Review
- **Tampil di NocoDB:** ya, judul baris = **Komponen**
- **Kunci anti-dobel:** ID Baris ODK
- **Induk:** Rincian Kontrak, BoQ Permintaan, Kunjungan Lapangan

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kunjungan** | `site_visit_id` | angka bulat | ya | sistem | → Kunjungan Lapangan. |
| **ID Baris ODK** | `odk_row_id` | teks | ya | sistem | unik. id baris repeat-group di ODK; kunci anti-dobel |
| **ID BoQ Permintaan** | `procurement_item_id` | angka bulat |  | sistem | → BoQ Permintaan. barang yang diterima (BAST vendor) |
| **ID Rincian Kontrak** | `contract_item_id` | angka bulat |  | sistem | → Rincian Kontrak. baris kontrak yang dibuktikan (BAST pelanggan); minimal satu dari dua rujukan terisi, kecuali jasa tanpa BoQ |
| **Komponen** | `component_label` | teks |  | sistem | mis. 'Switch 24 port' |
| **Nomor Seri** | `serial_number` | teks |  | sistem | hasil scan barcode di ODK, bukan ketikan; diperiksa unik lintas proyek |
| **Alamat MAC** | `mac_address` | teks |  | sistem |  |
| **Merek Model** | `brand_model` | teks |  | sistem |  |
| **Periode Layanan** | `service_period` | teks |  | sistem | untuk layanan berkala, mis. '2026-03' |
| **Catatan Cek Otomatis** | `auto_check_notes` | teks |  | sistem |  |
| **Status Review** | `review_status` | teks | ya | PM | ditolak = teknisi harus mengulang; alasannya di Catatan Review Pilihan: `menunggu`, `diterima`, `ditolak`. |
| **Diperiksa Oleh** | `reviewed_by` | teks |  | PM |  |
| **Waktu Diperiksa** | `reviewed_at` | tanggal & jam |  | PM |  |
| **Catatan Review** | `review_note` | teks |  | PM |  |

### Berkas Evidence (`evidence_file`)

Satu foto atau dokumen dari lapangan. Lampiran wajib kontrak yang berupa dokumen (laporan bulanan, BA uji terima) masuk ke sini dengan Jenis Berkas dokumen/laporan.

- **Status:** berlaku
- **Pemilik:** Network Engineer
- **Diisi oleh:** sistem; kolom milik PM: Status Review, Diperiksa Oleh, Waktu Diperiksa, Catatan Review
- **Tampil di NocoDB:** ya, judul baris = **Nama Lampiran ODK**
- **Kunci anti-dobel:** ID Kunjungan + Nama Lampiran ODK
- **Induk:** Syarat Kontrak, Unit Evidence, Kunjungan Lapangan

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kunjungan** | `site_visit_id` | angka bulat | ya | sistem | → Kunjungan Lapangan. |
| **ID Unit Evidence** | `evidence_unit_id` | angka bulat |  | sistem | → Unit Evidence. kosong untuk foto kegiatan per lokasi (jasa instalasi) |
| **ID Syarat Kontrak** | `requirement_id` | angka bulat |  | sistem | → Syarat Kontrak. lampiran wajib kontrak yang dipenuhi berkas ini (BA uji terima, surat jalan) |
| **Nama Lampiran ODK** | `odk_attachment_name` | teks | ya | sistem | kunci anti-dobel bersama ID Kunjungan |
| **Jenis Berkas** | `shot_type` | teks | ya | sistem | Pilihan: `label_kardus`, `label_sn`, `kelengkapan`, `terpasang`, `proses_pasang`, `hasil_uji`, `lokasi_luas`, `bersama_pic`, `screenshot`, `laporan`, `dokumen`. |
| **Tautan Berkas** | `file_url` | teks | ya | sistem | object storage (S3/MinIO/Drive), bukan lampiran NocoDB; URL tidak publik |
| **Sidik Berkas** | `file_sha256` | teks |  | sistem | berkas yang sama di dua unit terlihat |
| **Tipe Berkas** | `mime_type` | teks |  | sistem |  |
| **Ukuran Byte** | `file_size_bytes` | angka bulat |  | sistem |  |
| **Waktu Ambil** | `taken_at` | tanggal & jam |  | sistem | EXIF bila ada, else waktu kirim |
| **Lintang EXIF** | `exif_lat` | koordinat GPS |  | sistem | sering kosong: aplikasi pesan membuang EXIF |
| **Bujur EXIF** | `exif_lon` | koordinat GPS |  | sistem |  |
| **SN Terbaca dari Foto** | `decoded_sn` | teks |  | sistem | hasil decode barcode, dibandingkan dengan Nomor Seri unit (deterministik) |
| **Skor Ketajaman** | `sharpness_score` | angka |  | sistem | variance of Laplacian; rendah = calon buram, PM yang memutuskan |
| **Catatan Cek Otomatis** | `auto_check_notes` | teks |  | sistem |  |
| **Status Review** | `review_status` | teks | ya | PM | ditolak = teknisi harus mengulang; alasannya di Catatan Review Pilihan: `menunggu`, `diterima`, `ditolak`. |
| **Diperiksa Oleh** | `reviewed_by` | teks |  | PM |  |
| **Waktu Diperiksa** | `reviewed_at` | tanggal & jam |  | PM |  |
| **Catatan Review** | `review_note` | teks |  | PM |  |

### Aturan Evidence (`evidence_rule`)

Foto apa yang wajib, berapa, per apa -- sebagai DATA yang dirawat Network Engineer. Dipakai n8n/compiler untuk cek kelengkapan dan oleh XLSForm sebagai pilihan.

- **Status:** berlaku
- **Pemilik:** Network Engineer
- **Diisi oleh:** Network Engineer (manusia)
- **Tampil di NocoDB:** ya, judul baris = **Jenis Berkas**
- **Kunci anti-dobel:** Jenis Kegiatan + Jenis Bukti + Jenis Berkas
- **Induk:** -

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **Jenis Kegiatan** | `activity_type` | teks | ya | Network Engineer | Pilihan: `pengadaan`, `instalasi`, `pemeliharaan`. |
| **Jenis Bukti** | `evidence_kind` | teks |  | Network Engineer | kosong = aturan per lokasi yang berlaku untuk semua jenis barang Pilihan: `perangkat_ber_sn`, `material`, `lisensi`, `jasa`, `layanan_berkala`. |
| **Jenis Berkas** | `shot_type` | teks | ya | Network Engineer | Pilihan: `label_kardus`, `label_sn`, `kelengkapan`, `terpasang`, `proses_pasang`, `hasil_uji`, `lokasi_luas`, `bersama_pic`, `screenshot`, `laporan`, `dokumen`. |
| **Berlaku Per** | `scope` | teks | ya | Network Engineer | Pilihan: `unit`, `lokasi`, `periode`. |
| **Jumlah Minimal** | `min_count` | angka bulat | ya | Network Engineer |  |
| **Panduan** | `guidance` | teks |  | Network Engineer | kalimat untuk teknisi di formulir ODK |
| **Aktif** | `active` | angka bulat | ya | Network Engineer |  |

### Kelompok: verifikasi

Nilai yang dibaca sistem beserta buktinya, dan keputusan PM per field.

### Temuan Konsistensi (`consistency_finding`)

Hasil cek konsistensi satu kontrak pelanggan terhadap BoQ Permintaan, SPH vendor, dan BA Nego yang sudah DITAUTKAN (tautan PM, bukan saran mesin). Ditulis mesin setiap kali pemeriksaan dipicu; temuan yang tidak muncul lagi dihapus. Temuan bukan keputusan: PM yang menilai apakah selisihnya wajar.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Temuan**
- **Kunci anti-dobel:** ID Kontrak + Kunci Temuan
- **Induk:** Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kontrak** | `contract_id` | angka bulat | ya | sistem | → Kontrak. |
| **Kunci Temuan** | `finding_key` | teks | ya | sistem | aturan + Id baris yang diperiksa, mis. 'volume_sph_kurang:sph_item=45'. Tetap sama di setiap pemeriksaan ulang, jadi temuan yang sudah beres terhapus |
| **Aturan** | `rule` | teks | ya | sistem | Pilihan: `item_kontrak_belum_diadakan`, `volume_alokasi_kurang`, `volume_alokasi_lebih`, `boq_belum_ada_penawaran`, `volume_sph_kurang`, `harga_beli_di_atas_harga_jual`, `harga_di_atas_hps`, `nego_di_atas_penawaran`, `mata_uang_berbeda`. |
| **Tingkat** | `severity` | teks | ya | sistem | Pilihan: `galat`, `peringatan`, `informasi`. |
| **Yang Diperiksa** | `subject_text` | teks |  | sistem | baris yang ditemukan bermasalah, mis. 'Rincian SPH No 2 · Switch 24 port' |
| **Temuan** | `message` | teks | ya | sistem |  |
| **Acuan** | `expected_text` | teks |  | sistem | nilai di sisi kontrak / BoQ / SPH acuan |
| **Nilai Diperiksa** | `actual_text` | teks |  | sistem | nilai di dokumen yang diperiksa |
| **Versi Aturan** | `rule_version` | teks |  | sistem |  |

### Hasil Ekstraksi (`extracted_field`)

Satu baris per field: nilai terbaca + bukti. Antrean kerja PM. Ditulis mesin saja; dokumen yang sudah mulai diperiksa PM tidak ditimpa otomatis.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** ya, judul baris = **Nama Field**
- **Kunci anti-dobel:** ID Dokumen + Nama Field
- **Induk:** Dokumen

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Dokumen** | `document_id` | angka bulat | ya | sistem | → Dokumen. |
| **Nama Field** | `field_path` | teks | ya | sistem | mis. 'Nomor Kontrak Kerja' atau 'List Item/Barang[0].Harga Satuan' |
| **Nilai Terbaca Sistem** | `ai_value_text` | teks |  | sistem |  |
| **Halaman Bukti** | `evidence_page` | angka bulat |  | sistem | dihitung sistem, bukan ditulis LLM |
| **Kutipan Bukti** | `evidence_quote` | teks |  | sistem | potongan teks dokumen tempat nilai ditemukan |
| **Skor Bukti** | `evidence_score` | angka |  | sistem | 0-1: seberapa persis nilai ditemukan di teks dokumen |
| **Skor Keyakinan** | `confidence` | angka |  | sistem | 0-1: gabungan Skor Bukti, mutu teks sumber, dan hasil aturan validasi. Untuk mengurutkan antrean PM dari yang paling berisiko; BUKAN persetujuan |
| **Status Bukti** | `system_status` | teks | ya | sistem | saran sistem, BUKAN persetujuan. Yang diperiksa sistem hanya apakah nilai ada di dokumen, bukan apakah perannya benar Pilihan: `bukti_kuat`, `bukti_cukup`, `perlu_dicek`, `tidak_ada_di_dokumen`, `bertentangan`, `kosong`. |
| **Alasan Status** | `status_reason` | teks |  | sistem | kenapa sistem memberi Status Bukti ini, mis. aturan validasi yang dilanggar atau bacaan OCR kedua yang berbeda. Kosong bila tidak ada catatan |

### Keputusan PM (`field_review`)

Keputusan PM per field (hlm. 11 & 20). Pipeline tidak pernah menulis ke sini. Nilai yang boleh dipakai dokumen hilir hanya yang ada keputusannya di sini.

- **Status:** berlaku
- **Pemilik:** PM
- **Diisi oleh:** PM (manusia)
- **Tampil di NocoDB:** ya, judul baris = **Nama Field**
- **Kunci anti-dobel:** ID Dokumen + Nama Field
- **Induk:** Rincian Kontrak, Dokumen, Hasil Ekstraksi, Rincian SPH

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Dokumen** | `document_id` | angka bulat | ya | PM | → Dokumen. dokumen dengan keputusan PM tidak boleh terhapus diam-diam |
| **Nama Field** | `field_path` | teks | ya | PM |  |
| **ID Hasil Ekstraksi** | `extracted_field_id` | angka bulat |  | PM | → Hasil Ekstraksi. keputusan per field; kosong untuk keputusan per baris rincian |
| **ID Rincian SPH** | `sph_item_id` | angka bulat |  | PM | → Rincian SPH. keputusan satu baris penawaran di grid verifikasi SPH; Nama Field menunjuk barisnya, mis. 'Daftar Penawaran Harga[2]' |
| **ID Rincian Kontrak** | `contract_item_id` | angka bulat |  | PM | → Rincian Kontrak. keputusan satu baris BoQ kontrak; Nama Field menunjuk barisnya, mis. 'List Item/Barang[2]' |
| **Nilai Sistem Saat Diperiksa** | `reviewed_ai_value_text` | teks |  | PM | nilai yang DILIHAT PM saat memutuskan; bila nilai sistem berubah, keputusan lama tidak berlaku untuk nilai baru |
| **Keputusan** | `decision` | teks | ya | PM | Pilihan: `benar`, `dikoreksi`, `ditolak`. |
| **Nilai Final** | `final_value_text` | teks |  | PM | wajib diisi bila dikoreksi |
| **Diperiksa Oleh** | `reviewed_by` | teks | ya | PM |  |
| **Waktu Diperiksa** | `reviewed_at` | tanggal & jam | ya | PM |  |
| **Catatan PM** | `reviewer_note` | teks |  | PM |  |

### Kelompok: audit

Jejak teknis pemrosesan. Hanya ada di PostgreSQL, tidak tampil di NocoDB.

### Riwayat Pemrosesan (`extraction_run`)

Jejak tiap pemrosesan -- dasar bukti 'Terukur' (hlm. 21). Hanya di PostgreSQL.

- **Status:** berlaku
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** tidak (hanya PostgreSQL)
- **Kunci anti-dobel:** belum ada
- **Induk:** Dokumen

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Dokumen** | `document_id` | angka bulat | ya | sistem | → Dokumen. |
| **Mesin OCR** | `ocr_engine` | teks |  | sistem |  |
| **Model LLM** | `llm_model` | teks |  | sistem |  |
| **Versi Prompt** | `prompt_version` | teks |  | sistem |  |
| **Versi Skema** | `schema_version` | teks |  | sistem |  |
| **Jumlah Panggilan LLM** | `llm_call_count` | angka bulat |  | sistem |  |
| **Detik Pembacaan** | `parse_seconds` | angka |  | sistem |  |
| **Detik Ekstraksi** | `extract_seconds` | angka |  | sistem |  |
| **Status Validasi** | `validation_status` | teks |  | sistem |  |
| **Mulai** | `started_at` | tanggal & jam |  | sistem |  |

## Tabel usulan (ditunda)

Belum dibuat di NocoDB. Menunggu kesepakatan bersama RPA Engineer (nomor & render
BAST). DDL-nya ada di `generated/schema_usulan.sql` untuk dibahas di workshop skema.
Pilihan nilainya sengaja belum diterjemahkan: diputuskan saat disepakati.

### Kelompok: bast

Serah terima. BAST pelanggan dibaca dari kontrak; nomor & render oleh RPA.

### BAST (`bast`)

DITUNDA: dirancang bersama RPA (nomor & render) dan Network Engineer (lampiran) di workshop skema. BAST hasil ekstraksi dokumen lama atau hasil susunan sistem.

- **Status:** ditunda
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** belum (tabel usulan)
- **Kunci anti-dobel:** ID Dokumen
- **Induk:** Kontrak, Dokumen

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Dokumen** | `document_id` | angka bulat | ya | sistem | unik. → Dokumen. |
| **Arah** | `direction` | teks | ya | sistem | customer = kita->pelanggan (acuan: kontrak); vendor = vendor->kita (acuan: PO) -- hlm. 10 Pilihan: `customer`, `vendor`, `unknown`. |
| **ID Kontrak** | `contract_id` | angka bulat |  | sistem | → Kontrak. hanya untuk BAST pelanggan |
| **Rujukan PO MyBhakti** | `mybhakti_po_ref` | teks |  | sistem | diisi n8n; bukan relasi |
| **Nomor BAST Pelanggan** | `bast_number_customer` | teks |  | sistem |  |
| **Nomor BAST Internal** | `bast_number_internal` | teks |  | sistem | dari numbering service milik RPA (hlm. 20) |
| **Tanggal Serah Terima Tertulis** | `handover_date_text` | teks |  | sistem |  |
| **Tanggal Serah Terima** | `handover_date` | tanggal |  | sistem |  |
| **Kota Serah Terima** | `handover_city` | teks |  | sistem |  |
| **Nama Pekerjaan** | `work_title` | teks |  | sistem |  |
| **Jenis Dokumen Dasar** | `basis_doc_type` | teks |  | sistem | Pilihan: `contract`, `pks`, `spk`, `order_note`, `purchase_order`, `other`. |
| **Nomor Dokumen Dasar** | `basis_doc_number` | teks |  | sistem |  |
| **Tanggal Dokumen Dasar Tertulis** | `basis_doc_date_text` | teks |  | sistem |  |
| **Tanggal Dokumen Dasar** | `basis_doc_date` | tanggal |  | sistem |  |
| **Nilai Dokumen Dasar** | `basis_doc_value` | angka |  | sistem |  |
| **PPN Nilai Dasar** | `basis_doc_value_vat` | teks |  | sistem | Pilihan: `included`, `excluded`, `unstated`. |
| **Mata Uang** | `currency` | kode 3 huruf | ya | sistem |  |
| **Pernyataan Penerimaan** | `acceptance_statement` | teks |  | sistem |  |

### Pihak BAST (`bast_party`)

DITUNDA: dirancang bersama RPA (nomor & render) dan Network Engineer (lampiran) di workshop skema. Tepat 2 baris per BAST: penyerah dan penerima.

- **Status:** ditunda
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** belum (tabel usulan)
- **Kunci anti-dobel:** ID BAST + Peran
- **Induk:** BAST

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID BAST** | `bast_id` | angka bulat | ya | sistem | → BAST. |
| **Peran** | `role` | teks | ya | sistem | peran, BUKAN 'Pihak Pertama/Kedua' -- label itu terbalik antar-format Pilihan: `handover`, `receiver`. |
| **Nama Instansi** | `org_name_text` | teks | ya | sistem |  |
| **Nama Penandatangan** | `signer_name` | teks |  | sistem | kosong bila tidak terbaca |
| **Jabatan Penandatangan** | `signer_title` | teks |  | sistem |  |
| **Alamat** | `org_address_text` | teks |  | sistem |  |
| **Rujukan Pihak MyBhakti** | `mybhakti_party_ref` | teks |  | sistem |  |

### Rincian BAST (`bast_item`)

DITUNDA: dirancang bersama RPA (nomor & render) dan Network Engineer (lampiran) di workshop skema. Baris serah terima.

- **Status:** ditunda
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** belum (tabel usulan)
- **Kunci anti-dobel:** ID BAST + No Urut
- **Induk:** BAST, Rincian Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID BAST** | `bast_id` | angka bulat | ya | sistem | → BAST. |
| **No Urut** | `line_no` | angka bulat | ya | sistem |  |
| **ID Rincian Kontrak** | `contract_item_id` | angka bulat |  | sistem | → Rincian Kontrak. baris BoQ kontrak yang diserahkan; uraian & harga dibaca dari kontrak |
| **Uraian** | `description` | teks | ya | sistem |  |
| **Volume** | `quantity` | angka |  | sistem | volume yang DISERAHKAN -- bisa lebih kecil dari kontrak bila parsial |
| **Satuan** | `unit` | teks |  | sistem |  |
| **Harga Satuan** | `unit_price` | angka |  | sistem |  |
| **Jumlah Harga** | `line_total` | angka |  | sistem |  |
| **Hasil Uji** | `test_result` | teks |  | sistem | diisi setelah uji, bukan sebelumnya |
| **Tanggal Aktif Tertulis** | `activation_date_text` | teks |  | sistem |  |
| **Tanggal Aktif** | `activation_date` | tanggal |  | sistem |  |
| **Nomor AO** | `service_order_ref` | teks |  | sistem |  |
| **SID** | `service_id` | teks |  | sistem |  |
| **Lokasi** | `location` | teks |  | sistem |  |
| **Keterangan** | `remarks` | teks |  | sistem |  |

### Kondisi BAST (`bast_condition`)

DITUNDA: dirancang bersama RPA (nomor & render) dan Network Engineer (lampiran) di workshop skema. Fakta tambahan BAST sebagai baris, bukan kolom baru.

- **Status:** ditunda
- **Pemilik:** AI Engineer
- **Diisi oleh:** sistem
- **Tampil di NocoDB:** belum (tabel usulan)
- **Kunci anti-dobel:** belum ada
- **Induk:** BAST

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID BAST** | `bast_id` | angka bulat | ya | sistem | → BAST. |
| **Jenis Kondisi** | `condition_type` | teks | ya | sistem | Pilihan: `progress_percent`, `service_active_since`, `acceptance_test_ref`, `delivery_reconciliation_ref`, `supporting_document`, `amount_in_words`. |
| **Nilai Teks** | `value_text` | teks |  | sistem |  |
| **Nilai Angka** | `value_number` | angka |  | sistem |  |
| **Nilai Tanggal** | `value_date` | tanggal |  | sistem |  |

### Draf BAST (`bast_draft`)

DITUNDA: dirancang bersama RPA (nomor & render) dan Network Engineer (lampiran) di workshop skema. Belum punya kunci anti-dobel: wajib diputuskan sebelum berlaku, karena tanpa kunci, pengiriman ulang menghapus persetujuan PM.

- **Status:** ditunda
- **Pemilik:** RPA Engineer
- **Diisi oleh:** sistem; kolom milik PM: Disetujui Oleh, Waktu Disetujui
- **Tampil di NocoDB:** belum (tabel usulan)
- **Kunci anti-dobel:** belum ada
- **Induk:** BAST, Kontrak

| Judul (NocoDB) | Nama teknis | Tipe | Wajib | Diisi | Keterangan |
|---|---|---|---|---|---|
| **ID Kontrak** | `contract_id` | angka bulat | ya | sistem | → Kontrak. |
| **Nomor Draf** | `draft_bast_number` | teks |  | sistem |  |
| **Nama Pekerjaan** | `work_title` | teks | ya | sistem |  |
| **Tanggal Serah Terima Tertulis** | `handover_date_text` | teks |  | sistem |  |
| **Tanggal Serah Terima** | `handover_date` | tanggal |  | sistem |  |
| **Kota Serah Terima** | `handover_city` | teks |  | sistem |  |
| **Status** | `status` | teks | ya | sistem | Pilihan: `draft`, `pending_review`, `approved`, `generated`, `rejected`. |
| **Template** | `template_name` | teks |  | sistem |  |
| **Pernyataan Penerimaan** | `acceptance_statement` | teks |  | sistem |  |
| **Tautan Dokumen** | `generated_doc_url` | teks |  | sistem |  |
| **ID BAST Tercetak** | `generated_bast_id` | angka bulat |  | sistem | → BAST. |
| **Disetujui Oleh** | `approved_by` | teks |  | PM |  |
| **Waktu Disetujui** | `approved_at` | tanggal & jam |  | PM |  |
