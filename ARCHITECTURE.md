# Architecture

Phase 1 establishes a normalized relational core, deployment environment, versioned API shell, and CLI. `civicdata` owns civic concepts; API clients consume stable civic resources rather than database tables.

The API is versioned under `/api/v1`; it exposes civic concepts, never table names. Phase 1 includes
a small source/document attribution relationship solely for the demonstration seed data. Immutable
document archiving, extraction metadata, and full provenance begin in Phase 2.

## Phase 2 document archive

`ingest_document` fingerprints bytes before writing to `FilesystemRawStore`, which places them under
`sha256/<prefix>/<hash>`. `DocumentVersion` makes a retrieval immutable; repeated bytes for the same
document return the existing version, while changed bytes create a new one. `SourceLocation` and
`Evidence` preserve the route from a civic claim to a precise archived version.

## Validation and review

Validation runs independently of extraction and creates durable review items instead of discarding
questionable records. Entity aliases are reviewed data; fuzzy or ambiguous names become review items,
not automatic merges.

## Optional AI

AI providers are isolated in `packages/ai`. They receive text and return strict structured candidate
data. The core system remains operational with AI disabled; no AI provider writes civic records.

## Extension map

- Models and library API: `packages/civicdata/`
- HTTP endpoints: `apps/api/`
- Database migrations: `migrations/`
