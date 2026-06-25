# RecruitLens Ultra
## India.Runs Hackathon | Data & AI Challenge: Intelligent Candidate Discovery

### Setup

```bash
pip install -r requirements.txt
```

### Run Ranking

```bash
python rank.py --candidates candidates.jsonl --out submission.csv
```

### Validate Submission

```bash
python validate_submission.py submission.csv
```

### Demo UI (Streamlit)

```bash
streamlit run app.py
```

### Architecture

7-signal multi-layer ranking engine:
- Skills Match (30%) — Trust-multiplied with endorsements + duration + assessment scores
- Semantic Fit (18%) — TF-IDF similarity to job description
- Behavioral Signals (18%) — All 23 Redrob platform signals
- Career Quality (15%) — Product company experience, growth trajectory
- Experience Fit (10%) — Bell-curve around JD's 5-9yr sweet spot
- Location (5%) — Pune/Noida preferred
- Education (4%) — Institution tier + field relevance

Runtime: ~2-3 minutes for 100K candidates | CPU only | No API calls
