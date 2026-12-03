"""Policy-first advanced bidding workflow planner for GreenCo Concierge.

Creates rules and evaluation checklists. It does not accept live bids, hold funds,
award contracts, sign agreements, or execute purchases.
"""
import re
from datetime import datetime, timezone

class BiddingRequestError(ValueError):
    pass


def _clean(value, maximum):
    if not isinstance(value, str):
        return ""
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
