# -*- coding: utf-8 -*-
import json
import re


class McpRuleEngine:
    """Evaluate plain-data MCP rules without executing administrator-provided code."""

    MAX_SEARCH_TEXT = 64 * 1024

    def __init__(self, rules):
        self.rules = rules or []

    def evaluate(self, scan_context):
        findings = []
        for rule in self.rules:
            found = self._evaluate_rule(rule, scan_context)
            limit = int(rule.get("max_findings") or 0)
            findings.extend(found[:limit] if limit else found)
        return findings

    def _evaluate_rule(self, rule, context):
        if rule.get("target") in {"server", "authentication"}:
            return self._evaluate_server_rule(rule, context)
        found = []
        for obj in self._get_target_objects(rule.get("target"), context):
            text = self._build_searchable_text(obj, rule.get("search_scope", "all"))
            patterns = self._match_patterns(text, rule.get("patterns", []),
                                            rule.get("match_type", "contains"),
                                            rule.get("match_mode", "any"))
            if patterns:
                found.append(self._build_finding(rule, context, obj, patterns))
                if rule.get("stop_after_match"):
                    break
        return found

    def _evaluate_server_rule(self, rule, context):
        if rule.get("match_type") == "server_condition":
            condition = rule.get("server_condition")
            if not self._server_condition_matches(condition, context):
                return []
            matches = [condition]
        else:
            text = json.dumps(context, ensure_ascii=False, default=str)[:self.MAX_SEARCH_TEXT]
            matches = self._match_patterns(text, rule.get("patterns", []),
                                           rule.get("match_type", "contains"),
                                           rule.get("match_mode", "any"))
            if not matches:
                return []
        return [self._build_finding(rule, context,
                                    {"name": context.get("endpoint_url") or "MCP Server"}, matches)]

    @staticmethod
    def _get_target_objects(target, context):
        collection = {"tool": "tools", "resource": "resources", "prompt": "prompts"}.get(target)
        return (context.get(collection, []) or []) if collection else []

    @classmethod
    def _build_searchable_text(cls, obj, scope):
        name = str(obj.get("name") or "")
        description = str(obj.get("description") or "")
        uri = str(obj.get("uri") or obj.get("uriTemplate") or "")
        schema = json.dumps(obj.get("inputSchema") or obj.get("arguments") or obj.get("schema") or {},
                            ensure_ascii=False, default=str)
        values = {"name": name, "description": description, "uri": uri, "schema": schema}
        return (values.get(scope, " ".join(values.values())))[:cls.MAX_SEARCH_TEXT]

    def _match_patterns(self, text, patterns, match_type, match_mode):
        if not patterns:
            return []
        matches = [p for p in patterns if self._pattern_matches(text, p, match_type)]
        if match_mode == "all" and len(matches) != len(patterns):
            return []
        return matches

    @staticmethod
    def _pattern_matches(text, pattern, match_type):
        text, pattern = (text or "")[:McpRuleEngine.MAX_SEARCH_TEXT], pattern or ""
        if match_type == "contains":
            return pattern.casefold() in text.casefold()
        if match_type == "word":
            return bool(re.search(r"\b%s\b" % re.escape(pattern), text, flags=re.IGNORECASE))
        if match_type == "regex":
            # Inputs are bounded to 64 KiB and rule patterns to 500 characters in the model.
            return bool(re.search(pattern, text, flags=re.IGNORECASE))
        return False

    @staticmethod
    def _server_condition_matches(condition, context):
        if condition == "anonymous_access":
            return bool(context.get("reachable") and not context.get("auth_required")
                        and context.get("auth_type") == "none")
        if condition == "authentication_required":
            return bool(context.get("auth_required"))
        if condition == "no_ssl":
            return str(context.get("endpoint_url") or "").lower().startswith("http://")
        if condition == "unknown_authentication":
            return context.get("auth_type") == "unknown"
        if condition == "no_tools":
            return not context.get("tools")
        if condition == "no_protocol_version":
            return not context.get("protocol_version")
        return False

    def _build_finding(self, rule, context, obj, matched_patterns):
        name = obj.get("name") or obj.get("uri") or obj.get("uriTemplate") or "Unnamed object"
        values = {
            "object_type": rule.get("target", "object"), "object_name": name,
            "matched_patterns": ", ".join(matched_patterns),
            "endpoint_url": context.get("endpoint_url", ""),
            "auth_type": context.get("auth_type", "unknown"),
            "protocol_version": context.get("protocol_version") or "",
        }
        return {
            "rule_id": rule.get("id"), "code": rule.get("code"), "title": rule.get("title"),
            "severity": rule.get("severity"), "category": rule.get("category"),
            "target": rule.get("target"), "object_name": name,
            "matched_patterns": matched_patterns,
            "evidence": self._safe_format(rule.get("evidence_template", ""), values),
            "recommendation": rule.get("recommendation", ""),
            "risk_weight": float(rule.get("risk_weight") or 0.0), "tags": rule.get("tags", ""),
        }

    @staticmethod
    def _safe_format(template, values):
        result = template or ""
        for key, value in values.items():
            result = result.replace("{" + key + "}", str(value))
        return result
