"""Policy-first advanced bidding workflow planner for GreenCo Concierge.

Creates rules and evaluation checklists. It does not accept live bids, hold funds,
award contracts, sign agreements, or execute purchases.
"""
import math
import re
from datetime import datetime, timezone

class BiddingRequestError(ValueError):
    pass


def _clean(value, maximum):
    if not isinstance(value, str):
        return ""
    if any((ord(ch) < 32 and ch not in "\n\r\t") or ord(ch) == 127 for ch in value):
        raise BiddingRequestError("Bidding request contains unsupported control characters.")
    return re.sub(r"\s+", " ", value).strip()[:maximum]


def create_bidding_plan(payload):
    if not isinstance(payload, dict):
        raise BiddingRequestError("Provide bidding event details.")
    title = _clean(payload.get("title"), 180)
    description = _clean(payload.get("description"), 3000)
    if len(title) < 3 or len(description) < 12:
        raise BiddingRequestError("A title and meaningful event description are required.")
    method = _clean(payload.get("method") or "sealed_bid", 40).lower()
    if method not in {"sealed_bid", "open_ascending", "reverse_auction", "request_for_quote", "request_for_proposal"}:
        raise BiddingRequestError("Unsupported bidding method.")
    currency = _clean(payload.get("currency") or "USD", 3).upper()
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise BiddingRequestError("Currency must be a three-letter ISO-style code.")
    close_at = _clean(payload.get("close_at"), 40)
    if close_at:
        try:
            parsed = datetime.fromisoformat(close_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError
            if parsed <= datetime.now(timezone.utc):
                raise BiddingRequestError("Closing time must be in the future and include a timezone.")
        except BiddingRequestError:
            raise
        except ValueError:
            raise BiddingRequestError("Closing time must be ISO 8601 with a timezone.")
    award = _clean(payload.get("award_criteria") or "Best value against published criteria", 500)
    return {
        "kind": "bidding_event_plan",
        "status": "planning_only",
        "title": title,
        "description": description,
        "method": method,
        "currency": currency,
        "close_at": close_at or None,
        "award_criteria": award,
        "workflow": [
            "Publish scope, eligibility, submission format, timeline and evaluation criteria before bids open.",
            "Verify bidder identity and authority using proportionate, privacy-preserving checks.",
            "Collect bids through authenticated, encrypted submission with timestamped audit events.",
            "Apply method-specific rules consistently and prevent unauthorized bid visibility or edits.",
            "Check completeness, conflicts of interest, duplicate submissions and disclosed eligibility requirements.",
            "Evaluate bids against the pre-published criteria; retain human review for exceptions and close decisions.",
            "Notify participants, record the award rationale and preserve an auditable event history.",
            "Use a separately approved contract, payment and dispute workflow for any resulting transaction."
        ],
        "fairness_controls": [
            "No hidden changes to criteria after bids open.",
            "No bidder data leakage or cross-bidder visibility in sealed processes.",
            "Conflict-of-interest declarations and reviewer separation.",
            "Timestamped, append-only event history and documented correction process.",
            "Accessible submission process and reasonable accommodation.",
            "Human approval required for award, contract, payment, purchase and dispute resolution."
        ],
        "capabilities": {
            "event_plan_generation": True,
            "live_bid_collection": False,
            "bidder_identity_verification": False,
            "automated_award": False,
            "contract_execution": False,
            "payment_or_escrow": False
        }
    }


def evaluate_bids(payload):
    """Rank a supplied bid set against explicit weights; never award automatically."""
    if not isinstance(payload, dict):
        raise BiddingRequestError("Provide a bidding evaluation request.")
    bids = payload.get("bids")
    if not isinstance(bids, list) or not 1 <= len(bids) <= 100:
        raise BiddingRequestError("Provide between 1 and 100 bids.")
    direction = _clean(payload.get("price_direction") or "lower_is_better", 30)
    if direction not in {"lower_is_better", "higher_is_better"}:
        raise BiddingRequestError("Price direction must be lower_is_better or higher_is_better.")
    raw_weights = payload.get("weights") or {"price": 50, "quality": 30, "delivery": 20}
    if not isinstance(raw_weights, dict) or set(raw_weights) - {"price", "quality", "delivery", "sustainability"}:
        raise BiddingRequestError("Weights may include price, quality, delivery and sustainability only.")
    weights = {}
    for key in ("price", "quality", "delivery", "sustainability"):
        value = raw_weights.get(key, 0)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value > 100 or not math.isfinite(float(value)):
            raise BiddingRequestError("Each criterion weight must be a number from 0 to 100.")
        weights[key] = float(value)
    weight_total = sum(weights.values())
    if weight_total <= 0:
        raise BiddingRequestError("At least one evaluation weight must be greater than zero.")
    weights = {key: value / weight_total for key, value in weights.items()}
    normalized = []
    seen = set()
    for bid in bids:
        if not isinstance(bid, dict):
            raise BiddingRequestError("Each bid must be an object.")
        bid_id = _clean(bid.get("id"), 80)
        if not bid_id or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,79}", bid_id) or bid_id in seen:
            raise BiddingRequestError("Each bid needs a unique, valid reference.")
        seen.add(bid_id)
        price = bid.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0 or price > 1e12 or not math.isfinite(float(price)):
            raise BiddingRequestError("Each bid price must be a positive finite number.")
        scores = {"price": float(price)}
        for key in ("quality", "delivery", "sustainability"):
            value = bid.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value > 100 or not math.isfinite(float(value)):
                raise BiddingRequestError("Non-price criterion scores must be from 0 to 100.")
            scores[key] = float(value)
        normalized.append({"id": bid_id, "price": float(price), "scores": scores})
    min_price = min(item["price"] for item in normalized)
    max_price = max(item["price"] for item in normalized)
    results = []
    for item in normalized:
        if direction == "lower_is_better":
            price_score = 100.0 if max_price == min_price else (min_price / item["price"]) * 100.0
        else:
            price_score = 100.0 if max_price == min_price else (item["price"] / max_price) * 100.0
        components = {
            "price": price_score,
            "quality": item["scores"]["quality"],
            "delivery": item["scores"]["delivery"],
            "sustainability": item["scores"]["sustainability"]
        }
        total = sum(components[key] * weights[key] for key in weights)
        results.append({"bid_id": item["id"], "price": item["price"], "score": round(total, 4), "criterion_scores": {key: round(components[key], 4) for key in weights}})
    results.sort(key=lambda item: (-item["score"], item["bid_id"]))
    return {
        "kind": "bid_evaluation",
        "status": "advisory_ranking_only",
        "price_direction": direction,
        "normalized_weights": {key: round(value, 6) for key, value in weights.items()},
        "ranked_bids": [{"rank": index + 1, **item} for index, item in enumerate(results)],
        "award_authorized": False,
        "note": "This comparison is advisory. It does not verify bidders, change published rules, select a winner, award a contract or authorize payment."
    }
