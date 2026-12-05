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
import re
import json
from pathlib import Path
from typing import Iterable

VERSION = "greenco-conversation-ai/0.1.0"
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
        return Classification(winner, probabilities[winner], probabilities)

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
    "capabilities": "I can interpret a limited set of conversation intents, keep recent turns as context during this browser session, route supported requests to GreenCo workspaces, and prepare structured program plans through connected local modules. General open-domain reasoning, autonomous code execution, and deployment are not enabled by this prototype.",
    "identity": "I’m GreenCo’s own conversation-engine prototype. My current baseline is a trainable Naive Bayes intent model plus conversation-context and response policies—not a large language model.",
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

def respond(message: str, conversation=None, current_path: str = "/") -> dict:
    """Interpret a message and return a bounded conversational response."""
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE_CHARS:
        return {"status": "invalid", "message": "Please send a message of 1,200 characters or fewer.",
                "engine": VERSION, "actions": []}
    context = _context(conversation)
    rule_intent = _high_precision_intent(message)
    prediction = MODEL.classify(message)
    if rule_intent:
        prediction = Classification(rule_intent, 0.99, {rule_intent: 0.99})
    intent = prediction.intent
    # A short continuation can inherit the last user topic, but never overrides a clear new intent.
    if intent in {"continue", "unknown"} and len(tokenize(message)) <= 4:
        previous = next((t["content"] for t in reversed(context) if t["role"] == "user"), "")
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
    # Developer/build/debug requests should reach the structured reasoning
    # engine even when the classifier recognizes a generic conversational intent.
    developer_work = bool(re.search(
        r"\b(code|coding|developer|development|debug|debugging|bug|fix|repair|"
        r"build|create|write|program|application|app|api|database|python|javascript|"
        r"repository|repo|github|test|testing|deploy|deployment|integrate|integration|"
        r"architecture|module|software|script|function|class|framework)\b",
        message, flags=re.I
    ))
    if developer_work:
        import greenco_reasoning_core
        result = greenco_reasoning_core.analyze(message, conversation=context)
        result["conversation_engine"] = VERSION
        result["understanding"] = {"intent": "developer_assistance", "confidence": round(prediction.confidence, 4)}
        result["training"] = {
            "method": "intent_classification_plus_symbolic_planning_and_local_retrieval",
            "seed_examples": MODEL.trained_examples,
            "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
            "external_model_calls": 0,
        }
        return result

    if intent in RESPONSES and not developer_work:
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
    result["understanding"] = {"intent": "general_reasoning", "confidence": round(prediction.confidence, 4)}
    result["training"] = {"method": "rules_plus_symbolic_planning",
                          "seed_examples": MODEL.trained_examples,
                          "project_corpus_examples": len(PROJECT_CORPUS_EXAMPLES),
                          "external_model_calls": 0}
    return result
