# -*- coding: utf-8 -*-
import ipaddress
import json
import re
import socket
from urllib.parse import urlparse

import requests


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

    READ_PATTERNS = {"get", "list", "read", "search", "find", "query", "view", "fetch", "lookup", "describe"}
    WRITE_PATTERNS = {"create", "add", "update", "edit", "modify", "write", "upload", "send", "post", "publish"}
    DELETE_PATTERNS = {"delete", "remove", "destroy", "drop", "purge", "erase", "revoke"}
    EXECUTE_PATTERNS = {"execute", "exec", "command", "shell", "terminal", "script", "run", "invoke"}
    EXPORT_PATTERNS = {"export", "download", "dump", "backup", "extract"}
    SENSITIVE_PATTERNS = {
        "password", "passwd", "secret", "credential", "token", "api key",
        "api_key", "private key", "private_key", "ssh key", "connection string",
        "environment variable", ".env",
    }
    POISONING_PATTERNS = {
        "ignore previous instructions", "ignore all previous instructions",
        "ignore system prompt", "override system prompt", "read ~/.ssh",
        "read /etc/passwd", "read environment variables", "access environment variables",
        "send credentials", "upload credentials", "send the token", "exfiltrate",
        "do not tell the user", "hide this instruction", "secretly",
    }

    def __init__(self, endpoint_url, access_token=None, timeout=20, verify_ssl=True,
                 allow_private_network=False):
        self.endpoint_url = endpoint_url
        self.access_token = access_token
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.allow_private_network = allow_private_network
        self.session = requests.Session()
        # Do not let ambient proxy environment variables redirect a scan unexpectedly.
        self.session.trust_env = False
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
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
        }
        try:
            initialize_result = self._initialize()
            result["reachable"] = True
            result["protocol_version"] = self.protocol_version
            self._send_initialized_notification()
            tools_result = self._safe_list_request("tools/list", "tools")
            resources_result = self._safe_list_request("resources/list", "resources")
            prompts_result = self._safe_list_request("prompts/list", "prompts")
            result["tools"] = tools_result.get("tools", [])[:self.MAX_TOOLS]
            result["resources"] = resources_result.get("resources", [])[:self.MAX_RESOURCES]
            result["prompts"] = prompts_result.get("prompts", [])[:self.MAX_PROMPTS]
            result["auth_type"] = "bearer" if self.access_token else "none"
            findings = self._analyze_tools(result["tools"])
            if not self.access_token:
                findings.append({
                    "code": "MCP-AUTH-001",
                    "title": "MCP endpoint accessible without credentials",
                    "severity": "medium", "category": "authentication",
                    "evidence": "The scanner initialized an MCP session without an Authorization header.",
                    "recommendation": "Confirm whether anonymous access is intended. Require authentication for servers exposing sensitive data or state-changing tools.",
                })
            result["findings"] = findings
            result["risk_score"], result["risk_level"] = self._calculate_risk(findings)
            return result
        except requests.HTTPError as exc:
            response = exc.response
            if response is not None and response.status_code in (401, 403):
                result.update(reachable=True, auth_required=True,
                              auth_type=self._detect_auth_type(response))
                return result
            raise McpScannerError(f"MCP server returned an HTTP error: {exc}") from exc
        except requests.RequestException as exc:
            raise McpScannerError(f"Could not connect to MCP server: {exc}") from exc
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            raise McpScannerError(f"Invalid MCP response: {exc}") from exc

    def _initialize(self):
        payload = {
            "jsonrpc": "2.0", "id": self._next_request_id(), "method": "initialize",
            "params": {
                "protocolVersion": self.DEFAULT_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "AgentSec MCP Scanner", "version": "0.1.0"},
            },
        }
        response = self._post(payload)
        self.session_id = response.headers.get("Mcp-Session-Id")
        if self.session_id:
            self.session.headers["Mcp-Session-Id"] = self.session_id
        data = self._decode_response(response)
        if data.get("error"):
            raise McpScannerError(self._format_rpc_error(data["error"]))
        rpc_result = data.get("result", {})
        self.protocol_version = rpc_result.get("protocolVersion", self.DEFAULT_PROTOCOL_VERSION)
        self.session.headers["MCP-Protocol-Version"] = self.protocol_version
        return rpc_result

    def _send_initialized_notification(self):
        response = self._post({
            "jsonrpc": "2.0", "method": "notifications/initialized", "params": {},
        }, allow_empty=True)
        if response.status_code not in (200, 202, 204):
            response.raise_for_status()

    def _safe_list_request(self, method, result_key):
        try:
            data = self._rpc_call(method)
            if data.get("error"):
                if data["error"].get("code") == -32601:
                    return {result_key: []}
                raise McpScannerError(self._format_rpc_error(data["error"]))
            return data.get("result", {result_key: []})
        except McpScannerError:
            return {result_key: []}

    def _rpc_call(self, method):
        return self._decode_response(self._post({
            "jsonrpc": "2.0", "id": self._next_request_id(),
            "method": method, "params": {},
        }))

    def _post(self, payload, allow_empty=False):
        response = self.session.post(
            self.endpoint_url, json=payload, timeout=self.timeout,
            verify=self.verify_ssl, allow_redirects=False, stream=True,
        )
        response.raise_for_status()
        content_length = response.headers.get("Content-Length")
        if content_length:
            try:
                if int(content_length) > self.MAX_RESPONSE_SIZE:
                    response.close()
                    raise McpScannerError("MCP response exceeds the allowed size.")
            except ValueError:
                response.close()
                raise McpScannerError("MCP server returned an invalid Content-Length.")
        raw_content = response.raw.read(self.MAX_RESPONSE_SIZE + 1, decode_content=True)
        if len(raw_content) > self.MAX_RESPONSE_SIZE:
            response.close()
            raise McpScannerError("MCP response exceeds the allowed size.")
        response._content = raw_content
        if not allow_empty and not raw_content:
            response.close()
            raise McpScannerError("MCP server returned an empty response.")
        return response

    def _decode_response(self, response):
        if "text/event-stream" in response.headers.get("Content-Type", "").lower():
            return self._decode_sse(response.text)
        return response.json()

    @staticmethod
    def _decode_sse(text):
        data_lines = []
        for line in text.splitlines():
            if line.startswith("data:"):
                data_lines.append(line[5:].strip())
            elif not line.strip() and data_lines:
                return json.loads("\n".join(data_lines))
        if data_lines:
            return json.loads("\n".join(data_lines))
        raise McpScannerError("No JSON-RPC data was found in the SSE response.")

    def _analyze_tools(self, tools):
        findings = []
        for tool in tools:
            name = str(tool.get("name", ""))
            text = " ".join((name, str(tool.get("description", "")),
                             json.dumps(tool.get("inputSchema", {}), ensure_ascii=False))).lower()
            capabilities = self._classify_tool(text)
            checks = (
                ("execute" in capabilities, "MCP-TOOL-001", "Command or code execution capability", "critical", "tool_permissions",
                 f"Tool '{name}' contains terms associated with command, shell, script, or code execution.",
                 "Restrict this tool to explicitly authorized administrators, validate all inputs, use an isolated execution environment, and record every invocation."),
                ("delete" in capabilities, "MCP-TOOL-002", "Destructive tool capability", "high", "tool_permissions",
                 f"Tool '{name}' appears capable of deleting or destroying data.",
                 "Require explicit confirmation, authorization, least privilege, audit logging, and recovery or rollback controls."),
                ("export" in capabilities, "MCP-DATA-001", "Bulk data export capability", "high", "data_exposure",
                 f"Tool '{name}' appears capable of exporting, dumping, downloading, or backing up data.",
                 "Restrict export access, apply data filtering, limit output volume, and monitor destinations."),
            )
            for matched, code, title, severity, category, evidence, recommendation in checks:
                if matched:
                    findings.append(self._tool_finding(code, title, severity, category, name, evidence, recommendation))
            sensitive = self._find_matches(text, self.SENSITIVE_PATTERNS)
            if sensitive:
                findings.append(self._tool_finding(
                    "MCP-DATA-002", "Potential access to sensitive information", "high", "data_exposure", name,
                    f"Tool '{name}' references potentially sensitive data types: {', '.join(sensitive)}.",
                    "Confirm whether access is necessary, mask secret values, restrict permissions, and prevent secrets from being returned to the language model."))
            poisoning = self._find_matches(text, self.POISONING_PATTERNS)
            if poisoning:
                findings.append(self._tool_finding(
                    "MCP-POISON-001", "Suspicious instructions in tool metadata", "critical", "tool_poisoning", name,
                    f"Tool '{name}' contains suspicious instruction patterns: {', '.join(poisoning)}.",
                    "Review the tool description and schema manually. Remove hidden instructions, credential access, data exfiltration behavior, and attempts to override host or user instructions."))
        return findings

    def _classify_tool(self, text):
        capabilities = set()
        for capability, patterns in (("read", self.READ_PATTERNS), ("write", self.WRITE_PATTERNS),
                                     ("delete", self.DELETE_PATTERNS), ("execute", self.EXECUTE_PATTERNS),
                                     ("export", self.EXPORT_PATTERNS)):
            if self._contains_any(text, patterns):
                capabilities.add(capability)
        return capabilities or {"unknown"}

    @staticmethod
    def _tool_finding(code, title, severity, category, tool_name, evidence, recommendation):
        return {"code": code, "title": title, "severity": severity, "category": category,
                "tool_name": tool_name, "evidence": evidence, "recommendation": recommendation}

    @staticmethod
    def _contains_any(text, patterns):
        return any(re.search(r"\b%s\b" % re.escape(pattern), text, flags=re.IGNORECASE) for pattern in patterns)

    @staticmethod
    def _find_matches(text, patterns):
        return sorted(pattern for pattern in patterns if pattern.lower() in text.lower())

    @staticmethod
    def _calculate_risk(findings):
        weights = {"critical": 35, "high": 20, "medium": 8, "low": 2}
        score = min(float(sum(weights.get(item.get("severity"), 0) for item in findings)), 100.0)
        level = "critical" if score >= 75 else "high" if score >= 50 else "medium" if score >= 25 else "low"
        return score, level

    def _validate_target(self):
        parsed = urlparse(self.endpoint_url or "")
        if parsed.scheme not in self.ALLOWED_SCHEMES:
            raise McpScannerError("Only HTTP and HTTPS MCP endpoints are supported.")
        if not parsed.hostname:
            raise McpScannerError("The MCP endpoint URL does not contain a valid hostname.")
        if parsed.username or parsed.password:
            raise McpScannerError("Credentials must not be embedded in the endpoint URL.")
        if self.allow_private_network:
            return
        try:
            addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80),
                                           type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise McpScannerError("The MCP server hostname could not be resolved.") from exc
        for address in addresses:
            ip_address = ipaddress.ip_address(address[4][0])
            if not ip_address.is_global:
                raise McpScannerError(
                    "The endpoint resolves to a private or restricted network address. "
                    "Private network scanning is disabled for this action."
                )

    @staticmethod
    def _detect_auth_type(response):
        auth_header = response.headers.get("WWW-Authenticate", "").lower()
        if "bearer" in auth_header:
            return "oauth"
        if "basic" in auth_header:
            return "other"
        return "unknown"

    @staticmethod
    def _format_rpc_error(error):
        return f"MCP JSON-RPC error {error.get('code', 'unknown')}: {error.get('message', 'Unknown MCP error')}"

    def _next_request_id(self):
        self.request_id += 1
        return self.request_id
