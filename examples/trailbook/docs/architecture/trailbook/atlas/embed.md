![System map](atlas/system-map-light.svg)

Interactive version: [atlas/index.html](atlas/index.html)

![Logging a hike with photos](atlas/flow-log-a-hike-light.svg)

1. The member opens Trailbook, signs in with an emailed link and fills in the hike.
2. The page shrinks each chosen photo to about 0.3 MB before anything is sent.
3. The page saves the hike.
4. For each photo, the page asks the upload helper for an upload address.
5. The helper checks that the member really is signed in.
6. The page uploads the photo straight to storage, then records it against the hike.

![The weekly backup](atlas/flow-weekly-backup-light.svg)

1. The scheduled job exports the whole database.
2. It stores the encrypted file and deletes backups older than eight weeks.

```mermaid
erDiagram
  member ||--o{ hike : "logged by"
  hike ||--o{ photo : "belongs to"
  member {
    uuid id PK
    text email UK
    text name
    timestamptz joined_at
  }
  hike {
    uuid id PK
    uuid member_id FK
    date hiked_on
    text route
    numeric distance_km
    text notes
  }
  photo {
    uuid id PK
    uuid hike_id FK
    text storage_key UK
    timestamptz deleted_at
  }
```
