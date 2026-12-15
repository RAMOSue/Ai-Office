"""Small HTTP helper shared by the providers."""
import json
import time
import urllib.error
import urllib.request

from ..core import AgentError


def call(service, url, headers=None, body=None, data=None, method=None, timeout=180, tries=1):
    """Returns (bytes, headers). body is sent as JSON, data as raw bytes. Only raise tries for calls that are safe to repeat."""
    headers = dict(headers or {})
    if body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    for n in range(1, tries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method or ("POST" if data is not None else "GET"))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), r.headers
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            if n < tries and (e.code == 429 or e.code >= 500):
                try:
                    wait = float(e.headers.get("Retry-After") or 0)
                except ValueError:
                    wait = 0
                time.sleep(min(60, wait or 3 * n))
                continue
            hint = {401: " Check the key in .env.", 403: " Check your balance or plan.", 402: " Check your balance or plan."}.get(e.code, "")
            raise AgentError(f"{service} said {e.code}: {detail}{hint}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if n < tries:
                time.sleep(3 * n)
                continue
            raise AgentError(f"Could not reach {service}: {e}")


def call_json(*a, **k):
    return json.loads(call(*a, **k)[0])
