import re
from scanner.modules.base_module import ScanModule


class DataExposureChecker(ScanModule):
    """Detects sensitive data exposure in API responses."""

    PATTERNS = {
        "email": (
            re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'),
            "HIGH", 6.5,
        ),
        "ssn": (
            re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
            "CRITICAL", 9.0,
        ),
        "credit_card": (
            re.compile(r'\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b'),
            "CRITICAL", 9.0,
        ),
        "jwt_token": (
            re.compile(r'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'),
            "HIGH", 7.5,
        ),
        "aws_key": (
            re.compile(r'AKIA[0-9A-Z]{16}'),
            "CRITICAL", 9.5,
        ),
        "private_key": (
            re.compile(r'-----BEGIN (RSA |EC )?PRIVATE KEY-----'),
            "CRITICAL", 9.5,
        ),
        "password_field": (
            re.compile(r'"password"\s*:\s*"[^"]+"', re.IGNORECASE),
            "CRITICAL", 9.0,
        ),
        "internal_ip": (
            re.compile(
                r'\b(10\.\d{1,3}\.\d{1,3}\.\d{1,3}'
                r'|192\.168\.\d{1,3}\.\d{1,3}'
                r'|172\.(1[6-9]|2[0-9]|3[01])\.\d{1,3}\.\d{1,3})\b'
            ),
            "MEDIUM", 4.3,
        ),
        "stack_trace": (
            re.compile(
                r'(Traceback \(most recent call last\)'
                r'|at [a-zA-Z]+\.[a-zA-Z]+\('
                r'|NullPointerException'
                r'|SQLException'
                r'|ORA-\d{5}'
                r'|MySQLSyntaxError)',
                re.IGNORECASE,
            ),
            "HIGH", 6.8,
        ),
        "api_key_response": (
            re.compile(
                r'"(api_key|apikey|secret_key|client_secret)"\s*:\s*"[^"]+"',
                re.IGNORECASE,
            ),
            "CRITICAL", 9.5,
        ),
    }

    DESCRIPTIONS = {
        "email": "Email addresses found in response. While emails alone may not be critical, bulk leakage enables phishing and spam.",
        "ssn": "Social Security Numbers detected in response body. This is extremely sensitive PII that can lead to identity theft.",
        "credit_card": "Credit or debit card numbers found in response. This is a PCI-DSS compliance violation.",
        "jwt_token": "JSON Web Tokens found in response body. Exposed tokens can be used for session hijacking.",
        "aws_key": "AWS access keys found in response. Attackers can use these to access cloud resources.",
        "private_key": "Private cryptographic key material found in response. This enables impersonation and decryption.",
        "password_field": "Password values found in response body. Passwords should never be returned in API responses.",
        "internal_ip": "Internal/private IP addresses leaked in response, revealing network topology.",
        "stack_trace": "Stack trace or error details from the server are visible, revealing internal implementation.",
        "api_key_response": "API keys or client secrets found in response body. These should be kept server-side only.",
    }

    SENSITIVE_RESPONSE_FIELDS = {
        "id", "created_at", "role", "is_admin", "password_hash",
        "internal_id", "stripe_customer_id",
    }

    SECURITY_HEADERS = [
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Content-Security-Policy",
        "Strict-Transport-Security",
    ]

    async def run(self, endpoint: dict) -> list:
        findings = []
        url = endpoint.get("full_url", "")
        method = endpoint.get("method", "GET")

        resolved_url = re.sub(r"\{\w+\}", "1", url)

        # CHECK 1 — Sensitive data in response body
        resp = await self._safe_request(method, resolved_url)
        if resp and resp.status_code < 400:
            body = resp.text
            for pattern_name, (regex, severity, cvss) in self.PATTERNS.items():
                matches = regex.findall(body)
                if matches:
                    sample = str(matches[0])
                    sanitized = self._sanitize(sample)
                    findings.append(self._make_finding(
                        endpoint,
                        vuln_type="Sensitive data exposed",
                        severity=severity,
                        title=f"Sensitive data exposed in response: {pattern_name}",
                        description=self.DESCRIPTIONS.get(pattern_name, f"{pattern_name} pattern detected in response body."),
                        evidence=f"Matched '{pattern_name}' pattern: {sanitized}",
                        remediation=self._get_remediation(pattern_name),
                        cvss_score=cvss,
                    ))

            # CHECK 3 — Sensitive data in response headers
            self._check_headers(endpoint, resp, findings)

        # CHECK 2 — Verbose error messages
        await self._check_verbose_errors(endpoint, resolved_url, findings)

        # CHECK 4 — Mass assignment / excessive data exposure
        if method in ("POST", "PUT"):
            await self._check_mass_assignment(endpoint, resolved_url, method, resp, findings)

        return findings

    async def _check_verbose_errors(self, endpoint, url, findings):
        # Send malformed request
        sep = "&" if "?" in url else "?"
        test_url = f"{url}{sep}id=abc"
        resp = await self._safe_request("GET", test_url)
        if resp:
            body = resp.text
            stack_pattern = self.PATTERNS["stack_trace"][0]
            if stack_pattern.search(body):
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Verbose errors",
                    severity="HIGH",
                    title="Verbose error messages reveal internal implementation",
                    description="Error responses contain stack traces, file paths, or database details that reveal internal system architecture.",
                    evidence=body[:300],
                    remediation="Return generic error messages to clients. Log detailed errors server-side only.",
                    cvss_score=6.8,
                ))
                return

        # Try sending invalid JSON
        resp2 = await self._safe_request(
            "POST", url,
            content="{invalid json",
            headers={"Content-Type": "application/json"},
        )
        if resp2:
            body2 = resp2.text
            stack_pattern = self.PATTERNS["stack_trace"][0]
            if stack_pattern.search(body2):
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Verbose errors",
                    severity="HIGH",
                    title="Verbose error messages reveal internal implementation",
                    description="Malformed input causes the server to return detailed error information.",
                    evidence=body2[:300],
                    remediation="Return generic error messages to clients. Log detailed errors server-side only.",
                    cvss_score=6.8,
                ))

    def _check_headers(self, endpoint, resp, findings):
        headers = resp.headers

        # Server version disclosure
        server = headers.get("server", "")
        if server and re.search(r"[\d.]+", server):
            findings.append(self._make_finding(
                endpoint,
                vuln_type="Server version disclosed",
                severity="LOW",
                title="Server header reveals version information",
                description="The Server header discloses the web server software and version, aiding attackers in targeting known vulnerabilities.",
                evidence=f"Server: {server}",
                remediation="Remove or obfuscate the Server header. Do not reveal exact software versions.",
                cvss_score=3.7,
            ))

        # X-Powered-By
        powered = headers.get("x-powered-by", "")
        if powered:
            findings.append(self._make_finding(
                endpoint,
                vuln_type="Technology disclosed",
                severity="LOW",
                title="X-Powered-By header reveals technology stack",
                description="The X-Powered-By header reveals the backend framework or language, providing information for targeted attacks.",
                evidence=f"X-Powered-By: {powered}",
                remediation="Remove the X-Powered-By header in production.",
                cvss_score=3.7,
            ))

        # Missing security headers
        for hdr in self.SECURITY_HEADERS:
            if hdr.lower() not in {k.lower() for k in headers}:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Missing security headers",
                    severity="INFO",
                    title=f"Missing security header: {hdr}",
                    description=f"The response does not include the {hdr} header, reducing defense-in-depth protections.",
                    evidence=f"Header '{hdr}' not present in response",
                    remediation=f"Add the {hdr} header to all responses.",
                    cvss_score=2.7,
                ))

    async def _check_mass_assignment(self, endpoint, url, method, baseline_resp, findings):
        test_body = {"name": "test", "email": "test@test.com"}
        resp = await self._safe_request(method, url, json=test_body)
        if resp is None or resp.status_code >= 400:
            return

        try:
            resp_data = resp.json()
        except Exception:
            return

        if isinstance(resp_data, dict):
            unexpected = set(resp_data.keys()) - set(test_body.keys())
            sensitive_exposed = unexpected & self.SENSITIVE_RESPONSE_FIELDS
            if len(unexpected) > 5 or sensitive_exposed:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Excessive data exposure",
                    severity="MEDIUM",
                    title="Endpoint returns excessive fields in response",
                    description="The response contains significantly more fields than the request, possibly exposing internal database fields.",
                    evidence=f"Unexpected fields: {', '.join(list(unexpected)[:10])}",
                    remediation="Use response DTOs/serializers that explicitly whitelist returned fields. Never return the full database object.",
                    cvss_score=5.3,
                ))

    def _sanitize(self, value: str) -> str:
        if len(value) <= 6:
            return "****"
        return value[:3] + "****" + value[-3:]

    def _get_remediation(self, pattern_name: str) -> str:
        remediations = {
            "email": "Minimize PII in API responses. Only return email when explicitly requested and user is authorized.",
            "ssn": "Never return SSNs in API responses. Mask or tokenize sensitive identifiers.",
            "credit_card": "Never return full card numbers. Show only last 4 digits. Ensure PCI-DSS compliance.",
            "jwt_token": "Do not include tokens in response bodies. Use secure HTTP-only cookies or Authorization headers.",
            "aws_key": "Immediately rotate exposed AWS keys. Store secrets in environment variables or a secrets manager.",
            "private_key": "Never expose private keys via API. Store securely and rotate immediately if leaked.",
            "password_field": "Never return passwords or hashes in responses. Use write-only password fields.",
            "internal_ip": "Sanitize responses to remove internal IP addresses. Use a reverse proxy to hide internal topology.",
            "stack_trace": "Return generic error messages to clients. Log detailed errors server-side only.",
            "api_key_response": "Never return API keys in responses. Store server-side only and rotate if exposed.",
        }
        return remediations.get(pattern_name, "Review and redact sensitive data from API responses.")
