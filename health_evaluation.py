"""Structured, non-diagnostic health intake and conservative product-safety gate.

This module organizes clues across body systems and screens product suggestions.
It does not diagnose, prescribe, rank treatments, or replace clinical review.
"""
from __future__ import annotations
from typing import Any

VERSION = "greenco.health-evaluation.v1"
MAX_TEXT = 500
MAX_SECTIONS = 16

# Review-of-systems coverage based on standard clinical history structure.
SYSTEMS = {
    "general": ["fever", "chills", "fatigue", "weakness", "night_sweats", "unintentional_weight_change", "appetite_change"],
    "skin_hair_nails": ["rash", "itching", "color_change", "wounds", "bruising", "hair_loss", "nail_change", "new_or_changing_lesion"],
    "head_neurologic": ["headache", "dizziness", "fainting", "numbness", "tingling", "weakness", "tremor", "seizure", "memory_or_confusion"],
    "eyes": ["vision_change", "eye_pain", "redness", "discharge", "light_sensitivity"],
    "ears_nose_throat": ["hearing_change", "ear_pain", "ringing", "nasal_congestion", "nosebleed", "sore_throat", "swallowing_difficulty", "voice_change"],
    "cardiovascular": ["chest_pain", "palpitations", "leg_swelling", "exercise_intolerance", "cold_extremities"],
    "respiratory": ["shortness_of_breath", "cough", "wheezing", "sputum", "coughing_blood", "snoring"],
    "gastrointestinal": ["abdominal_pain", "nausea", "vomiting", "diarrhea", "constipation", "heartburn", "blood_in_stool", "stool_change", "bloating"],
    "urinary_reproductive": ["painful_urination", "frequency", "urgency", "blood_in_urine", "incontinence", "pelvic_or_testicular_pain", "menstrual_change", "pregnancy_or_postpartum_context"],
    "musculoskeletal": ["joint_pain", "muscle_pain", "stiffness", "swelling", "back_pain", "mobility_change"],
    "endocrine_metabolic": ["heat_intolerance", "cold_intolerance", "increased_thirst", "increased_urination", "unusual_hunger"],
    "hematologic_lymphatic": ["unusual_bleeding", "easy_bruising", "swollen_lymph_nodes", "pallor_reported"],
    "allergy_immune": ["hives", "swelling", "recurrent_infections", "known_allergy_reaction"],
    "mental_health": ["low_mood", "anxiety", "irritability", "concentration_change", "self_harm_thoughts", "sleep_disturbance"],
    "sleep_energy": ["sleep_onset_difficulty", "frequent_waking", "early_waking", "daytime_sleepiness", "breathing_pauses_reported"],
    "function": ["reduced_daily_activity", "falls", "balance_change", "work_or_school_impact"],
}

# This list is only an emergency escalation prompt, not a complete detector.
URGENT_CLUES = {
    "chest_pain", "shortness_of_breath", "coughing_blood", "fainting",
    "seizure", "sudden_weakness", "one_sided_weakness", "slurred_speech",
    "sudden_confusion", "sudden_vision_loss", "severe_bleeding",
    "throat_swelling", "tongue_swelling", "self_harm_immediate_danger",
}

def _clean(value: Any, limit: int = MAX_TEXT) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:limit]

def evaluate_health_intake(payload: Any) -> dict:
    """Validate and organize reported clues; never infer a diagnosis."""
    if not isinstance(payload, dict):
        raise ValueError("Provide a health evaluation object.")
    report = payload.get("systems", {})
    if not isinstance(report, dict) or len(report) > MAX_SECTIONS:
        raise ValueError("Systems must be an object with supported body-system sections.")
    normalized = {}
    urgent = []
    for system, allowed in SYSTEMS.items():
        raw = report.get(system, [])
        if not isinstance(raw, list) or len(raw) > 40:
            raise ValueError(f"{system} must contain a list of reported clues.")
        items = []
        for clue in raw:
            if not isinstance(clue, str) or clue not in allowed:
                raise ValueError(f"Unsupported clue for {system}.")
            items.append(clue)
            if clue in URGENT_CLUES:
                urgent.append(clue)
        normalized[system] = sorted(set(items))

    context = payload.get("context", {})
    if not isinstance(context, dict):
        raise ValueError("Context must be an object.")
    context_fields = (
        "onset", "duration", "frequency", "severity_self_reported",
        "progression", "triggers", "relief_factors", "recent_illness",
        "recent_travel", "environmental_or_work_exposures", "diet_changes",
        "activity_changes", "stressors", "medical_history", "family_history",
        "medications_and_doses", "otc_products", "supplements", "allergies",
        "recent_tests_or_results", "care_team_notes",
    )
    clean_context = {key: _clean(context.get(key)) for key in context_fields if context.get(key) is not None}
    observations = payload.get("observations", [])
    if not isinstance(observations, list) or len(observations) > 100:
        raise ValueError("Observations must be a list of no more than 100 items.")
    clean_observations = []
    for item in observations:
        if not isinstance(item, dict):
            raise ValueError("Each observation must be an object.")
        clean_observations.append({
            "kind": _clean(item.get("kind"), 80),
            "value": _clean(str(item.get("value", "")), 100),
            "unit": _clean(item.get("unit"), 30),
            "source": _clean(item.get("source"), 100),
            "measured_at": _clean(item.get("measured_at"), 60),
            "quality_note": _clean(item.get("quality_note"), 200),
        })
    present = {name: clues for name, clues in normalized.items() if clues}
    return {
        "version": VERSION,
        "status": "organized_self_reported_health_information",
        "diagnosis": None,
        "body_systems_reviewed": list(SYSTEMS),
        "reported_clues": present,
        "context": clean_context,
        "observations": clean_observations,
        "urgent_clues_matched": sorted(set(urgent)),
        "urgency": "emergency_now" if urgent else "not_determined",
        "guidance": (
            "Call 911 now for a possible emergency; do not wait for this evaluation."
            if urgent else
            "This intake cannot determine whether symptoms are safe or identify their cause. "
            "Discuss persistent, worsening, sudden, or concerning symptoms with a qualified clinician."
        ),
        "missingness_note": "An unreported item is unknown, not a confirmed absence.",
        "causality_established": False,
        "clinical_review_required": True,
    }

def screen_product_suggestion(product: Any, health_profile: Any, *, emergency: bool = False) -> dict:
    """Gate product suggestions; never prescribe or imply a product treats a condition."""
    if not isinstance(product, dict) or not isinstance(health_profile, dict):
        raise ValueError("Provide product details and a health-safety profile.")
    name = _clean(product.get("name"), 120)
    category = _clean(product.get("category"), 80)
    if not name or not category:
        raise ValueError("Product name and category are required.")
    if emergency or health_profile.get("urgent_clues_matched"):
        return {"status": "blocked_emergency", "product": name, "suggestion_allowed": False,
                "reason": "Emergency guidance takes priority over product suggestions.",
                "instruction": "Call 911 now for a possible emergency."}
    required = ("age_band", "allergies", "medications_reviewed", "relevant_conditions_reviewed",
                "pregnancy_status_reviewed", "intended_use", "clinician_or_pharmacist_review")
    missing = [field for field in required if field not in health_profile]
    if missing:
        return {"status": "insufficient_safety_context", "product": name,
                "suggestion_allowed": False, "missing_safety_checks": missing,
                "reason": "Do not personalize a health-related product suggestion until safety context is reviewed."}
    if health_profile.get("allergies") and product.get("ingredients"):
        ingredients = product.get("ingredients")
        if not isinstance(ingredients, list):
            raise ValueError("Product ingredients must be a list when supplied.")
        allergy_terms = {str(x).casefold() for x in health_profile["allergies"]}
        if any(str(x).casefold() in allergy_terms for x in ingredients):
            return {"status": "blocked_possible_allergen", "product": name,
                    "suggestion_allowed": False, "reason": "A listed ingredient matches a reported allergy; pharmacist/clinician review required."}
    if health_profile.get("clinician_or_pharmacist_review") is not True:
        return {"status": "professional_review_required", "product": name,
                "suggestion_allowed": False, "reason": "A qualified professional must review suitability and interactions."}
    return {
        "status": "eligible_for_human_review",
        "product": name,
        "category": category,
        "suggestion_allowed": False,
        "reason": "The item may be presented for clinician/pharmacist review, not as an individualized treatment recommendation.",
        "required_checks": ["intended use and evidence", "ingredients and allergens",
                            "medication and supplement interactions", "age and pregnancy suitability",
                            "contraindications", "regulatory status", "manufacturer and quality",
                            "cost, alternatives, and conflicts of interest"],
        "diagnosis": None,
        "purchase_enabled": False,
    }
