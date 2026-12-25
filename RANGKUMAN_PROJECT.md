# Rangkuman Project Belajar Odoo 20 (`e:\Odoo\custom_addons`)

Dokumen ini merangkum seluruh modul, fitur, dan konfigurasi pengembangan Odoo 20 yang sudah dibuat di workspace `e:\Odoo\custom_addons`.

> **Terakhir diverifikasi**: 25 Desember 2026  
> **Hasil validator statis (`check_module.py --all`)**: 5 modul `[PASS]`, 1 modul `[FAIL]` (`custom_restaurant`).

---

## 1. Daftar Modul di Workspace

| Modul | Jenis | `depends` | `application` | Status Validator Statis |
| --- | --- | --- | --- | --- |
| `employee_attendance` | Standalone (dari 0) | `['base', 'mail']` | `True` | `PASS` (0 error, 0 warning) |
| `latihan_perpustakaan` | Standalone (dari 0) | `['base']` | `True` | `PASS` (0 error, 0 warning) |
| `contact_extension` | Inherit (`res.partner`) | `['base', 'contacts']` | `False` | `PASS` (0 error, 0 warning) |
| `hr_extension` | Inherit (`hr.employee`) | `['hr']` | `False` | `PASS` (0 error, 0 warning) |
| `sale_extension` | Inherit (`sale.order`) | `['sale_management']` | `False` | `PASS` (0 error, 0 warning) |
| `custom_restaurant` | Inherit (`pos_restaurant`) | `['pos_restaurant']` | `False` | `FAIL` (1 error: file legacy `security/ir.model.access.csv`) |

---

## 2. Detail Modul Standalone (Bikin dari 0)

### A. `employee_attendance` (v0.2 — Project Utama)
Aplikasi absensi karyawan multi-role lengkap dengan dashboard interaktif, kiosk tablet lobi, workflow koreksi, dan laporan PDF.

- **Security Multi-Role (`security/`)**:
  - `attendance_security.xml`: Hierarki 3 role menggunakan `res.groups.privilege` (`Employee Attendance`):
    - **Employee** (`group_attendance_user`)
    - **Department Manager** (`group_attendance_dept_manager`)
    - **HR Manager** (`group_attendance_manager`)
  - `ir.access.csv`: Aturan akses & domain Odoo 20 untuk seluruh model (`department`, `shift`, `employee`, `record`, `correction`, `report.wizard`).
- **Master Data & Sequence (`data/`)**:
  - `ir_sequence_data.xml`: Penomoran otomatis untuk absensi (`ATT/%(year)s/`) dan koreksi (`COR/%(year)s/`).
  - `shift_data.xml`: Shift default **Regular Office (08:00 - 17:00)**, toleransi keterlambatan **15 menit**, standar **8 jam kerja**.
- **Models (`models/`)**:
  - `shift.py` (`attendance.shift`): Master jam kerja, toleransi keterlambatan, dan validasi jam.
  - `department.py` (`attendance.department`): Master departemen, `active`, dan smart button jumlah karyawan (`action_view_employees`).
  - `employee.py` (`attendance.employee`): Profil karyawan dengan chatter (`mail.thread`, `mail.activity.mixin`), relasi 1-1 ke `res.users` (`models.Constraint`), `shift_id`, `kiosk_pin` (4–6 digit angka, khusus Manager/HR), dan smart button riwayat absensi.
  - `attendance_record.py` (`attendance.record`): Pencatatan Check-In/Out, `work_mode` (`wfo`/`wfh`/`onsite`), lokasi GPS opsional, anti double check-in, kalkulasi otomatis `is_late`, `late_minutes`, dan `overtime_hours`, serta helper dashboard & kiosk.
  - `correction.py` (`attendance.correction`): Alur pengajuan koreksi (`draft` → `submitted` → `approved` / `rejected`) yang otomatis memperbarui atau membuat `attendance.record` saat disetujui.
- **API & Frontend OWL 3 (`controllers/`, `static/`)**:
  - `controllers/controllers.py`: Endpoint JSON-RPC (`type='jsonrpc'`, `auth='user'`):
    - `/api/attendance/dashboard`, `/api/attendance/check_in`, `/api/attendance/check_out`
    - `/api/attendance/kiosk/employees`, `/api/attendance/kiosk/toggle`
  - **My Attendance Dashboard** (`attendance_dashboard.{js,xml,scss}`): Hero profil, jam real-time, timer durasi kerja, pilihan mode kerja, KPI bulan ini, ringkasan tim (Manager/HR), dan tabel absensi terbaru.
  - **Lobby Kiosk Mode** (`attendance_kiosk.{js,xml,scss}`): Tampilan *fullscreen* untuk tablet lobi (khusus Department Manager / HR Manager), pencarian karyawan, numpad **wajib PIN**, layar sambutan *auto-reset* 4 detik, dan tombol **Exit Kiosk**.
- **Views, Pembatasan Role & PDF Report (`views/`, `wizard/`, `report/`)**:
  - View lengkap: `list`, `form`, `search`, `calendar`, `graph`, `pivot`, dan smart buttons.
  - Field `shift_id`, `check_in`, dan `check_out` dikunci `readonly` bagi Employee biasa (wajib lewat Correction Requests).
  - Menu **Employees**, **Reporting**, dan **Kiosk Mode** dibatasi minimal `Department Manager`; menu **Configuration** khusus `HR Manager`.
  - Wizard & QWeb PDF Report (`web.basic_layout` + `AbstractModel` parser + `t-out`) dengan banner header, 4 kartu KPI, dan tabel detail absensi.

### B. `latihan_perpustakaan` (v0.1)
Modul latihan awal untuk memahami struktur dasar modul Odoo (`__manifest__.py`, model sederhana `latihan_perpustakaan.latihan_perpustakaan` dengan field `name`, `umur`, `pekerjaan`, `description`, `security/ir.access.csv`, dan view dasar).

---

## 3. Detail Modul Inherit (Extend Modul Bawaan Odoo 20)

Semua modul ekstensi menggunakan `application: False` dan tidak mengedit folder core Odoo.

### A. `contact_extension` (`depends: ['base', 'contacts']`)
- **Model (`models/res_partner.py`)**: `_inherit = 'res.partner'`, menambah field `nik_ktp` (validasi `@api.constrains` wajib 16 digit angka jika diisi) dan `customer_level` (`regular` / `vip` / `platinum`).
- **Views (`views/res_partner_views.xml`)**:
  - `base.view_partner_form`: menyisipkan `customer_level` dan `nik_ktp` setelah `category_id`.
  - `base.view_partner_tree`: menambah kolom badge `customer_level` dan `nik_ktp`.
  - `base.view_res_partner_filter`: menambah filter **VIP & Platinum** dan Group By **Customer Level**.

### B. `hr_extension` (`depends: ['hr']`)
- **Model (`models/hr_employee.py`)**: `_inherit = 'hr.employee'`, menambah:
  - `bpjs_number` (field-level security `groups='hr.group_hr_user'`).
  - `emergency_relation` (`spouse` / `parent` / `sibling` / `other`).
  - `uniform_size` (`S` / `M` / `L` / `XL` / `XXL`).
- **Views (`views/hr_employee_views.xml`)**: Meng-inherit `hr.view_employee_form` untuk menyisipkan `emergency_relation` di tab **Personal** (bagian *Emergency Contact*) dan grup **Additional HR Info** (`bpjs_number`, `uniform_size`) di tab **Work**.

### C. `sale_extension` (`depends: ['sale_management']`)
- **Model (`models/sale_order.py`)**: `_inherit = 'sale.order'`, menambah `delivery_note` dan `discount_reason`, serta **override `action_confirm()`** (menolak konfirmasi jika ada baris diskon > 10% tanpa `discount_reason`, lalu memanggil `super().action_confirm()`).
- **Views (`views/sale_order_views.xml`)**: Meng-inherit `sale.view_order_form` dan `sale.sale_order_tree`.
- **Report (`report/sale_report_templates.xml`)**: Meng-inherit `sale.report_saleorder_document` untuk menampilkan kotak **Delivery Note** di PDF Quotation/Sales Order menggunakan `t-out`.

### D. `custom_restaurant` (`depends: ['pos_restaurant']`)
Modul kustomisasi POS Restaurant (di luar rangkaian latihan absensi/inherit di atas). Saat dicek validator statis masih terdapat 1 error: adanya file legacy `security/ir.model.access.csv` (Odoo 20 menggunakan `security/ir.access.csv`).

---

## 4. Setup Konsistensi AI, Validator & Editor

- **Rule Selalu Aktif**: `AGENTS.md` — berisi path Odoo 20 lokal, aturan *Verify-First* (cek core addons sebelum menulis `inherit_id`/`xpath`), daftar breaking changes Odoo 20, dan validasi wajib.
- **Skills (On-Demand)** di `.agents/skills/`:
  - `odoo-new-module/SKILL.md`: SOP membuat modul standalone baru dari 0.
  - `odoo-inherit-module/SKILL.md`: SOP meng-inherit modul bawaan Odoo 20.
  - `odoo-owl-report/SKILL.md`: SOP komponen OWL 3, JSON-RPC controller, dan QWeb PDF report.
- **Script Validator Statis**: `.agents/scripts/check_module.py` — mengecek `py_compile`, anti-pattern Python (`_sql_constraints`, `type='json'`), manifest `data`/`assets`, format `security/ir.access.csv`, parse XML, validasi RNG view Odoo 20, dan lint QWeb/OWL 3.
  ```powershell
  & "C:\Program Files\Odoo 20.0.20261210\python\python.exe" e:\Odoo\custom_addons\.agents\scripts\check_module.py --all
  ```
- **Konfigurasi Editor**: `.vscode/settings.json` — asosiasi bahasa (`*.py`, `*.xml`, `*.js`, `*.scss`), bracket colorization, `tabSize: 4`, `formatOnSave`, dan default formatter Prettier untuk JS/SCSS/JSON.

---

## 5. Catatan & Tindak Lanjut Opsional
1. **`custom_restaurant`**: rapikan/hapus file legacy `security/ir.model.access.csv` jika tidak diperlukan atau migrasikan ke `security/ir.access.csv` agar seluruh workspace lolos `check_module.py --all`.
2. **Timezone User di Odoo**: pastikan **Preferences → Timezone** akun diset ke `Asia/Jakarta` agar jam Check-In di dashboard/kiosk sesuai dengan WIB.
3. **Materi Lanjutan yang Bisa Dicoba**:
   - Menyatukan konsep `employee_attendance` agar meng-inherit `hr.employee` bawaan Odoo.
   - Membuat endpoint REST/JWT untuk integrasi aplikasi mobile.
   - Praktik deploy Odoo ke VPS + domain + Nginx + SSL (HTTPS).
