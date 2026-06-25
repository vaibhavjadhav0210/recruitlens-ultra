# modules/skill_gap.py
"""Skill gap analysis: what the talent pool is missing vs the JD."""

JD_REQUIRED_SKILLS = [
    'embeddings', 'sentence-transformers', 'faiss', 'vector database',
    'pinecone', 'weaviate', 'qdrant', 'milvus', 'elasticsearch',
    'hybrid search', 'retrieval', 'ranking', 'nlp', 'python',
    'ndcg', 'mrr', 'evaluation', 'a/b testing', 'learning to rank',
]

JD_NICE_SKILLS = [
    'lora', 'qlora', 'peft', 'fine-tuning', 'xgboost', 'lightgbm',
    'reranking', 'pytorch', 'transformers', 'huggingface', 'llm',
    'distributed systems', 'mlops', 'docker', 'kubernetes',
]


def analyze_skill_gap(candidates: list) -> dict:
    """
    Analyze what skills the candidate pool has vs what the JD requires.
    Returns a skill coverage and gap summary.
    """
    all_skills = {}
    for c in candidates:
        for s in c.get('skills', []):
            name = s.get('name', '').lower()
            if not name:
                continue
            prof = s.get('proficiency', 'beginner')
            if name not in all_skills:
                all_skills[name] = {'count': 0, 'advanced_count': 0}
            all_skills[name]['count'] += 1
            if prof in ('advanced', 'expert'):
                all_skills[name]['advanced_count'] += 1

    total = max(len(candidates), 1)

    required_coverage = {}
    for skill in JD_REQUIRED_SKILLS:
        matches = [
            (name, data) for name, data in all_skills.items()
            if skill in name or name in skill
        ]
        if matches:
            best = max(matches, key=lambda x: x[1]['count'])
            required_coverage[skill] = {
                'coverage_pct': round(best[1]['count'] / total * 100, 1),
                'advanced_pct': round(best[1]['advanced_count'] / total * 100, 1),
            }
        else:
            required_coverage[skill] = {'coverage_pct': 0.0, 'advanced_pct': 0.0}

    top_skills = sorted(all_skills.items(), key=lambda x: x[1]['count'], reverse=True)[:20]
    gaps = [
        skill for skill, data in required_coverage.items()
        if data['coverage_pct'] < 20
    ]

    return {
        'required_coverage': required_coverage,
        'top_skills_in_pool': [(name, data['count']) for name, data in top_skills],
        'critical_gaps': gaps,
        'total_candidates_analyzed': total,
    }
