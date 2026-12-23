# AGENTS.md

pyinfopedia is a typed client for the Infopédia dictionary of European Portuguese.

| Path | Content |
| :--- | :--- |
| `pyinfopedia/client.py`, `verbs.py`, `models.py` | Lookups, parsers and models |
| `pyinfopedia/transport.py` | Requests |
| `pyinfopedia/dataset.py`, `crawl.py`, `corpus.py` | Files of many words |
| `tests/` | Tests, with saved pages in `tests/fixtures/` |

Setup and tests:

```bash
uv venv
uv pip install --prerelease=allow -e ".[test]"
.venv/bin/pytest -m "not live"
```

The live tests send requests to the site: `PYINFOPEDIA_FLARESOLVERR=http://host:8191 .venv/bin/pytest -m live`. Do not run them without a reason.

Rules:

- Tests and documentation examples use saved or made-up pages.
- Never edit `pyinfopedia/version.py`.
