# Workflows

Phase 7 uses Prefect tasks for crawl, ingest, extract, validate, index, and reprocess operations.
Tasks declare retries and can be invoked individually; reprocessing reads a `DocumentVersion` from the
raw archive, so it does not redownload material. `index_task` is deliberately a stable no-op seam until
Phase 12 provides a search provider.

For local execution, call the flows from `civicworkflows.flows`. For a deployed Prefect server, use the
optional `worker` Compose profile after creating a compatible work pool.
