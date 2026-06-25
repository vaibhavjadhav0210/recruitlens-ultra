# modules/reasoner.py

CONSULTING_COMPANIES = {
    'tcs', 'infosys', 'wipro', 'accenture', 'cognizant', 'capgemini',
    'hcl', 'tech mahindra', 'mindtree', 'ltimindtree', 'mphasis',
}

ML_CORE_SKILLS = {
    'embeddings', 'faiss', 'vector', 'nlp', 'retrieval', 'ranking',
    'sentence-transformers', 'pytorch', 'tensorflow', 'rag', 'llm',
    'fine-tuning', 'fine tuning', 'pinecone', 'milvus', 'elasticsearch',
    'weaviate', 'qdrant', 'opensearch', 'lora', 'qlora', 'peft',
    'recommendation', 'search', 'machine learning', 'ml', 'ai',
}


def generate_reasoning(candidate: dict, score: float, score_breakdown: dict, rank: int) -> str:
    """
    Generates a specific, honest 1-2 sentence reasoning.
    Must NOT hallucinate skills/experience not in the profile.
    Must acknowledge concerns if they exist.
    """
    profile = candidate.get('profile', {})
    career = candidate.get('career_history', [])
    skills = candidate.get('skills', [])
    signals = candidate.get('redrob_signals', {})

    title = profile.get('current_title', 'Unknown Title')
    company = profile.get('current_company', '')
    yoe = profile.get('years_of_experience', 0)
    location = profile.get('location', '')
    country = profile.get('country', '')
    notice = signals.get('notice_period_days', 60)
    response_rate = signals.get('recruiter_response_rate', 0)
    github_score = signals.get('github_activity_score', -1)
    open_to_work = signals.get('open_to_work_flag', False)
    last_active = signals.get('last_active_date', '')

    # Find top ML skills actually in the profile
    top_ml_skills = []
    for s in skills:
        name_lower = s['name'].lower()
        if any(ml in name_lower for ml in ML_CORE_SKILLS):
            if s.get('proficiency') in ('advanced', 'expert'):
                top_ml_skills.append(s['name'])
    top_ml_skills = top_ml_skills[:3]

    # Build strength statement
    strengths = []
    if top_ml_skills:
        strengths.append(f"{len(top_ml_skills)} core AI/ML skills ({', '.join(top_ml_skills)})")
    if 5 <= yoe <= 9:
        strengths.append(f"{yoe}yr experience in JD sweet-spot")
    elif yoe > 9:
        strengths.append(f"{yoe}yr total experience")
    if github_score > 60:
        strengths.append(f"strong GitHub activity ({github_score:.0f}/100)")
    if open_to_work:
        strengths.append("actively looking")
    if notice <= 30:
        strengths.append(f"available in {notice} days")

    # Build concern statement
    concerns = []
    if yoe < 4:
        concerns.append(f"below JD experience range ({yoe}yrs)")
    elif yoe > 13:
        concerns.append(f"over-experienced ({yoe}yrs, may want stable role)")

    # Check consulting-only career
    all_companies = [j.get('company', '').lower() for j in career]
    is_consulting_only = all(
        any(cons in comp for cons in CONSULTING_COMPANIES) for comp in all_companies if comp
    )
    if is_consulting_only:
        concerns.append("consulting-only background (JD preference for product-company exp)")

    if response_rate < 0.15:
        concerns.append(f"low recruiter response rate ({response_rate:.0%})")

    if notice > 90:
        concerns.append(f"long notice period ({notice} days)")

    # Check if outside India and not relocating
    willing_to_relocate = signals.get('willing_to_relocate', False)
    if country.lower() not in ('india', '') and not willing_to_relocate:
        concerns.append(f"based in {country}, no relocation willingness")

    # Compose the reasoning
    loc_str = f"{location}, {country}" if country else location

    if strengths:
        strength_text = f"{title} at {company} ({yoe}yr); {'; '.join(strengths[:2])}."
    else:
        strength_text = f"{title} with {yoe}yr experience at {company}."

    if concerns:
        concern_text = f" Concern: {concerns[0]}."
    else:
        concern_text = f" Located in {loc_str}." if loc_str else ""

    return f"{strength_text}{concern_text}"
