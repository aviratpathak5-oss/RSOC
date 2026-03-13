import re
from scanner.modules.base_module import ScanModule


class AuthZChecker(ScanModule):
    """Tests authorization vulnerabilities: BOLA, BFLA, IDOR."""

    ID_PATTERN = re.compile(r"/\{(\w*id\w*)\}", re.IGNORECASE)

    ADMIN_PATHS = ["/admin", "/admin/users", "/manage", "/internal", "/superuser", "/root"]

    async def run(self, endpoint: dict) -> list:
        findings = []
        url = endpoint.get("full_url", "")
        method = endpoint.get("method", "GET")
        path = endpoint.get("path", "")

        # CHECK 1 — BOLA (Broken Object Level Authorization)
        if self.ID_PATTERN.search(path):
            await self._check_bola(endpoint, url, method, findings)

        # CHECK 2 — BFLA (Broken Function Level Authorization)
        await self._check_bfla(endpoint, url, findings)

        # CHECK 3 — IDOR via parameter tampering
        await self._check_idor(endpoint, url, method, findings)

        return findings

    async def _check_bola(self, endpoint, url, method, findings):
        # Resolve test URLs by replacing {id}-like params
        base_resolved = re.sub(r"\{\w+\}", "1", url)
        baseline = await self._safe_request(method, base_resolved)
        if not baseline or baseline.status_code >= 400:
            return

        baseline_body = baseline.text.strip()
        if not baseline_body or baseline_body in ("{}", "[]"):
            return

        test_ids = ["2", "3", "100", "9999"]
        for tid in test_ids:
            test_url = re.sub(r"\{\w+\}", tid, url)
            if test_url == base_resolved:
                continue
            resp = await self._safe_request(method, test_url)
            if resp and 200 <= resp.status_code < 300:
                resp_body = resp.text.strip()
                if resp_body and resp_body not in ("{}", "[]") and resp_body != baseline_body:
                    findings.append(self._make_finding(
                        endpoint,
                        vuln_type="BOLA",
                        severity="HIGH",
                        title="Broken Object Level Authorization (BOLA) detected",
                        description="Different resource IDs return different data without ownership verification, allowing any user to access any resource.",
                        evidence=f"Accessed {test_url} with no ownership check — returned {resp.status_code} with data",
                        remediation="Validate that the authenticated user owns or has permission to access the requested resource ID on every request.",
                        cvss_score=8.1,
                    ))
                    return  # one finding per endpoint

    async def _check_bfla(self, endpoint, url, findings):
        base = url.split("?")[0].rstrip("/")

        # Try admin-like paths
        for admin_path in self.ADMIN_PATHS:
            test_url = base + admin_path
            resp = await self._safe_request("GET", test_url)
            if resp and 200 <= resp.status_code < 300:
                body = resp.text.strip()
                if body and body not in ("{}", "[]"):
                    findings.append(self._make_finding(
                        endpoint,
                        vuln_type="BFLA",
                        severity="HIGH",
                        title="Broken Function Level Authorization (BFLA)",
                        description="Admin or privileged function endpoints are accessible without proper role verification.",
                        evidence=f"{test_url} returned {resp.status_code} with data",
                        remediation="Implement role-based access control. Verify user permissions at the function/method level, not just resource level.",
                        cvss_score=8.1,
                    ))
                    return

        # Try method override
        method = endpoint.get("method", "GET")
        override_methods = []
        if method == "GET":
            override_methods = ["DELETE", "PUT"]
        elif method == "POST":
            override_methods = ["GET"]

        resolved_url = re.sub(r"\{\w+\}", "1", url)
        for om in override_methods:
            resp = await self._safe_request(om, resolved_url)
            if resp and 200 <= resp.status_code < 300:
                findings.append(self._make_finding(
                    endpoint,
                    vuln_type="BFLA",
                    severity="HIGH",
                    title="Broken Function Level Authorization (BFLA)",
                    description=f"Endpoint allowed {om} method when originally defined as {method}, indicating missing method-level access control.",
                    evidence=f"{om} {resolved_url} returned {resp.status_code}",
                    remediation="Implement role-based access control. Verify user permissions at the function/method level, not just resource level.",
                    cvss_score=8.1,
                ))
                return

    async def _check_idor(self, endpoint, url, method, findings):
        resolved_url = re.sub(r"\{\w+\}", "1", url)

        # Baseline
        baseline = await self._safe_request(method, resolved_url)
        if not baseline:
            return

        baseline_len = len(baseline.text)
        baseline_status = baseline.status_code

        # Try privilege escalation params
        tamper_params = [
            ("user_id", "1"),
            ("account_id", "1"),
            ("admin", "true"),
        ]

        for param, value in tamper_params:
            sep = "&" if "?" in resolved_url else "?"
            test_url = f"{resolved_url}{sep}{param}={value}"
            resp = await self._safe_request(method, test_url)
            if resp is None:
                continue

            if param == "admin" and value == "true":
                body_diff = abs(len(resp.text) - baseline_len)
                if resp.status_code != baseline_status or body_diff > 100:
                    findings.append(self._make_finding(
                        endpoint,
                        vuln_type="IDOR",
                        severity="HIGH",
                        title="Potential privilege escalation via parameter tampering",
                        description="Adding admin or role parameters to the request changes the response, suggesting the server trusts client-supplied authorization parameters.",
                        evidence=f"?{param}={value} changed response: status {baseline_status}->{resp.status_code}, body size diff {body_diff}",
                        remediation="Never trust client-supplied role or privilege parameters. Derive all authorization from server-side session/token.",
                        cvss_score=7.5,
                    ))
                    return
