from models import Finding


VULN_SCORES = {
    "SQL Injection": 9.8,
    "JWT algorithm confusion": 9.1,
    "No authentication": 9.8,
    "Invalid token accepted": 8.1,
    "BOLA": 8.1,
    "BFLA": 8.1,
    "SSRF": 9.3,
    "Template Injection": 9.8,
    "Path Traversal": 8.6,
    "XSS": 7.2,
    "Brute force auth": 7.5,
    "Sensitive data exposed": 7.5,
    "Stack trace exposed": 6.8,
    "Missing rate limiting": 5.3,
    "Verbose errors": 6.8,
    "Missing security headers": 2.7,
    "HTTP not HTTPS": 5.9,
    "API key in URL": 3.7,
}

SEVERITY_WEIGHTS = {
    "CRITICAL": 10,
    "HIGH": 7,
    "MEDIUM": 4,
    "LOW": 1,
    "INFO": 0,
}

REMEDIATIONS = {
    "SQL Injection": "Use parameterized queries or ORM. Never concatenate user input into SQL strings.",
    "JWT algorithm confusion": "Explicitly whitelist allowed JWT algorithms. Reject tokens with alg:none.",
    "No authentication": "Implement Bearer token or API key authentication. Validate tokens server-side on every request.",
    "Invalid token accepted": "Validate token signature and expiry. Reject all malformed tokens with 401.",
    "BOLA": "Validate that the authenticated user owns or has permission to access the requested resource ID on every request.",
    "BFLA": "Implement role-based access control. Verify user permissions at the function/method level.",
    "SSRF": "Validate and whitelist allowed URL schemes and destinations. Block requests to private IP ranges.",
    "Template Injection": "Never render user input through template engines. Use sandboxed template rendering.",
    "Path Traversal": "Validate and sanitize all file path inputs. Use allowlists for permitted paths.",
    "XSS": "HTML-encode all user input before rendering. Implement Content-Security-Policy headers.",
    "Brute force auth": "Implement account lockout after 5 failed attempts. Add rate limiting for auth endpoints.",
    "Sensitive data exposed": "Review and redact sensitive data from API responses. Use explicit response schemas.",
    "Stack trace exposed": "Return generic error messages to clients. Log detailed errors server-side only.",
    "Missing rate limiting": "Implement rate limiting (e.g., 100 req/min per IP). Return 429 with Retry-After header.",
    "Verbose errors": "Return generic error messages to clients. Disable DEBUG mode in production.",
    "Missing security headers": "Add security headers: X-Content-Type-Options, X-Frame-Options, CSP, HSTS.",
    "HTTP not HTTPS": "Enforce HTTPS for all API endpoints. Use HSTS headers.",
    "API key in URL": "Move API keys to Authorization header or request body.",
}


def calculate_overall_risk(findings: list) -> tuple:
    if not findings:
        return (0.0, "SAFE")

    total_points = 0
    for f in findings:
        severity = f.severity if hasattr(f, "severity") else f.get("severity", "INFO")
        weight = SEVERITY_WEIGHTS.get(severity, 0)
        total_points += weight

    # Cap at 100 points
    total_points = min(total_points, 100)

    # Normalize to 0-10 scale
    score = round(total_points / 10, 1)
    score = min(score, 10.0)

    # Determine label
    if score >= 9.0:
        label = "CRITICAL"
    elif score >= 7.0:
        label = "HIGH"
    elif score >= 4.0:
        label = "MEDIUM"
    elif score >= 2.0:
        label = "LOW"
    else:
        label = "SAFE"

    return (score, label)


def deduplicate_findings(findings: list) -> list:
    seen = {}
    for f in findings:
        key = (
            getattr(f, "endpoint", ""),
            getattr(f, "vulnerability_type", ""),
            getattr(f, "method", ""),
        )
        if key in seen:
            existing = seen[key]
            if getattr(f, "cvss_score", 0) > getattr(existing, "cvss_score", 0):
                seen[key] = f
        else:
            seen[key] = f
    return list(seen.values())


def get_remediation(vuln_type: str) -> str:
    return REMEDIATIONS.get(vuln_type, "Review and fix the identified vulnerability following security best practices.")
