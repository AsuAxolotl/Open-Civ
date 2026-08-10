# Connector development

Phase 3 connectors discover public URLs; they do not download or parse documents. Start with a
YAML configuration in `connectors/` using the example configuration as a template. The CLI validates
the configuration before it is used.

For the usual case, start with the guided command instead of writing YAML by hand:

```sh
civicdata connect https://www.example.gov/meetings --name "Example City" --state "Georgia"
```

It creates `connectors/example-city-georgia/example-city-georgia.yaml`, limits crawling to the
URL's hostname, defaults to a conservative 0.5 requests/second, and prints the next validation and
crawl commands. It never contacts the government website while creating settings. Do not overwrite
an existing connector; use a new slug or review the existing configuration first.

When configuration cannot represent a publishing system, subclass `GovernmentConnector` under
`packages/connectors/`. Implement only the discovery capabilities the government actually provides.
Do not embed crawl or extraction behavior in a connector; those belong to later phases.
