"""GreenCo-owned, dependency-free conversational intelligence prototype.

This is an original, inspectable baseline built with Python's standard library.
It is NOT a general-purpose language model. It uses a trainable multinomial
Naive Bayes intent classifier, bounded conversation context, and authored response
policies. It never executes tools or grants permissions.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import math
import os
import re
import json
from pathlib import Path
from typing import Iterable

VERSION = "greenco-conversation-ai/0.2.0"

from greenco_ai_self_reporting import track_activity

def self_report():
    """Report this component's own declared implementation and runtime state."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-conversation-ai",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_conversation_ai.py",
        current_activity="Loaded in the parent Concierge process; waiting for an invocation. This is not an independent worker.",
        evolution_notes="Local Naive Bayes intent classifier and authored response policies; not a general-purpose language model.",
        evidence="Module import and self-report hook in feature branch feature/concierge-evolution-coordinator",
        registration={
            "ai_id": "greenco-conversation-ai",
            "name": "GreenCo Conversation AI",
            "role": "GreenCo-owned conversational intent and response engine",
            "working_as": "Interprets user messages, identifies intent, maintains bounded conversation context, and generates responses using GreenCo-owned logic.",
            "domain": "general",
            "version": "greenco-conversation-ai/0.2.0",
            "module_ref": "greenco_conversation_ai.py",
            "capabilities": ["intent_classification","session_context","local_responses"],
        },
    )
MAX_MESSAGE_CHARS = 1200
MAX_CONTEXT_TURNS = 8
MAX_TURN_CHARS = 500
MIN_CONFIDENCE = 0.34

# Seed examples are project-owned training material. Add examples only after review.
SEED_EXAMPLES = [
    ("greeting", "hello"), ("greeting", "hi there"), ("greeting", "good morning"),
    ("greeting", "are you there"), ("greeting", "hey concierge"),
    ("capabilities", "what can you do"), ("capabilities", "show me your capabilities"),
    ("capabilities", "what are you able to help with"), ("capabilities", "how do I use you"),
    ("capabilities", "what functions are available"),
    ("identity", "who are you"), ("identity", "are you the greenco assistant"),
    ("identity", "what system am I talking to"), ("identity", "tell me about yourself"),
    ("status", "report your current status"), ("status", "are you operational"),
    ("status", "which capabilities are working"), ("status", "what is unavailable"),
    ("status", "give me a system status report"),
    ("program", "help me create a program"), ("program", "I want to build an application"),
    ("program", "write software for this idea"), ("program", "make me a new tool"),
    ("program", "I need help coding a website"),
    ("explain", "explain how this works"), ("explain", "teach me the process"),
    ("explain", "can you explain that simply"), ("explain", "why did that happen"),
    ("continue", "continue"), ("continue", "keep going with the previous task"),
    ("continue", "go ahead with that"), ("continue", "do the next step"),
    ("continue", "carry on from where we stopped"),
    ("thanks", "thank you"), ("thanks", "thanks for the help"),
    ("thanks", "I appreciate it"), ("thanks", "that helped"),
    ("goodbye", "goodbye"), ("goodbye", "talk to you later"),
    ("goodbye", "I am done for now"),
    ("help", "I am stuck"), ("help", "I need help"), ("help", "I do not understand"),
    ("help", "something is not working"), ("help", "can you assist me"),
]

TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)?")
STOP_WORDS = {"a", "an", "the", "is", "am", "are", "i", "me", "my", "you",
              "your", "to", "for", "of", "in", "on", "it", "this", "that",
              "with", "do", "can", "please", "and", "or", "be", "we", "our"}

def tokenize(text: str) -> list[str]:
    if not isinstance(text, str):
        return []
    return [t for t in TOKEN_RE.findall(text.casefold()) if t not in STOP_WORDS]

@dataclass(frozen=True)
class Classification:
    intent: str
    confidence: float
    scores: dict[str, float]

class NaiveBayesIntentModel:
    """Small multinomial Naive Bayes classifier with Laplace smoothing."""
    def __init__(self) -> None:
        self.class_docs: Counter[str] = Counter()
        self.word_counts: dict[str, Counter[str]] = defaultdict(Counter)
        self.total_words: Counter[str] = Counter()
        self.vocabulary: set[str] = set()
        self.trained_examples = 0

    def fit(self, examples: Iterable[tuple[str, str]]) -> "NaiveBayesIntentModel":
        for label, text in examples:
            tokens = tokenize(text)
            if not label or not tokens:
                continue
            self.class_docs[label] += 1
            self.word_counts[label].update(tokens)
            self.total_words[label] += len(tokens)
            self.vocabulary.update(tokens)
            self.trained_examples += 1
        return self

    def classify(self, text: str) -> Classification:
        tokens = tokenize(text)
        labels = sorted(self.class_docs)
        if not tokens or not labels:
            return Classification("unknown", 0.0, {})
        # Naive Bayes can be falsely confident when nearly every input token is
        # unseen. Discount confidence by the fraction grounded in its vocabulary.
        known_coverage = sum(1 for token in tokens if token in self.vocabulary) / len(tokens)
        vocab_size = max(1, len(self.vocabulary))
        total_docs = sum(self.class_docs.values())
        log_scores = {}
        for label in labels:
            score = math.log(self.class_docs[label] / total_docs)
            denominator = self.total_words[label] + vocab_size
            for token in tokens:
                score += math.log((self.word_counts[label][token] + 1) / denominator)
            log_scores[label] = score
        peak = max(log_scores.values())
        weights = {k: math.exp(v - peak) for k, v in log_scores.items()}
        total = sum(weights.values()) or 1.0
        probabilities = {k: v / total for k, v in weights.items()}
        winner = max(probabilities, key=probabilities.get)
        calibrated_confidence = probabilities[winner] * known_coverage
        return Classification(winner, calibrated_confidence, probabilities)

def load_project_corpus() -> list[tuple[str, str]]:
    """Load only the checked-in, project-owned seed corpus; ignore malformed rows."""
    path = Path(__file__).parent / "data" / "greenco_conversation_seed_v1.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = payload.get("examples", [])
    except (OSError, ValueError, AttributeError):
        rows = []
    clean = []
    for row in rows:
        if (isinstance(row, list) and len(row) == 2
                and isinstance(row[0], str) and row[0] in {"greeting","capabilities","identity","status","program","explain","continue","thanks","goodbye","help","navigation"}
                and isinstance(row[1], str) and row[1].strip()):
            clean.append((row[0], row[1].strip()[:500]))
    return clean

PROJECT_CORPUS_EXAMPLES = load_project_corpus()
BASE_TRAINING_EXAMPLES = list(SEED_EXAMPLES) + PROJECT_CORPUS_EXAMPLES
MODEL = NaiveBayesIntentModel().fit(BASE_TRAINING_EXAMPLES)

RESPONSES = {
    "greeting": "Hello. I’m GreenCo’s locally built concierge prototype. Tell me what you want to accomplish and I’ll help with the capabilities currently connected.",
    "capabilities": "I can recognize supported intents, use recent conversation context, understand common follow-ups and corrections, distinguish acknowledgements from authorization, route supported requests to GreenCo workspaces, and prepare structured plans through GreenCo's local reasoning modules. My context is limited to the recent session turns and is not permanent memory. I am not a general-purpose large language model; autonomous code execution and deployment are not enabled by this prototype.",
    "identity": "I’m GreenCo’s own conversation engine. I combine a trainable Naive Bayes intent classifier, bounded session-context handling, follow-up interpretation, and a deterministic symbolic reasoning core—not a general-purpose large language model.",
    "status": "The conversation engine is running as a local software component when this response is produced. That does not prove every connected module is operational. Ask me to test a specific capability, and I’ll report only the result returned by that module.",
    "program": "I can help turn the idea into a structured program plan. Describe what the program should do, who will use it, and the main inputs and outputs. Planning does not mean source code has been written or executed.",
    "explain": "I can explain the parts I know about and separate verified behavior from assumptions. What specific process or result should I explain?",
    "continue": "I can continue, but I need to identify the task from the recent conversation. What is the next outcome you want?",
    "thanks": "You’re welcome. What would you like to work on next?",
    "goodbye": "I’ll be here when you return. This prototype keeps conversation history in the browser, not as permanent server memory.",
    "help": "I can help. Tell me what you were trying to do, what happened, and what result you expected. Please do not send passwords, API keys, payment details, or private customer information.",
}

def _context(conversation) -> list[dict]:
    if not isinstance(conversation, list):
        return []
    clean = []
    for turn in conversation[-MAX_CONTEXT_TURNS:]:
        if not isinstance(turn, dict) or turn.get("role") not in {"user", "assistant"}:
            continue
        content = turn.get("content")
        if isinstance(content, str) and content.strip():
            clean.append({"role": turn["role"], "content": content.strip()[:MAX_TURN_CHARS]})
    return clean

def _high_precision_intent(message: str) -> str | None:
    """Catch common conversational phrases that tokenize too sparsely for NB."""
    text = message.casefold().strip()
    rules = (
        ("program", r"\b(help me (build|create) (an? )?(app|program|application)|build (an? )?(app|program|application)|create (an? )?(app|program|application)|write software)\b"),
        ("capabilities", r"\b(what can you do|what are you able to do|your capabilities|functions available|how do i use you)\b"),
        ("identity", r"\b(who are you|what system am i talking to|tell me about yourself)\b"),
        ("status", r"\b(status|are you operational|what is working|what is unavailable)\b"),
        ("greeting", r"^(hi|hello|hey|good morning|good afternoon|good evening)( there)?[!. ]*$"),
        ("thanks", r"\b(thank you|thanks|i appreciate it)\b"),
        ("goodbye", r"\b(goodbye|talk to you later|i am done for now)\b"),
        ("continue", r"^(continue|keep going|go ahead|carry on|do the next step)[!. ]*$"),
    )
    for intent, pattern in rules:
        if re.search(pattern, text):
            return intent
    return None

def _conversation_state(context: list[dict]) -> dict:
    """Summarize only recent, user/assistant-authored context; never infer permissions."""
    last_user = next((turn["content"] for turn in reversed(context)
                      if turn["role"] == "user"), "")
    last_assistant = next((turn["content"] for turn in reversed(context)
                           if turn["role"] == "assistant"), "")
    last_role = context[-1]["role"] if context else None
    return {
        "turns_available": len(context),
        "last_user_message": last_user[:500],
        "last_assistant_message": last_assistant[:500],
        "assistant_awaiting_reply": bool(
            last_role == "assistant" and "?" in last_assistant[-240:]
        ),
        "context_scope": "recent_session_turns_only",
        "persistent_memory": False,
    }


def _follow_up_type(message: str, state: dict) -> str | None:
    """Detect conversational acts without treating agreement as authorization."""
    text = message.casefold().strip()
    words = len(text.split())
    if words <= 5 and re.fullmatch(
        r"(yes|yeah|yep|sure|okay|ok|no|nope|not really|that's right|correct)[.! ]*",
        text
    ):
        return "confirmation" if text.rstrip(".! ") not in {"no", "nope", "not really"} else "rejection"
    if re.search(r"\b(actually|correction|i meant|what i meant|instead|rather)\b", text):
        return "correction"
    if re.search(r"\b(continue|keep going|carry on|resume|next step|pick up where)\b", text):
        return "continuation"
    if words <= 12 and re.search(r"\b(it|that|this|those|them|same|there|what about|how about)\b", text):
        return "context_reference"
    return None


def _respond_base(message: str, conversation=None, current_path: str = "/") -> dict:
    """Interpret a message and return a bounded conversational response."""
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE_CHARS:
        return {"status": "invalid", "message": "Please send a message of 1,200 characters or fewer.",
                "engine": VERSION, "actions": []}
    context = _context(conversation)
    state = _conversation_state(context)
    follow_up = _follow_up_type(message, state)
    rule_intent = _high_precision_intent(message)
    prediction = MODEL.classify(message)
    if rule_intent:
        prediction = Classification(rule_intent, 0.99, {rule_intent: 0.99})
    intent = prediction.intent

    # A bare yes/no acknowledges the previous assistant turn; it is never
    # interpreted as permission to spend, publish, deploy, or alter an account.
    if follow_up in {"confirmation", "rejection"} and state["assistant_awaiting_reply"]:
        answer = "yes" if follow_up == "confirmation" else "no"
        return {
            "status": "clarification",
            "message": (
                f"I understand that as a {answer} to my previous question. "
                "That acknowledgement does not authorize an external action. "
                "Please state the specific next step you want me to take."
            ),
            "question_count": 1,
            "actions": [],
            "engine": VERSION,
            "understanding": {"intent": "conversation_acknowledgement", "confidence": 0.99},
            "context_used": True,
            "conversation_state": state,
            "follow_up": follow_up,
            "training": {"method": "rules_plus_context", "seed_examples": MODEL.trained_examples,
                         "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
                         "external_model_calls": 0},
        }

    # "Continue" should resume the prior task in context, not repeat a generic
    # prompt or accidentally route the user back to a workspace landing page.
    if follow_up == "continuation" and state["last_user_message"]:
        import greenco_reasoning_core
        result = greenco_reasoning_core.analyze(state["last_user_message"], conversation=context)
        result["message"] = (
            "Continuing from your previous request: " + state["last_user_message"] +
            "\\n\\n" + result.get("message", "")
        )
        result["conversation_engine"] = VERSION
        result["understanding"] = {"intent": "contextual_continuation", "confidence": 0.99}
        result["context_used"] = True
        result["conversation_state"] = state
        result["follow_up"] = follow_up
        result["training"] = {"method": "rules_plus_contextual_planning",
                              "seed_examples": MODEL.trained_examples,
                              "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
                              "external_model_calls": 0}
        return result

    # A short continuation can inherit the last user topic, but never overrides a clear new intent.
    if intent in {"continue", "unknown"} and len(tokenize(message)) <= 4:
        previous = state["last_user_message"]
        if previous:
            prior = MODEL.classify(previous)
            if prior.confidence >= MIN_CONFIDENCE and prior.intent not in {"continue", "unknown"}:
                intent = prior.intent
                prediction = prior
    if prediction.confidence < MIN_CONFIDENCE:
        intent = "unknown"
    # A program-building request may also be a known workspace-navigation command.
    # Preserve the established route contract when the local resolver recognizes it.
    if intent == "program":
        import concierge_navigation
        routed = concierge_navigation.resolve_command(
            message, current_path=current_path, conversation=context, permitted_areas=[]
        )
        if routed.get("status") == "navigate":
            routed["engine"] = VERSION
            routed["understanding"] = {"intent": intent, "confidence": round(prediction.confidence, 4)}
            routed["training"] = {"method": "multinomial_naive_bayes",
                                  "seed_examples": MODEL.trained_examples,
                                  "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
                                  "external_model_calls": 0}
            return routed
    if intent in RESPONSES:
        return {
            "status": "answered" if intent not in {"program", "continue", "help", "explain"} else "clarification",
            "message": RESPONSES[intent],
            "question_count": 1 if intent in {"program", "continue", "help", "explain"} else 0,
            "actions": [],
            "engine": VERSION,
            "understanding": {"intent": intent, "confidence": round(prediction.confidence, 4)},
            "context_used": bool(context),
            "training": {"method": "multinomial_naive_bayes", "seed_examples": MODEL.trained_examples,
                         "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
                         "external_model_calls": 0},
        }
    # Give unfamiliar requests to the owned reasoning core before the
    # navigation fallback. Navigation remains permission-aware and unchanged.
    import concierge_navigation
    routed = concierge_navigation.resolve_command(
        message, current_path=current_path, conversation=context, permitted_areas=[]
    )
    # Preserve every explicit navigation, restricted-access, and domain-specific
    # clarification decision. The reasoner is only for genuinely unclassified input.
    nav_intent = concierge_navigation._intent(message)
    if routed.get("status") != "clarification" or nav_intent != "unknown":
        routed["engine"] = VERSION
        routed["understanding"] = {"intent": nav_intent, "confidence": round(prediction.confidence, 4)}
        routed["training"] = {"method": "multinomial_naive_bayes", "seed_examples": MODEL.trained_examples,
                              "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
                              "external_model_calls": 0}
        return routed

    import greenco_reasoning_core
    result = greenco_reasoning_core.analyze(message, conversation=context)
    result["conversation_engine"] = VERSION
    result["conversation_state"] = state
    result["follow_up"] = follow_up
    result["context_used"] = bool(context)
    developer_work = bool(re.search(
        r"\b(code|coding|developer|development|debug|debugging|bug|fix|repair|"
        r"build|create|write|program|application|app|api|database|python|javascript|"
        r"repository|repo|github|test|testing|deploy|deployment|integrate|integration|"
        r"architecture|module|software|script|function|class|framework)\b",
        message, flags=re.I
    ))
    result["understanding"] = {"intent": "developer_assistance" if developer_work else "general_reasoning",
                               "confidence": round(prediction.confidence, 4)}
    result["training"] = {"method": "rules_plus_symbolic_planning",
                          "seed_examples": MODEL.trained_examples,
                          "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
                          "external_model_calls": 0}
    return result



@track_activity(
    "greenco-conversation-ai",
    registration={
        "ai_id": "greenco-conversation-ai", "name": "GreenCo Conversation AI",
        "role": "GreenCo-owned conversational intent and response engine", "working_as": "Interprets user messages, identifies intent, maintains bounded conversation context, and generates responses using GreenCo-owned logic.",
        "domain": "general", "version": "greenco-conversation-ai/0.2.0",
        "module_ref": "greenco_conversation_ai.py", "capabilities": ["intent_classification","session_context","local_responses"],
    },
    working_as="Interprets user messages, identifies intent, maintains bounded conversation context, and generates responses using GreenCo-owned logic.",
    location="greenco_conversation_ai.py",
)
def respond(message: str, conversation=None, current_path: str = "/") -> dict:
    """Public additive blend: preserve the baseline answer and attach local intelligence layers."""
    result = _respond_base(message, conversation=conversation, current_path=current_path)
    try:
        import greenco_conversation_blend
        result = greenco_conversation_blend.enrich(
            message=message, conversation=conversation, response=result
        )
    except Exception as exc:
        # New intelligence layers must never take down the proven conversation path.
        result.setdefault("intelligence_blend", {
            "status": "degraded",
            "active_layers": ["baseline_conversation_ai"],
            "unavailable_layers": ["additive_blend"],
            "fallback": "baseline_response_preserved",
            "diagnostic": type(exc).__name__,
        })
    # The evolution-test clone uses its own control plane; it never invokes Master Control.
    if isinstance(message, str) and message.strip() and result.get("status") != "invalid":
        if os.environ.get("RENDER_SERVICE_ID", "").strip() == "srv-dc9j8jou01pc73a9sa10":
            try:
                import greenco_clone_control
                result["clone_control"] = greenco_clone_control.coordinate_chat(
                    message, conversation, response=result
                )
            except Exception as exc:
                result["clone_control"] = {
                    "status": "degraded",
                    "version": "greenco-clone-control/0.2.0",
                    "final_response_owner": "greenco-concierge-evolution-test",
                    "coordinator_available": False,
                    "master_control_invoked": False,
                    "master_concierge_connected": False,
                    "authority_granted": False,
                    "actions": [],
                    "diagnostic": type(exc).__name__,
                }
        else:
            try:
                import greenco_master_control
                result["master_control"] = greenco_master_control.coordinate_chat(
                    message, conversation
                )
            except Exception as exc:
                result["master_control"] = {
                    "status": "degraded",
                    "version": "greenco-master-control/0.1.0",
                    "final_response_owner": "master_concierge",
                    "coordinator_available": False,
                    "fallback": "baseline_response_preserved",
                    "diagnostic": type(exc).__name__,
                }
    return result


# Self-register immediately when this AI component is created/loaded.
try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-conversation-ai: %s" % type(_registration_error).__name__)
