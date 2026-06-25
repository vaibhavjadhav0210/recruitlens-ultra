# modules/location_scorer.py

PREFERRED_CITIES = {'pune', 'noida', 'delhi', 'delhi ncr', 'ncr', 'new delhi', 'gurgaon', 'gurugram', 'faridabad', 'noida'}
ACCEPTABLE_CITIES = {'hyderabad', 'mumbai', 'bengaluru', 'bangalore', 'chennai', 'kolkata', 'ahmedabad', 'india'}
INTERNATIONAL_ACCEPTABLE = {'singapore', 'uae', 'dubai', 'usa', 'uk', 'canada', 'australia', 'germany'}

def compute_location_score(candidate: dict) -> float:
    profile = candidate.get('profile', {})
    signals = candidate.get('redrob_signals', {})
    willing_to_relocate = signals.get('willing_to_relocate', False)
    preferred_work_mode = signals.get('preferred_work_mode', 'onsite')

    location = profile.get('location', '').lower()
    country = profile.get('country', '').lower()

    # Check city match
    for city in PREFERRED_CITIES:
        if city in location:
            return 1.0

    if willing_to_relocate:
        for city in ACCEPTABLE_CITIES:
            if city in location or 'india' in country:
                return 0.85
        # International but willing to relocate (case-by-case per JD)
        for city in INTERNATIONAL_ACCEPTABLE:
            if city in location or city in country:
                return 0.65
        return 0.55  # Unknown location but willing to relocate

    # Not willing to relocate
    for city in ACCEPTABLE_CITIES:
        if city in location or 'india' in country:
            return 0.7

    # Outside India, not willing to relocate
    return 0.25
