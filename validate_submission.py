# validate_submission.py
"""
Validates submission.csv against hackathon requirements.
Run: python validate_submission.py submission.csv
"""
import csv
import sys

def validate(path):
    errors = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    # Check column names
    required_cols = {'candidate_id', 'rank', 'score', 'reasoning'}
    actual_cols = set(reader.fieldnames or [])
    missing = required_cols - actual_cols
    if missing:
        errors.append(f"Missing columns: {missing}")

    if len(rows) != 100:
        errors.append(f"Row count: expected 100, got {len(rows)}")

    ranks = [int(r['rank']) for r in rows]
    if ranks != list(range(1, 101)):
        errors.append(f"Ranks are not 1-100 in order. Got: {ranks[:5]}...")

    scores = [float(r['score']) for r in rows]
    for i in range(1, len(scores)):
        if scores[i] > scores[i-1] + 0.0001:
            errors.append(f"Score not non-increasing at rank {i+1}: {scores[i]} > {scores[i-1]}")
            break

    ids = [r['candidate_id'] for r in rows]
    if len(ids) != len(set(ids)):
        errors.append("Duplicate candidate_ids found!")

    for r in rows:
        if not r.get('reasoning','').strip():
            errors.append(f"Empty reasoning for rank {r['rank']}")
            break

    if errors:
        print("❌ VALIDATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("✅ submission.csv is VALID!")
        print(f"   Rows: {len(rows)}, Ranks: 1-100, Scores: {scores[0]:.4f} → {scores[-1]:.4f}")

if __name__ == '__main__':
    validate(sys.argv[1] if len(sys.argv) > 1 else 'submission.csv')
