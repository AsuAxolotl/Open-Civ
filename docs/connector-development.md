# Connector development

Phase 3 connectors discover public URLs; they do not download or parse documents. Start with a
YAML configuration in `connectors/` using the example configuration as a template. The CLI validates
the configuration before it is used.

When configuration cannot represent a publishing system, subclass `GovernmentConnector` under
`packages/connectors/`. Implement only the discovery capabilities the government actually provides.
Do not embed crawl or extraction behavior in a connector; those belong to later phases.
