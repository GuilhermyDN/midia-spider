"""
Auth mockado + estado global da geração (logs em tempo real).
"""

import threading
import uuid
from datetime import datetime

# ─── Auth ─────────────────────────────────────────────────────────────────────

MOCK_CREDENTIALS = {
    "username": "guydamasceno",
    "password": "GGstudio#2310",
}

_valid_tokens: set = set()


def login(username: str, password: str) -> str | None:
    if username == MOCK_CREDENTIALS["username"] and password == MOCK_CREDENTIALS["password"]:
        token = str(uuid.uuid4())
        _valid_tokens.add(token)
        return token
    return None


def validate_token(token: str) -> bool:
    return token in _valid_tokens


def logout(token: str):
    _valid_tokens.discard(token)


# ─── Estado de geração (logs em tempo real) ───────────────────────────────────

TOTAL_STEPS = 8

class GenerationState:
    def __init__(self):
        self._lock  = threading.Lock()
        self.logs: list  = []
        self.running: bool = False
        self.step: int     = 0
        self.total_steps: int = TOTAL_STEPS
        self.done: bool    = False
        self.error: bool   = False

    def start(self):
        with self._lock:
            self.logs = []
            self.running = True
            self.step = 0
            self.done = False
            self.error = False

    def log(self, message: str, kind: str = "info"):
        """kind: info | success | warning | error | step"""
        with self._lock:
            if kind == "step":
                self.step = min(self.step + 1, self.total_steps)
            entry = {
                "id": len(self.logs),
                "message": message,
                "kind": kind,
                "step": self.step,
                "pct": int((self.step / self.total_steps) * 100),
                "ts": datetime.utcnow().strftime("%H:%M:%S"),
            }
            self.logs.append(entry)

    def finish(self, success: bool = True):
        with self._lock:
            self.running = False
            self.done = True
            self.error = not success
            if success:
                self.step = self.total_steps

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "running": self.running,
                "done": self.done,
                "error": self.error,
                "step": self.step,
                "total_steps": self.total_steps,
                "pct": int((self.step / self.total_steps) * 100),
                "logs": list(self.logs),
            }


generation_state = GenerationState()
