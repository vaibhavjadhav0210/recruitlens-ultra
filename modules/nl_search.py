# modules/nl_search.py
"""Natural language search parser for candidate queries."""

import re

CITY_KEYWORDS = {
    'bangalore': 'Bangalore', 'bengaluru': 'Bangalore',
    'mumbai': 'Mumbai', 'delhi': 'Delhi', 'noida': 'Noida',
    'pune': 'Pune', 'hyderabad': 'Hyderabad', 'chennai': 'Chennai',
    'kolkata': 'Kolkata', 'jaipur': 'Jaipur', 'india': 'India',
}

SENIORITY_KEYWORDS = {
    'junior': (0, 3), 'mid': (3, 6), 'senior': (5, 12),
    'lead': (6, 15), 'staff': (7, 15), 'principal': (8, 20),
}

def parse_nl_query(query: str) -> dict:
    """
    Parse natural language query into filter dict.
    Example: 'Find senior Python devs in Bangalore with 5+ years'
    Returns: {'min_yoe': 5, 'location': 'Bangalore', 'skills': ['python'], 'seniority': 'senior'}
    """
    query_lower = query.lower()
    filters = {}

    # Extract years of experience
    yoe_match = re.search(r'(\d+)\+?\s*year', query_lower)
    if yoe_match:
        filters['min_yoe'] = int(yoe_match.group(1))

    # Extract location
    for keyword, city in CITY_KEYWORDS.items():
        if keyword in query_lower:
            filters['location'] = city
            break

    # Extract seniority
    for level, (min_y, max_y) in SENIORITY_KEYWORDS.items():
        if level in query_lower:
            filters['seniority'] = level
            if 'min_yoe' not in filters:
                filters['min_yoe'] = min_y
            filters['max_yoe'] = max_y
            break

    # Extract skill keywords
    common_skills = [
        'python', 'java', 'javascript', 'react', 'node', 'sql',
        'machine learning', 'deep learning', 'nlp', 'computer vision',
        'pytorch', 'tensorflow', 'aws', 'gcp', 'azure', 'docker',
        'kubernetes', 'faiss', 'elasticsearch', 'embeddings', 'llm',
        'rag', 'vector', 'retrieval', 'ranking', 'recommendation',
    ]
    found_skills = [s for s in common_skills if s in query_lower]
    if found_skills:
        filters['skills'] = found_skills

    # Notice period
    notice_match = re.search(r'notice\s*(?:under|below|<)?\s*(\d+)', query_lower)
    if notice_match:
        filters['max_notice'] = int(notice_match.group(1))

    # Open to work
    if 'open to work' in query_lower or 'available' in query_lower or 'actively' in query_lower:
        filters['open_to_work'] = True

    return filters


def apply_nl_filters(candidates: list, filters: dict) -> list:
    """Apply parsed NL filters to candidate list."""
    result = []
    for c in candidates:
        p = c.get('profile', {})
        sig = c.get('redrob_signals', {})
        skills = [s.get('name', '').lower() for s in c.get('skills', [])]

        # Min experience
        if 'min_yoe' in filters:
            if p.get('years_of_experience', 0) < filters['min_yoe']:
                continue

        # Max experience
        if 'max_yoe' in filters:
            if p.get('years_of_experience', 0) > filters['max_yoe']:
                continue

        # Location
        if 'location' in filters:
            loc = (p.get('location', '') + ' ' + p.get('country', '')).lower()
            if filters['location'].lower() not in loc:
                if not sig.get('willing_to_relocate', False):
                    continue

        # Skills
        if 'skills' in filters:
            found = any(
                any(fs in sk for sk in skills)
                for fs in filters['skills']
            )
            if not found:
                continue

        # Notice
        if 'max_notice' in filters:
            if sig.get('notice_period_days', 999) > filters['max_notice']:
                continue

        # Open to work
        if filters.get('open_to_work'):
            if not sig.get('open_to_work_flag', False):
                continue

        result.append(c)
    return result
