# ADR 0001: Keep Orbit a modular monolith

- **Status:** Accepted
- **Date:** 2026-12-14

## Context

Orbit is a small, single-deployable product. Its workflows need internal capability replaceability without the operational and data-distribution costs of independently deployed services.

## Decision

Keep one deployable modular monolith and one product bounded context. Organize code around Inbox, Tasks, Study, Relationships, and Energy capabilities. Capabilities communicate through small public application contracts while keeping their own domain, application, API, and persistence responsibilities. Continue using one SQLite database and the existing schema, with module-owned persistence access. Keep AI behind use-case-facing ports with Ollama as the sole adapter.

## Consequences

Capabilities can evolve behind in-process contracts without changing deployment topology or splitting persisted data. The shared database remains a deliberate integration constraint. Avoid microservices and multi-provider or framework abstractions until the product requires them.
