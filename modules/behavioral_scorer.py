# modules/behavioral_scorer.py
from datetime import datetime, date

def compute_behavioral_score(candidate: dict) -> float:
    """
    Scores all 23 redrob behavioral signals.
    Returns a score between 0.0 and 1.0.
    A great paper candidate who is unreachable should be DOWN-WEIGHTED.
    An average paper candidate who is actively looking should be UP-WEIGHTED.
    """
    signals = candidate.get('redrob_signals', {})
    today = date.today()

    score_components = []

    # 1. AVAILABILITY SIGNALS (are they reachable?) — WEIGHT: HIGH
    open_to_work = signals.get('open_to_work_flag', False)
    availability_score = 1.0 if open_to_work else 0.5
    score_components.append(('availability', availability_score, 0.20))

    # 2. RECENCY — last active date
    last_active = signals.get('last_active_date', '')
    if last_active:
        try:
            active_dt = datetime.strptime(last_active, '%Y-%m-%d').date()
            days_inactive = (today - active_dt).days
            if days_inactive <= 7:
                recency_score = 1.0
            elif days_inactive <= 30:
                recency_score = 0.9
            elif days_inactive <= 90:
                recency_score = 0.7
            elif days_inactive <= 180:
                recency_score = 0.4
            else:
                recency_score = 0.15  # Effectively unavailable
        except:
            recency_score = 0.5
    else:
        recency_score = 0.3
    score_components.append(('recency', recency_score, 0.20))

    # 3. RECRUITER RESPONSIVENESS — critical signal
    response_rate = signals.get('recruiter_response_rate', 0)
    avg_response_time = signals.get('avg_response_time_hours', 48)
    if response_rate >= 0.7 and avg_response_time <= 4:
        responsiveness_score = 1.0
    elif response_rate >= 0.5:
        responsiveness_score = 0.8
    elif response_rate >= 0.3:
        responsiveness_score = 0.6
    elif response_rate >= 0.1:
        responsiveness_score = 0.35
    else:
        responsiveness_score = 0.1
    score_components.append(('responsiveness', responsiveness_score, 0.15))

    # 4. NOTICE PERIOD — JD says "love sub-30 day, can buy out 30 days"
    notice = signals.get('notice_period_days', 60)
    if notice <= 0:
        notice_score = 1.0  # Immediately available
    elif notice <= 30:
        notice_score = 1.0
    elif notice <= 60:
        notice_score = 0.8
    elif notice <= 90:
        notice_score = 0.6
    else:
        notice_score = 0.4  # >90 days is a real problem
    score_components.append(('notice_period', notice_score, 0.10))

    # 5. ENGAGEMENT SIGNALS
    profile_views = signals.get('profile_views_received_30d', 0)
    saved_by_recruiters = signals.get('saved_by_recruiters_30d', 0)
    search_appearances = signals.get('search_appearance_30d', 0)
    apps_submitted = signals.get('applications_submitted_30d', 0)

    # Normalize engagement (actively being found by recruiters = good signal)
    engagement_score = min(
        0.4 * min(profile_views / 20, 1.0) +
        0.3 * min(saved_by_recruiters / 5, 1.0) +
        0.2 * min(search_appearances / 50, 1.0) +
        0.1 * min(apps_submitted / 10, 1.0),
        1.0
    )
    score_components.append(('engagement', engagement_score, 0.10))

    # 6. RELIABILITY SIGNALS — will they actually show up?
    interview_completion = signals.get('interview_completion_rate', 0.5)
    offer_acceptance = signals.get('offer_acceptance_rate', -1)
    if offer_acceptance == -1:
        offer_score = 0.6  # Unknown, neutral
    else:
        offer_score = offer_acceptance
    reliability_score = 0.6 * interview_completion + 0.4 * offer_score
    score_components.append(('reliability', reliability_score, 0.08))

    # 7. PROFILE QUALITY
    completeness = signals.get('profile_completeness_score', 0) / 100
    verified_email = 1.0 if signals.get('verified_email', False) else 0.0
    verified_phone = 1.0 if signals.get('verified_phone', False) else 0.0
    linkedin = 1.0 if signals.get('linkedin_connected', False) else 0.5
    profile_quality = 0.4 * completeness + 0.2 * verified_email + 0.2 * verified_phone + 0.2 * linkedin
    score_components.append(('profile_quality', profile_quality, 0.07))

    # 8. GITHUB ACTIVITY (the JD wants engineers who code)
    github = signals.get('github_activity_score', -1)
    if github == -1:
        github_score = 0.4  # No GitHub = slight negative but not disqualifying
    elif github >= 70:
        github_score = 1.0
    elif github >= 40:
        github_score = 0.75
    elif github >= 20:
        github_score = 0.55
    else:
        github_score = 0.3
    score_components.append(('github', github_score, 0.05))

    # 9. NETWORK & SOCIAL PROOF
    connections = min(signals.get('connection_count', 0) / 200, 1.0)
    endorsements_recv = min(signals.get('endorsements_received', 0) / 100, 1.0)
    network_score = 0.5 * connections + 0.5 * endorsements_recv
    score_components.append(('network', network_score, 0.05))

    # Compute weighted behavioral score
    total_weight = sum(w for _, _, w in score_components)
    weighted_sum = sum(s * w for _, s, w in score_components)
    behavioral_score = weighted_sum / total_weight

    return min(max(behavioral_score, 0.0), 1.0)
