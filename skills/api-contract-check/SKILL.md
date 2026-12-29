---
name: api-contract-check
description: Check cross-service impact before changing any route or event in CampusEats. Use this BEFORE planning or writing code whenever a ticket or request adds, changes, renames or removes an endpoint, path, request or response field, status code, error code, header or RabbitMQ event, or when one service calls another (for example order calling catalog), even if the user does not mention contracts or breaking changes.
---

# API contract check

A change in one service can silently break another, and each service's own
tests will still pass. Find every caller and consumer before changing anything.

1. Name each route or event affected, with its current and proposed shape
   (method, path, fields and types, status and error codes, payload).
2. Find who depends on it: the gateway (routing and public paths), every
   service that calls the route (look for URL variables such as CATALOG_URL),
   every consumer of the event, tests and README examples.
3. Read those files through the GitHub connector. If it is not available, ask
   the user to attach them and wait. Never guess what a file contains.
4. Report a table: caller or consumer | file | what it relies on | breaks? (yes/no) | fix.
   List anything you could not check. If nothing depends on it yet, say so and
   state the contract that future callers will rely on.
5. Stop and wait for approval before any code. If there is a ticket, offer to
   post the findings as a comment on it.
