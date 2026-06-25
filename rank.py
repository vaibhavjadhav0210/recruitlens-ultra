# rank.py
"""
RecruitLens Ultra — Main Ranking Script
India.Runs Hackathon | Data & AI Challenge: Intelligent Candidate Discovery

Usage:
    python rank.py --candidates candidates.jsonl --out submission.csv

Runtime: ~2-3 minutes for 100K candidates on CPU
Memory: ~4-6 GB RAM
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from tqdm import tqdm

# Import all modules
from modules.loader import load_candidates
from modules.honeypot import check_honeypot
from modules.skill_scorer import compute_skill_score
from modules.career_scorer import compute_career_score
from modules.experience_scorer import compute_experience_score
from modules.behavioral_scorer import compute_behavioral_score
from modules.location_scorer import compute_location_score
from modules.education_scorer import compute_education_score
from modules.semantic_scorer import build_tfidf_scorer
from modules.aggregator import compute_final_score
from modules.reasoner import generate_reasoning


def candidate_sort_id(candidate_id: str) -> int:
    try:
        return int(candidate_id.split('_')[1])
    except (IndexError, ValueError):
        return 10**12


def submission_sort_key(result: dict) -> tuple[float, int]:
    # Match the precision written to CSV so rounded ties are deterministic.
    return (-round(float(result['score']), 4), candidate_sort_id(result['candidate_id']))


def main():
    parser = argparse.ArgumentParser(description='RecruitLens Ultra Ranker')
    parser.add_argument('--candidates', required=True, help='Path to candidates.jsonl')
    parser.add_argument('--out', required=True, help='Output CSV path')
    args = parser.parse_args()

    start_time = time.time()
    print("=" * 60)
    print("🎯 RecruitLens Ultra — Starting ranking pipeline")
    print("=" * 60)

    # -----------------------------------------------------------------------
    # STAGE 1: Load candidates
    # -----------------------------------------------------------------------
    candidates = load_candidates(args.candidates)

    # -----------------------------------------------------------------------
    # STAGE 2: Build semantic index (TF-IDF, vectorized — fast)
    # -----------------------------------------------------------------------
    semantic_scores = build_tfidf_scorer(candidates)

    # -----------------------------------------------------------------------
    # STAGE 3: Score each candidate
    # -----------------------------------------------------------------------
    print("\n📊 Scoring all candidates...")
    results = []
    honeypot_count = 0
    skipped_count = 0

    for candidate in tqdm(candidates, desc="Scoring"):
        cid = candidate['candidate_id']

        # Honeypot detection first — honeypots get score 0
        is_honeypot, hp_reason = check_honeypot(candidate)
        if is_honeypot:
            honeypot_count += 1
            results.append({
                'candidate_id': cid,
                'score': 0.001,  # Very low but non-zero so it appears in rankings if needed
                'is_honeypot': True,
                'scores': {},
                'reasoning': f"FLAGGED: {hp_reason}"
            })
            continue

        # Compute all signal scores
        scores = {
            'skill':      compute_skill_score(candidate),
            'semantic':   semantic_scores.get(cid, 0.0),
            'behavioral': compute_behavioral_score(candidate),
            'career':     compute_career_score(candidate),
            'experience': compute_experience_score(candidate),
            'location':   compute_location_score(candidate),
            'education':  compute_education_score(candidate),
        }

        final_score = compute_final_score(scores)

        results.append({
            'candidate_id': cid,
            'score': final_score,
            'is_honeypot': False,
            'scores': scores,
            'reasoning': None  # Generated later for top 100 only
        })

    print(f"\n🛡️  Honeypots detected and excluded: {honeypot_count}")

    # -----------------------------------------------------------------------
    # STAGE 4: Sort and select top 100
    # -----------------------------------------------------------------------
    print("\n📋 Selecting top 100 candidates...")
    valid_results = [r for r in results if not r['is_honeypot']]
    # Sort by rounded score descending, then candidate_id ascending for deterministic submission tie-breaking.
    valid_results.sort(key=submission_sort_key)
    top_100 = valid_results[:100]

    # -----------------------------------------------------------------------
    # STAGE 5: Generate reasoning for top 100
    # -----------------------------------------------------------------------
    print("\n✍️  Generating reasoning for top 100...")
    cid_to_candidate = {c['candidate_id']: c for c in candidates}

    for rank_idx, result in enumerate(top_100):
        cid = result['candidate_id']
        candidate = cid_to_candidate[cid]
        result['reasoning'] = generate_reasoning(
            candidate=candidate,
            score=result['score'],
            score_breakdown=result['scores'],
            rank=rank_idx + 1
        )

    # -----------------------------------------------------------------------
    # STAGE 6: Normalize scores to be non-increasing
    # -----------------------------------------------------------------------
    # Scores are already sorted descending. Ensure strict non-increasing.
    for i in range(1, len(top_100)):
        if top_100[i]['score'] > top_100[i-1]['score']:
            top_100[i]['score'] = top_100[i-1]['score']
    # Re-sort to maintain correct tie-breaking order after any fixup
    top_100.sort(key=submission_sort_key)

    # -----------------------------------------------------------------------
    # STAGE 7: Write submission CSV
    # -----------------------------------------------------------------------
    print(f"\n💾 Writing submission to {args.out}...")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['candidate_id', 'rank', 'score', 'reasoning'])
        for rank_num, result in enumerate(top_100, start=1):
            writer.writerow([
                result['candidate_id'],
                rank_num,
                f"{result['score']:.4f}",
                result.get('reasoning', '')
            ])

    elapsed = time.time() - start_time
    print(f"\n✅ Done! Ranked {len(candidates)} candidates in {elapsed:.1f} seconds.")
    print(f"📄 Output: {args.out}")
    print(f"🛡️  Honeypots excluded: {honeypot_count}")
    print(f"🥇 Top candidate: {top_100[0]['candidate_id']} (score: {top_100[0]['score']:.4f})")
    print(f"💯 Rank 100 candidate: {top_100[99]['candidate_id']} (score: {top_100[99]['score']:.4f})")
    print("\n🎯 Run validate_submission.py to check your CSV before submitting!")


if __name__ == '__main__':
    main()
