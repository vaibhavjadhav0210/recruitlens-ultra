# modules/skill_scorer.py
import re

# ===========================================================================
# SKILLS extracted from the Job Description — Senior AI Engineer role
# ===========================================================================

# MUST-HAVE skills (from JD "Things you absolutely need" section)
CRITICAL_SKILLS = {
    # Embeddings & retrieval
    'sentence-transformers', 'sentence transformers', 'embeddings', 'embedding',
    'openai embeddings', 'bge', 'e5', 'vector search', 'dense retrieval',
    'hybrid retrieval', 'hybrid search', 'retrieval', 'rag',
    # Vector databases
    'pinecone', 'weaviate', 'qdrant', 'milvus', 'faiss', 'opensearch',
    'elasticsearch', 'vector database', 'vector db', 'ann',
    # Core ML/AI
    'python', 'machine learning', 'ml', 'nlp', 'natural language processing',
    'information retrieval', 'ranking', 'search', 'recommendation',
    # Evaluation
    'ndcg', 'mrr', 'map', 'a/b testing', 'evaluation framework',
    'learning to rank', 'ltr',
}

# NICE-TO-HAVE skills (bonus points)
BONUS_SKILLS = {
    'lora', 'qlora', 'peft', 'fine-tuning', 'fine tuning', 'finetuning',
    'xgboost', 'lightgbm', 'reranking', 're-ranking', 'rerank',
    'distributed systems', 'inference optimization', 'open source',
    'pytorch', 'tensorflow', 'transformers', 'huggingface',
    'llm', 'large language model', 'gpt', 'bert', 'roberta',
    'spark', 'kafka', 'airflow', 'mlops', 'kubeflow',
    'docker', 'kubernetes', 'aws', 'gcp', 'azure',
    'postgresql', 'redis', 'mongodb',
}

# NEGATIVE signals (from JD "Things we explicitly do NOT want")
CONSULTING_COMPANIES = {
    'tcs', 'tata consultancy', 'infosys', 'wipro', 'accenture',
    'cognizant', 'capgemini', 'hcl', 'tech mahindra', 'mphasis',
    'hexaware', 'mindtree', 'l&t infotech', 'ltimindtree',
}

# Skills that are red flags when they dominate (wrong domain for this JD)
WRONG_DOMAIN_SKILLS = {
    'computer vision', 'object detection', 'image segmentation', 'yolo',
    'speech recognition', 'tts', 'asr', 'robotics', 'ros',
    'photoshop', 'illustrator', 'figma', 'ui design',
    'digital marketing', 'seo', 'social media',
    'accounting', 'finance', 'excel', 'powerpoint',
}

PROFICIENCY_WEIGHT = {'beginner': 0.3, 'intermediate': 0.6, 'advanced': 0.85, 'expert': 1.0}


def compute_skill_score(candidate: dict) -> float:
    """
    Returns skill score 0.0–1.0.
    Uses trust multiplier based on endorsements + duration + assessment scores.
    Penalizes wrong-domain skill dominance.
    """
    skills = candidate.get('skills', [])
    signals = candidate.get('redrob_signals', {})
    career = candidate.get('career_history', [])
    profile = candidate.get('profile', {})
    assessment_scores = signals.get('skill_assessment_scores', {})

    if not skills:
        return 0.0

    # Build skill lookup
    skill_map = {}
    for s in skills:
        name_lower = s['name'].lower().strip()
        skill_map[name_lower] = s

    def get_trust(skill_name: str, skill_obj: dict) -> float:
        """Trust score 0.0-1.0 based on endorsements, duration, assessment."""
        endorsements = skill_obj.get('endorsements', 0)
        duration = skill_obj.get('duration_months', 0)
        proficiency = PROFICIENCY_WEIGHT.get(skill_obj.get('proficiency', 'beginner'), 0.3)

        # Endorsement score (log scale, max at ~50 endorsements)
        endorse_score = min(endorsements / 50, 1.0) ** 0.5

        # Duration score (max at 36 months)
        duration_score = min(duration / 36, 1.0)

        # Assessment bonus from redrob platform
        assess_score = 0.0
        for assess_name, score in assessment_scores.items():
            if assess_name.lower() in skill_name or skill_name in assess_name.lower():
                assess_score = score / 100
                break

        # Combine: proficiency is base, trust multiplies it
        trust = proficiency * (0.4 + 0.3 * endorse_score + 0.2 * duration_score + 0.1 * assess_score)
        return min(trust, 1.0)

    # Score critical skills
    critical_score = 0.0
    critical_matched = 0
    for skill_keyword in CRITICAL_SKILLS:
        for name_lower, skill_obj in skill_map.items():
            if skill_keyword in name_lower or name_lower in skill_keyword:
                trust = get_trust(name_lower, skill_obj)
                critical_score += trust
                critical_matched += 1
                break

    # Normalize critical score (there are ~30+ critical skills, getting 12+ is excellent)
    critical_normalized = min(critical_score / 12, 1.0)

    # Score bonus skills
    bonus_score = 0.0
    for skill_keyword in BONUS_SKILLS:
        for name_lower, skill_obj in skill_map.items():
            if skill_keyword in name_lower or name_lower in skill_keyword:
                trust = get_trust(name_lower, skill_obj)
                bonus_score += trust * 0.5
                break
    bonus_normalized = min(bonus_score / 8, 1.0)

    # Wrong domain penalty
    wrong_domain_count = sum(
        1 for name_lower in skill_map
        if any(wd in name_lower for wd in WRONG_DOMAIN_SKILLS)
    )
    wrong_domain_ratio = wrong_domain_count / max(len(skills), 1)
    domain_penalty = 1.0 - (wrong_domain_ratio * 0.6)  # up to 60% penalty

    # Consulting-only career penalty (from JD: we explicitly do NOT want this)
    all_companies_lower = {job.get('company', '').lower() for job in career}
    consulting_only = all(
        any(cons in comp for cons in CONSULTING_COMPANIES)
        for comp in all_companies_lower if comp
    ) and len(all_companies_lower) > 0
    consulting_penalty = 0.7 if consulting_only else 1.0

    final = (0.75 * critical_normalized + 0.25 * bonus_normalized) * domain_penalty * consulting_penalty
    return min(max(final, 0.0), 1.0)
