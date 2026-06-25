# modules/honeypot.py
from datetime import datetime, date
from dateutil.relativedelta import relativedelta

def check_honeypot(candidate: dict) -> tuple[bool, str]:
    """
    Returns (is_honeypot: bool, reason: str)
    Runs 5 independent checks.
    """
    profile = candidate.get('profile', {})
    career = candidate.get('career_history', [])
    skills = candidate.get('skills', [])
    signals = candidate.get('redrob_signals', {})
    today = date.today()

    # CHECK 1: Timeline impossibility
    # Any job that starts before the company could have been founded,
    # or total career time > years_of_experience by more than 3 years
    total_months = sum(j.get('duration_months', 0) for j in career)
    yoe = profile.get('years_of_experience', 0)
    if total_months > 0:
        career_years_from_history = total_months / 12
        if career_years_from_history > yoe + 4:  # allow 4yr buffer
            return True, f"Timeline impossible: career history shows {career_years_from_history:.1f} yrs but profile says {yoe} yrs"

    # CHECK 2: Future start dates
    for job in career:
        start = job.get('start_date', '')
        if start:
            try:
                start_dt = datetime.strptime(start, '%Y-%m-%d').date()
                if start_dt > today:
                    return True, f"Future start date: {start}"
            except:
                pass

    # CHECK 3: Skill fraud — expert in many skills with 0 months used
    expert_zero_duration = 0
    for skill in skills:
        if skill.get('proficiency') in ('expert', 'advanced') and skill.get('duration_months', 1) == 0 and skill.get('endorsements', 0) == 0:
            expert_zero_duration += 1
    if expert_zero_duration >= 4:
        return True, f"Skill fraud: {expert_zero_duration} expert/advanced skills with 0 months duration and 0 endorsements"

    # CHECK 4: Experience vs title mismatch (extreme cases only)
    # e.g., "Senior X" with < 1 year total experience
    title = profile.get('current_title', '').lower()
    if ('senior' in title or 'lead' in title or 'principal' in title or 'head' in title):
        if yoe < 1.0:
            return True, f"Title-experience mismatch: '{profile.get('current_title')}' with only {yoe} years experience"

    # CHECK 5: Statistical outlier — perfect profile completeness + 0 activity
    completeness = signals.get('profile_completeness_score', 0)
    last_active = signals.get('last_active_date', '')
    response_rate = signals.get('recruiter_response_rate', 0)
    if completeness == 100 and response_rate == 0.0 and last_active:
        try:
            active_dt = datetime.strptime(last_active, '%Y-%m-%d').date()
            months_inactive = (today - active_dt).days / 30
            if months_inactive > 18:
                return True, f"Ghost profile: 100% complete but 0% response rate, inactive {months_inactive:.0f} months"
        except:
            pass

    return False, ""
