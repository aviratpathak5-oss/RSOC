import re
import time

from scanner.modules.base_module import ScanModule


class InjectionTester(ScanModule):
    """Tests for SQL injection, XSS, path traversal, SSRF, and template injection."""

    SQL_PAYLOADS = [
        "' OR '1'='1",
        "' OR 1=1 --",
        "1; DROP TABLE users--",
        "' UNION SELECT null,null,null--",
        "1' AND SLEEP(2)--",
        "admin'--",
    ]

    XSS_PAYLOADS = [
        "<script>alert('xss')</script>",
        "<img src=x onerror=alert(1)>",
        "javascript:alert(1)",
        "'><svg onload=alert(1)>",
    ]

    PATH_TRAVERSAL_PAYLOADS = [
        "../../../etc/passwd",
        "..\\..\\..\\windows\\win.ini",
        "%2e%2e%2f%2e%2e%2fetc%2fpasswd",
        "....//....//etc/passwd",
    ]

    SSRF_PAYLOADS = [
        "http://169.254.169.254/latest/meta-data/",
        "http://localhost:8080",
        "http://0.0.0.0:22",
        "http://[::1]:80",
    ]

    TEMPLATE_INJECTION_PAYLOADS = [
        "{{7*7}}",
        "${7*7}",
        "<%= 7*7 %>",
        "#{7*7}",
    ]

    SQL_ERROR_KEYWORDS = [
        "syntax error", "mysql_fetch", "ora-", "sqlite",
        "sqlstate", "unclosed quotation", "unterminated string",
    ]

    FILE_PARAM_NAMES = {"file", "path", "name", "document", "resource", "filename", "filepath"}
    URL_PARAM_NAMES = {"url", "webhook", "callback", "redirect", "endpoint", "target", "uri", "link"}

    async def run(self, endpoint: dict) -> list:
        findings = []
        url = endpoint.get("full_url", "")
        method = endpoint.get("method", "GET")
        path = endpoint.get("path", "")

        resolved_url = re.sub(r"\{\w+\}", "1", url)

        # Get baseline response
        baseline = await self._safe_request(method, resolved_url)
        if baseline is None:
            return findings

        baseline_status = baseline.status_code
        baseline_time = 0  # rough estimate
        baseline_len = len(baseline.text)

        # CHECK 1 — SQL Injection
        await self._check_sql_injection(endpoint, resolved_url, method, baseline_status, findings)

        # CHECK 2 — XSS
        await self._check_xss(endpoint, resolved_url, method, findings)

        # CHECK 3 — Path Traversal
        params = endpoint.get("parameters", [])
        param_names = {p.get("name", "").lower() for p in params}
        if param_names & self.FILE_PARAM_NAMES:
            await self._check_path_traversal(endpoint, resolved_url, method, baseline_len, findings)

        # CHECK 4 — SSRF
        if param_names & self.URL_PARAM_NAMES:
            await self._check_ssrf(endpoint, resolved_url, method, findings)

        # CHECK 5 — SSTI
        if method == "POST":
            await self._check_ssti(endpoint, resolved_url, findings)

        return findings

    async def _check_sql_injection(self, endpoint, url, method, baseline_status, findings):
        for payload in self.SQL_PAYLOADS:
            if method in ("GET", "DELETE"):
                sep = "&" if "?" in url else "?"
                test_url = f"{url}{sep}q={payload}"
                start = time.monotonic()
                resp = await self._safe_request("GET", test_url)
                elapsed = time.monotonic() - start
            else:
                test_url = url
                start = time.monotonic()
                resp = await self._safe_request(
                    method, url,
                    json={"q": payload, "search": payload},
                )
                elapsed = time.monotonic() - start

            if resp is None:
                continue

            body_lower = resp.text.lower()
            detected = False

            # Check for SQL error keywords
            for keyword in self.SQL_ERROR_KEYWORDS:
                if keyword in body_lower:
                    detected = True
                    break

            # Check for status change to 500
            if not detected and resp.status_code == 500 and baseline_status == 200:
                detected = True

            # Check for time-based detection (sleep)
            if not detected and "sleep" in payload.lower() and elapsed > 1.5:
                detected = True

            if detected:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="SQL Injection",
                    severity="CRITICAL",
                    title="SQL Injection vulnerability detected",
                    description="The endpoint is vulnerable to SQL injection, allowing attackers to read, modify, or delete database contents.",
                    evidence=f"Payload: {payload} — Response: {resp.text[:200]}",
                    remediation="Use parameterized queries or ORM. Never concatenate user input into SQL strings.",
                    cvss_score=9.8,
                ))
                return  # One finding per endpoint

    async def _check_xss(self, endpoint, url, method, findings):
        for payload in self.XSS_PAYLOADS:
            sep = "&" if "?" in url else "?"
            test_url = f"{url}{sep}q={payload}"
            resp = await self._safe_request("GET", test_url)

            if resp and payload in resp.text:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="XSS",
                    severity="HIGH",
                    title="Reflected XSS vulnerability detected",
                    description="User input is reflected in the response without proper encoding, allowing script injection.",
                    evidence=f"Payload: {payload} found unescaped in response body",
                    remediation="HTML-encode all user input before rendering. Implement Content-Security-Policy headers.",
                    cvss_score=7.2,
                ))
                return

    async def _check_path_traversal(self, endpoint, url, method, baseline_len, findings):
        for payload in self.PATH_TRAVERSAL_PAYLOADS:
            sep = "&" if "?" in url else "?"
            test_url = f"{url}{sep}file={payload}"
            resp = await self._safe_request("GET", test_url)

            if resp is None:
                continue

            body = resp.text.lower()
            traversal_indicators = ["root:", "bin/bash", "[boot loader]"]
            detected = any(ind in body for ind in traversal_indicators)

            if not detected and abs(len(resp.text) - baseline_len) > 500:
                detected = True

            if detected:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Path Traversal",
                    severity="HIGH",
                    title="Path traversal vulnerability detected",
                    description="The endpoint allows directory traversal, potentially exposing system files.",
                    evidence=f"Payload: {payload} — Response length: {len(resp.text)}",
                    remediation="Validate and sanitize all file path inputs. Use allowlists for permitted paths. Never pass raw user input to filesystem operations.",
                    cvss_score=8.6,
                ))
                return

    async def _check_ssrf(self, endpoint, url, method, findings):
        for payload in self.SSRF_PAYLOADS:
            sep = "&" if "?" in url else "?"
            test_url = f"{url}{sep}url={payload}"

            start = time.monotonic()
            resp = await self._safe_request("GET", test_url)
            elapsed = time.monotonic() - start

            if resp is None:
                continue

            body = resp.text.lower()
            ssrf_indicators = ["ami-id", "instance-id", "meta-data", "iam"]
            detected = any(ind in body for ind in ssrf_indicators)

            if not detected and "169.254.169.254" in payload and resp.status_code == 200 and elapsed < 0.5:
                detected = True

            if detected:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="SSRF",
                    severity="CRITICAL",
                    title="Server-Side Request Forgery (SSRF) vulnerability detected",
                    description="The endpoint follows user-supplied URLs without validation, allowing requests to internal services.",
                    evidence=f"Payload: {payload} — Status: {resp.status_code}",
                    remediation="Validate and whitelist allowed URL schemes and destinations. Block requests to private IP ranges and cloud metadata endpoints.",
                    cvss_score=9.3,
                ))
                return

    async def _check_ssti(self, endpoint, url, findings):
        for payload in self.TEMPLATE_INJECTION_PAYLOADS:
            resp = await self._safe_request(
                "POST", url,
                json={"input": payload, "template": payload, "text": payload},
            )

            if resp is None:
                continue

            if payload == "{{7*7}}" and "49" in resp.text:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Template Injection",
                    severity="CRITICAL",
                    title="Server-Side Template Injection (SSTI) detected",
                    description="User input is processed by a server-side template engine, allowing arbitrary code execution.",
                    evidence=f"Payload: {payload} — Response contains '49'",
                    remediation="Never render user input through template engines. Use sandboxed template rendering.",
                    cvss_score=9.8,
                ))
                return
            elif payload == "${7*7}" and "49" in resp.text:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="Template Injection",
                    severity="CRITICAL",
                    title="Server-Side Template Injection (SSTI) detected",
                    description="User input is processed by a server-side template engine, allowing arbitrary code execution.",
                    evidence=f"Payload: {payload} — Response contains '49'",
                    remediation="Never render user input through template engines. Use sandboxed template rendering.",
                    cvss_score=9.8,
                ))
                return
