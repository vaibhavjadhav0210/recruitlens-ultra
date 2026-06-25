# modules/loader.py
import json
import pandas as pd
from pathlib import Path
from tqdm import tqdm

def load_candidates(jsonl_path: str) -> list[dict]:
    """Load all candidates from JSONL file."""
    candidates = []
    path = Path(jsonl_path)
    with open(path, 'r', encoding='utf-8') as f:
        for line in tqdm(f, desc="Loading candidates", total=100000):
            line = line.strip()
            if line:
                candidates.append(json.loads(line))
    print(f"Loaded {len(candidates)} candidates.")
    return candidates
