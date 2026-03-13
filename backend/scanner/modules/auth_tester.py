import base64
import json

from scanner.modules.base_module import ScanModule


class AuthTester(ScanModule):
    """Tests authentication vulnerabilities across 5 checks."""

    async def run(self, endpoint: dict) -> list:
        findings = []
        url = endpoint.get("full_url", "")
        method = endpoint.get("method", "GET")

        # CHECK 1 — No authentication
        resp = await self._safe_request(method, url)
        if resp and 200 <= resp.status_code < 300:
            body = resp.text.strip()
            if body and body not in ("{}", "[]", ""):
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="No authentication",
                    severity="CRITICAL",
                    title="Endpoint accessible without authentication",
                    description="The endpoint returns data without requiring any authentication headers or tokens.",
                    evidence=body[:300],
                    remediation="Implement Bearer token or API key authentication. Validate tokens server-side on every request.",
                    cvss_score=9.8,
                ))

        # CHECK 2 — Invalid/expired token
        resp = await self._safe_request(
            method, url,
            headers={"Authorization": "Bearer invalidtoken_abc123XYZ"},
        )
        if resp and 200 <= resp.status_code < 300:
            findings.append(self._make_finding(
                endpoint,
                vuln_type="Invalid token accepted",
                severity="HIGH",
                title="Endpoint accepts invalid authentication tokens",
                description="The endpoint responded successfully to a request with a clearly invalid Bearer token.",
                evidence=f"Status {resp.status_code} with Bearer invalidtoken_abc123XYZ",
                remediation="Validate token signature and expiry. Reject all malformed tokens with 401.",
                cvss_score=8.1,
            ))

        # CHECK 3 — JWT algorithm confusion (alg:none)
        header = base64.urlsafe_b64encode(
            json.dumps({"alg": "none", "typ": "JWT"}).encode()
        ).rstrip(b"=").decode()
        payload = base64.urlsafe_b64encode(
            json.dumps({"sub": "1", "role": "admin"}).encode()
        ).rstrip(b"=").decode()
        alg_none_token = f"{header}.{payload}."

        resp = await self._safe_request(
            method, url,
            headers={"Authorization": f"Bearer {alg_none_token}"},
        )
        if resp and 200 <= resp.status_code < 300:
            findings.append(self._make_finding(
                endpoint,
                vuln_type="JWT algorithm confusion",
                severity="CRITICAL",
                title="JWT algorithm confusion vulnerability (alg:none)",
                description="The endpoint accepted a JWT token with algorithm set to 'none', bypassing signature verification.",
                evidence=f"Token with alg:none accepted. Status {resp.status_code}",
                remediation="Explicitly whitelist allowed JWT algorithms. Reject tokens with alg:none.",
                cvss_score=9.1,
            ))

        # CHECK 4 — API key in URL
        for param in ("api_key=", "token=", "access_token="):
            if param in url.lower():
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="API key in URL",
                    severity="LOW",
                    title="API key exposed in URL",
                    description="API credentials are passed as URL query parameters, which may be logged in server access logs and browser history.",
                    evidence=f"URL contains '{param}' parameter",
                    remediation="Move API keys to Authorization header or request body. Keys in URLs appear in server logs.",
                    cvss_score=3.7,
                ))
                break

        # CHECK 5 — HTTP instead of HTTPS
        if url.startswith("http://") and not url.startswith("http://localhost") and not url.startswith("http://127.0.0.1"):
            findings.append(self._make_finding(
                endpoint,
                vuln_type="HTTP not HTTPS",
                severity="MEDIUM",
                title="Endpoint served over unencrypted HTTP",
                description="The endpoint uses HTTP instead of HTTPS, allowing interception of API traffic.",
                evidence=f"URL scheme: {url.split('://')[0]}://",
                remediation="Enforce HTTPS for all API endpoints. Use HSTS headers.",
                cvss_score=5.9,
            ))

        return findings
