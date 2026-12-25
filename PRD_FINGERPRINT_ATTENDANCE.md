# PRD: Integrasi Absensi Fingerprint (Simulasi) & Rekap Jam Kerja

**Project**: Pengembangan lanjutan modul [`employee_attendance`](file:///e:/Odoo/custom_addons/employee_attendance) (Odoo 20)  
**Status**: Draft — Menunggu Review & Approval  
**Versi Dokumen**: v1.0 (MVP)

---

## 1. Product Overview

### Problem Statement & Goal
Saat ini `employee_attendance` mendukung absensi lewat **OWL Dashboard** dan **Lobby Kiosk**. Perusahaan berencana menggunakan **mesin absensi fingerprint fisik**, namun perangkat belum dibeli. Diperlukan lapisan integrasi & **simulator mesin fingerprint** yang memakai kontrak API identik dengan mesin sungguhan, sehingga seluruh alur **log mentah, pencegahan double-tap, kalkulasi jam kerja/telat/lembur, dan rekap bulanan total jam kerja per karyawan** dapat diuji dan dipakai terlebih dahulu tanpa menunggu pembelian hardware.

### Target Users & Roles
| Role | Grup Odoo | Kebutuhan Utama |
| --- | --- | --- |
| **Employee** | `group_attendance_user` | Melihat hasil tap fingerprint miliknya, total jam kerja, telat, dan lembur; mengajukan koreksi jika lupa tap |
| **Department Manager** | `group_attendance_dept_manager` | Memantau log & absensi anggota departemennya, menyetujui koreksi, melihat rekap tim |
| **HR Manager** | `group_attendance_manager` | Mengelola profil & mapping `biometric_id` karyawan, shift, departemen, reprocess log `unmatched`, dan mencetak rekap jam kerja seluruh karyawan *(tanpa akses `api_key` / konfigurasi teknis mesin)* |
| **IT Admin** | `group_attendance_admin` *(implies `group_attendance_manager`, otomatis mencakup `base.user_admin`)* | **Kontrol penuh teknis & bisnis**: kelola master mesin fingerprint (`attendance.device`), generate/rotate `api_key`, jalankan **Simulator Mesin**, audit log teknis (`raw_payload`, `error`), kelola user/hak akses, serta seluruh wewenang HR Manager ke bawah |

### Scope
**In Scope — MVP (v1.0)**
- Master mesin fingerprint (`attendance.device`) dengan `serial_number` dan `api_key`.
- Mapping `biometric_id` unik pada profil `attendance.employee`.
- Penyimpanan **raw log** setiap tap (`attendance.biometric.log`) sebagai audit trail.
- Endpoint REST/JSON penerima push single tap & batch tap dari mesin/simulator.
- Aturan bisnis: auto Check-In/Out, pencegahan **double-tap** (cooldown), penanganan ID tidak dikenal (`unmatched`), serta reuse perhitungan `worked_hours`, `is_late`, `late_minutes`, dan `overtime_hours`.
- **Simulator mesin fingerprint** (Wizard di dalam Odoo + script Python eksternal opsional untuk menembak API).
- **Rekap Jam Kerja per Karyawan** (wizard + PDF report ringkasan bulanan: hari hadir, total jam kerja, lembur, telat, dan sesi belum check-out).

**Out of Scope — v2.0 (Ditunda)**
- Integrasi protokol SDK langsung ke hardware fisik (ZKTeco TCP/UDP port 4370 / ADMS) — akan ditambahkan setelah mesin asli dibeli dengan memanfaatkan model & log yang sama.
- Shift lintas hari / shift malam (*overnight shift* melewati 00:00).
- Perhitungan gaji / payroll & potongan keterlambatan otomatis.
- Export file `.xlsx` berformat khusus payroll (MVP fokus ke PDF + CSV bawaan Odoo List View).
- Manajemen cuti/izin/sakit.

---

## 2. User Flow & Odoo Status Mapping

### End-to-End Flow
```mermaid
sequenceDiagram
    actor Emp as Karyawan
    participant Dev as Mesin Fingerprint / Simulator
    participant API as Odoo REST API (/api/v1/attendance/fingerprint/*)
    participant Log as attendance.biometric.log
    participant Rec as attendance.record

    Emp->>Dev: Tempel jari (biometric_id)
    Dev->>API: POST push (X-Device-Key, device_sn, biometric_id, timestamp)
    API->>API: Validasi device_sn & X-Device-Key
    alt Device tidak valid / non-aktif
        API-->>Dev: 401 Unauthorized
    else Device valid
        API->>Log: Simpan raw log (status=pending)
        API->>API: Cari attendance.employee by biometric_id
        alt Karyawan tidak ditemukan
            API->>Log: Update status=unmatched
            API-->>Dev: 200 OK (logged as unmatched)
        else Tap terlalu dekat (double-tap < cooldown)
            API->>Log: Update status=duplicate
            API-->>Dev: 200 OK (ignored as duplicate)
        else Valid Check-In (tidak ada sesi terbuka)
            API->>Rec: Create attendance.record (state=checked_in, work_mode=wfo)
            API->>Log: Link record_id, status=processed, action=in
            API-->>Dev: 201/200 OK (checked_in)
        else Valid Check-Out (ada sesi terbuka)
            API->>Rec: Update check_out, state=checked_out (hitung jam, OT)
            API->>Log: Link record_id, status=processed, action=out
            API-->>Dev: 200 OK (checked_out)
        end
    end
```

### Mapping Status `attendance.biometric.log`
| Status Log | Arti Bisnis | Dampak ke `attendance.record` |
| --- | --- | --- |
| `processed` | Tap valid & berhasil diproses | Membuat Check-In baru atau menutup sesi Check-Out |
| `duplicate` | Tap berulang dalam rentang cooldown (misal < 2 menit) | Diabaikan (tidak membuat record baru) |
| `unmatched` | `biometric_id` belum terhubung ke karyawan aktif mana pun | Tidak diproses; menunggu HR mapping lalu reprocess |
| `error` | Format waktu/data invalid atau gagal validasi bisnis | Tidak diproses; `error_message` dicatat |

### Mapping Status `attendance.record` (Existing)
| State Odoo | Arti di Rekap HR |
| --- | --- |
| `draft` | Belum check-in (tidak dihitung sebagai hadir) |
| `checked_in` | Sedang bekerja / **belum check-out** (ditandai *Missing Out* jika melewati hari) |
| `checked_out` | Sesi selesai, menunggu approval Manager/HR |
| `approved` | Sesi final & terverifikasi untuk rekap bulanan |

---

## 3. Functional Requirements (FR) per Feature

### Feature 1: Master Mesin Fingerprint (`attendance.device`)
- **FR-01.1**: **IT Admin** dapat membuat, mengedit, dan menonaktifkan data mesin fingerprint (HR Manager hanya read-only nama/lokasi/status mesin).
  - *Acceptance Criteria*: Field wajib `name` dan `serial_number` (unik via `models.Constraint`). Status `active=False` membuat API menolak push dari mesin tersebut.
  - *Odoo Mapping*: New model `attendance.device` (`name`, `serial_number`, `location`, `api_key`, `duplicate_window_minutes` default `2`, `last_sync_at`, `active`, `log_count`).
- **FR-01.2**: **IT Admin** dapat men-generate ulang `api_key` unik untuk autentikasi push API.
  - *Acceptance Criteria*: Tombol **Regenerate API Key** pada form mesin membuat string acak aman (`secrets.token_urlsafe(32)`). Field `api_key` dan tombol regenerate **hanya terlihat oleh `group_attendance_admin`**.
  - *Odoo Mapping*: `attendance.device.action_regenerate_api_key()`.

### Feature 2: Mapping `biometric_id` Karyawan
- **FR-02.1**: HR Manager dapat mengatur `biometric_id` (ID user pada mesin fingerprint) pada profil karyawan.
  - *Acceptance Criteria*: Jika diisi, `biometric_id` wajib **unik** antar karyawan (`models.Constraint`), hanya huruf/angka tanpa spasi.
  - *Odoo Mapping*: Field baru `biometric_id` (`Char`) pada `attendance.employee` (tampil di `employee_views.xml`).
- **FR-02.2**: Karyawan yang belum punya akun login Odoo (`user_id` kosong) tetap dapat absen lewat fingerprint selama `biometric_id` terisi.
  - *Acceptance Criteria*: Proses push tidak mensyaratkan `employee.user_id`.
  - *Odoo Mapping*: Lookup `attendance.employee` berdasarkan `[('biometric_id', '=', biometric_id), ('active', '=', True)]`.

### Feature 3: Raw Biometric Log & Auto Check-In/Out Engine
- **FR-03.1**: Setiap tap yang diterima dari mesin/simulator wajib disimpan di `attendance.biometric.log` sebelum diproses.
  - *Acceptance Criteria*: Menyimpan `device_id`, `biometric_id`, `punch_time` (disimpan UTC), `punch_type` (`auto`/`in`/`out`), `detected_action` (`in`/`out`/`none`), `status`, `employee_id`, `record_id`, `error_message`, dan `raw_payload` (field teknis `raw_payload` hanya terlihat oleh **IT Admin**).
  - *Odoo Mapping*: New model `attendance.biometric.log` (read-only bagi non-manager; hapus/audit teknis penuh oleh `group_attendance_admin`).
- **FR-03.2**: Pencegahan **double-tap** (duplicate punch).
  - *Acceptance Criteria*: Jika terdapat log `processed` atau `duplicate` sebelumnya untuk `biometric_id` yang sama dalam selisih `< device.duplicate_window_minutes` (default 2 menit), log baru ditandai `status='duplicate'` dan tidak mengubah `attendance.record`.
  - *Odoo Mapping*: Helper `_process_biometric_log()` pada `attendance.biometric.log`.
- **FR-03.3**: Auto toggle Check-In dan Check-Out berdasarkan sesi aktif karyawan.
  - *Acceptance Criteria*:
    - Jika tidak ada `attendance.record` berstatus `checked_in` → buat record baru (`work_mode='wfo'`, `check_in=punch_time`, `location_note='Fingerprint: <device.name>'`, `state='checked_in'`).
    - Jika sudah ada record `checked_in` dan `punch_time > check_in` → tutup sesi (`check_out=punch_time`, `state='checked_out'`), lalu sistem otomatis menghitung `worked_hours`, `is_late`, `late_minutes`, dan `overtime_hours` menggunakan logika shift yang sudah ada.
    - Jika `punch_time < check_in` (urutan waktu tidak valid) → log ditandai `status='error'` dengan pesan jelas.
  - *Odoo Mapping*: Reuse `_create_check_in_record` dan `_close_active_session` di `attendance.record` (dengan parameter opsional `timestamp`).
- **FR-03.4**: Penanganan `unmatched` dan tombol **Reprocess**.
  - *Acceptance Criteria*: Jika `biometric_id` belum terdaftar, log disimpan dengan `status='unmatched'`. Setelah HR mengisi `biometric_id` pada karyawan terkait, HR dapat menekan tombol **Reprocess** pada log agar langsung diproses menjadi `attendance.record`.
  - *Odoo Mapping*: `attendance.biometric.log.action_reprocess()`.
- **FR-03.5**: Deteksi *Missing Check-Out* lintas hari.
  - *Acceptance Criteria*: Jika karyawan memiliki sesi `checked_in` dari **hari sebelumnya** (berdasarkan timezone `Asia/Jakarta` / user tz) dan hari ini melakukan tap baru, sistem menandai log sebagai `error` (`Previous day session still open — please submit correction`) agar HR/Manager tidak mencampur 2 hari kerja menjadi 1 sesi 24+ jam.
  - *Odoo Mapping*: Pengecekan tanggal lokal di `_process_biometric_log()`.

### Feature 4: Simulator Mesin Fingerprint
- **FR-04.1**: **IT Admin** dapat mensimulasikan tap fingerprint langsung dari UI Odoo lewat wizard **Simulate Fingerprint Scan**.
  - *Acceptance Criteria*: Pilih `device_id`, `employee_id` (atau ketik `biometric_id` manual untuk menguji kasus `unmatched`), `punch_time` (default sekarang), dan `punch_type` (`auto`/`in`/`out`) → klik **Send Tap** → menampilkan hasil (`processed` / `duplicate` / `unmatched` / `error`).
  - *Odoo Mapping*: New `TransientModel` `attendance.fingerprint.simulator` (akses menu dibatasi ke `group_attendance_admin`).
- **FR-04.2**: Tersedia opsi simulasi **Batch Harian** / **Script Python Eksternal** yang menembak endpoint REST API sungguhan.
  - *Acceptance Criteria*: Script `simulate_fingerprint.py` dapat dijalankan dari terminal untuk mengirim contoh skenario (tepat waktu, telat > 15 menit, lembur > 8 jam, double-tap, dan ID tidak dikenal) ke `POST /api/v1/attendance/fingerprint/push`.
  - *Odoo Mapping*: Standalone helper script di luar folder core (memanggil HTTP API).

### Feature 5: Rekap Absensi & Total Jam Kerja per Karyawan
- **FR-05.1**: Wizard rekap menerima filter `date_from`, `date_to`, `department_id` (opsional), dan `employee_ids` (opsional), serta opsi **Include Only Approved** (default: tidak dicentang agar `checked_out` ikut terbaca saat testing).
  - *Acceptance Criteria*: Jika `date_to < date_from`, tampilkan `ValidationError`.
  - *Odoo Mapping*: Perluasan wizard laporan atau model baru `attendance.recap.wizard`.
- **FR-05.2**: PDF & ringkasan rekap menampilkan **1 baris ringkasan per karyawan**:
  - *Acceptance Criteria*: Kolom wajib:
    - Nama & Kode Karyawan, Departemen, Shift
    - **Total Hari Hadir** (jumlah tanggal lokal unik yang memiliki `check_in`)
    - **Total Jam Kerja** (`sum(worked_hours)`)
    - **Total Lembur** (`sum(overtime_hours)`)
    - **Jumlah Telat** (`late_count`) & **Total Menit Telat** (`sum(late_minutes)`)
    - **Belum Check-Out** (jumlah record berstatus `checked_in` pada periode tersebut)
  - *Odoo Mapping*: `AbstractModel` report parser + QWeb template (`web.basic_layout`, wajib `t-out`, tanpa `report_file`).
- **FR-05.3**: Department Manager hanya dapat melihat rekap anggota departemennya; HR Manager melihat semua departemen.
  - *Acceptance Criteria*: Record/domain filter menghormati `group_attendance_dept_manager` (`department_id.manager_id = user.id`) dan `group_attendance_manager`.
  - *Odoo Mapping*: Aturan di `security/ir.access.csv` + domain check di parser.

---

## 4. API Contract Summary (Mengikuti Skill `odoo-rest-api`)

Semua endpoint memakai `type='http'`, `auth='public'`, `csrf=False`, dengan envelope JSON standar:
- Sukses: `{"ok": true, "data": ...}`
- Error: `{"ok": false, "error": "<pesan>"}`

| Method & Endpoint | Auth | Request Summary | Response Summary |
| --- | --- | --- | --- |
| `GET /api/v1/attendance/fingerprint/health` | `X-Device-Key` + `?device_sn=` | Cek koneksi mesin ke Odoo | `200`: `{device_name, server_time_utc, active}` / `401` |
| `POST /api/v1/attendance/fingerprint/push` | `X-Device-Key` | `{device_sn, biometric_id, timestamp, punch_type?}` | `200`: `{log_id, status, action, employee_name, record_name}` / `400` / `401` |
| `POST /api/v1/attendance/fingerprint/batch` | `X-Device-Key` | `{device_sn, logs: [{biometric_id, timestamp, punch_type?}]}` | `200`: `{total, processed, duplicate, unmatched, error, results}` / `400` / `401` |

> **Format Timestamp**: ISO-8601 (`2026-12-25T08:05:00+07:00`) atau `YYYY-MM-DD HH:MM:SS` (jika tanpa offset timezone, diasumsikan zona waktu `Asia/Jakarta` dan dikonversi ke UTC sebelum disimpan).

---

## 5. Security & Production Readiness Checklist

- [ ] `api_key` mesin wajib dicek dengan perbandingan aman (`hmac.compare_digest`).
- [ ] `security/ir.access.csv` menggunakan format Odoo 20 (`id,name,model_id,group_id/id,operation,domain`).
- [ ] `sudo()` pada controller hanya digunakan **setelah** `device_sn` & `api_key` terverifikasi valid dan `active=True`.
- [ ] Saat nanti memakai mesin fingerprint fisik di produksi, server Odoo wajib menggunakan **HTTPS** (VPS + Nginx + SSL) atau berada di LAN kantor yang terlindungi.
- [ ] Seluruh perubahan divalidasi dengan `check_module.py employee_attendance` sebelum di-upgrade.

---

## 6. Open Decisions Sebelum Masuk ke `/plan` Teknis

Mohon tinjau dokumen ini dan konfirmasi 2 hal singkat berikut:
1. **Default timezone timestamp tanpa offset dari mesin/simulator**: pakai **`Asia/Jakarta` (UTC+7)**?
2. **Aturan `duplicate_window_minutes` (anti double-tap)**: default **2 menit** sudah pas, atau ingin **5 menit**?
3. **Nama menu & laporan rekap**: gabung ke modul **`employee_attendance`** (direkomendasikan) atau dipisah jadi modul baru `employee_attendance_fingerprint`?
