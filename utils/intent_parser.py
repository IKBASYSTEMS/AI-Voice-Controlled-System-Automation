from __future__ import annotations

import json
from typing import Any

import requests


class OllamaIntentParser:
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "mistral", timeout_s: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s

    def parse(self, text: str) -> dict[str, Any]:
        prompt = (
            "You are an intent parser for an offline system automation assistant.\n"
            "Return ONLY valid minified JSON. No markdown. No code fences. No extra keys.\n"
            "Schema:\n"
            '{\"action\":\"open_app|list_files|current_dir|system_memory|run_server|unknown\",'
            '\"target\":\"string\",'
            '\"args\":{}}\n'
            "Rules:\n"
            "- If unsure, set action=unknown.\n"
            "- target should be a short lowercase identifier (e.g. chrome, vscode, terminal).\n"
            "- args must be an object.\n"
            "\n"
            f"Input: {text}\n"
            "Output JSON:"
        )

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0},
        }
        r = requests.post(f"{self.base_url}/api/generate", json=payload, timeout=self.timeout_s)
        r.raise_for_status()
        data = r.json()
        raw = (data.get("response") or "").strip()

        obj = self._safe_json_loads(raw)
        if not isinstance(obj, dict):
            return {"action": "unknown", "target": "", "args": {}}

        action = str(obj.get("action") or "unknown").strip()
        target = str(obj.get("target") or "").strip().lower()
        args = obj.get("args") if isinstance(obj.get("args"), dict) else {}

        allowed_actions = {"open_app", "list_files", "current_dir", "system_memory", "run_server", "unknown"}
        if action not in allowed_actions:
            action = "unknown"

        return {"action": action, "target": target, "args": args}

    def _safe_json_loads(self, s: str) -> Any:
        try:
            return json.loads(s)
        except Exception:
            pass
        try:
            start = s.find("{")
            end = s.rfind("}")
            if start != -1 and end != -1 and end > start:
                return json.loads(s[start : end + 1])
        except Exception:
            return None
        return None

