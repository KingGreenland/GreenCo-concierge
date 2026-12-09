"""Versioned shared language registry and rollout coordinator.

The in-memory repository is for deterministic tests and local prototyping only.
A production deployment must inject a durable Matrix repository and authenticated
agent delivery adapter; this module does not claim network delivery or model training.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any, Protocol
from pathlib import Path

LANGUAGE_KINDS = {"human", "programming", "domain", "markup", "data"}
PACKAGE_STATES = {"draft", "research", "validation", "pending_approval", "released",
                  "deprecated", "revoked"}
AGENT_STATES = {"registered", "delivered", "installed", "validated", "ready", "failed"}
ID_RE = re.compile(r"^[a-z][a-z0-9_.-]{1,79}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


class LanguageServiceError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _required(value: Any, field_name: str, limit: int = 500) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise LanguageServiceError(f"{field_name} must be non-empty text (max {limit}).")
    return value.strip()


def _safe_id(value: Any, field_name: str) -> str:
    value = _required(value, field_name, 80).lower()
    if not ID_RE.fullmatch(value):
        raise LanguageServiceError(f"{field_name} must be a stable lowercase identifier.")
    return value


@dataclass
class LanguagePackage:
    language_id: str
    version: str
    kind: str
    display_name: str
    specification: dict
    examples: list
    conformance_tests: list
    provenance: list
    rights_status: str
    compatibility: dict = field(default_factory=dict)
    state: str = "draft"
    created_at: str = field(default_factory=_now)
    approved_by: str | None = None
    content_hash: str = ""


@dataclass
class Agent:
    agent_id: str
    role: str
    required_capabilities: list[str]
    installed: dict[str, str] = field(default_factory=dict)


class LanguageRepository(Protocol):
    packages: dict
    agents: dict
    rollouts: dict
    audit: list


class InMemoryLanguageRepository:
    """Test/local repository. Replace with a transactional PostgreSQL adapter in production."""
    def __init__(self):
        self.packages = {}
        self.agents = {}
        self.rollouts = {}
        self.audit = []


class LanguageService:
    def __init__(self, repository: LanguageRepository):
        self.repo = repository

    def _audit(self, action: str, actor: str, ref: str, **details):
        self.repo.audit.append({"at": _now(), "action": action, "actor": actor,
                                "ref": ref, "details": details})

    def register_agent(self, agent_id: str, *, role: str,
                       required_capabilities: list[str] | None = None) -> dict:
        agent_id = _safe_id(agent_id, "agent_id")
        role = _required(role, "role", 120)
        caps = required_capabilities or []
        if not isinstance(caps, list) or any(not isinstance(x, str) or not x.strip() for x in caps):
            raise LanguageServiceError("required_capabilities must be a list of non-empty strings.")
        self.repo.agents[agent_id] = Agent(agent_id, role, sorted(set(caps)))
        self._audit("agent_registered", agent_id, agent_id, role=role)
        return self.agent_status(agent_id)

    def create_package(self, *, language_id: str, version: str, kind: str,
                       display_name: str, specification: dict, examples: list,
                       conformance_tests: list, provenance: list, rights_status: str,
                       compatibility: dict | None = None, actor: str = "administrator") -> dict:
        language_id = _safe_id(language_id, "language_id")
        version = _required(version, "version", 40)
        if not VERSION_RE.fullmatch(version):
            raise LanguageServiceError("version must use semantic versioning (major.minor.patch).")
        if kind not in LANGUAGE_KINDS:
            raise LanguageServiceError("Unsupported language kind.")
        display_name = _required(display_name, "display_name", 160)
        if not isinstance(specification, dict) or not specification:
            raise LanguageServiceError("A non-empty language specification is required.")
        if not isinstance(examples, list) or not examples:
            raise LanguageServiceError("At least one reviewed example is required.")
        if not isinstance(conformance_tests, list) or not conformance_tests:
            raise LanguageServiceError("A conformance test suite is required.")
        if not isinstance(provenance, list) or not provenance or any(not isinstance(x, (str, dict)) for x in provenance):
            raise LanguageServiceError("Provenance must contain traceable references.")
        if not isinstance(compatibility or {}, dict):
            raise LanguageServiceError("compatibility must be an object.")
        try:
            json.dumps({"specification": specification, "examples": examples,
                        "conformance_tests": conformance_tests, "provenance": provenance,
                        "compatibility": compatibility or {}}, sort_keys=True, ensure_ascii=False)
        except (TypeError, ValueError):
            raise LanguageServiceError("Package metadata must be JSON-serializable.")
        if rights_status not in {"internal", "public_domain", "approved_storage", "link_only", "unknown"}:
            raise LanguageServiceError("Unrecognized rights status.")
        key = (language_id, version)
        if key in self.repo.packages:
            raise LanguageServiceError("Language package version already exists; versions are immutable.")
        payload = {"language_id": language_id, "version": version, "kind": kind,
                   "display_name": display_name, "specification": specification,
                   "examples": examples, "conformance_tests": conformance_tests,
                   "provenance": provenance, "rights_status": rights_status,
                   "compatibility": compatibility or {}}
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                           separators=(",", ":")).encode()).hexdigest()
        pkg = LanguagePackage(**payload, content_hash=digest)
        self.repo.packages[key] = pkg
        self._audit("package_created", actor, f"{language_id}@{version}", sha256=digest)
        return self.package_status(language_id, version)

    def advance_state(self, language_id: str, version: str, state: str, *,
                      actor: str = "administrator", evidence: dict | None = None) -> dict:
        key = (language_id, version)
        pkg = self.repo.packages.get(key)
        if pkg is None:
            raise LanguageServiceError("Unknown language package.")
        transitions = {"draft": {"research"}, "research": {"validation"},
                       "validation": {"pending_approval"}, "pending_approval": {"released"},
                       "released": {"deprecated", "revoked"},
                       "deprecated": {"revoked"}, "revoked": set()}
        if state not in transitions.get(pkg.state, set()):
            raise LanguageServiceError(f"Invalid package transition: {pkg.state} -> {state}.")
        if state == "released":
            evidence = evidence or {}
            required = ("conformance_passed", "security_review_passed", "rights_review_passed")
            if any(evidence.get(x) is not True for x in required):
                raise LanguageServiceError("Release requires passing conformance, security, and rights reviews.")
            if pkg.rights_status not in {"internal", "public_domain", "approved_storage"}:
                raise LanguageServiceError("Package rights do not permit stored distribution.")
            pkg.approved_by = _required(actor, "approver", 120)
        pkg.state = state
        self._audit("package_state_changed", actor, f"{language_id}@{version}",
                    state=state, evidence=evidence or {})
        return self.package_status(language_id, version)

    def start_rollout(self, language_id: str, version: str, *,
                      agent_ids: list[str] | None = None,
                      actor: str = "administrator") -> dict:
        pkg = self.repo.packages.get((language_id, version))
        if pkg is None or pkg.state != "released":
            raise LanguageServiceError("Only a released package can be distributed.")
        targets = sorted(agent_ids if agent_ids is not None else self.repo.agents.keys())
        if not targets:
            raise LanguageServiceError("No registered agents are available for rollout.")
        if any(x not in self.repo.agents for x in targets):
            raise LanguageServiceError("Rollout includes an unregistered agent.")
        rollout_id = f"{language_id}@{version}"
        rollout = self.repo.rollouts.setdefault(rollout_id, {})
        for agent_id in targets:
            rollout.setdefault(agent_id, {"state": "delivered", "installed_version": None,
                                          "competency_passed": None, "updated_at": _now()})
        self._audit("rollout_started", actor, rollout_id, targets=targets)
        return self.rollout_status(language_id, version)

    def acknowledge(self, language_id: str, version: str, agent_id: str, *,
                    installed: bool, competency_passed: bool | None = None,
                    test_evidence: dict | None = None) -> dict:
        rollout_id = f"{language_id}@{version}"
        item = self.repo.rollouts.get(rollout_id, {}).get(agent_id)
        if item is None:
            raise LanguageServiceError("Agent is not part of this rollout.")
        if installed is not True:
            item.update(state="failed", updated_at=_now())
        else:
            item.update(state="installed", installed_version=version, updated_at=_now())
            self.repo.agents[agent_id].installed[language_id] = version
            if competency_passed is True:
                item.update(state="ready", competency_passed=True)
            elif competency_passed is False:
                item.update(state="failed", competency_passed=False)
            else:
                item.update(competency_passed=None)
        self._audit("agent_language_acknowledged", agent_id, rollout_id,
                    state=item["state"], test_evidence=test_evidence or {})
        return self.rollout_status(language_id, version)

    def agent_status(self, agent_id: str) -> dict:
        agent = self.repo.agents.get(agent_id)
        if agent is None:
            raise LanguageServiceError("Unknown agent.")
        return {"agent_id": agent_id, "role": agent.role,
                "required_capabilities": list(agent.required_capabilities),
                "installed_languages": dict(agent.installed)}

    def get_package(self, language_id: str, version: str = "1.0.0") -> dict:
        """Return a read-only copy of a language package for agent reference."""
        pkg = self.repo.packages.get((language_id, version))
        if pkg is None:
            raise LanguageServiceError("Unknown language package.")
        return json.loads(json.dumps({
            "language_id": pkg.language_id,
            "version": pkg.version,
            "kind": pkg.kind,
            "display_name": pkg.display_name,
            "specification": pkg.specification,
            "examples": pkg.examples,
            "conformance_tests": pkg.conformance_tests,
            "provenance": pkg.provenance,
            "rights_status": pkg.rights_status,
            "compatibility": pkg.compatibility,
            "state": pkg.state,
            "content_hash": pkg.content_hash,
        }, ensure_ascii=False))

    def agent_language_context(self, agent_id: str, language_id: str = "en-us",
                               version: str = "1.0.0") -> dict:
        """Give a registered Clone agent read access without implying package rollout."""
        agent_id = _safe_id(agent_id, "agent_id")
        agent = self.repo.agents.get(agent_id)
        if agent is None:
            raise LanguageServiceError("Agent is not registered in the Clone language registry.")
        package = self.get_package(language_id, version)
        return {
            "agent_id": agent_id,
            "role": agent.role,
            "language_package": package,
            "read_access": True,
            "delivery_state": "shared_registry_reference_not_installed",
            "agent_installation_verified": False,
            "matrix_persistence_verified": False,
        }

    def package_status(self, language_id: str, version: str) -> dict:
        pkg = self.repo.packages.get((language_id, version))
        if pkg is None:
            raise LanguageServiceError("Unknown language package.")
        return {"language_id": pkg.language_id, "version": pkg.version, "kind": pkg.kind,
                "display_name": pkg.display_name, "state": pkg.state,
                "content_hash": pkg.content_hash, "approved_by": pkg.approved_by}

    def rollout_status(self, language_id: str, version: str) -> dict:
        rollout = self.repo.rollouts.get(f"{language_id}@{version}", {})
        entries = {k: dict(v) for k, v in rollout.items()}
        total = len(entries)
        ready = sum(v["state"] == "ready" for v in entries.values())
        return {"language_id": language_id, "version": version, "total_agents": total,
                "ready_agents": ready, "all_ready": total > 0 and ready == total,
                "agents": entries}

    def rollback(self, language_id: str, version: str, *, agent_id: str,
                 known_good_version: str, actor: str = "administrator") -> dict:
        old = self.repo.packages.get((language_id, known_good_version))
        current = self.repo.packages.get((language_id, version))
        if old is None or current is None or old.state not in {"released", "deprecated"}:
            raise LanguageServiceError("Rollback target must be a known-good released version.")
        if agent_id not in self.repo.agents:
            raise LanguageServiceError("Unknown agent.")
        self.repo.agents[agent_id].installed[language_id] = known_good_version
        rollout = self.repo.rollouts.setdefault(f"{language_id}@{version}", {})
        rollout[agent_id] = {"state": "ready", "installed_version": known_good_version,
                             "competency_passed": True, "updated_at": _now()}
        self._audit("agent_language_rollback", actor, f"{language_id}@{version}",
                    agent_id=agent_id, restored=known_good_version)
        return self.agent_status(agent_id)


def register_builtin_language_catalog(service: LanguageService, catalog_path: str | None = None) -> dict:
    """Load reviewed, repository-owned draft language packages into a supplied repository.

    This is intentionally opt-in and in-memory unless the caller supplies a durable
    repository adapter. It never releases packages or starts agent rollouts.
    """
    path = Path(catalog_path) if catalog_path else Path(__file__).resolve().parent / "data" / "clone_language_catalog_v1.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LanguageServiceError("Built-in language catalog could not be read.") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != "1.0":
        raise LanguageServiceError("Unsupported built-in language catalog schema.")
    packages = payload.get("packages")
    if not isinstance(packages, list) or not 1 <= len(packages) <= 40:
        raise LanguageServiceError("Built-in catalog must contain 1 to 40 packages.")
    created, existing = [], []
    for item in packages:
        if not isinstance(item, dict):
            raise LanguageServiceError("Every built-in language package must be an object.")
        language_id, version = item.get("language_id"), item.get("version")
        if (language_id, version) in service.repo.packages:
            existing.append(f"{language_id}@{version}")
            continue
        status = service.create_package(
            language_id=language_id,
            version=version,
            kind=item.get("kind"),
            display_name=item.get("display_name"),
            specification=item.get("specification"),
            examples=item.get("examples"),
            conformance_tests=item.get("conformance_tests"),
            provenance=item.get("provenance"),
            rights_status=item.get("rights_status", "internal"),
            compatibility=item.get("compatibility", {}),
            actor="greenco-curated-language-library",
        )
        created.append(f"{status['language_id']}@{status['version']}")
    return {
        "catalog_version": payload.get("catalog_version", "unspecified"),
        "packages_seen": len(packages),
        "packages_created": created,
        "packages_already_present": existing,
        "released": 0,
        "rollouts_started": 0,
        "storage_mode": "in_memory_unless_durable_repository_injected",
    }



_CLONE_LANGUAGE_SERVICE: LanguageService | None = None
_CLONE_LANGUAGE_CATALOG_STATUS: dict | None = None


def get_clone_language_service(*, reset: bool = False) -> LanguageService:
    """Load the repository-owned language catalog and all Clone agents in memory.

    This is a local shared registry only. It does not release packages, start
    rollouts, write to PostgreSQL, or claim Matrix persistence.
    """
    global _CLONE_LANGUAGE_SERVICE, _CLONE_LANGUAGE_CATALOG_STATUS
    if reset or _CLONE_LANGUAGE_SERVICE is None:
        repository = InMemoryLanguageRepository()
        service = LanguageService(repository)
        catalog_status = register_builtin_language_catalog(service)
        from greenco_agent_communication import (
            CLONE_AGENT_IDS, CLONE_SYSTEM_COMPONENT_IDS, CAPABILITIES,
        )
        for agent_id in sorted(CLONE_AGENT_IDS | CLONE_SYSTEM_COMPONENT_IDS):
            service.register_agent(
                agent_id,
                role=agent_id,
                required_capabilities=sorted(CAPABILITIES),
            )
        _CLONE_LANGUAGE_SERVICE = service
        _CLONE_LANGUAGE_CATALOG_STATUS = catalog_status
    return _CLONE_LANGUAGE_SERVICE


def clone_language_catalog_status() -> dict:
    """Return truthful in-memory language and agent readiness counts."""
    from greenco_agent_communication import CLONE_AGENT_IDS, CLONE_SYSTEM_COMPONENT_IDS
    service = get_clone_language_service()
    packages = list(service.repo.packages.values())
    human_count = sum(package.kind == "human" for package in packages)
    technical_count = sum(package.kind != "human" for package in packages)
    released_count = sum(package.state == "released" for package in packages)
    rollout_count = len(service.repo.rollouts)
    return {
        **(_CLONE_LANGUAGE_CATALOG_STATUS or {}),
        "packages_loaded_in_memory": len(packages),
        "human_language_profiles": human_count,
        "technical_language_profiles": technical_count,
        "clone_agents_registered": len(service.repo.agents),
        "specialist_agents_registered": len(CLONE_AGENT_IDS),
        "system_components_registered": len(CLONE_SYSTEM_COMPONENT_IDS),
        "released_packages": released_count,
        "rollouts_started": rollout_count,
        "storage_mode": "in_memory",
        "matrix_persistence_verified": False,
    }


def get_agent_language_context(agent_id: str, language_id: str = "en-us",
                               version: str = "1.0.0") -> dict:
    """Shared language reference entry point for any allow-listed Clone agent."""
    return get_clone_language_service().agent_language_context(agent_id, language_id, version)



def read_english_volume_section(section_title: str | None = None, *, max_chars: int = 4000) -> dict:
    """Read one bounded English-volume section without requiring Matrix connectivity."""
    if isinstance(max_chars, bool) or not isinstance(max_chars, int) or not 500 <= max_chars <= 8000:
        raise LanguageServiceError("max_chars must be an integer from 500 to 8,000.")
    path = Path(__file__).resolve().parent / "knowledge" / "languages" / "english-language-volume-1.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise LanguageServiceError("English Language Volume 1 source is unavailable.") from exc
    selected_heading = None
    selected_lines = lines
    if section_title:
        wanted = _required(section_title, "section_title", 160).lstrip("#").strip().casefold()
        heading_index = None
        heading_level = None
        for index, line in enumerate(lines):
            match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
            if match and match.group(2).casefold() == wanted:
                heading_index = index
                heading_level = len(match.group(1))
                selected_heading = match.group(2)
                break
        if heading_index is None:
            raise LanguageServiceError("Requested English-volume section was not found.")
        end_index = len(lines)
        for index in range(heading_index + 1, len(lines)):
            match = re.match(r"^(#{1,6})\s+(.+?)\s*$", lines[index])
            if match and len(match.group(1)) <= heading_level:
                end_index = index
                break
        selected_lines = lines[heading_index:end_index]
    content = "\n".join(selected_lines).strip()
    truncated = len(content) > max_chars
    if truncated:
        content = content[:max_chars].rsplit("\n", 1)[0]
    return {
        "source": "knowledge/languages/english-language-volume-1.md",
        "section": selected_heading or "document_excerpt",
        "content": content,
        "truncated": truncated,
        "read_only": True,
        "matrix_indexed": None,
        "indexing_status": "not_verified_database_isolation_gate_closed",
    }
