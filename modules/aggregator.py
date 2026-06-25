# modules/aggregator.py

# ===========================================================================
# SCORING WEIGHTS — tuned for this specific JD
# Rationale explained per signal
# ===========================================================================
WEIGHTS = {
    # Skills: Most important — JD explicitly details required skills
    'skill': 0.30,

    # Semantic: TF-IDF surface similarity — good baseline
    'semantic': 0.18,

    # Behavioral: JD explicitly warns about unavailable candidates
    'behavioral': 0.18,

    # Career: JD wants product company, not consulting or research
    'career': 0.15,

    # Experience: JD has 5-9yr sweet spot
    'experience': 0.10,

    # Location: JD wants Pune/Noida, flexible on India
    'location': 0.05,

    # Education: Nice to have, not a hard filter per JD
    'education': 0.04,
}

assert abs(sum(WEIGHTS.values()) - 1.0) < 0.001, "Weights must sum to 1.0"


def compute_final_score(scores: dict) -> float:
    """
    scores: dict with keys matching WEIGHTS
    Returns final weighted score 0.0–1.0
    """
    final = sum(WEIGHTS[k] * scores.get(k, 0.0) for k in WEIGHTS)
    return min(max(final, 0.0), 1.0)
