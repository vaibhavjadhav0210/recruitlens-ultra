#!/usr/bin/env python3
import csv
import re
import sys
from pathlib import Path

REQUIRED_HEADER = ["candidate_id", "rank", "score", "reasoning"]
CANDIDATE_ID_PATTERN = re.compile(r"^CAND_[0-9]{7}$")
EXPECTED_DATA_ROWS = 100

def validate_submission(csv_path):
    errors = []
    path = Path(csv_path)
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            try:
                header = next(reader)
            except StopIteration:
                errors.append("File is empty.")
                return errors
            if header != REQUIRED_HEADER:
                errors.append(f"Header must be exactly: {','.join(REQUIRED_HEADER)}")
            data_rows = []
            for row in reader:
                if any(cell.strip() for cell in row):
                    data_rows.append(row)
    except OSError as e:
        errors.append(f"Cannot read file: {e}")
        return errors

    n = len(data_rows)
    if n != EXPECTED_DATA_ROWS:
        errors.append(f"Expected 100 data rows, found {n}.")

    seen_ids = set()
    seen_ranks = set()
    by_rank = []

    for i, cells in enumerate(data_rows):
        row_num = i + 2
        if len(cells) != 4:
            errors.append(f"Row {row_num}: expected 4 columns, got {len(cells)}.")
            continue
        row = dict(zip(REQUIRED_HEADER, cells))
        cid = row["candidate_id"].strip()
        rank_s = row["rank"].strip()
        score_s = row["score"].strip()

        if not CANDIDATE_ID_PATTERN.match(cid):
            errors.append(f"Row {row_num}: bad candidate_id '{cid}'.")
        elif cid in seen_ids:
            errors.append(f"Row {row_num}: duplicate candidate_id '{cid}'.")
        else:
            seen_ids.add(cid)

        try:
            rank = int(rank_s)
            if not 1 <= rank <= 100:
                errors.append(f"Row {row_num}: rank {rank} out of range.")
            elif rank in seen_ranks:
                errors.append(f"Row {row_num}: duplicate rank {rank}.")
            else:
                seen_ranks.add(rank)
        except ValueError:
            errors.append(f"Row {row_num}: rank must be integer.")
            rank = None

        try:
            score = float(score_s)
        except ValueError:
            errors.append(f"Row {row_num}: score must be float.")
            score = None

        if rank is not None and score is not None and cid:
            by_rank.append((rank, score, cid))

    missing = set(range(1, 101)) - seen_ranks
    if missing:
        errors.append(f"Missing ranks: {sorted(missing)}")

    by_rank.sort(key=lambda x: x[0])
    for i in range(len(by_rank) - 1):
        r1, s1, c1 = by_rank[i]
        r2, s2, c2 = by_rank[i + 1]
        if s1 < s2:
            errors.append(f"Score not non-increasing: rank {r1} ({s1}) < rank {r2} ({s2}).")
        if s1 == s2 and c1 > c2:
            errors.append(f"Tie-break failed at ranks {r1},{r2}: {c1} > {c2}.")

    return errors

def main():
    if len(sys.argv) != 2:
        print("Usage: python validate_submission.py <file>.csv")
        sys.exit(1)
    errors = validate_submission(sys.argv[1])
    if errors:
        print(f"Validation failed ({len(errors)} issues):")
        for e in errors:
            print(f"- {e}")
        sys.exit(1)
    print("Submission is valid.")

if __name__ == "__main__":
    main()
