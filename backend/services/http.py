"""JSON over HTTPS with timeout and limited retries (standard library only)."""
import json, time, urllib.error, urllib.parse, urllib.request


class ProviderError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def request_json(url, params=None, body=None, headers=None, retries=2, timeout=10):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json", **(headers or {})}
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or attempt == retries:
                raise ProviderError("Provider request failed.", e.code) from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            if attempt == retries:
                raise ProviderError("Provider unavailable.") from None
        time.sleep(2 ** attempt)
