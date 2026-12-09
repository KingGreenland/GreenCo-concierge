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
import unicodedata
from typing import Any, Protocol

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



def identify_language(text: str) -> dict:
    """Provide conservative script/stop-word language identification without a provider."""
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        raise LanguageServiceError("text must contain 1 to 20000 characters.")
    sample = text.casefold()
    script_counts = {
        "Latin": sum(1 for ch in sample if "LATIN" in unicodedata.name(ch, "")),
        "Cyrillic": sum(1 for ch in sample if "CYRILLIC" in __import__("unicodedata").name(ch, "")),
        "Arabic": sum(1 for ch in sample if "ARABIC" in __import__("unicodedata").name(ch, "")),
        "Han": sum(1 for ch in sample if "CJK UNIFIED IDEOGRAPH" in __import__("unicodedata").name(ch, "")),
        "Hiragana": sum(1 for ch in sample if "HIRAGANA" in __import__("unicodedata").name(ch, "")),
        "Katakana": sum(1 for ch in sample if "KATAKANA" in __import__("unicodedata").name(ch, "")),
        "Hangul": sum(1 for ch in sample if "HANGUL" in __import__("unicodedata").name(ch, "")),
        "Greek": sum(1 for ch in sample if "GREEK" in __import__("unicodedata").name(ch, "")),
        "Hebrew": sum(1 for ch in sample if "HEBREW" in __import__("unicodedata").name(ch, "")),
        "Thai": sum(1 for ch in sample if "THAI" in __import__("unicodedata").name(ch, "")),
        "Devanagari": sum(1 for ch in sample if "DEVANAGARI" in __import__("unicodedata").name(ch, "")),
    }
    letter_count = sum(script_counts.values())
    if not letter_count:
        return {"language_code": "und", "script": "Unknown", "confidence": 0.0,
                "status": "undetermined", "method": "local_heuristic",
                "limitations": "No recognizable letters were found."}
    script, count = max(script_counts.items(), key=lambda item: item[1])
    ratio = count / letter_count
    if ratio < 0.45:
        return {"language_code": "und", "script": script, "confidence": round(ratio, 3),
                "status": "mixed_or_undetermined", "method": "local_heuristic",
                "limitations": "Multiple scripts or too little text; confirm with the user."}
    if script == "Hiragana" or script == "Katakana" or (script == "Han" and (script_counts["Hiragana"] + script_counts["Katakana"])):
        code, confidence = "ja", min(0.99, ratio)
    elif script == "Han":
        code, confidence = "zh", min(0.85, ratio * 0.85)
    elif script == "Hangul":
        code, confidence = "ko", min(0.99, ratio)
    elif script == "Greek":
        code, confidence = "el", min(0.99, ratio)
    elif script == "Hebrew":
        code, confidence = "he", min(0.99, ratio)
    elif script == "Thai":
        code, confidence = "th", min(0.99, ratio)
    elif script == "Devanagari":
        code, confidence = "und-Deva", min(0.75, ratio * 0.75)
    elif script == "Arabic":
        code = "fa" if any(ch in sample for ch in "پچژگ") else ("ur" if any(ch in sample for ch in "ٹڈڑںھ") else "ar")
        confidence = min(0.85, ratio * 0.85)
    elif script == "Cyrillic":
        code = "uk" if any(ch in sample for ch in "іїєґ") else ("ru" if any(ch in sample for ch in "ыэъё") else "und-Cyrl")
        confidence = min(0.85, ratio * 0.85)
    else:
        words = set(re.findall(r"[a-zà-ÿ]+", sample))
        indicators = {
            "en": {"the", "and", "is", "are", "you", "that", "with", "for", "this", "from"},
            "es": {"el", "la", "los", "las", "y", "que", "de", "en", "para", "con"},
            "fr": {"le", "la", "les", "et", "est", "des", "une", "pour", "avec", "dans"},
            "de": {"der", "die", "das", "und", "ist", "ein", "eine", "mit", "für", "nicht"},
            "pt": {"o", "a", "os", "as", "e", "que", "de", "para", "com", "uma"},
            "it": {"il", "lo", "la", "gli", "e", "che", "di", "per", "con", "una"},
            "nl": {"de", "het", "een", "en", "van", "voor", "met", "is", "niet", "dat"},
        }
        scores = {code: len(words & terms) for code, terms in indicators.items()}
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        best, score = ranked[0]
        second = ranked[1][1]
        if score >= 2 and score > second:
            code, confidence = best, min(0.95, 0.45 + 0.08 * score + 0.04 * (score - second))
        else:
            code, confidence = "und-Latn", min(0.6, ratio * 0.6)
    return {"language_code": code, "script": script, "confidence": round(confidence, 3),
            "status": "detected" if not code.startswith("und") else "undetermined",
            "method": "local_heuristic",
            "limitations": "Short text, names, mixed language, dialect, and closely related languages can reduce accuracy; confirm important decisions."}


def build_translation_request(text: str, target_language: str, *,
                              source_language: str | None = None,
                              style: str = "neutral") -> dict:
    """Build a bounded translation contract; this does not call a provider."""
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        raise LanguageServiceError("text must contain 1 to 20000 characters.")
    target = _required(target_language, "target_language", 40)
    if not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})?", target):
        raise LanguageServiceError("target_language must be a language code such as en or es-MX.")
    if source_language is not None:
        source_language = _required(source_language, "source_language", 40)
        if not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})?", source_language):
            raise LanguageServiceError("source_language must be a language code such as en or es-MX.")
    if not isinstance(style, str) or style not in {"neutral", "formal", "conversational", "technical"}:
        raise LanguageServiceError("style must be neutral, formal, conversational, or technical.")
    return {
        "operation": "translate", "source_language": source_language,
        "target_language": target, "style": style, "text": text.strip(),
        "preserve": ["names", "numbers", "dates", "units", "identifiers", "code", "negation", "qualifications"],
        "uncertainty_policy": "flag ambiguous idioms, names, and technical terms; never invent an equivalent",
        "authority": "reference_only", "provider_call_performed": False,
        "execution_enabled": False,
    }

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
