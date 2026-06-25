# modules/career_scorer.py
from datetime import datetime

TIER1_COMPANIES = {
    'google', 'meta', 'microsoft', 'amazon', 'apple', 'netflix', 'openai',
    'anthropic', 'deepmind', 'nvidia', 'salesforce', 'adobe', 'oracle',
    'uber', 'airbnb', 'stripe', 'razorpay', 'flipkart', 'meesho',
    'zomato', 'swiggy', 'phonepe', 'paytm', 'cred', 'freshworks',
    'zoho', 'moengage', 'browserstack', 'sigmoid', 'slintel',
}

CONSULTING_COMPANIES = {
    'tcs', 'infosys', 'wipro', 'accenture', 'cognizant', 'capgemini',
    'hcl', 'tech mahindra', 'mphasis', 'mindtree', 'ltimindtree',
    'hexaware', 'l&t', 'ibm', 'atos', 'dxc',
}

RESEARCH_KEYWORDS = {
    'research', 'scientist', 'phd', 'postdoc', 'lab', 'institute',
    'academia', 'university', 'professor', 'lecturer',
}

PRODUCT_KEYWORDS = {
    'engineer', 'developer', 'architect', 'ml engineer', 'ai engineer',
    'data scientist', 'data engineer', 'platform', 'infrastructure',
}

ML_RELEVANT_INDUSTRIES = {
    'ai', 'machine learning', 'fintech', 'edtech', 'saas', 'e-commerce',
    'healthcare', 'tech', 'software', 'data', 'analytics', 'cloud',
    'cybersecurity', 'media', 'gaming',
}

SENIORITY_LEVELS = [
    ('intern', 0), ('trainee', 1), ('junior', 2), ('associate', 2),
    ('analyst', 2), ('engineer', 3), ('developer', 3), ('scientist', 3),
    ('senior', 4), ('lead', 4), ('staff', 4), ('principal', 5),
    ('manager', 4), ('architect', 5), ('director', 5), ('head', 5), ('vp', 6),
]


def get_seniority_level(title: str) -> int:
    title_lower = title.lower()
    level = 2  # default: mid-level
    for keyword, lv in SENIORITY_LEVELS:
        if keyword in title_lower:
            level = max(level, lv)
    return level


def compute_career_score(candidate: dict) -> float:
    """
    Returns career quality score 0.0–1.0
    Rewards: product company experience, ML-relevant industry, career growth
    Penalizes: pure consulting, pure research, title-stagnation, job-hopping
    """
    career = candidate.get('career_history', [])
    profile = candidate.get('profile', {})

    if not career:
        return 0.1

    score = 0.0
    weights_sum = 0.0

    # 1. Company quality (weighted by duration)
    company_quality_scores = []
    total_months = sum(j.get('duration_months', 0) for j in career)

    consulting_months = 0
    research_months = 0
    product_months = 0

    for job in career:
        company_lower = job.get('company', '').lower()
        title_lower = job.get('title', '').lower()
        industry_lower = job.get('industry', '').lower()
        duration = job.get('duration_months', 0)
        company_size = job.get('company_size', '51-200')

        # Company tier
        if any(t1 in company_lower for t1 in TIER1_COMPANIES):
            company_q = 1.0
        elif any(cons in company_lower for cons in CONSULTING_COMPANIES):
            company_q = 0.3
            consulting_months += duration
        else:
            # Mid-tier: score by size and industry
            size_score = {'1-10': 0.5, '11-50': 0.6, '51-200': 0.7,
                         '201-500': 0.75, '501-1000': 0.8, '1001-5000': 0.85,
                         '5001-10000': 0.9, '10001+': 0.85}.get(company_size, 0.6)
            industry_score = 0.75 if any(rel in industry_lower for rel in ML_RELEVANT_INDUSTRIES) else 0.5
            company_q = (size_score + industry_score) / 2

        # Research penalty
        if any(rw in title_lower for rw in RESEARCH_KEYWORDS):
            research_months += duration
            company_q *= 0.6  # JD explicitly says no pure research without production deployment

        # Product bonus
        if any(pw in title_lower for pw in PRODUCT_KEYWORDS):
            product_months += duration

        if duration > 0:
            company_quality_scores.append((company_q, duration))

    if company_quality_scores:
        weighted_company_quality = sum(q * d for q, d in company_quality_scores) / max(total_months, 1)
    else:
        weighted_company_quality = 0.3

    # 2. Career growth — seniority should increase over time
    if len(career) >= 2:
        sorted_career = sorted(career, key=lambda j: j.get('start_date', ''))
        levels = [get_seniority_level(j.get('title', '')) for j in sorted_career]
        growth = levels[-1] - levels[0]  # positive = grew
        growth_score = min(max((growth + 2) / 4, 0), 1.0)
    else:
        current_level = get_seniority_level(profile.get('current_title', ''))
        growth_score = min(current_level / 5, 1.0)

    # 3. Tenure penalty (job-hopping: avg < 12 months)
    avg_tenure = total_months / max(len(career), 1)
    if avg_tenure < 8:
        tenure_score = 0.3
    elif avg_tenure < 12:
        tenure_score = 0.6
    elif avg_tenure < 18:
        tenure_score = 0.8
    else:
        tenure_score = 1.0

    # 4. Production vs research balance
    if total_months > 0:
        research_ratio = research_months / total_months
        product_ratio = product_months / total_months
        balance_score = (1.0 - research_ratio * 0.7) * (0.5 + product_ratio * 0.5)
    else:
        balance_score = 0.5

    final = (0.40 * weighted_company_quality +
             0.25 * growth_score +
             0.20 * tenure_score +
             0.15 * balance_score)

    return min(max(final, 0.0), 1.0)
