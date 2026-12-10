# Implementation plan

Work happens in small slices, each built test-first (red → green → refactor),
reviewed, and then committed. Detailed issue files live in `issues/`, which is
kept local and never committed.

| #  | Slice                                   | Status |
|----|-----------------------------------------|--------|
| 00 | Project scaffolding, `/health`, Docker  | ☑      |
| 01 | Domain: geometry (Position, Direction)  | ☑      |
| 02 | Domain: map (grid, walkability, dirt)   | ☑      |
| 03 | TXT map parser                          | ☑      |
| 04 | JSON map parser                         | ☑      |
| 05 | `PUT /map` endpoint                     | ☑      |
| 06 | Domain: robot cleaning policies         | ☑      |
| 07 | Domain: cleaning session runner         | ☑      |
| 08 | Application: cleaning service + history | ☑      |
| 09 | `POST /clean` endpoint                  | ☑      |
| 10 | `GET /history` CSV endpoint             | ☐      |
| 11 | README, Docker check, spec walkthrough  | ☐      |

## Architecture

```
app/
  main.py                 # create_app(): wires routers and dependencies
  domain/                 # plain Python, no FastAPI/Pydantic
    geometry.py           # Position, Direction
    map.py                # Map, Tile
    errors.py             # DomainError hierarchy
    robots.py             # cleaning policies (basic, premium)
    session.py            # session runner -> SessionReport
  map_parsing/            # file bytes -> Map, raises MapParseError
    txt_parser.py
    json_parser.py
  services/
    cleaning_service.py   # current map + history, clock injected
    history.py            # in-memory, insertion ordered
    reports.py            # SessionReport (id, timestamps, state, duration)
    errors.py             # NoMapLoadedError
  api/
    schemas.py            # request/response models
    formatting.py         # shared RFC 3339 timestamp format
    dependencies.py
    routes/               # health, map, clean, history
tests/
  unit/                   # domain, parsers, service
  api/                    # HTTP contract tests via TestClient
```

## Principles

- The domain layer never imports FastAPI or Pydantic.
- Every rule in the assignment's contract has a test, edge cases included.
- Time comes from an injected clock, so reports are deterministic in tests.
