![System map](atlas/system-map-light.svg)

Interactive version: [atlas/index.html](atlas/index.html)

![Booking with a deposit](atlas/flow-booking-light.svg)

1. The patient picks a free time on the clinic's page.
2. The site asks the application to hold that time.
3. The application saves a held booking that expires in 30 minutes.
4. The application asks the payment provider for a checkout page for the deposit.
5. The patient pays on the provider's page.
6. The provider tells the application the deposit was paid. The message is checked, stored and queued.
7. The job runner records the payment and confirms the booking in one step.
8. The job runner sends the confirmation email.

![Payment arrives after the hold expired](atlas/flow-late-payment-light.svg)

1. The hold runs out. The job runner marks the booking expired and the time becomes free.
2. A payment message for that booking arrives late.
3. The job runner tries to confirm the booking again.
4. The time was taken, so the job runner refunds the deposit automatically.
5. The patient gets an apology with a link to rebook.

```mermaid
erDiagram
  clinic ||--o{ practitioner : "works at"
  clinic ||--o{ service : "offered by"
  clinic ||--o{ patient : "known to"
  practitioner ||--o{ booking : "with"
  service ||--o{ booking : "for"
  patient ||--o{ booking : "made by"
  booking ||--o{ payment : "deposit for"
  clinic ||--o{ staff_user : "works at"
  staff_user ||--o{ audit_log : "done by"
  clinic {
    uuid id PK
    text name
    text slug UK
    text time_zone
    text payment_account
    int retention_months
  }
  practitioner {
    uuid id PK
    uuid clinic_id FK
    text name
    jsonb weekly_hours
    boolean active
  }
  service {
    uuid id PK
    uuid clinic_id FK
    text name
    int duration_min
    int deposit_cents
  }
  patient {
    uuid id PK
    uuid clinic_id FK
    text name
    citext email
    text phone
  }
  booking {
    uuid id PK
    uuid practitioner_id FK
    uuid service_id FK
    uuid patient_id FK
    tstzrange during
    text status
    timestamptz hold_expires_at
  }
  payment {
    uuid id PK
    uuid booking_id FK
    text provider_ref UK
    int amount_cents
    text status
    timestamptz paid_at
  }
  staff_user {
    uuid id PK
    uuid clinic_id FK
    text email UK
    text role
  }
  audit_log {
    uuid id PK
    uuid staff_user_id FK
    text action
    text subject
    timestamptz at
  }
```

```mermaid
stateDiagram-v2
  [*] --> held
  held --> confirmed: deposit paid
  confirmed --> attended: staff marks attended
  held --> expired: 30 minutes without payment
  expired --> confirmed: late payment and the time is still free
  confirmed --> cancelled: cancelled
  confirmed --> no_show: staff marks no-show
  attended --> [*]
  cancelled --> [*]
  no_show --> [*]
```
