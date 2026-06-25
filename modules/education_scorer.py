# modules/education_scorer.py

TIER1_INSTITUTIONS = {
    'iit', 'iim', 'bits', 'nit', 'iiit', 'iisc', 'tifr', 'cmi',
    'mit', 'stanford', 'oxford', 'cambridge', 'cmu', 'berkeley', 'caltech',
}

RELEVANT_FIELDS = {
    'computer science', 'cs', 'software', 'information technology', 'it',
    'artificial intelligence', 'machine learning', 'data science',
    'electronics', 'ece', 'electrical', 'mathematics', 'statistics',
}

DEGREE_WEIGHTS = {
    'phd': 1.0, 'ph.d': 1.0, 'doctorate': 1.0,
    'm.tech': 0.9, 'mtech': 0.9, 'm.e.': 0.9,
    'm.s.': 0.85, 'ms': 0.85, 'msc': 0.85, 'm.sc': 0.85,
    'mba': 0.6,
    'b.tech': 0.75, 'btech': 0.75, 'b.e.': 0.75, 'be': 0.75,
    'b.s.': 0.7, 'bs': 0.7, 'bsc': 0.7,
}

TIER_SCORES = {'tier_1': 1.0, 'tier_2': 0.75, 'tier_3': 0.5, 'tier_4': 0.3, 'unknown': 0.5}

def compute_education_score(candidate: dict) -> float:
    education = candidate.get('education', [])
    certifications = candidate.get('certifications', [])

    if not education and not certifications:
        return 0.3

    best_score = 0.0
    for edu in education:
        tier = edu.get('tier', 'unknown')
        tier_score = TIER_SCORES.get(tier, 0.5)

        degree = edu.get('degree', '').lower()
        degree_weight = 0.6  # default
        for deg_key, weight in DEGREE_WEIGHTS.items():
            if deg_key in degree:
                degree_weight = weight
                break

        field = edu.get('field_of_study', '').lower()
        field_relevant = any(rel in field for rel in RELEVANT_FIELDS)
        field_bonus = 0.15 if field_relevant else 0.0

        institution = edu.get('institution', '').lower()
        institution_bonus = 0.1 if any(t1 in institution for t1 in TIER1_INSTITUTIONS) else 0.0

        edu_score = min(tier_score * degree_weight + field_bonus + institution_bonus, 1.0)
        best_score = max(best_score, edu_score)

    # Certification bonus (small)
    cert_bonus = min(len(certifications) * 0.03, 0.1)
    return min(best_score + cert_bonus, 1.0)
