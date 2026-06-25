# modules/reasoner.py

CONSULTING_COMPANIES = {
    'tcs', 'infosys', 'wipro', 'accenture', 'cognizant', 'capgemini',
    'hcl', 'tech mahindra', 'mindtree', 'ltimindtree', 'mphasis',
}

ML_CORE_SKILLS = {
    'embeddings', 'faiss', 'vector', 'nlp', 'retrieval', 'ranking',
    'sentence-transformers', 'pytorch', 'tensorflow', 'rag', 'llm',
    'fine-tuning', 'fine tuning', 'finetuning', 'pinecone', 'milvus',
    'elasticsearch', 'weaviate', 'qdrant', 'opensearch', 'lora', 'qlora',
    'peft', 'recommendation', 'search', 'machine learning', 'ml', 'ai',
    'information retrieval', 'semantic search', 'vector search', 'pgvector',
    'llamaindex', 'langchain', 'xgboost', 'lightgbm', 'mlflow', 'kubeflow',
    'bert', 'gpt', 'transformers', 'huggingface', 'spacy', 'nltk',
}


def generate_reasoning(candidate: dict, score: float, score_breakdown: dict, rank: int) -> str:
    profile = candidate.get('profile', {})
    career = candidate.get('career_history', [])
    skills = candidate.get('skills', [])
    signals = candidate.get('redrob_signals', {})

    title = profile.get('current_title', 'Unknown')
    company = profile.get('current_company', '')
    yoe = profile.get('years_of_experience', 0)
    location = profile.get('location', '')
    country = profile.get('country', '')
    notice = signals.get('notice_period_days', 60)
    response_rate = signals.get('recruiter_response_rate', 0)
    github_score = signals.get('github_activity_score', -1)
    open_to_work = signals.get('open_to_work_flag', False)

    top_ml_skills = []
    for s in skills:
        name = s.get('name', '')
        name_lower = name.lower()
        if any(ml in name_lower for ml in ML_CORE_SKILLS):
            if s.get('proficiency') in ('advanced', 'expert'):
                top_ml_skills.append(name)

    if len(top_ml_skills) < 3:
        for s in skills:
            name = s.get('name', '')
            name_lower = name.lower()
            if any(ml in name_lower for ml in ML_CORE_SKILLS):
                if s.get('proficiency') == 'intermediate' and name not in top_ml_skills:
                    top_ml_skills.append(name)

    product_companies = []
    for job in career:
        comp = job.get('company', '')
        comp_lower = comp.lower()
        if not any(cons in comp_lower for cons in CONSULTING_COMPANIES):
            if job.get('duration_months', 0) >= 12:
                product_companies.append(comp)

    parts = [f"{title} at {company} ({yoe}yr)"]

    if top_ml_skills:
        skill_str = ', '.join(top_ml_skills[:5])
        parts.append(f"skills: {skill_str}")

    if 5 <= yoe <= 9:
        parts.append("experience in JD sweet-spot")
    elif yoe > 9:
        parts.append(f"{yoe}yr experience")

    if github_score >= 60:
        parts.append(f"GitHub {github_score:.0f}/100")

    if open_to_work:
        parts.append("actively looking")

    if notice <= 30:
        parts.append(f"available in {notice} days")
    elif notice <= 60:
        parts.append(f"notice {notice} days")

    loc_str = f"{location}, {country}" if country and country.lower() != 'india' else location
    if loc_str:
        parts.append(f"based in {loc_str}")

    concerns = []
    if yoe < 4:
        concerns.append(f"below JD exp range ({yoe}yr)")
    if response_rate < 0.15:
        concerns.append(f"low response rate ({response_rate:.0%})")
    if notice > 90:
        concerns.append(f"long notice ({notice} days)")

    all_comps = [j.get('company', '').lower() for j in career if j.get('company')]
    is_consulting = len(all_comps) > 0 and all(
        any(c in comp for c in CONSULTING_COMPANIES) for comp in all_comps
    )
    if is_consulting:
        concerns.append("consulting-only background")

    result = '; '.join(parts[:4]) + '.'
    if concerns:
        result += f" Concern: {', '.join(concerns[:2])}."

    return result
