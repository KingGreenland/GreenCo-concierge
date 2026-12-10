"""Versioned Clone language registry and rollout coordinator.

The in-memory repository is for deterministic tests and local prototyping only.
MatrixLanguageRepository uses pre-provisioned tables and separate reader/writer
credentials. No network delivery is claimed until an authenticated delivery adapter
is installed; package profiles do not imply model training or a translation engine.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import re
import uuid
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


class AgentDeliveryAdapter(Protocol):
    """Authenticated transport contract; implementations must verify signed receipts."""
    def deliver(self, agent_id: str, package: dict) -> dict: ...
    def verify_receipt(self, receipt: dict, *, agent_id: str,
                       language_id: str, version: str) -> bool: ...


class InMemoryLanguageRepository:
    """Test/local repository. Replace with a transactional PostgreSQL adapter in production."""
    def __init__(self):
        self.packages = {}
        self.agents = {}
        self.rollouts = {}
        self.audit = []


class MatrixLanguageRepository:
    """Durable Clone-only repository backed by pre-provisioned Matrix tables.

    Runtime DDL is never performed. Construction verifies the dedicated reader and
    table presence; mutations require the separate narrow writer credential.
    """
    clone_only = True

    def __init__(self, *, auto_persist: bool = True):
        self.packages = {}
        self.agents = {}
        self.rollouts = {}
        self.audit = []
        self.auto_persist = auto_persist
        self._persisted_audit_count = 0
        self._verify_schema()
        self.reload()

    @staticmethod
    def _payload(value: Any) -> dict:
        if isinstance(value, str):
            value = json.loads(value)
        if not isinstance(value, dict):
            raise LanguageServiceError("Matrix language record payload is malformed.")
        return value

    @staticmethod
    def _digest(value: dict) -> str:
        return hashlib.sha256(json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")).hexdigest()

    def _verify_schema(self) -> None:
        import database
        import greenco_knowledge_matrix as matrix
        matrix.require_matrix_reader()
        matrix.ensure_schema()
        with database.matrix_reader_connection() as conn:
            row = conn.execute(
                "SELECT to_regclass('public.knowledge_language_registry') AS registry, "
                "to_regclass('public.knowledge_language_audit') AS audit"
            ).fetchone()
        if not row or not row.get("registry") or not row.get("audit"):
            raise LanguageServiceError(
                "Durable language registry migration is not installed; runtime DDL is disabled."
            )

    def reload(self) -> None:
        import database
        import greenco_knowledge_matrix as matrix
        matrix.require_matrix_reader()
        packages, agents, rollouts, audit = {}, {}, {}, []
        with database.matrix_reader_connection() as conn:
            rows = conn.execute(
                "SELECT record_type,record_key,payload,content_hash "
                "FROM knowledge_language_registry ORDER BY record_type,record_key"
            ).fetchall()
            audit_rows = conn.execute(
                "SELECT occurred_at,actor,action,record_ref,details "
                "FROM knowledge_language_audit ORDER BY occurred_at,audit_id"
            ).fetchall()
        from greenco_agent_communication import CLONE_AGENT_IDS
        for row in rows:
            payload = self._payload(row["payload"])
            kind, key = row["record_type"], row["record_key"]
            if kind == "package":
                pkg = LanguagePackage(**payload)
                if key != f"{pkg.language_id}@{pkg.version}":
                    raise LanguageServiceError("Matrix language package key does not match its payload.")
                if pkg.content_hash != row.get("content_hash"):
                    raise LanguageServiceError("Matrix language package content hash does not match its payload.")
                packages[(pkg.language_id, pkg.version)] = pkg
            elif kind == "agent":
                agent = Agent(**payload)
                if agent.agent_id not in CLONE_AGENT_IDS or key != agent.agent_id:
                    raise LanguageServiceError("Matrix language registry contains an out-of-scope agent.")
                if self._digest(payload) != row.get("content_hash"):
                    raise LanguageServiceError("Matrix language agent profile hash does not match its payload.")
                agents[agent.agent_id] = agent
            elif kind == "rollout":
                if not isinstance(payload, dict) or any(x not in CLONE_AGENT_IDS for x in payload):
                    raise LanguageServiceError("Matrix language rollout contains an out-of-scope agent.")
                if self._digest(payload) != row.get("content_hash"):
                    raise LanguageServiceError("Matrix language rollout hash does not match its payload.")
                rollouts[key] = payload
            else:
                raise LanguageServiceError("Unknown Matrix language record type.")
        for row in audit_rows:
            details = row["details"]
            if isinstance(details, str):
                details = json.loads(details)
            occurred = row["occurred_at"]
            audit.append({
                "at": occurred.isoformat() if hasattr(occurred, "isoformat") else str(occurred),
                "action": row["action"], "actor": row["actor"],
                "ref": row["record_ref"], "details": details or {},
            })
        self.packages, self.agents, self.rollouts, self.audit = packages, agents, rollouts, audit
        self._persisted_audit_count = len(audit)

    def persist(self) -> None:
        import database
        import greenco_knowledge_matrix as matrix
        matrix.require_matrix_writer()
        matrix.ensure_schema()
        self._verify_schema()
        records = []
        for (language_id, version), pkg in self.packages.items():
            payload = asdict(pkg)
            records.append(("package", f"{language_id}@{version}", payload, pkg.content_hash))
        for agent_id, agent in self.agents.items():
            payload = asdict(agent)
            records.append(("agent", agent_id, payload, self._digest(payload)))
        for rollout_id, rollout in self.rollouts.items():
            payload = rollout
            records.append(("rollout", rollout_id, payload, self._digest(payload)))
        with database.matrix_writer_connection() as conn:
            for record_type, record_key, payload, content_hash in records:
                encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False)
                if record_type == "package":
                    cursor = conn.execute(
                        """INSERT INTO knowledge_language_registry
                             (record_type,record_key,payload,content_hash)
                           VALUES (%s,%s,%s::jsonb,%s)
                           ON CONFLICT (record_type,record_key) DO UPDATE
                           SET payload=EXCLUDED.payload,updated_at=NOW()
                           WHERE knowledge_language_registry.content_hash=EXCLUDED.content_hash
                           RETURNING record_key""",
                        (record_type, record_key, encoded, content_hash),
                    )
                    if not cursor.fetchone():
                        raise LanguageServiceError(
                            "Immutable language package version conflicts with an existing content hash."
                        )
                else:
                    conn.execute(
                        """INSERT INTO knowledge_language_registry
                             (record_type,record_key,payload,content_hash)
                           VALUES (%s,%s,%s::jsonb,%s)
                           ON CONFLICT (record_type,record_key) DO UPDATE
                           SET payload=EXCLUDED.payload,content_hash=EXCLUDED.content_hash,updated_at=NOW()""",
                        (record_type, record_key, encoded, content_hash),
                    )
            for event in self.audit[self._persisted_audit_count:]:
                conn.execute(
                    """INSERT INTO knowledge_language_audit
                         (audit_id,actor,action,record_ref,details)
                       VALUES (%s::uuid,%s,%s,%s,%s::jsonb)""",
                    (str(uuid.uuid4()), event["actor"], event["action"], event["ref"],
                     json.dumps(event["details"], sort_keys=True, ensure_ascii=False)),
                )
        self._persisted_audit_count = len(self.audit)


class LanguageService:
    def __init__(self, repository: LanguageRepository, *,
                 delivery_adapter: AgentDeliveryAdapter | None = None):
        self.repo = repository
        self.delivery_adapter = delivery_adapter

    def _audit(self, action: str, actor: str, ref: str, **details):
        self.repo.audit.append({"at": _now(), "action": action, "actor": actor,
                                "ref": ref, "details": details})
        persist = getattr(self.repo, "persist", None)
        if callable(persist) and getattr(self.repo, "auto_persist", True):
            try:
                persist()
            except Exception as exc:
                reload_repo = getattr(self.repo, "reload", None)
                if callable(reload_repo):
                    try:
                        reload_repo()
                    except Exception:
                        self.repo.packages.clear()
                        self.repo.agents.clear()
                        self.repo.rollouts.clear()
                        self.repo.audit.clear()
                raise LanguageServiceError(
                    "Language registry change was not committed to Matrix."
                ) from exc

    def register_agent(self, agent_id: str, *, role: str,
                       required_capabilities: list[str] | None = None,
                       actor: str = "administrator") -> dict:
        agent_id = _safe_id(agent_id, "agent_id")
        if getattr(self.repo, "clone_only", False):
            from greenco_agent_communication import CLONE_AGENT_IDS
            if agent_id not in CLONE_AGENT_IDS:
                raise LanguageServiceError("Only the eleven Clone-owned agents can be registered.")
        role = _required(role, "role", 120)
        caps = required_capabilities or []
        if not isinstance(caps, list) or any(not isinstance(x, str) or not x.strip() for x in caps):
            raise LanguageServiceError("required_capabilities must be a list of non-empty strings.")
        self.repo.agents[agent_id] = Agent(agent_id, role, sorted(set(caps)))
        self._audit("agent_registered", actor, agent_id, role=role)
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
            item = rollout.setdefault(agent_id, {
                "state": "registered",
                "delivery_status": "not_dispatched",
                "installed_version": None,
                "competency_passed": None,
                "updated_at": _now(),
            })
            if self.delivery_adapter is not None and item.get("delivery_status") != "delivered":
                try:
                    receipt = self.delivery_adapter.deliver(agent_id, asdict(pkg))
                    verified = (
                        isinstance(receipt, dict)
                        and isinstance(receipt.get("receipt_id"), str)
                        and bool(receipt.get("receipt_id").strip())
                        and self.delivery_adapter.verify_receipt(
                            receipt, agent_id=agent_id, language_id=language_id, version=version
                        ) is True
                    )
                except Exception:
                    receipt, verified = {}, False
                if verified:
                    item.update(
                        state="delivered", delivery_status="delivered",
                        delivery_receipt_id=_required(receipt.get("receipt_id"), "delivery receipt id", 160),
                        delivered_at=_now(), updated_at=_now(),
                    )
                else:
                    item.update(state="failed", delivery_status="rejected", updated_at=_now())
        self._audit(
            "rollout_dispatched" if self.delivery_adapter is not None else "rollout_prepared",
            actor, rollout_id, targets=targets,
            delivery_status="verified" if self.delivery_adapter is not None else "not_dispatched",
        )
        return self.rollout_status(language_id, version)

    def acknowledge(self, language_id: str, version: str, agent_id: str, *,
                    installed: bool, competency_passed: bool | None = None,
                    test_evidence: dict | None = None) -> dict:
        rollout_id = f"{language_id}@{version}"
        item = self.repo.rollouts.get(rollout_id, {}).get(agent_id)
        if item is None:
            raise LanguageServiceError("Agent is not part of this rollout.")
        if item.get("delivery_status") != "delivered":
            raise LanguageServiceError(
                "Agent acknowledgement requires an authenticated delivery receipt."
            )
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
        pending_delivery = sum(v.get("delivery_status") != "delivered" for v in entries.values())
        return {"language_id": language_id, "version": version, "total_agents": total,
                "ready_agents": ready, "pending_delivery_agents": pending_delivery,
                "all_ready": total > 0 and ready == total,
                "delivery_adapter_configured": self.delivery_adapter is not None, "agents": entries}

    def rollback(self, language_id: str, version: str, *, agent_id: str,
                 known_good_version: str, actor: str = "administrator") -> dict:
        old = self.repo.packages.get((language_id, known_good_version))
        current = self.repo.packages.get((language_id, version))
        if old is None or current is None or old.state not in {"released", "deprecated"}:
            raise LanguageServiceError("Rollback target must be a known-good released version.")
        if agent_id not in self.repo.agents:
            raise LanguageServiceError("Unknown agent.")
        if self.delivery_adapter is None:
            raise LanguageServiceError("Rollback requires an authenticated agent-delivery adapter.")
        try:
            receipt = self.delivery_adapter.deliver(agent_id, asdict(old))
            verified = (
                isinstance(receipt, dict)
                and isinstance(receipt.get("receipt_id"), str)
                and bool(receipt.get("receipt_id").strip())
                and self.delivery_adapter.verify_receipt(
                    receipt, agent_id=agent_id, language_id=language_id,
                    version=known_good_version,
                ) is True
            )
        except Exception:
            receipt, verified = {}, False
        if not verified:
            raise LanguageServiceError("Rollback delivery receipt could not be authenticated.")
        self.repo.agents[agent_id].installed[language_id] = known_good_version
        rollout = self.repo.rollouts.setdefault(f"{language_id}@{version}", {})
        rollout[agent_id] = {
            "state": "ready", "delivery_status": "delivered",
            "delivery_receipt_id": receipt["receipt_id"],
            "installed_version": known_good_version,
            "competency_passed": True, "updated_at": _now(),
        }
        self._audit("agent_language_rollback", actor, f"{language_id}@{version}",
                    agent_id=agent_id, restored=known_good_version,
                    delivery_receipt_id=receipt["receipt_id"])
        return self.agent_status(agent_id)


def create_matrix_language_service(*, delivery_adapter: AgentDeliveryAdapter | None = None):
    """Create a durable service; fails closed if dedicated Matrix access is unavailable."""
    return LanguageService(MatrixLanguageRepository(), delivery_adapter=delivery_adapter)


def register_clone_agent_roster(service: LanguageService, *,
                              actor: str = "greenco-curated-language-library") -> dict:
    """Register all eleven Clone agents for language-package delivery tracking."""
    from greenco_agent_communication import CLONE_AGENT_IDS
    from greenco_ai_registry import CORE_AI_COMPONENTS

    roles = {}
    for component in CORE_AI_COMPONENTS:
        if not isinstance(component, dict):
            continue
        agent_id = component.get("ai_id")
        if agent_id in CLONE_AGENT_IDS:
            roles[agent_id] = component.get("role") or component.get("name") or agent_id

    repository = service.repo
    previous_auto_persist = getattr(repository, "auto_persist", None)
    if previous_auto_persist is not None:
        repository.auto_persist = False
    registered = []
    try:
        for agent_id in sorted(CLONE_AGENT_IDS):
            if agent_id in repository.agents:
                continue
            service.register_agent(
                agent_id,
                role=roles.get(agent_id, agent_id),
                required_capabilities=[
                    "human_readable_output", "plain_language", "technical_writing",
                ],
                actor=actor,
            )
            registered.append(agent_id)
        if previous_auto_persist:
            repository.persist()
    except Exception:
        if previous_auto_persist is not None:
            try:
                repository.reload()
            except Exception:
                repository.packages.clear()
                repository.agents.clear()
                repository.rollouts.clear()
                repository.audit.clear()
        raise
    finally:
        if previous_auto_persist is not None:
            repository.auto_persist = previous_auto_persist
    return {
        "registered_count": len(registered),
        "registered_agent_ids": registered,
        "clone_agent_count": len(CLONE_AGENT_IDS),
        "delivery_started": False,
    }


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
    repository = service.repo
    previous_auto_persist = getattr(repository, "auto_persist", None)
    if previous_auto_persist is not None:
        repository.auto_persist = False
    try:
        for item in packages:
            if not isinstance(item, dict):
                raise LanguageServiceError("Every built-in language package must be an object.")
            language_id, version = item.get("language_id"), item.get("version")
            if (language_id, version) in repository.packages:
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
        if previous_auto_persist:
            repository.persist()
    except Exception:
        if previous_auto_persist is not None:
            try:
                repository.reload()
            except Exception:
                repository.packages.clear()
                repository.agents.clear()
                repository.rollouts.clear()
                repository.audit.clear()
        raise
    finally:
        if previous_auto_persist is not None:
            repository.auto_persist = previous_auto_persist
    return {
        "catalog_version": payload.get("catalog_version", "unspecified"),
        "packages_seen": len(packages),
        "packages_created": created,
        "packages_already_present": existing,
        "released": 0,
        "rollouts_started": 0,
        "storage_mode": (
            "matrix_durable" if isinstance(repository, MatrixLanguageRepository)
            else "durable_repository" if callable(getattr(repository, "persist", None))
            else "in_memory"
        ),
        "delivery_adapter_configured": service.delivery_adapter is not None,
    }
