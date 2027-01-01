# Decision 0001: local-first modular monolith

Status: accepted for MVP.

We use one FastAPI process with separate domain, service, storage and API modules. A modular monolith keeps the research flow traceable and testable. SQLite makes local setup repeatable without another service. There is no claim of PostgreSQL support. A separate worker, queue or microservice would add operational cost before measured workload justifies one.
