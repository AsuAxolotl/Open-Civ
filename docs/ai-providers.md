# AI providers

AI is disabled unless `AI_ENABLED=true`. Implement `AIProvider` for a local or hosted model without
hard-coding a provider into the core application. Providers return JSON-like data only; `AIExtractor`
validates it against `StructuredExtraction` and records provider, model, prompt/schema versions, raw
output, timestamp, and validation result in `AIExtraction`.

Valid output is a **candidate**, not a civic record. It must still pass the ordinary validation and
review process before a future workflow may persist it.
