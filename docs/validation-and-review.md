# Validation and review

Phase 6 validation treats doubtful data as review work, not verified fact. `civicdata validate`
checks motion references, vote values, service dates, and provenance requirements. Each finding creates
or retains an open `ReviewItem`.

Person resolution uses exact canonical names and approved aliases only. Multiple possible identities
create an `ambiguous_person` review item; the system never merges them automatically. Administrators
can inspect `GET /api/v1/review-items` and resolve items with `POST /api/v1/review-items/{id}`.
