# HEALTHCONNECT

HEALTHCONNECT is a modular Django hospital operations starter with role-aware access, patient records, appointment booking, clinical notes, draft/final prescriptions and PDF output, lab orders, pharmacy stock dispensing, billing, notifications, and an audit trail.

## Start locally

1. Use Python 3.11 or newer and install packages: `python -m pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and set a private `DJANGO_SECRET_KEY`. The project reads process environment variables; load `.env` with your preferred local environment manager.
3. For local development, leave `DB_NAME` empty (SQLite). For PostgreSQL, set the `DB_*` values and install a reachable PostgreSQL server.
4. Run `python manage.py migrate`.
5. Create your own administrator login with `python manage.py createsuperuser`.
6. Optionally create fictional, idempotent sample records: `python manage.py seed_demo_data`.
7. Run `python manage.py runserver` and open `http://127.0.0.1:8000/`.

The seed command creates 20 employees per employee category (140 total), 13 departments, sample patients, future appointments, clinical notes, prescriptions, lab orders/tests, medicine batches and invoices. It refreshes appointment fixtures for the demo patients when rerun; other seeded records use stable IDs and do not duplicate. Seeded employee accounts are inactive and have unusable passwords. No shared or fabricated login credentials are included. An administrator must deliberately create/activate real logins and assign roles.

## Roles and administration

The custom user model supports Super Admin, Hospital Admin, Doctor, Nurse, Receptionist, Pharmacist, Laboratory Technician, Accountant, and Patient. Role-specific Django Groups and model permissions are created during `migrate`. Use Django Admin to manage users, departments, employees, patients, appointments and activate accounts. New public registrations are patient-only. Use Django Admin or `createsuperuser` for trusted account provisioning; do not expose staff account creation to the public.

Backend views enforce role access. Patient portal queries are scoped to the signed-in patient. Doctors see patients with an appointment on record; nurses require an explicit `PatientCareAssignment`. Appointment slots have a database uniqueness constraint for active appointments. Pharmacy dispensing records inventory movements in a transaction; billing records payments but does not claim to process online payments.

## Commands

- `python manage.py check` — Django configuration checks.
- `python manage.py makemigrations` — create schema migration files after model changes.
- `python manage.py migrate` — apply migrations.
- `python manage.py seed_demo_data` — safely add the fictional demo set; reruns do not duplicate keyed records.
- `python manage.py test` — run automated authorization and integrity tests.

## Configuration and security

SQLite is intended for local development. Configure PostgreSQL for deployment. Set `DJANGO_DEBUG=0`, a private randomly generated secret, and production hosts before exposure. Transactional email can use Brevo's HTTP API after a sender is verified, by setting `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, and (optionally) `BREVO_SENDER_NAME` as environment secrets; SMTP remains an optional fallback for local development. `HEALTHCONNECT_DEMO_EMAILS=1` enables generic secure-portal email alerts after prescription finalization, invoice creation/payment, and approved lab results. These messages contain no patient, medical, or billing details and link to the signed-in portal; the feature is disabled by default. The `send_demo_email` command sends one fictional test email only after interactive confirmation of a mailbox the operator controls. Brevo accepting the request does not by itself confirm inbox delivery. Do not send real patient information through this demo or hobby-tier services. Online payment processing, medical document uploads, and production deployment hardening are not implemented. Prescription and invoice PDFs are generated on request with ReportLab. Patient files are not uploaded or served publicly.

See [docs/architecture.md](docs/architecture.md) and [docs/role-permission-matrix.md](docs/role-permission-matrix.md) for design details and current permission boundaries.
