"""Agent kill switch: turn the bot off for every worker at once, without a deploy.

PCI SSC's AI principles say an AI system should be "easily disabled", and its 2026 guidance on
"monitored autonomy" asks for shutdown triggers. This is that trigger. It is for incidents: a
jailbreak spreading, a model behaving badly, a data leak under investigation.

    disable(who, reason, tenants=None)   off everywhere, or for the listed tenants only
    enable(who, reason)                  back on
    engaged(tenant)                      the switch record if the agent is off for this tenant

While it is engaged, a turn calls neither the model nor any tool. The worker checks it before
the turn starts and again before every model call (the heartbeat), so a turn already running
stops at its next step. The reply is fixed, nothing is committed, and the client gets a 503 with
Retry-After, so resending the same msg_id after the switch is released gets a real answer.

State lives in the shared store (control key "agent_switch") and each process re-reads it at most
every `cache_s` seconds, so every pod sees a change within that window. Changes need an admin
(ControlPlane) and are written to the control audit stream and as a security event.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

CONTROL_KEY = "agent_switch"


class AgentDisabled(Exception):
    def __init__(self, record: dict[str, Any]):
        super().__init__(record.get("reason", "agent disabled"))
        self.record = record


class AgentSwitch:
    def __init__(self, store, clock: Callable[[], float] = time.time, cache_s: float = 2.0):
        self.store, self.clock, self.cache_s = store, clock, cache_s
        self._cached: tuple[float, dict | None] | None = None

    def state(self, force: bool = False) -> dict | None:
        now = self.clock()
        if force or self._cached is None or now - self._cached[0] >= self.cache_s:
            # A failed read raises: a store outage already stops turns, and silently treating
            # "can't read the switch" as "on" would defeat it.
            self._cached = (now, self.store.read_control(CONTROL_KEY) or None)
        return self._cached[1]

    def engaged(self, tenant_id: str) -> dict | None:
        rec = self.state()
        if not rec or not rec.get("disabled"):
            return None
        tenants = rec.get("tenants") or []
        return rec if not tenants or tenant_id in tenants else None

    def check(self, tenant_id: str) -> None:
        rec = self.engaged(tenant_id)
        if rec:
            raise AgentDisabled(rec)

    def write(self, record: dict | None) -> None:
        self.store.write_control(CONTROL_KEY, record or {})
        self._cached = None
