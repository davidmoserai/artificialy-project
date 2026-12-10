# Cleaning Robot API

A small REST API, built with FastAPI, that remotely controls a household cleaning robot. You upload a
floor map, run cleaning sessions with a `basic` or `premium` robot, and download the session history
as CSV. All state is kept in memory for the lifetime of the process.

## Running the service

### With Docker

```bash
docker build -t cleaning-robot .
docker run --rm -p 8000:8000 cleaning-robot
```

The service listens on http://localhost:8000. Interactive docs are at http://localhost:8000/docs.

### Locally

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                     # create .venv with runtime + dev dependencies
uv run uvicorn app.main:app --reload        # http://localhost:8000
```

## Running the tests and checks

```bash
uv run pytest            # all tests
uv run ruff check .      # lint
uv run ruff format .     # format
```

## Example session

```bash
printf 'oxoo\nooxo\noooo\n' > map.txt
curl -X PUT localhost:8000/map -F file=@map.txt
# {"rows":3,"cols":4,"walkable_tiles":10}

curl -X POST localhost:8000/clean -H 'Content-Type: application/json' -d '{
  "start": {"x": 0, "y": 1},
  "robot_model": "premium",
  "actions": [{"direction": "east", "steps": 1}, {"direction": "south", "steps": 1}]
}'
# 200 with a completed session report (409 with an error report on a collision)

curl localhost:8000/history
# id,started_at,state,robot_model,submitted_actions,successful_steps,cleaned_tiles,duration_ms
# ...
```

## Project structure

```
app/
  main.py                  # create_app(): wires the service, error handlers and routers
  domain/                  # the core rules, in plain Python with no FastAPI or Pydantic
    geometry.py            #   Position, Direction (movement deltas)
    map.py                 #   Map: walkability and dirt state, plus its invariants
    robots.py              #   RobotModel and the per-model cleaning rule
    session.py             #   run_cleaning_session(): stepping, cleaning, collisions
    errors.py              #   domain errors (InvalidMapError, InvalidStartError)
  map_parsing/             # uploaded file bytes -> Map
    formats.py             #   pick a parser by file extension
    txt_parser.py
    json_parser.py
    _map_builder.py        #   shared: Map invariant violations -> MapParseError
  services/                # application layer: state for the lifetime of the process
    cleaning_service.py    #   current map, runs and records sessions (clock injected)
    reports.py             #   SessionReport: id, timestamps, state, duration
    history.py             #   append-only, in-memory session log
  api/                     # HTTP layer
    routes/                #   one module per endpoint: health, map, clean, history
    schemas.py             #   request/response models and their mapping to domain types
    formatting.py          #   RFC 3339 timestamp format shared by JSON and CSV
    history_csv.py         #   CSV rendering
    errors.py              #   maps domain and service errors to HTTP status codes
    dependencies.py        #   FastAPI dependency that provides the service
tests/
  unit/                    # domain, parsers, service, formatting (no HTTP)
  api/                     # HTTP contract tests through TestClient
```

Dependencies point inward: `api` uses `services` and `map_parsing`, which use `domain`. The
domain never imports anything from the outer layers.

## Design notes

- **Domain first.** Map invariants (rectangular, at least 1×1, no dirty walls) are enforced once in
  `Map`, so both file formats share them. The difference between robot models lives in a single
  table in `robots.py`, so the session code never branches on the model.
- **Collisions are a result, not an exception.** A collision ends the session early and produces an
  `error` report, which is recorded in history and returned with HTTP 409. Invalid input (no map,
  invalid start) raises instead, and is never recorded.
- **Errors map to HTTP status codes in one place.** Routes contain no try/except.
  `api/errors.py` maps `UnsupportedMapFormatError` → 415, `MapParseError` and `InvalidStartError` →
  422, and `NoMapLoadedError` → 409. Malformed bodies get FastAPI's standard 422.
- **Deterministic time.** `CleaningService` takes a clock and an id factory, so tests can assert
  exact timestamps. API tests swap the service in through `app.dependency_overrides`. Timestamps are cut to milliseconds when they are captured, and `duration_ms` is
  computed from those two values. Both the JSON report and the CSV use the same
  `format_timestamp()`, so `started_at` is identical in both.
- **Strict input types.** Coordinates, `steps`, `rows` and `cols` reject floats, numeric strings and
  booleans (`StrictInt`), matching the contract's "integer" wording.
- **Requests are handled one at a time.** Routes are `async def` and never pause mid-request, so
  requests run one after another on the event loop and cannot interfere with the shared map.
  Concurrent cleaning jobs are out of scope.

## Choices where the contract is silent

- A map made only of walls is valid. A clean request on it returns 422, because no start tile can be walkable.
- A TXT file may mix `\n` and `\r\n` line endings. A lone `\r` is rejected.
- Unknown extra fields in JSON maps and request bodies are ignored. In JSON maps, `"dirty": null` is
  treated as if `dirty` were omitted.
- Order of checks on `POST /clean`: a malformed body gets 422 first (FastAPI validates the body
  before the handler runs). With a valid body and no map loaded, the response is 409. Only then is
  the start position checked against the map (422).
- A multipart part without a filename is not a file upload. FastAPI rejects it with 422 before the
  extension check (415) applies.
- Error bodies outside the session report use `{"detail": "<message>"}`, matching FastAPI's own
  format.
- Timestamps always carry three decimal places, e.g. `2026-07-11T09:30:00.000Z`.
