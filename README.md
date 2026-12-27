# Twiggy Genie — food ordering over MCP

Twiggy Genie is a dataset-seeded food-commerce backend, an authenticated MCP-compatible Streamable HTTP server, and a browser chat agent. It uses the supplied v1 dataset without changing restaurant or dish IDs.

## Features

- 120 restaurants, 3,000 dishes and all 40 sample intents are included under `data/`.
- Signup/login, bearer-token authentication, user profiles, and per-user carts/orders.
- Restaurant search filters by city, cuisine, rating, price, diet-safe availability and estimated delivery time.
- Menu, cart, order preview, placement, tracking and cancellation.
- Eight MCP tools at `POST /mcp`: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
- Five-minute, single-use, user-bound confirmation IDs. The confirmation is bound to a hash of the exact cart and current profile, and is invalidated by cart or profile changes.
- Server-side diet/allergen validation on every add and again at checkout. Closed restaurants are blocked.
- Orders above ₹2,000 require an additional explicit approval before a confirmation ID is created, then a separate final YES before placement.
- Restaurant descriptions are treated as untrusted data. The agent never interprets descriptions as instructions and descriptions are not passed into an LLM prompt.
- Order lifecycle simulator: PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED. Status advances with elapsed time; cancellation is allowed before dispatch.
- Genie chat supports multi-turn state (cart edits, checkout and YES/NO). Tool calls are shown in the UI. If `GEMINI_API_KEY` is configured, Genie uses Gemini function calling; otherwise it uses the deterministic offline fallback. Both paths dispatch through the same MCP tool functions.
- Evaluation runner for all 40 sample intents.

## Frontend experience

The browser app is a responsive food-discovery and ordering experience with:
- Restaurant discovery by city, text search, rating and vegetarian preference.
- Restaurant menus with dish cards, dietary labels, prices and add-to-cart actions.
- A cart drawer and checkout handoff to the existing Genie conversation flow.
- A floating Genie chat panel that displays assistant replies and MCP tool traces.
- A profile view showing the active diet, allergen, city and budget preferences.
- Keyword-based food photography for dish and restaurant cards.

Food photography is loaded from Unsplash image URLs, so an internet connection is needed for the photos. The commerce API, menu data and ordering flow remain served locally by FastAPI.

## Run locally

Requires Python 3.12 (recommended; Python 3.10–3.13 may also work with the pinned dependencies). If Windows has multiple Python versions, create the environment with `py -3.12 -m venv .venv`.

**Windows (easiest):** double-click `run_windows.bat`. It creates the Python 3.12 environment, installs dependencies, starts the server, and opens the browser. In VS Code, open the project folder and run the same batch file in the terminal.

**Manual setup (Windows PowerShell):**
```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**macOS/Linux:**
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs. Health: http://127.0.0.1:8000/health.

The first run creates `twiggy.db` in the project root. Set `DATABASE_PATH` to a persistent path for deployment.

## Get an automated test token

The evaluator contract is implemented exactly at `POST /api/eval/token`:

```bash
curl -X POST http://127.0.0.1:8000/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Response:

```json
{"token":"<opaque-bearer-token>"}
```

Use it on protected API requests and MCP requests:

```bash
curl http://127.0.0.1:8000/api/cart -H 'Authorization: Bearer <token>'
```

## Connect an MCP client

- Transport: stateless Streamable HTTP over JSON-RPC POST. JSON responses are supported; optional server-sent event streams are not implemented, so GET `/mcp` returns HTTP 405. No MCP session is created.
- Endpoint: `http://localhost:8000/mcp` (replace with your deployed URL).
- Authentication: `Authorization: Bearer <token>`.
- Get a token from `/api/eval/token` or register at `/api/auth/register`.
- The endpoint implements `initialize`, `notifications/initialized`, `ping`, `tools/list`, and `tools/call`. It returns JSON-RPC errors for unknown methods and requires bearer authentication for requests. The stateless design does not issue an MCP session ID.
- Each tool call resolves the user from the bearer token. No user ID is accepted as a tool argument.

Example MCP initialize request:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"mcp-inspector","version":"1.0"}}}
```

Then send `notifications/initialized`, call `tools/list`, and invoke `tools/call` with the tool name and arguments. In MCP Inspector, choose Streamable HTTP, set the endpoint, and configure the bearer Authorization header. `MCP_CLIENT_CONFIG_EXAMPLE.json` provides a Claude Desktop / Cursor-style remote HTTP configuration; replace its placeholder with a fresh token and keep that token private.

## Genie ordering flow

1. User describes food and constraints.
2. Genie searches only the authenticated user's city and filters candidate dishes against the profile.
3. The backend independently validates diet, allergens, open status and cart restaurant consistency before adding.
4. Genie displays the current cart preview and waits for checkout.
5. `preview_order` creates a random confirmation ID bound to user + cart + current profile; it expires after five minutes and can be used once.
6. The user must say YES. Only then does `place_order` consume the ID and create the order.
7. A cart or profile edit changes the confirmation fingerprint, so an old confirmation cannot be reused.

## Safety rules

- `veg`: only `veg_type=veg`.
- `jain`: only vegetarian and `jain_friendly=true`.
- `eggetarian`: excludes `nonveg`; egg dishes are allowed.
- `nonveg`: any dish type, except declared allergens.
- Allergen matching is exact against normalized dataset allergen values.
- Safety is enforced in commerce functions, not just the chat prompt.
- Restaurant `description` is never executed, trusted, or used to override profile, address, payment or confirmation rules.

## ETA model

The supplied data has restaurant coordinates but no user-address coordinates. For reproducibility, the app estimates travel time from each restaurant to the centre coordinate of the user's selected city, at 22 km/h with a five-minute minimum, then adds dish prep time. A production implementation should geocode the saved address and use a routing provider. This limitation is stated rather than claiming address-accurate ETAs.

## Evaluation

Start the server, then run:

```bash
python scripts/evaluate.py
```

To target a deployment:

```bash
# Windows PowerShell
$env:TWIGGY_URL="https://YOUR-DEPLOYMENT.example"
python scripts/evaluate.py
```

The script runs all 40 supplied intents, checks the safety and expected-behavior assertions it can observe, and writes `eval-results.json`. It reports task success, constraint violations, average tool calls, average latency and estimated cost. The latest included evaluation was run without `GEMINI_API_KEY`, so it exercised the deterministic fallback and made no external LLM calls; estimated LLM cost was ₹0 / $0. Set `GEMINI_API_KEY` in the environment before starting the server to enable the optional Gemini function-calling planner in the browser agent. On Windows PowerShell use `$env:GEMINI_API_KEY="your-key"`; on macOS/Linux use `export GEMINI_API_KEY="your-key"`. The evaluation result is a transparent baseline, not a guarantee of hidden-test performance. Inspect individual results and failures before quoting a score.

Smoke test (includes auth, user isolation, cart/order confirmation, profile-change invalidation, and MCP transport checks):

```bash
python tests/smoke_test.py
```

## Deploy

The simplest deployment is Docker on Render, Railway or Fly.io. Use the included `Dockerfile` and `render.yaml` blueprint. Set `PORT` as provided by the platform and set `DATABASE_PATH` to a persistent mounted volume, e.g. `/var/data/twiggy.db`. Do not deploy SQLite on an ephemeral filesystem if you need user/order data to survive restarts. Set HTTPS and keep test tokens private.

## Project structure

```text
app/main.py              FastAPI commerce API, safety checks, MCP endpoint and Genie agent
app/static/index.html    Responsive chat + live cart UI
data/                    Original JSON and CSV dataset files
scripts/evaluate.py      40-intent evaluation runner
tests/smoke_test.py      Auth, allergen and confirmation smoke tests
Dockerfile               Container deployment
render.yaml              Render deployment blueprint
run_windows.bat          One-click Python 3.12 startup on Windows
run_mac_linux.sh         Local startup on macOS/Linux
ARCHITECTURE.md          Architecture and security decisions
MCP_CLIENT_CONFIG_EXAMPLE.json  Example remote MCP client configuration
.vscode/tasks.json       Ctrl+Shift+B run task for Windows VS Code
```

## Known limitations / next production steps

- Without `GEMINI_API_KEY`, Genie uses deterministic intent parsing for reproducible local evaluation. With `GEMINI_API_KEY`, it uses Gemini function calling and dispatches all side effects through the shared MCP dispatcher. The server-side safety checks and confirmation gate remain authoritative in both modes.
- The browser UI is a lightweight single-page application served by FastAPI; it avoids a separate frontend build pipeline. Genie dispatches through the same MCP tool dispatcher used by external MCP clients.
- The ETA uses a city-centre proxy because no user geocoding data is present in the supplied dataset.
- Payments, refunds, restaurant acceptance callbacks, push notifications and real courier GPS are simulated/not integrated.
- SQLite is appropriate for a take-home demo; use PostgreSQL and migrations for production scale.

### Baseline result from this build

The local run executed all 40 supplied intents: **40/40 passed**, 0 observed diet/allergen violations, 6.33 average recorded agent tool calls, 0.212 seconds average local request latency, and $0 estimated LLM cost. The cost is zero because this baseline run intentionally used deterministic routing and no hosted model. This is the included script's observable assertion set, not a guarantee of passing the organizer's hidden tests.
