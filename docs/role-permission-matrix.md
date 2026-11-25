# Role and permission matrix

Permissions are checked on the server by role decorators and object-scoped queries. Django Admin is restricted to Django staff/superusers unless an admin view is explicitly added.

| Capability | Super Admin | Hospital Admin | Doctor | Nurse | Receptionist | Pharmacist | Lab Technician | Accountant | Patient |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Dashboard | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | own portal |
| Employee/dept directory | ✓ | ✓ | — | — | — | — | — | — | departments only |
| Patient registration | ✓ | ✓ | — | — | ✓ | — | — | — | self-registration |
| Patient records | all | all | appointment-linked | assigned only | search/basic workflows | — | — | — | own only |
| Appointment booking | ✓ | ✓ | assigned schedule | — | ✓ | — | — | — | own only |
| Clinical notes | ✓* | ✓* | authorized patients | assigned patients | — | — | — | — | own view |
| Prescriptions | — | — | create/finalize | — | — | — | — | — | own finalized PDF |
| Laboratory orders/results | view | view | request | — | — | — | enter/approve | — | own view |
| Dispensing/stock | — | — | — | — | — | dispense | — | — | — |
| Invoices/payments | ✓ | ✓ | — | — | — | — | — | manage | own view/pay history |
| Audit trail | ✓ | ✓ | — | — | — | — | — | — | — |
| Notifications | own inbox | own inbox | own inbox | own inbox | own inbox | own inbox | own inbox | own inbox | own inbox |

`✓*` Admin clinical note creation is not exposed in the current UI. User role grants are separate from Django's `is_staff`/`is_superuser` flags. This matrix describes implemented routes, not a claim of completed functionality for all capabilities named in the original specification.
