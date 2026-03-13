import json
import uuid
from urllib.parse import urljoin

import httpx
import yaml


class EndpointParser:
    COMMON_SPEC_PATHS = [
        "/openapi.json",
        "/swagger.json",
        "/api-docs",
        "/v1/openapi.json",
        "/docs/openapi.json",
    ]

    COMMON_ENDPOINTS = [
        ("GET", "/users"),
        ("GET", "/users/{id}"),
        ("POST", "/users"),
        ("GET", "/products"),
        ("GET", "/products/{id}"),
        ("POST", "/login"),
        ("POST", "/auth/login"),
        ("POST", "/auth/token"),
        ("GET", "/profile"),
        ("GET", "/me"),
        ("GET", "/admin/users"),
        ("GET", "/orders"),
        ("GET", "/orders/{id}"),
        ("DELETE", "/users/{id}"),
        ("PUT", "/users/{id}"),
        ("GET", "/settings"),
        ("GET", "/config"),
        ("GET", "/health"),
        ("GET", "/status"),
        ("POST", "/register"),
        ("GET", "/api/users"),
        ("POST", "/api/login"),
    ]

    async def parse(self, source: str, spec_text: str = None) -> list:
        import asyncio

        # ── WEBSITE DETECTION GUARD ──────────────────────
        # Only run this check when user gives a URL, not a spec
        if not spec_text:
            try:
                async with httpx.AsyncClient(verify=False) as client:
                    probe = await client.get(
                        source.rstrip('/'),
                        timeout=10,
                        follow_redirects=True
                    )
                    
                    content_type = probe.headers.get(
                        'content-type', '')
                    body = probe.text.strip() if probe.text else ''
                    
                    # It's a website if:
                    # - content-type contains text/html
                    # - OR body starts with <!doctype or <html
                    is_html = (
                        'text/html' in content_type or
                        body.lower().startswith('<!doctype') or
                        body.lower().startswith('<html')
                    )
                    
                    if is_html:
                        # Before rejecting, give it one chance:
                        # check if an OpenAPI spec exists under it
                        spec_found = False
                        spec_paths = [
                            '/openapi.json', '/swagger.json',
                            '/api-docs', '/v1/openapi.json',
                            '/swagger/v1/swagger.json',
                            '/openapi.yaml',
                        ]
                        for path in spec_paths:
                            try:
                                spec_resp = await client.get(
                                    source.rstrip('/') + path,
                                    timeout=5
                                )
                                if spec_resp.status_code == 200:
                                    spec_body = spec_resp.text.strip()
                                    if (spec_body.startswith('{') and
                                        ('paths' in spec_body or
                                         'swagger' in spec_body or
                                         'openapi' in spec_body)):
                                        spec_found = True
                                        source = (source.rstrip('/') 
                                                  + path)
                                        break
                            except:
                                continue
                        
                        if not spec_found:
                            # Quick probe for common JSON endpoints in case it's an API without a spec
                            api_probe_paths = [
                                '/users', '/posts', '/api/users',
                                '/api/v1/status', '/api/health', '/status'
                            ]
                            for path in api_probe_paths:
                                try:
                                    probe_resp = await client.get(
                                        source.rstrip('/') + path,
                                        timeout=4
                                    )
                                    probe_ct = probe_resp.headers.get('content-type', '').lower()
                                    if probe_resp.status_code == 200 and 'application/json' in probe_ct:
                                        spec_found = True
                                        break
                                except:
                                    continue
                                
                        if not spec_found:
                            raise ValueError(
                                "WEBSITE_ERROR:" + source
                            )
            
            except ValueError:
                raise  # Re-raise our own error
            except:
                pass  # Network errors handled later
        # ── END WEBSITE DETECTION GUARD ──────────────────
        
        # If spec text provided directly, parse it immediately
        if spec_text:
            try:
                import yaml
                spec = yaml.safe_load(spec_text)
                return self._parse_openapi_spec(spec, source)
            except:
                pass

        base_url = source.rstrip('/')

        async with httpx.AsyncClient(verify=False, follow_redirects=True) as client:
            # STEP 1: Check if the URL itself is an OpenAPI spec
            if any(source.endswith(ext) for ext in ['.json', '.yaml', '.yml']):
                try:
                    resp = await client.get(source, timeout=10)
                    if resp.status_code == 200:
                        import yaml
                        spec = yaml.safe_load(resp.text)
                        if isinstance(spec, dict) and ('paths' in spec or 'swagger' in spec or 'openapi' in spec):
                            return self._parse_openapi_spec(spec, base_url)
                except:
                    pass

            # STEP 2: Try to find OpenAPI spec at common paths
            spec_paths = [
                '/openapi.json', '/swagger.json', '/api-docs',
                '/swagger/v1/swagger.json', '/v1/openapi.json',
                '/v2/api-docs', '/openapi.yaml', '/swagger.yaml',
                '/api/swagger.json', '/docs/openapi.json',
                '/api/openapi.json', '/swagger/doc.json',
                '/api-docs/swagger.json', '/swagger/swagger.json',
                '/v1/swagger.json', '/v2/swagger.json',
                '/v3/openapi.json', '/api/v1/swagger.json',
                '/api/v2/swagger.json',
            ]

            for path in spec_paths:
                try:
                    resp = await client.get(base_url + path, timeout=6)
                    if resp.status_code == 200:
                        text = resp.text.strip()
                        if text.startswith('{') or text.startswith('---'):
                            import yaml
                            spec = yaml.safe_load(text)
                            if isinstance(spec, dict) and ('paths' in spec or 'swagger' in spec or 'openapi' in spec):
                                return self._parse_openapi_spec(spec, base_url)
                except:
                    continue

            # STEP 3: Try common API base paths to find JSON
            api_base_paths = [
                '', '/api', '/api/v1', '/api/v2', '/api/v3',
                '/v1', '/v2', '/v3', '/rest', '/rest/api/2',
            ]

            working_base = None
            for path in api_base_paths:
                try:
                    test_url = base_url + path
                    resp = await client.get(test_url, timeout=6)
                    content_type = resp.headers.get('content-type', '')

                    # Accept if returns JSON
                    if 'application/json' in content_type:
                        working_base = test_url
                        break

                    # Accept if returns 401/403 
                    if resp.status_code in [401, 403]:
                        working_base = test_url
                        break

                    # Accept if body looks like JSON
                    text = resp.text.strip()
                    if text.startswith('{') or text.startswith('['):
                        working_base = test_url
                        break
                except:
                    continue

            # STEP 4: If we found a working base, generate endpoints from it.
            final_base = working_base or base_url

            guessed = self._generate_guessed_endpoints(final_base)

            # STEP 5: Probe each guessed endpoint
            valid_endpoints = []
            ACCEPT_STATUSES = {200, 201, 204, 400, 401, 403, 405, 422}

            probe_tasks = []
            for endpoint in guessed:
                probe_tasks.append(self._probe_endpoint(client, endpoint, ACCEPT_STATUSES))

            results = await asyncio.gather(*probe_tasks, return_exceptions=True)

            for endpoint, result in zip(guessed, results):
                if result is True:
                    valid_endpoints.append(endpoint)

            # STEP 6: If we found nothing at all, verify base connectivity before raising error
            if not valid_endpoints:
                try:
                    await client.get(base_url, timeout=10)
                except Exception:
                    raise ValueError(
                        f"Could not connect to {source}.\n\n"
                        "Possible reasons:\n"
                        "- The server is down or unreachable\n"
                        "- The URL has a typo\n"
                        "Try these working example APIs instead:\n"
                        "- https://petstore3.swagger.io/api/v3/openapi.json\n"
                        "- https://jsonplaceholder.typicode.com\n"
                        "- https://reqres.in/api\n"
                        "- https://fakerestapi.azurewebsites.net/swagger/v1/swagger.json"
                    )
                # Last resort — just return the guessed endpoints anyway
                return guessed[:10]

            return valid_endpoints

    async def _probe_endpoint(self, client: httpx.AsyncClient, endpoint: dict, accept_statuses: set) -> bool:
        try:
            resp = await client.request(
                endpoint['method'],
                endpoint['full_url'],
                timeout=5
            )
            return resp.status_code in accept_statuses
        except:
            return False

    def _load_spec_text(self, text: str) -> dict:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return yaml.safe_load(text)

    async def _fetch_spec(self, url: str) -> dict | None:
        try:
            async with httpx.AsyncClient(verify=False, timeout=10) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    return self._load_spec_text(resp.text)
        except Exception:
            pass
        return None

    def _extract_base_url(self, spec: dict, fallback: str) -> str:
        if "servers" in spec and spec["servers"]:
            return spec["servers"][0].get("url", fallback)
        if "host" in spec:
            scheme = "https" if "https" in spec.get("schemes", ["https"]) else "http"
            base_path = spec.get("basePath", "")
            return f"{scheme}://{spec['host']}{base_path}"
        return fallback.rstrip("/")

    def _parse_openapi_spec(self, spec: dict, base_url: str) -> list:
        endpoints = []
        paths = spec.get("paths", {})
        base = base_url.rstrip("/")

        for path, methods in paths.items():
            if not isinstance(methods, dict):
                continue
            for method, operation in methods.items():
                if method.upper() in ("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"):
                    if not isinstance(operation, dict):
                        continue

                    parameters = operation.get("parameters", [])
                    if not parameters and isinstance(methods.get("parameters"), list):
                        parameters = methods["parameters"]

                    has_auth = bool(
                        operation.get("security")
                        or spec.get("security")
                    )

                    request_body = operation.get("requestBody")

                    endpoints.append({
                        "method": method.upper(),
                        "path": path,
                        "full_url": base + path,
                        "parameters": parameters,
                        "has_auth": has_auth,
                        "request_body": request_body,
                        "tags": operation.get("tags", []),
                        "operation_id": operation.get("operationId", ""),
                    })
        return endpoints

    def _generate_guessed_endpoints(self, base_url: str) -> list:
        common = [
            ('GET', '/users'),
            ('GET', '/users/{id}'),
            ('POST', '/users'),
            ('GET', '/products'),
            ('GET', '/products/{id}'),
            ('POST', '/login'),
            ('POST', '/auth/login'),
            ('POST', '/auth/token'),
            ('GET', '/profile'),
            ('GET', '/me'),
            ('GET', '/items'),
            ('GET', '/items/{id}'),
            ('POST', '/register'),
            ('GET', '/orders'),
            ('GET', '/orders/{id}'),
            ('GET', '/posts'),
            ('GET', '/posts/{id}'),
            ('GET', '/categories'),
            ('GET', '/search'),
            ('GET', '/health'),
            ('GET', '/status'),
            ('GET', '/api/users'),
            ('POST', '/api/login'),
        ]
        
        endpoints = []
        for method, path in common:
            endpoints.append({
                'method': method,
                'path': path,
                'full_url': base_url + path,
                'parameters': self._extract_params(path),
                'has_auth': False,
                'request_body': None,
                'tags': [],
                'operation_id': ''
            })
        return endpoints

    def _extract_params(self, path: str) -> list:
        import re
        params = []
        for match in re.finditer(r'\{(\w+)\}', path):
            params.append({
                'name': match.group(1),
                'in': 'path',
                'required': True
            })
        return params

    def substitute_test_values(self, path: str, parameters: list) -> list:
        import re
        results = set()
        param_names = [p["name"] for p in parameters if p.get("in") == "path"]

        if not param_names:
            results.add(path)
            return list(results)

        test_maps = []
        for name in param_names:
            lower = name.lower()
            if "uuid" in lower:
                test_maps.append([
                    (name, "550e8400-e29b-41d4-a716-446655440000"),
                    (name, "invalid-uuid"),
                ])
            else:
                test_maps.append([
                    (name, "1"),
                    (name, "2"),
                    (name, "3"),
                ])

        # Generate combinations
        from itertools import product as cartesian_product
        for combo in cartesian_product(*test_maps):
            resolved = path
            for pname, pvalue in combo:
                resolved = resolved.replace("{" + pname + "}", pvalue)
            results.add(resolved)

        return list(results)
