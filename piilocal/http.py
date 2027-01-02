"""HTTP transport with retry and fake testing support."""
import json
import time
import urllib.request
import urllib.error


class Response:
    """Simple response object."""
    def __init__(self, status, body):
        self.status = status
        self.body = body

    def json(self):
        """Parse body as JSON."""
        return json.loads(self.body) if isinstance(self.body, str) else self.body


class Transport:
    """Real HTTP transport with retries."""

    def with_retry(self, method, url, tries=3, backoff=1.0):
        """Fetch URL with exponential backoff retries."""
        for attempt in range(tries):
            try:
                req = urllib.request.Request(url, method=method)
                req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
                with urllib.request.urlopen(req, timeout=10) as response:
                    body = response.read().decode('utf-8', errors='replace')
                    return Response(response.status, body)
            except urllib.error.HTTPError as e:
                if attempt == tries - 1:
                    return Response(e.code, "")
            except urllib.error.URLError as e:
                if attempt == tries - 1:
                    return Response(0, "")
            except Exception as e:
                if attempt == tries - 1:
                    return Response(0, "")
            time.sleep(backoff ** attempt)
        return Response(0, "")


class Fake:
    """Fake transport for testing. Expects list of (method, url, response) tuples."""

    def __init__(self, responses):
        self.responses = {(m, u): r for m, u, r in responses}

    def with_retry(self, method, url, tries=1, headers=None):
        """Return canned response."""
        key = (method, url)
        if key in self.responses:
            return self.responses[key]
        for (m, u), r in self.responses.items():
            if m == method and u in url:
                return r
        return Response(0, "")
