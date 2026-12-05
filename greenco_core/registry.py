"""In-memory first registry; persistence is added behind this interface in a later phase."""
from threading import RLock
from .contracts import AgentProfile

class AgentRegistry:
    def __init__(self):
        self._agents = {}
        self._active = {}
        self._lock = RLock()

    def register(self, profile: AgentProfile) -> None:
        with self._lock:
            if profile.agent_id in self._agents:
                raise ValueError("Agent id already registered")
            self._agents[profile.agent_id] = profile
            self._active[profile.agent_id] = 0

    def eligible(self, domain: str, scope: str):
        with self._lock:
            return tuple(
                agent for key, agent in self._agents.items()
                if agent.enabled and domain in agent.domains and scope in agent.scopes
                and self._active[key] < agent.max_concurrency
            )

    def acquire(self, agent_id: str) -> bool:
        with self._lock:
            agent = self._agents.get(agent_id)
            if not agent or not agent.enabled or self._active[agent_id] >= agent.max_concurrency:
                return False
            self._active[agent_id] += 1
            return True

    def release(self, agent_id: str) -> None:
        with self._lock:
            if agent_id not in self._active or self._active[agent_id] == 0:
                raise ValueError("No active lease exists for this agent")
            self._active[agent_id] -= 1
