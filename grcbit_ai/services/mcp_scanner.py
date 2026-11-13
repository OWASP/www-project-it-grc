# -*- coding: utf-8 -*-
import ipaddress
import json
import socket
from urllib.parse import urlparse

import requests

from odoo import _

from .rule_engine import McpRuleEngine


class McpScannerError(Exception):
    """Controlled error raised by the MCP scanner."""


class McpScanner:
    """Bounded, read-only MCP Streamable HTTP discovery and security scanner."""

    DEFAULT_PROTOCOL_VERSION = "2025-03-26"
    ALLOWED_SCHEMES = {"http", "https"}
    MAX_RESPONSE_SIZE = 2 * 1024 * 1024
    MAX_TOOLS = 1000
    MAX_RESOURCES = 1000
    MAX_PROMPTS = 1000

    def __init__(self, endpoint_url, security_rules=None, access_token=None, timeout=20,
                 verify_ssl=True, allow_private_network=False, env=None):
        self.endpoint_url = endpoint_url
        self.security_rules = security_rules or []
        self.rule_engine = McpRuleEngine(self.security_rules)
        self.access_token = access_token
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.allow_private_network = allow_private_network
        self.env = env
        self.session = requests.Session()
        self.session.trust_env = False
        self.session.headers.update({
            "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
            "User-Agent": "AgentSec-MCP-Scanner/0.1",
        })
        if access_token:
            self.session.headers["Authorization"] = f"Bearer {access_token}"
        self.request_id = 0
        self.session_id = None
        self.protocol_version = None

    def scan(self):
        self._validate_target()
        result = {
            "reachable": False, "auth_required": False, "protocol_version": None,
            "auth_type": "unknown", "tools": [], "resources": [], "prompts": [],
            "findings": [], "risk_score": 0.0, "risk_level": "unknown",
            "discovery_truncated": False,
        }
        try:
            self._initialize()
            result.update(reachable=True, protocol_version=self.protocol_version)
            self._send_initialized_notification()
            for method, key, limit in (("tools/list", "tools", self.MAX_TOOLS),
                                       ("resources/list", "resources", self.MAX_RESOURCES),
                                       ("prompts/list", "prompts", self.MAX_PROMPTS)):
                items, truncated = self._discover_all(method, key, limit)
                result[key] = items
                result["discovery_truncated"] = result["discovery_truncated"] or truncated
            result["auth_type"] = "bearer" if self.access_token else "none"
        except requests.HTTPError as exc:
            response = exc.response
            if response is None or response.status_code not in (401, 403):
                raise McpScannerError(_("MCP server returned an HTTP error: %(error)s", error=str(exc))) from exc
            result.update(reachable=True, auth_required=True,
                          auth_type=self._detect_auth_type(response))
        except requests.RequestException as exc:
            raise McpScannerError(_("Could not connect to MCP server: %(error)s", error=str(exc))) from exc
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            raise McpScannerError(_("Invalid MCP response: %(error)s", error=str(exc))) from exc
        context = {key: result.get(key) for key in (
            "reachable", "auth_required", "protocol_version", "auth_type", "tools", "resources", "prompts")}
        context["endpoint_url"] = self.endpoint_url
        findings = self.rule_engine.evaluate(context)
        result["findings"] = findings
        result["risk_score"], result["risk_level"] = self._calculate_risk(findings)
        return result

    def _initialize(self):
        payload = {
            "jsonrpc": "2.0", "id": self._next_request_id(), "method": "initialize",
            "params": {"protocolVersion": self.DEFAULT_PROTOCOL_VERSION, "capabilities": {},
                       "clientInfo": {"name": "AgentSec MCP Scanner", "version": "0.1.0"}},
        }
        response = self._post(payload)
        self.session_id = response.headers.get("Mcp-Session-Id")
        if self.session_id:
            self.session.headers["Mcp-Session-Id"] = self.session_id
        data = self._decode_response(response)
        if data.get("error"):
            raise McpScannerError(self._format_rpc_error(data["error"]))
        self.protocol_version = data.get("result", {}).get("protocolVersion", self.DEFAULT_PROTOCOL_VERSION)
        self.session.headers["MCP-Protocol-Version"] = self.protocol_version

    def _send_initialized_notification(self):
        response = self._post({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
                              allow_empty=True)
        if response.status_code not in (200, 202, 204):
            response.raise_for_status()

    def _discover_all(self, method, result_key, limit):
        items, cursor, seen_cursors = [], None, set()
        while len(items) < limit:
            data = self._rpc_call(method, cursor)
            if data.get("error"):
                if data["error"].get("code") == -32601:
                    break
                raise McpScannerError(self._format_rpc_error(data["error"]))
            page = data.get("result", {}) or {}
            values = page.get(result_key, []) or []
            if not isinstance(values, list):
                raise McpScannerError(_("MCP list response contains an invalid inventory."))
            items.extend(values[:max(0, limit - len(items))])
            next_cursor = page.get("nextCursor")
            if not next_cursor:
                return items, False
            if next_cursor in seen_cursors or next_cursor == cursor:
                raise McpScannerError(_("MCP server returned a repeated pagination cursor."))
            seen_cursors.add(next_cursor)
            cursor = next_cursor
        return items, bool(cursor)

    def _rpc_call(self, method, cursor=None):
        params = {"cursor": cursor} if cursor is not None else {}
        return self._decode_response(self._post({
            "jsonrpc": "2.0", "id": self._next_request_id(), "method": method, "params": params,
        }))

    def _post(self, payload, allow_empty=False):
        response = self.session.post(self.endpoint_url, json=payload, timeout=self.timeout,
                                     verify=self.verify_ssl, allow_redirects=False, stream=True)
        response.raise_for_status()
        length = response.headers.get("Content-Length")
        if length:
            try:
                if int(length) > self.MAX_RESPONSE_SIZE:
                    response.close()
                    raise McpScannerError(_("MCP response exceeds the allowed size."))
            except ValueError as exc:
                response.close()
                raise McpScannerError(_("MCP server returned an invalid Content-Length.")) from exc
        raw = response.raw.read(self.MAX_RESPONSE_SIZE + 1, decode_content=True)
        if len(raw) > self.MAX_RESPONSE_SIZE:
            response.close()
            raise McpScannerError(_("MCP response exceeds the allowed size."))
        response._content = raw
        if not allow_empty and not raw:
            response.close()
            raise McpScannerError(_("MCP server returned an empty response."))
        return response

    def _decode_response(self, response):
        if "text/event-stream" in response.headers.get("Content-Type", "").lower():
            return self._decode_sse(response.text)
        return response.json()

    def _decode_sse(self, text):
        data_lines = []
        for line in text.splitlines():
            if line.startswith("data:"):
                data_lines.append(line[5:].strip())
            elif not line.strip() and data_lines:
                return json.loads("\n".join(data_lines))
        if data_lines:
            return json.loads("\n".join(data_lines))
        raise McpScannerError(_("No JSON-RPC data was found in the SSE response."))

    @staticmethod
    def _calculate_risk(findings):
        score = min(sum(float(item.get("risk_weight") or 0.0) for item in findings), 100.0)
        if score >= 75:
            level = "critical"
        elif score >= 50:
            level = "high"
        elif score >= 25:
            level = "medium"
        else:
            level = "low"
        return score, level

    def _validate_target(self):
        parsed = urlparse(self.endpoint_url or "")
        if parsed.scheme not in self.ALLOWED_SCHEMES:
            raise McpScannerError(_("Only HTTP and HTTPS MCP endpoints are supported."))
        if not parsed.hostname:
            raise McpScannerError(_("The MCP endpoint URL does not contain a valid hostname."))
        if parsed.username or parsed.password:
            raise McpScannerError(_("Credentials must not be embedded in the endpoint URL."))
        if self.allow_private_network:
            return
        try:
            addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80),
                                           type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise McpScannerError(_("The MCP server hostname could not be resolved.")) from exc
        for address in addresses:
            if not ipaddress.ip_address(address[4][0]).is_global:
                raise McpScannerError(_("The endpoint resolves to a private or restricted network address. "
                                        "Private network scanning is disabled for this action."))

    @staticmethod
    def _detect_auth_type(response):
        header = response.headers.get("WWW-Authenticate", "").lower()
        if "bearer" in header:
            return "oauth"
        if "basic" in header:
            return "other"
        return "unknown"

    def _format_rpc_error(self, error):
        return _("MCP JSON-RPC error %(code)s: %(message)s",
                 code=error.get("code", "unknown"), message=error.get("message", _("Unknown MCP error")))

    def _next_request_id(self):
        self.request_id += 1
        return self.request_id
