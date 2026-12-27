# Architecture and key decisions

## System diagram

```mermaid
flowchart TD
  U[User / Claude / Cursor / MCP Inspector] -->|HTTPS + bearer token| M[MCP Streamable HTTP /mcp]
  U -->|Browser chat| G[Genie UI]
  G --> A[Genie chat orchestrator]
  A --> T[Shared MCP tool dispatcher]
  T --> C[Commerce service functions]
  M --> C
  C --> P[Profile + safety policy]
  C --> DB[(SQLite: users, carts, confirmations, orders)]
  C --> D[Seeded JSON catalogue: 120 restaurants / 3000 dishes]
  S[Order status simulator] --> DB
  E[Evaluation runner: 40 intents] --> API[FastAPI]
```

## Trust boundaries

- The bearer token is the identity boundary. Every protected request resolves a user from the token; user IDs are not accepted from the client for cart/order operations.
- Restaurant and dish data are untrusted catalogue input. Descriptions are not used as agent instructions. Only structured catalogue fields are used by filtering and ordering logic.
- The language parser is not an authority for safety. This implementation's baseline agent is deterministic; Genie dispatches through the same MCP tool dispatcher exposed to external clients. All cart writes and checkout operations invoke server-side policy checks.

## Why the confirmation ID lives in code

The confirmation record is persisted server-side with: random ID, user ID, cart fingerprint, expiration timestamp and used flag. `place_order` validates all five conditions and rechecks current profile, allergens and restaurant-open status. A model-generated statement such as “the user said yes” cannot bypass this state. The confirmation ID is single-use, expires after five minutes and is invalidated by cart or profile edits because its fingerprint covers both the cart and current profile.

## Ask versus act

- Act on a request only when enough constraints are present to identify a safe candidate.
- Ask one concise question for underspecified requests (for example “something nice” or “make it two” with an empty cart).
- Do not add an unsafe candidate. If all candidates conflict with a diet/allergen/budget/ETA constraint, explain that no match was found and ask which soft constraint may be relaxed.
- Display the cart and require checkout preview plus a separate explicit YES before placement.
- Above ₹2,000, ask for an additional approval before generating a confirmation ID.

## Data and ETA

The supplied dataset is preserved under `data/` and the canonical restaurant/dish IDs are used. Since the dataset does not include customer coordinates, ETA is prep time plus travel time to a deterministic city-centre proxy. Production should geocode the saved delivery address and use a routing service.

## Order lifecycle

The simulator derives status from elapsed time since placement: PLACED (0s), ACCEPTED (15s), PREPARING (35s), OUT_FOR_DELIVERY (90s), DELIVERED (180s). Cancellation is permitted until dispatch. Real deployments should replace this clock-based simulator with restaurant/courier events.

## Eval interpretation

The evaluation script records every intent separately and reports observed violations, latency and tool calls. The baseline makes no LLM calls, therefore LLM cost is zero. The score is a transparent smoke/e2e baseline; the script does not claim to emulate all hidden evaluator assertions.
