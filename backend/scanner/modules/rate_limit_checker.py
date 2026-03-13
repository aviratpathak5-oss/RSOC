import asyncio
import re
import time

from scanner.modules.base_module import ScanModule


class RateLimitChecker(ScanModule):
    """Tests for missing rate limiting, brute force susceptibility, and pagination limits."""

    RATE_LIMIT_HEADERS = {
        "x-ratelimit-limit",
        "x-ratelimit-remaining",
        "x-ratelimit-reset",
        "retry-after",
        "ratelimit-limit",
        "ratelimit-remaining",
    }

    AUTH_PATH_KEYWORDS = ["login", "auth", "token", "signin", "password"]

    async def run(self, endpoint: dict) -> list:
        findings = []
        url = endpoint.get("full_url", "")
        method = endpoint.get("method", "GET")
        path = endpoint.get("path", "").lower()

        # Resolve any path parameters
        resolved_url = re.sub(r"\{\w+\}", "1", url)

        # CHECK 1 — Missing rate limiting
        await self._check_rate_limiting(endpoint, resolved_url, method, findings)

        # CHECK 2 — Brute force on auth endpoints
        if any(kw in path for kw in self.AUTH_PATH_KEYWORDS):
            await self._check_brute_force(endpoint, resolved_url, findings)

        # CHECK 3 — Missing pagination limits
        if method == "GET" and not re.search(r"/\{?\w*id\w*\}?$", path, re.IGNORECASE):
            await self._check_pagination(endpoint, resolved_url, findings)

        return findings

    async def _check_rate_limiting(self, endpoint, url, method, findings):
        found_rate_headers = False
        found_429 = False

        async def send_one():
            return await self._safe_request(method, url)

        tasks = [send_one() for _ in range(20)]
        responses = await asyncio.gather(*tasks)

        for resp in responses:
            if resp is None:
                continue
            if resp.status_code == 429:
                found_429 = True
            for header in resp.headers:
                if header.lower() in self.RATE_LIMIT_HEADERS:
                    found_rate_headers = True

        if not found_rate_headers and not found_429:
            status_codes = [r.status_code for r in responses if r is not None]
            findings.append(self._make_finding(
                endpoint,
                vuln_type="Missing rate limiting",
                severity="MEDIUM",
                title="No rate limiting detected",
                description="The endpoint does not implement rate limiting, allowing unlimited requests.",
                evidence=f"20 consecutive requests all returned with no rate-limit headers. Status codes: {status_codes[:5]}...",
                remediation="Implement rate limiting (e.g., 100 req/min per IP). Return 429 with Retry-After header when limit exceeded. Use tools like nginx rate_limit or API gateway policies.",
                cvss_score=5.3,
            ))

    async def _check_brute_force(self, endpoint, url, findings):
        found_lockout = False
        found_rate_limit = False

        for _ in range(10):
            resp = await self._safe_request(
                "POST", url,
                json={"username": "admin", "password": "wrongpassword123"},
            )
            if resp is None:
                continue
            if resp.status_code == 429:
                found_rate_limit = True
                break
            for header in resp.headers:
                if header.lower() in self.RATE_LIMIT_HEADERS:
                    found_rate_limit = True
            # Check for lockout-like responses
            body = resp.text.lower()
            if "locked" in body or "captcha" in body or "too many" in body:
                found_lockout = True
                break

        if not found_lockout and not found_rate_limit:
            findings.append(self._make_finding(
                endpoint,
                vuln_type="Brute force auth",
                severity="HIGH",
                title="Authentication endpoint vulnerable to brute force",
                description="The authentication endpoint allows unlimited login attempts without lockout, rate limiting, or CAPTCHA.",
                evidence="10 failed login attempts with no lockout, no CAPTCHA challenge, no rate limit",
                remediation="Implement account lockout after 5 failed attempts. Add rate limiting specific to auth endpoints. Consider CAPTCHA for web-facing auth.",
                cvss_score=7.5,
            ))

    async def _check_pagination(self, endpoint, url, findings):
        sep = "&" if "?" in url else "?"

        for params in [f"limit=1000&page=1", f"per_page=10000"]:
            test_url = f"{url}{sep}{params}"
            start = time.monotonic()
            resp = await self._safe_request("GET", test_url)
            elapsed = time.monotonic() - start

            if resp is None:
                continue

            body_size = len(resp.text)
            if body_size > 50_000 or elapsed > 3.0:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Missing pagination limits",
                    severity="LOW",
                    title="Endpoint may lack pagination enforcement",
                    description="The endpoint does not enforce maximum page sizes, potentially allowing clients to retrieve excessive amounts of data.",
                    evidence=f"?{params} returned {body_size} bytes in {elapsed:.1f}s",
                    remediation="Enforce maximum page sizes server-side. Never allow clients to request unlimited records.",
                    cvss_score=3.1,
                ))
                return
