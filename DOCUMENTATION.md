# Hospital Project Documentation

Django-based hospital management system with multi-role user accounts (patient, doctor, secretary, admin), appointment scheduling, insurance, wallet payments, and an external HIS (Hospital Information System) sync layer.

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Apps Overview](#apps-overview)
3. [User Roles](#user-roles)
4. [Key Features](#key-features)
5. [Getting Started](#getting-started)
6. [Environment Variables](#environment-variables)
7. [Running the Project](#running-the-project)
8. [Admin Panel](#admin-panel)
9. [HIS Sync](#his-sync)
10. [Templates & UI](#templates--ui)

---

## Project Structure

```
hospital_project/
├── accounts/        # Custom user model, auth, registration, profiles
├── appointments/    # Doctor profiles, clinics, slots, scheduling, polls
├── common/          # Shared abstract models (UUID, TimeStamped, SoftDelete)
├── hospital/        # Hospital and Address CRUD
├── his_sync/        # Models and API client for syncing with external HIS
├── insurance/       # Patient insurance policies and insurance types
├── panel/           # Admin panel views (staff/admin only)
├── wallet/          # Wallet transactions and balance
├── templates/       # HTML templates (RTL, responsive)
├── static/          # Static assets (css, js, images)
├── media/           # User-uploaded files
├── requirements.txt # Python dependencies
├── manage.py
└── hospital_project/
    ├── settings.py
    ├── urls.py
    └── wsgi.py
```

---

## Apps Overview

| App | Purpose |
|-----|---------|
| `accounts` | Custom `User` model (email-based), `Role`, `Verification` OTP, auth backends, role-based mixins |
| `appointments` | `DrSpecialist`, `Clinic`, `DrVisitTimeSlots`, `DrTiming`, `DrAvailability`, booking, postpone, cancel, polls |
| `common` | Abstract base models: `TimeStampedModel`, `UUIDModel`, `SoftDeleteModel` |
| `hospital` | `Hospital` and `Address` models + CRUD views |
| `his_sync` | Models mirroring HIS entities (`PatientBedridden`, `PatientDrug`, `PatientGivenService`, `PatientMarcoPacs`, `PatientReception`, `ServiceTypes`), sync endpoint, and `HISApiClient` |
| `insurance` | `InsuranceType` and `BaseInsurance` |
| `panel` | Admin dashboard and CRUD views for hospitals, doctors, specialists, clinics, slots, insurance types, polls, secretaries, HIS sync stats |
| `wallet` | `Wallet` transaction records with multiple payment statuses |

---

## User Roles

The system uses a `Role` model (ManyToMany to `User`) with the following role names:

- **patient** — can search doctors, book slots, cancel own slots, view history, manage insurance and wallet
- **doctor** — can manage timings, availability, view secretaries, view patient history, cancel/postpone slots, view reports
- **secretary** — can book/cancel/postpone slots on behalf of doctors
- **admin** — can access `/panel/` (assigned via role or `is_staff=True`)
- **staff** (`is_staff=True`) — full admin access, including HIS sync endpoints (`/his-sync/`)

Authentication is email-based. The custom backend (`accounts.backends.UsernameOrEmailBackend`) also supports `<phone>@qiyasi.local` for phone-registered patients.

---

## Key Features

- **OTP-based registration** via phone (`accounts.views.RegisterPhoneView`, `RegisterVerifyView`, `RegisterCompleteView`)
- **Appointment booking** with slot availability, postpone, and cancel flows
- **Doctor weekly timings** and date-specific availability windows
- **Polls** per hospital, per doctor
- **Wallet** with status tracking (`ACCEPTED`, `REJECTED`, `WAITING`, `WAITING_FOR_ADMIN`, etc.)
- **HIS sync** via external API at `http://80.191.41.113:8087`; `HISApiClient` handles token generation and Shamsi date conversion
- **Responsive RTL templates** with sidebar navigation and status badges for slots

---

## Getting Started

### Prerequisites

- Python 3.9+
- pip

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Database Setup

```bash
python manage.py migrate
python manage.py createsuperuser
```

The default database is `db.sqlite3` (see `hospital_project/settings.py`). Override by updating `DATABASES` in settings if needed.

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | `change-me-in-production` | Django secret key |
| `DJANGO_DEBUG` | `True` | Django debug mode |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated allowed hosts |

---

## Running the Project

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` — the landing page is served by `accounts.views.LandingView`.

### URL Prefixes

| Prefix | App |
|--------|-----|
| `/` | Landing page |
| `/admin/` | Django admin |
| `/accounts/` | Login, register, profile, history |
| `/hospital/` | Hospital list/detail |
| `/appointments/` | Patient & doctor dashboards, booking |
| `/insurance/` | Patient insurance |
| `/wallet/` | Patient wallet |
| `/his-sync/` | Staff list views + HIS sync endpoint |
| `/panel/` | Admin panel (staff or `admin` role) |

---

## Admin Panel

The `/panel/` section is gated by `PanelAccessMixin` (staff or users with the `admin` role).

Routes under `/panel/`:

- `hospitals/` — CRUD
- `doctors/` — list, detail, create
- `specialists/` — list, create
- `clinics/` — list, create, edit
- `slots/` — list with date/status/doctor filters
- `insurance/` — types CRUD
- `polls/` — list, create
- `his/` — HIS sync dashboard with record counts
- `secretaries/` — list, create

---

## HIS Sync

The external HIS is accessed via `his_sync.his_client.HISApiClient`:

1. `generate_token()` — POST `/sync-by-his/generate-token`
2. `validate_token(token)` — POST `/sync-by-his/validate-token`
3. `get_reception_list(national_id, last_sync_date)` — syncs reception records
4. `get_marcopacs_list(national_id, last_sync_date)` — syncs PACS records
5. `sync_all_for_patient(national_id, last_sync_date)` — runs the full flow

Dates are converted to Shamsi (Jalali) format via `jdatetime`.

The staff-only endpoint `POST /his-sync/sync/` accepts JSON like:
```json
{"entity": "PatientReception", "data": [{"receptionID": "...", "nationalNo": "..."}]}
```
and bulk-upserts records into the his_sync models.

---

## تمدید خودکار برنامه هفتگی

برای اجرای خودکار روزانه، این خط را به crontab اضافه کنید:

```
0 1 * * * cd /path/to/hospital_project && python3.10 manage.py extend_schedules
```

یا از طریق پنل مدیریت، دکمه "تمدید نوبت‌های هفتگی" را بزنید.

منطق: برای هر برنامه هفتگی فعال پزشک، اگر فقط یک هفته از نوبت‌های تولید شده باقی مانده باشد، یک هفته جدید به صورت خودکار تولید می‌شود.

## Templates & UI

- Base template: `templates/base.html`
- Panel template: `templates/panel/base_panel.html` (sidebar layout)
- Landing: `templates/landing.html`
- Auth: `templates/accounts/`
- Appointment booking: `templates/appointments/`
- All static files in `static/` (css, js, images)
- User uploads in `media/`

The UI is RTL with Persian (Farsi) labels, emoji section headings (🏨, 🩺, 👩‍💼, etc.), and color-coded status badges for slots (`AVAILABLE`, `RESERVED`, `VISITED`, `CANCEL`, `CANCEL_BY_DOCTOR`, `ABSENT`).
