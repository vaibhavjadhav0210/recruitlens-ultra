# modules/experience_scorer.py
import math

def compute_experience_score(candidate: dict) -> float:
    """
    Bell-curve scoring around JD's 5-9 year sweet spot.
    Hard penalties for <2 years or >15 years.
    """
    profile = candidate.get('profile', {})
    yoe = profile.get('years_of_experience', 0)

    # Hard disqualifier
    if yoe < 2.0:
        return 0.05

    # JD says: "5-9 years, but we'll consider outside if signals are strong"
    # Sweet spot: 5-9 years → score 1.0
    # Good: 3-12 years → score 0.7-0.95
    # Acceptable: 2-15 years → score 0.3-0.6
    # Penalty: >15 years (over-qualified, wants stable role per JD)

    if 5.0 <= yoe <= 9.0:
        return 1.0
    elif 4.0 <= yoe < 5.0:
        return 0.85
    elif 9.0 < yoe <= 12.0:
        return 0.80
    elif 3.0 <= yoe < 4.0:
        return 0.65
    elif 12.0 < yoe <= 15.0:
        return 0.65
    elif 2.0 <= yoe < 3.0:
        return 0.40
    elif yoe > 15.0:
        # JD: "spent at Google/Meta wanting well-scoped role — not a fit"
        return 0.45
    else:
        return 0.10
