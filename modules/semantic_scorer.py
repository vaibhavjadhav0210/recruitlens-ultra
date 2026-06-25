# modules/semantic_scorer.py
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Full job description text — pre-extracted key content
JD_TEXT = """
Senior AI Engineer production experience embeddings based retrieval systems 
sentence transformers openai embeddings BGE E5 vector databases pinecone weaviate 
qdrant milvus opensearch elasticsearch faiss hybrid search hybrid retrieval 
ranking matching NLP natural language processing information retrieval python 
evaluation frameworks NDCG MRR MAP A/B testing learning to rank LTR 
LLM fine tuning LoRA QLoRA PEFT distributed systems inference optimization 
recommendation system product company startup 5 to 9 years experience 
applied machine learning production deployment real users scale 
embedding drift index refresh retrieval quality regression 
evaluation infrastructure offline benchmarks online testing recruiter feedback 
candidate job matching talent intelligence platform series A startup
scrappy ship fast iterate product engineering code quality open source
Pune Noida India hybrid flexible
"""


def build_tfidf_scorer(candidates: list[dict]) -> callable:
    """
    Builds TF-IDF vectorizer on all candidate texts.
    Returns a function that scores a single candidate.
    """
    print("Building TF-IDF index...")

    def candidate_to_text(c: dict) -> str:
        """Convert candidate to searchable text blob."""
        parts = []
        p = c.get('profile', {})
        parts.append(p.get('headline', ''))
        parts.append(p.get('summary', ''))
        parts.append(p.get('current_title', ''))
        parts.append(p.get('current_industry', ''))

        for job in c.get('career_history', []):
            parts.append(job.get('title', ''))
            parts.append(job.get('description', ''))
            parts.append(job.get('industry', ''))

        for skill in c.get('skills', []):
            # Repeat skills by proficiency weight to boost them
            prof = skill.get('proficiency', 'beginner')
            multiplier = {'beginner': 1, 'intermediate': 2, 'advanced': 3, 'expert': 4}.get(prof, 1)
            parts.extend([skill.get('name', '')] * multiplier)

        for cert in c.get('certifications', []):
            parts.append(cert.get('name', ''))

        assessment_scores = c.get('redrob_signals', {}).get('skill_assessment_scores', {})
        for skill_name in assessment_scores:
            parts.append(skill_name)

        return ' '.join(p for p in parts if p)

    # Build corpus
    texts = [candidate_to_text(c) for c in candidates]

    # Fit TF-IDF vectorizer
    vectorizer = TfidfVectorizer(
        max_features=8000,
        ngram_range=(1, 2),
        stop_words='english',
        sublinear_tf=True
    )
    tfidf_matrix = vectorizer.fit_transform(texts)
    jd_vector = vectorizer.transform([JD_TEXT])

    # Compute all similarities at once (fast, vectorized)
    print("Computing semantic similarities...")
    similarities = cosine_similarity(jd_vector, tfidf_matrix)[0]

    # Return dict of candidate_id -> semantic score
    score_map = {}
    for i, c in enumerate(candidates):
        score_map[c['candidate_id']] = float(similarities[i])

    # Normalize to 0-1
    max_sim = max(score_map.values()) if score_map else 1.0
    min_sim = min(score_map.values()) if score_map else 0.0
    range_sim = max_sim - min_sim
    if range_sim > 0:
        score_map = {k: (v - min_sim) / range_sim for k, v in score_map.items()}

    print("Semantic scoring complete.")
    return score_map
