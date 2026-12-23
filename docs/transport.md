# Transport
<!-- agent-hint
covers: Transport, modes, environment variables, errors, custom transport
source: pyinfopedia/transport.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

All requests go through `Transport`, a wrapper over `unblock_requests.CloudflareSession`. A Cloudflare check of the site can block a request. The mode selects how the request goes.

## Modes

| `mode` | How it fetches |
| :--- | :--- |
| `requests` | Plain `requests` |
| `curl_cffi` | Browser imitation with `curl_cffi`, extra `stealth` |
| `flaresolverr` | Through a [FlareSolverr](https://github.com/FlareSolverr/FlareSolverr) server |
| `wayback` | The page from the Wayback Machine, which has only archived pages |
| `None` (default) | `unblock_requests` chooses |

Another value raises `ValueError`.

```py
from pyinfopedia import Transport, get_word

transport = Transport(mode="flaresolverr", flaresolverr_url="http://host:8191")
entry = get_word("casa", transport=transport)
```

The arguments are keyword-only: `Transport(*, mode=None, flaresolverr_url=None, flaresolverr_timeout_ms=None, wayback_fallback=None)`.

## Environment variables

The session uses the prefix `PYINFOPEDIA`. An argument wins over its variable.

| Variable | Effect |
| :--- | :--- |
| `PYINFOPEDIA_TRANSPORT` | Mode |
| `PYINFOPEDIA_FLARESOLVERR_URL` | Server of FlareSolverr, which also selects that mode |
| `PYINFOPEDIA_FLARESOLVERR_TIMEOUT` | Time for one solve, in milliseconds |
| `PYINFOPEDIA_WAYBACK_FALLBACK` | Use the archive when a live request is blocked |

The other variables of [`unblock_requests`](https://github.com/LeMetadatarr/unblock_requests) work with the same prefix.

The scripts in [examples/](../examples) and the live tests read another name, `PYINFOPEDIA_FLARESOLVERR`.

## Behavior

A direct request has a timeout of 30 seconds. A request through the FlareSolverr server has the time for one solve and 30 seconds more: 90 seconds at the start. A status of 400 or above raises `requests.HTTPError`. `default_transport()` gives the transport of a call without `transport=`, made one time.

`get_text(url, *, params=None, timeout=30)` and `get_json(url, *, params=None, timeout=30)` fetch a page. A subclass that replaces `get_text` can serve saved pages, as in the examples.

---
[← Prev](api.md) · [Home](index.md) · [Next →](parsing.md)
