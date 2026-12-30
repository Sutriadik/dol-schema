# Changelog — dol-schema

Semua perubahan skema data Delivery Ops Layer dicatat di sini. Tiga repo bergantung pada
skema ini (`dol-parser`, `dol-n8n`, `dol-bast-compiler`), jadi setiap perubahan tabel atau
kolom harus terlihat di sini **sebelum** repo lain ikut menyesuaikan.

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id-ID/1.1.0/). Versi skema
adalah nilai `SCHEMA_VERSION` di `dol_schema/model.py`.

## Aturan versi

Format: `companion-TAHUN.BULAN.N`, mis. `companion-2026.10.1`.

Naikkan `SCHEMA_VERSION` **setiap kali** tabel, kolom, tipe, pilihan nilai (enum), atau
relasi berubah — termasuk penambahan. Perubahan yang TIDAK menaikkan versi: dokumentasi,
komentar, dan artefak turunan baru yang tidak mengubah bentuk data.

Setiap entri menyebut **dampak untuk konsumen**:

| Label | Artinya bagi n8n / compiler BAST / dol-parser |
|---|---|
| **aman** | hanya penambahan; payload lama tetap diterima |
| **perlu penyesuaian** | nama/tipe kolom berubah atau kolom wajib baru; konsumen harus diubah |
| **perlu migrasi data** | data yang sudah tersimpan harus diubah atau dipindah |

Langkah setiap perubahan skema:

1. Ubah `dol_schema/model.py`, naikkan `SCHEMA_VERSION`.
2. `python -m dol_schema --emit`, lalu commit `model.py` + `generated/` bersamaan.
3. Tambah entri di berkas ini.
4. Di dol-parser: sesuaikan pemeta, jalankan tes, lalu
   `scripts/nocodb_setup.py --compare-schema` untuk memastikan NocoDB masih sama.
5. Beri tahu pemilik n8n dan compiler BAST bila dampaknya bukan **aman**.

---

## [Belum dirilis]

(kosong)

## [companion-2026.12.2] - 2026-12-30

### Ditambah: dampak **aman**
- Tabel baru `consistency_finding` (`Temuan Konsistensi`), milik AI Engineer, ditulis mesin.
  Isinya hasil cek konsistensi satu kontrak pelanggan terhadap BoQ Permintaan, SPH vendor, dan
  BA Nego yang sudah ditautkan (Bulan 5, briefing hlm. 11 & 14). Kunci anti-dobel:
  `(contract_id, finding_key)`. Temuan yang tidak muncul lagi pada pemeriksaan ulang dihapus.
- Pilihan `rule` (`Aturan`): `item_kontrak_belum_diadakan`, `volume_alokasi_kurang`,
  `volume_alokasi_lebih`, `boq_belum_ada_penawaran`, `volume_sph_kurang`,
  `harga_beli_di_atas_harga_jual`, `harga_di_atas_hps`, `nego_di_atas_penawaran`,
  `mata_uang_berbeda`. Pilihan `severity` (`Tingkat`): `galat`, `peringatan`, `informasi`.
- Pemeriksaan hanya memakai tautan resmi (`sph_item.procurement_item_id` milik PM,
  `contract_procurement_allocation`, `sph.spph_id`, `procurement_request.contract_id`), bukan
  kolom saran mesin.
- **Untuk RPA (n8n):** tidak ada kolom yang perlu diisi. Endpoint dol-parser
  `POST /api/v1/kontrak/{document_id}/cek-konsistensi` boleh dipanggil sesudah tautan
  SPPH/BoQ/nego berubah. Base NocoDB cukup ditambah tabelnya (`--create-base` pada base yang
  ada menambah tabel yang belum ada).
- **Untuk Network:** tidak ada dampak.

## [companion-2026.12.1] - 2026-12-14

### Ditambah: dampak **aman**
- Kolom saran price matching di `sph_item` (Rincian SPH), diisi endpoint
  `POST /api/v1/sph/{document_id}/saran-tautan` dol-parser setelah n8n menautkan SPH ke SPPH:
  `suggested_procurement_item_id` (`ID Saran BoQ Permintaan`), `suggestion_label`
  (`Saran BoQ Permintaan`), `suggestion_score` (`Skor Saran`, 0–1), dan `suggestion_reason`
  (`Alasan Saran`).
- Saran bukan keputusan. Tautan resmi tetap `procurement_item_id`, milik PM. Kolom Id saran
  sengaja bukan foreign key, karena NocoDB hanya membuat satu relasi Link per pasangan tabel.
- **Untuk RPA (n8n):** panggil endpoint di atas sesudah mengisi `sph.spph_id`. Semua kolom
  opsional, jadi payload lama tetap diterima. Base NocoDB perlu dibuat ulang atau ditambah
  kolomnya.
- **Untuk Network:** tidak ada dampak.

## [companion-2026.11.3] - 2026-12-01

### Ditambah: dampak **aman**
- `contract.work_location_text` (`Lokasi Pelaksanaan`): lokasi instalasi/pelaksanaan pekerjaan
  di lapangan (acuan cek GPS ODK), terpisah dari kota penandatanganan dokumen (`location_text`).
- `contract.delivery_deadline_text` (`Batas Delivery Tertulis`) & `contract.delivery_deadline`
  (`Batas Delivery`): tanggal batas penyerahan/delivery pekerjaan (Pasal Jangka Waktu), terpisah
  dari `end_date` masa layanan/MRC agar reminder SLA n8n akurat.
- `contract_requirement.doc_kind` (`Jenis Dokumen`): kategori baku dokumen prasyarat BAST
  (`baut`, `bard`, `bapp`, `bapb`, `bast_vendor`, `surat_jalan`, `sertifikat_garansi`,
  `jaminan_pelaksanaan`, `laporan_pekerjaan`, `pemberitahuan_serah_terima`, `lainnya`), ikut
  terbaca di view `checklist_gabungan`. Semua kolom bersifat opsional sehingga payload lama
  tetap diterima.

## [companion-2026.11.2] - 2026-11-25

### Ditambah & Diperjelas: dampak **aman**
- `contract.direction` (`Arah`): enum `dari_pelanggan` (kontrak/SPK dari klien ke BUT, BUT sebagai
  `pelaksana`) dan `ke_vendor` (PKS/SPK dari BUT ke vendor/mitra, BUT sebagai `pemberi_kerja`).
  Penambahan bersifat opsional (nullable), sehingga payload lama tetap diterima.
- `contract_party.role`, `contract`, dan `contract_item`: meluruskan definisi peran berdasarkan
  kewajiban kontraktual (`pemberi_kerja` vs `pelaksana`), tidak lagi mengikat `pelaksana` harus
  selalu BUT.
- View `kesiapan_bast`: menyertakan kolom `c.direction` agar pemantauan kesiapan BAST langsung
  membedakan kontrak pelanggan dan kontrak mitra.

## [companion-2026.11.1] - 2026-11-14

### Ditambah: dampak **perlu penyesuaian** untuk n8n & dol-parser; base NocoDB perlu tabel baru
Tabel pengadaan (milik RPA) dan evidence (milik Network) kini **berlaku**, diambil dari usulan
`docs/WORKSHOP_SKEMA.md` bagian 2, 3, dan 5 serta ide yang baik dari ERD v1.1 (alokasi
kontrak-permintaan, revisi penawaran, thread SPPH per vendor). Tujuannya base NocoDB bisa
disiapkan tanpa menunggu; tim pemilik tetap boleh mengubahnya lewat PR.

- **Pengadaan** (domain baru `pengadaan`): `procurement_request` (Permintaan Pengadaan),
  `procurement_item` (BoQ Permintaan: barang yang DIBELI, hlm. 7), `spph` (satu surat = satu
  vendor = satu nomor, menyimpan `email_thread_id`), `negotiation` (ronde BA Nego),
  `contract_procurement_allocation` (milik PM: baris kontrak mana dipenuhi barang beli mana,
  berapa volume).
- **Evidence** menggantikan `evidence_photo` (ditunda): `site_visit` (satu kiriman ODK),
  `evidence_unit` (satu perangkat/roll/lisensi/periode; review PM per unit), `evidence_file`
  (satu foto/dokumen; unik per kiriman + nama lampiran, jadi satu kiriman boleh banyak foto),
  `evidence_rule` (milik Network: foto apa wajib, berapa, per apa -- aturan sebagai DATA).
  Pilihan review berbahasa Indonesia: `menunggu`, `diterima`, `ditolak`.
- `sph`: `spph_id`, `spph_number_ref_text`, `direction` (`masuk_dari_vendor` /
  `keluar_ke_pelanggan`; workshop 5a), `revision_no`, `supersedes_sph_id`,
  `vendor_address_text`, `vendor_contact_text` (5c).
- `sph_item.procurement_item_id` (milik PM; dasar banding harga, 5d) dan
  `contract_item.evidence_kind` + `procurement_item.evidence_kind` (milik PM; menentukan
  Aturan Evidence, ALUR 1.5).
- `DOC_TYPES` + `spph`, `ba_nego`: dokumen terbitan BUT didaftarkan agar punya sidik berkas.
- View baru di `schema.sql`: `evidence_siap_lampiran` (hanya berkas & unit yang diterima PM),
  `kelengkapan_unit` (foto wajib vs diterima per unit menurut Aturan Evidence),
  `checklist_gabungan` (kini berlaku, bukan usulan), dan **`kesiapan_bast`**: gerbang per
  kontrak dengan status `kontrak_belum_diverifikasi` / `evidence_belum_lengkap` /
  `foto_belum_lengkap` / `lampiran_wajib_belum` / `siap`. BAST hanya dirender bila `siap`.

Diuji: `schema.sql` + `schema_usulan.sql` dimuat ke PostgreSQL 16 (25 tabel, 9 view), lalu
`kesiapan_bast` dicoba dengan data contoh: dua unit, satu belum lengkap -> `foto_belum_lengkap`;
foto dan lampiran dilengkapi -> `siap`; PM menolak satu foto -> kembali `foto_belum_lengkap`.

Dampak: n8n perlu mengenal tabel baru (`schema.json` `insert_order`); dol-parser menaikkan
`DOL_SCHEMA_VERSION` dan boleh mengisi `direction` serta kontak vendor; base NocoDB perlu
tabel baru (`nocodb_setup.py --create-base` membuat ulang, atau tambah tabel lewat
`nocodb_fields.json`). Pertanyaan workshop yang kini punya jawaban bawaan: 2a (satu tabel
berkas untuk foto & dokumen), 2b (daftar BoQ sebagai Entity ODK), 2e (satu baris per foto),
3a, 3b, 3e, 5a, 5b, 5c, 5d.


### Ditambah: `payload.schema.json`
- `generated/payload.schema.json`: JSON Schema **draft 2020-12** untuk payload
  `{nama_tabel: [baris, ...]}`, dibangkitkan dari `model.py` (`to_json_schema()`). Sebelumnya
  `schema.json` berbentuk kustom dan payload hanya bisa divalidasi lewat Python
  (`validate_payload`); kini n8n (node Code + ajv) dan compiler BAST bisa memvalidasi sendiri.
  Aturannya: tipe kolom -> tipe JSON, enum -> `enum`, kolom NULL -> `[tipe, "null"]`, kolom
  berdefault dan FK tidak wajib, baris anak wajib membawa `_<induk>_ref`, kolom milik PM tidak
  ada di skema dan `additionalProperties: false` menolaknya. Tabel khusus PostgreSQL
  (`extraction_run`) ikut dengan tanda `x-in-nocodb: false`. Diuji terhadap keluaran nyata
  dol-parser: dua payload 10.7 lolos, empat payload lama (10.1) ditolak dengan alasan yang
  tepat (status lama, kolom `npwp`).

### Diperbaiki: view gerbang BAST, `payload.schema.json`, `validate_payload`, dan metadata NocoDB
- View `kesiapan_bast` & `kelengkapan_unit`: field berkeputusan `ditolak` atau koreksi per baris
  tidak lagi lolos gerbang sebagai `siap`; unit dengan `evidence_kind` kosong tidak lagi lolos
  diam-diam; aturan `scope = 'periode'` ikut dihitung; view baru `kelengkapan_lokasi` memeriksa
  aturan `scope = 'lokasi'` termasuk pekerjaan `jasa`.
- `evidence_rule`: `UNIQUE NULLS NOT DISTINCT` pada `(activity_type, evidence_kind, shot_type)`
  supaya aturan per lokasi (`evidence_kind` NULL) tidak bisa ganda; label penulis/keterangan
  diubah ke `Network Engineer`, bukan PM.
- `payload.schema.json`: placeholder `_procurement_item_ref` (kolom manusia `sph_item`) dibuang
  dari skema mesin; constraint `> 0`, `>= 0`, dan `IN (0, 1)` diterjemahkan ke
  `exclusiveMinimum` / `minimum` / `enum`.
- `validate_payload`: menolak placeholder `_...` yang tidak dikenal atau milik PM, memvalidasi
  kalender `date`/`timestamptz`, memeriksa duplikat kolom `unique=True`, dan me-resolve `_ref`
  saat memeriksa `unique_together` (sehingga dua kontrak di satu payload dengan `line_no=1` tidak
  false positive).
- `nocodb_fields.json` & `pyproject.toml`: enam kolom prosa baru (`term_text`, `agreed_terms`,
  `decision_note`, `guidance`, `note`, `vendor_address_text`) menjadi `LongText`,
  `contract_payment_term.amount` menjadi `Currency`, dan versi paket diselaraskan ke `2026.11.1`.

### Diperbaiki (sejak 2 Nov): keputusan per baris ikut terhitung
- View `nilai_terverifikasi`, `field_review_stale`, dan `document_review_status` kini membaca
  keputusan per baris dari grid verifikasi (10.7). Sebelumnya keputusan dengan Nama Field
  `Daftar Penawaran Harga[2]` tidak cocok dengan Nama Field sel mana pun
  (`Daftar Penawaran Harga[2].Harga Satuan`). Akibatnya baris yang sudah disetujui PM tidak
  pernah terhitung terverifikasi, dan keputusan baris yang basi tidak terlihat.
- View baru `keputusan_baris`: keputusan per baris beserta tanda `basi`. Keputusan basi bila
  Volume, Satuan, Harga Satuan, atau Jumlah Harga baris rincian kini berbeda dari Nilai Sistem
  Saat Diperiksa, atau bila nilai itu tidak bisa dibaca. Angka dibandingkan sebagai angka.
- Aturannya: `benar` per baris berlaku untuk setiap sel baris itu yang tidak punya keputusan
  sendiri, karena keputusan sel lebih spesifik. `dikoreksi` per baris tidak dipecah ke sel,
  karena Nilai Finalnya teks bebas. Sel-selnya tidak muncul di `nilai_terverifikasi`, tetapi
  tetap dihitung sudah diputuskan di `document_review_status`, sama seperti `ditolak`.
- `document_review_status.stale_count` kini menghitung sel, bukan baris keputusan.

Base NocoDB tidak perlu dibuat ulang (NocoDB tidak memakai view). dol-parser
`hitung_nilai_terverifikasi` mengikuti aturan yang sama. Diuji: `generated/schema.sql` dimuat
ke PostgreSQL 18, lalu view dicoba dengan data contoh: baris disetujui, baris basi, baris
tanpa satuan, keputusan sel yang menang atas baris, koreksi per baris, dan `[1]` vs `[10]`.


## [companion-2026.10.7] - 2026-10-16

### Ditambah: dampak **aman** untuk n8n, tetapi base NocoDB perlu dibuat ulang
- `field_review.extracted_field_id`, `field_review.sph_item_id`, `field_review.contract_item_id`:
  rujukan opsional dari Keputusan PM ke baris yang diputuskan (satu field Hasil Ekstraksi,
  atau satu baris Rincian SPH / Rincian Kontrak). Kunci keputusan tetap dokumen + Nama
  Field, jadi n8n yang membaca kolom lama tidak perlu diubah.
  Gunanya untuk PM di NocoDB: keputusan tampil di sebelah nilai sistem, antrean bisa
  menyembunyikan field yang sudah diputuskan, dan grid verifikasi SPH (briefing hlm. 14,
  Bulan 3) mencatat keputusan per baris penawaran. Untuk keputusan per baris, Nama Field
  menunjuk barisnya, mis. `Daftar Penawaran Harga[2]`.
  Prinsip satu penulis per tabel tetap: kolom ini diisi NocoDB saat PM mencatat keputusan,
  bukan oleh pipeline. `ON DELETE RESTRICT`: baris yang sudah diputuskan PM tidak boleh
  terhapus diam-diam saat dokumen diproses ulang.

Relasi di NocoDB dibuat oleh `scripts/nocodb_setup.py --create-base` (dol-parser); base lama
tidak punya kolom relasi ini. Diuji: `generated/schema.sql` dan `schema_usulan.sql` dimuat
bersih ke PostgreSQL 18.

## [companion-2026.10.6] - 2026-10-15

### Ditambah: dampak **aman** untuk n8n, tetapi base NocoDB perlu kolom baru
- `extracted_field.status_reason` (*Alasan Status*): kenapa sebuah field mendapat Status
  Bukti tertentu. dol-parser mengisinya dengan pesan aturan validasi yang menyebut field
  itu (mis. subtotal + PPN tidak sama dengan total) dan dengan hasil bacaan OCR kedua bila
  bacaannya berbeda. Sebelum versi ini alasan tersebut hanya muncul di Catatan Validasi
  dokumen, jadi PM yang membuka Antrean PM melihat `perlu_dicek` tanpa tahu sebabnya.
  Kosong bila sistem tidak punya catatan untuk field itu.

Base NocoDB 2026.10.5 belum punya kolom ini, dan payload 2026.10.6 akan ditolak di sana.
Ada dua cara: tambahkan kolom teks panjang berjudul `Alasan Status` di tabel Hasil Ekstraksi
lewat UI NocoDB, atau buat base baru dengan `scripts/nocodb_setup.py --create-base` di
dol-parser. Diuji: `generated/schema.sql` dan `schema_usulan.sql` dimuat bersih ke
PostgreSQL 18.

## [companion-2026.10.5] — 2026-10-10

### Ditambah — dampak: **aman** untuk n8n, tetapi **wajib base NocoDB baru**
- `extracted_field.confidence` (*Skor Keyakinan*): skor gabungan 0–1 yang sudah dihitung
  dol-parser (Skor Bukti + mutu teks sumber + hasil aturan validasi) kini tersimpan. Ini
  menutup butir "Diketahui, belum diperbaiki" di 2026.10.1. Arahan mentor: yang masuk
  NocoDB adalah nilai hasil ekstraksi dan skor keyakinannya. Gunanya mengurutkan antrean PM
  dari yang paling berisiko; **bukan** persetujuan, dan tidak mengubah *Status Bukti*.
- `document.parse_quality` (*Mutu Pembacaan*): `buruk`, `cukup`, `baik`, `sangat_baik`.
  Nilai mutu rata-rata dari mesin pembaca (laporan *confidence* Docling). Yang disimpan
  nilai hurufnya, bukan angkanya: Docling menyatakan angka skornya hanya informatif dan
  cara hitungnya bisa berubah. Kosong bila mesin pembaca tidak melaporkannya.
  Nilai ini ikut menilai layout, jadi **petunjuk, bukan ukuran salah baca**: pada 4 dokumen
  nyata, tiga hasil pindai bernilai `baik`/`sangat_baik`, sedangkan satu PDF digital yang
  teksnya terbaca utuh bernilai `cukup`. Karena itu dol-parser tidak membuat peringatan
  otomatis dari nilai ini.

Base NocoDB 2026.10.4 tidak punya kedua kolom ini; payload 2026.10.5 akan ditolak di sana.
Buat base baru: `scripts/nocodb_setup.py --create-base` di dol-parser.

Catatan: di PostgreSQL kolom skor bertipe `numeric(18,2)`, jadi 0,876 tersimpan 0,88. Sama
dengan `evidence_score` sejak awal; cukup untuk mengurutkan, bukan untuk membandingkan
selisih kecil.

## [companion-2026.10.4] — 2026-10-07

### Ditambah — dampak: **aman** untuk n8n, tetapi **wajib base NocoDB baru**
- `contract_item.charge_type` dan `sph_item.charge_type` (*Jenis Biaya*): `otc`, `mrc`,
  atau `otc_dan_mrc`. Kontrak layanan Telkom menulis harga di kolom OTC/MRC; tanpa kolom
  ini, Harga Satuan bulanan (MRC) tidak bisa dibedakan dari harga sekali bayar, dan
  volume x harga satuan tidak sama dengan Jumlah Harga (yang = harga x volume x periode).
  Diisi dol-parser dari judul kolom tabel, bukan tebakan LLM; kosong bila tidak jelas.
- Tabel `contract_payment_term` (*Ketentuan Pembayaran*): semua baris ketentuan
  pembayaran kontrak, dengan sebutan termin dan nominal hanya bila tertulis eksplisit.
  Dibutuhkan sebelum skema BAST disepakati (WORKSHOP_SKEMA 1a & 1c: BAST per termin).

Base NocoDB 2026.10.3 tidak punya kolom/tabel ini; payload 2026.10.4 akan ditolak di sana.
Buat base baru: `scripts/nocodb_setup.py --create-base` di dol-parser.

## [companion-2026.10.3] — 2026-10-04

### Dihapus — dampak: **perlu penyesuaian**
- `contract_party.npwp` dan `sph.vendor_npwp`. NPWP tidak dipakai di BAST maupun di
  verifikasi PM, jadi tidak disimpan (keputusan pengguna). dol-parser tetap meminta NPWP
  di prompt LLM: menghapusnya dari prompt diukur menurunkan akurasi field lain (lenient
  0,884 -> 0,858; nilai salah yang lolos 4 -> 8), jadi pemeta yang membuangnya.
  Konsekuensi untuk n8n: pencocokan vendor SPH ke data vendor MyBhakti
  (`sph.mybhakti_vendor_ref`) hanya bisa lewat nama vendor, yang ejaannya sering berbeda
  antar-dokumen. Base NocoDB 2026.10.2 belum pernah dibuat, jadi tidak ada data yang hilang.

## [companion-2026.10.2] — 2026-10-02

Fokus: hanya yang sudah pasti yang berlaku; semua yang terlihat orang kantor berbahasa
Indonesia. **Wajib membuat base NocoDB baru** (judul kolom dan pilihan nilai berubah).

### Diubah — dampak: **perlu migrasi data** (base NocoDB baru)
- **Judul tabel & kolom di NocoDB kini bahasa Indonesia** (`Table.label`, `Column.label`),
  mis. `contract.contract_number` tampil sebagai *Kontrak → Nomor Kontrak*. Nama teknis
  tidak berubah. API rekaman NocoDB memakai **judul** sebagai kunci, jadi setiap pengirim
  menerjemahkan lewat `to_nocodb_record()` / `columns[].label` di schema.json.
- **Pilihan nilai yang tampil di sel NocoDB kini bahasa Indonesia:**
  `doc_type` (`kontrak`/`sph`/`bast`), `contract_type` (`other` → `lainnya`),
  `contract_party.role` (`pemberi_kerja`/`pelaksana`), `requirement_type`
  (`lampiran_wajib`/`syarat_serah_terima`/`boleh_parsial`), `field_review.decision`
  (`benar`/`dikoreksi`/`ditolak`), dan `extracted_field.system_status`
  (`bukti_kuat`, `bukti_cukup`, `perlu_dicek`, `tidak_ada_di_dokumen`, `bertentangan`,
  `kosong`). `auto_verified` diganti karena terbaca "sudah diverifikasi", padahal sistem
  hanya memeriksa keberadaan nilai di dokumen.
- `document.content_hash` = **sha256** isi berkas (dol-parser dulu mengirim sha1 di sini
  sementara `document_id` ke n8n sha256 -- keduanya tidak pernah cocok).
- **Ditunda (status `ditunda`, tidak dibuat di NocoDB):** `bast`, `bast_party`, `bast_item`,
  `bast_condition`, `bast_draft`, `evidence_photo`. Menunggu kesepakatan dengan RPA dan
  Network Engineer. DDL-nya pindah ke `generated/schema_usulan.sql` bersama view
  `bast_rincian`, `evidence_siap_lampiran`, `checklist_gabungan`.
- **Dihapus:** `sph_item.contract_item_id`. Menghubungkan baris SPH langsung ke baris kontrak
  mengandaikan satu barang jual = satu barang beli; briefing hlm. 7 memisahkan contract item
  dan procurement item. Dirancang ulang bersama tabel banding (Bulan 5). Belum pernah diisi.
- `nocodb_fields.json` berbentuk `{tabel: {title, description, columns: [{column_name,
  title, uidt, ...}]}}`; `schema.json` memuat `label` & `status`, dan `insert_order` hanya
  berisi tabel yang berlaku.

### Ditambahkan — dampak: **aman**
- View `nilai_terverifikasi`: satu-satunya sumber nilai untuk dokumen hilir (BAST) --
  hanya field yang diputuskan PM `benar`/`dikoreksi` dan belum basi.
- `contract.location_text` (sudah diekstrak sebagai "Lokasi", dulu tidak tersimpan),
  `contract_party.party_label_text` (sebutan "PIHAK PERTAMA" apa adanya; peran disimpan
  terpisah), `contract_requirement.evidence_page`.
- `COMMENT ON TABLE/COLUMN` di DDL berisi label Indonesia + keterangan.
- Konvensi baru di schema.json: `status_tabel`, `judul_nocodb`, `dokumen_sudah_direview`,
  `nilai_terverifikasi`.
- `docs/WORKSHOP_SKEMA.md` (keputusan yang masih terbuka) dan
  `docs/usulan-alur-bast/TEMUAN_14_BAST.md` (temuan 14 BAST asli), dipindah dari dol-parser.
- Tes invarian: label wajib & aman untuk API NocoDB, tabel berlaku tidak bergantung pada
  usulan, tabel berlaku yang ditulis mesin wajib punya kunci anti-dobel (18 tes).

### Dilonggarkan — dampak: **aman**
- `contract.work_title`, `contract_party.signer_name` (dan pada tabel usulan:
  `bast.work_title`, `bast_party.signer_name`) boleh kosong. Kolom wajib untuk nilai yang
  bisa tidak terbaca mendorong pengirim mengarang pengisi ("(tidak terbaca)", nama berkas
  sebagai judul pekerjaan).

### Diperbaiki
- `document_review_status` tidak lagi menghitung keputusan PM yang basi sebagai
  terverifikasi; ada kolom `stale_count`. Diuji di PostgreSQL 18.
- `bast_rincian` (usulan) memakai volume BAST lebih dulu: serah terima parsial.

## [companion-2026.10.1] — 2026-10-01

Merapikan skema untuk tiga tim dan PM: kontrak data eksplisit untuk n8n, tabel evidence untuk
Network Engineer, tampilan NocoDB yang terbaca PM, dan resep penyusunan BAST. 16 tabel
(15 di NocoDB). **Semua kolom & tabel lama tetap** — diverifikasi dengan membandingkan
schema.json sebelum/sesudah: nol kolom hilang atau berubah tipe.

### Ditambahkan — dampak: **aman** (hanya penambahan)
- Tabel `contract_requirement`: aturan dari kontrak (lampiran wajib, syarat serah terima,
  boleh parsial) beserta pasal & kutipan — separuh *checklist gabungan* (briefing hlm. 11 & 15).
- Tabel `evidence_photo` (pemilik: Network Engineer, **usulan untuk disepakati**): foto ODK
  per baris BoQ, SN, GPS, dan status review PM. Kunci anti-dobel `odk_instance_id`.
- `contract.contract_type`, `contract.mybhakti_project_ref`; `sph.mybhakti_project_ref`,
  `sph.mybhakti_vendor_ref`.
- `sph_item.contract_item_id` — kunci price matching / tabel banding (Bulan 5).
- `bast_item.contract_item_id` + kolom serah terima (`activation_date[_text]`,
  `service_order_ref`, `service_id`, `location`) dari pola BAST Telkom (Tanggal Aktif, AO, SID).
- `document.validation_notes` — peringatan tingkat dokumen (mis. salinan ganda) kini terlihat PM.
- Tipe kolom `coord` → `numeric(9,6)` untuk GPS (numeric(18,2) memotong koordinat).
- View PostgreSQL untuk BAST: `bast_rincian`, `evidence_siap_lampiran`, `checklist_gabungan`
  (diuji di PostgreSQL 16 dengan data contoh BAST Tasikmalaya).
- `generated/KAMUS_DATA.md` — kamus data berbahasa Indonesia, dibangkitkan dari model.
- `schema.json`: `owner`, `domain`, `display_column`, `upsert_key`, `parent_refs`,
  `human_columns` per tabel, dan blok `conventions` (aturan untuk setiap pengirim data).
- `nocodb_fields.json`: keterangan kolom (tooltip di NocoDB) dan judul baris (`pv`).
- Penanda kolom milik PM (`Column.written_by="human"`): `bast_draft.approved_by/approved_at`,
  `evidence_photo.review_*`. Validator **menolak** payload mesin yang menyertakannya.
- `tests/` — 10 tes invarian skema (FK, urutan insert, kolom PM, artefak tidak basi).

### Diubah — dampak: **perlu penyesuaian** (hanya tampilan NocoDB)
- Kolom `*_score` di NocoDB: `Percent` → `Decimal`. Skor disimpan 0–1; tipe Percent
  menampilkan 0,876 sebagai "0,876%". Base NocoDB lama perlu dibangun ulang.
- `model.py` disusun ulang mengikuti alur bisnis; tiap tabel punya `owner` dan `domain`.
  `natural_key()` & `parent_refs()` kini bagian dari paket (dulu disalin di dol-parser).

### Diperbaiki
- dol-parser mengirim `bast_draft.approved_by = None` — memproses ulang kontrak akan
  **menghapus persetujuan PM** saat PATCH. Ditemukan oleh aturan kolom-milik-PM yang baru.
  **Koreksi (2026.10.2):** perbaikan ini tidak lengkap. `bast_draft` tidak punya kunci
  anti-dobel, sehingga pengirim memakai strategi hapus-lalu-isi-ulang dan persetujuan PM
  tetap hilang. Tabelnya kini ditunda; kuncinya wajib diputuskan sebelum berlaku.

### Dokumentasi & diagram (29 Sep 2026)
- `generated/schema.dbml`: diagram skema untuk dbdiagram.io / ekstensi dbdiagram di VS Code
  dan Antigravity, dibangkitkan dari `model.py` lewat `to_dbml()`. `--check` ikut gagal bila
  diagram basi. Warna header menandai penulis tabel (mesin / manusia / hanya PostgreSQL).
- `docs/usulan-v2/`: usulan skema v2 (nama Indonesia, 9 tabel NocoDB). **Ditunda** —
  tim memilih tetap memakai skema sekarang; disimpan sebagai arsip ide.

- README: tabel artefak memuat `schema.dbml` dan cara membuka diagram.
- `docs/ERD.md`: diagram yang berlaku ditegaskan ada di `generated/schema.dbml`; Mermaid di
  dokumen itu hanya ringkasan konseptual.

### Diketahui, belum diperbaiki
- Kolom FK bertipe `integer` sementara PK `id` bertipe `bigint`. PostgreSQL menerimanya dan
  pada volume sekarang tidak bermasalah, tetapi tipe FK seharusnya sama dengan PK.
- `extracted_field` hanya menyimpan `evidence_score`; skor gabungan `confidence` yang
  dihitung dol-parser tidak tersimpan.

## [companion-2026.09.1] — 2026-09-28

Rilis pertama sebagai repo terpisah dari dol-parser. 14 tabel; 13 di antaranya dikirim ke
NocoDB.

### Ditambahkan (`933494f`)
- Definisi skema sebagai satu sumber kebenaran di `dol_schema/model.py`, dipindah dari
  `dol-parser/app/companion/model.py`. Tabel: `document`, `extraction_run`, `bast`,
  `bast_party`, `bast_item`, `bast_condition`, `extracted_field`, `field_review`,
  `contract`, `contract_party`, `contract_item`, `sph`, `bast_draft`.
- Artefak dibangkitkan: `generated/schema.sql` (PostgreSQL), `generated/schema.json`
  (n8n & compiler BAST), `generated/nocodb_fields.json` (pembuatan tabel NocoDB).
- `bast_draft.generated_bast_id` (FK → `bast.id`, RESTRICT): tanpa kolom ini, kontrak yang
  di-generate ulang membuat PM tidak tahu draf mana yang menghasilkan BAST yang mana.
  Dampak: **aman**.

### Ditambahkan (`d3a6403`)
- Tabel `sph_item`: baris penawaran SPH. Sebelumnya hanya grand total yang tersimpan,
  sehingga grid verifikasi SPH dan tabel banding antar-vendor tidak mungkin dibuat.
  Dampak: **aman**.
- `sph.vendor_name`, `sph.vendor_npwp`: SPH datang dari vendor, tetapi sebelumnya hanya
  klien yang tersimpan. Dampak: **aman**.
- Penanda `Table.nocodb`: `extraction_run` (engine OCR, model LLM, durasi) tetap dibuat di
  PostgreSQL tetapi tidak dikirim ke NocoDB, sesuai arahan Delivery Ops. Dampak: **aman**.

> **Catatan:** perubahan `d3a6403` mengubah bentuk data tetapi `SCHEMA_VERSION` tidak
> dinaikkan, sehingga dua bentuk skema berbeda sama-sama bernama `companion-2026.09.1`.
> Konsumen yang membaca versi ini sebaiknya memakai bentuk **setelah** `d3a6403`. Aturan
> versi di atas dibuat supaya ini tidak terulang.
