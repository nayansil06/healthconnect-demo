# Architecture and database notes

## Application modules

- `accounts`: custom user model and the nine application roles.
- `core`: departments, employee profiles, care assignments, shared forms, permission helpers and web workflows.
- `patients`: patient identity and demographic/contact records.
- `appointments`: doctor/department schedule and slot constraints.
- `clinical`: attributed medical notes and version-safe finalized prescription workflow.
- `laboratory`: test catalogue, orders, results and approving technician.
- `pharmacy`: medicines, batches, dispensing, and stock transactions.
- `billing`: invoices and decimal payment transactions.
- `auditlog`: actor, action, record reference, timestamp and minimal metadata.
- `notifications`: in-app event messages for appointment, prescription, laboratory and billing updates.

Each domain has independent Django migrations. Models use foreign keys with protective deletion for clinical and financial history; timestamps are included on changing records. Appointment slots are indexed and have a partial unique constraint preventing two non-cancelled visits for a doctor at the same start time. Medicine batches are unique per medicine and batch number. Patient/employee IDs and invoice/prescription IDs are unique.

## Workflow and authorization

Public registration creates patient accounts only. Staff accounts are provisioned through trusted administration. A role-specific Django Group is assigned to each user, with Django model permissions provisioned after migrations; the `roles_allowed` decorator also checks authorization in request handlers. Patient list, appointment, invoice and report queries are scoped to the requesting patient. Clinical record access checks appointment-based doctor access or explicit nurse assignment. A doctor creates prescriptions only for patients with an appointment and can finalize a draft once; the PDF endpoint serves a patient's own finalized prescription.

Appointment insertion and pharmacy deductions use database transactions. Billing payments use decimal values and record receipts internally; there is no payment gateway integration. A lab technician entering results marks the result approved and stores the approving account. Audit entries are created for primary patient, appointment, clinical, lab, prescription, pharmacy and billing events.

## Data handling limitations

This is a development baseline, not a production-certified electronic health record. There are no file uploads, external payment gateway, SMTP delivery, full change-history snapshots, doctor availability calendar, nurse task/shift workflow, or production media controls. Staff access should be reviewed with the hospital's privacy and compliance requirements before using real patient information.
