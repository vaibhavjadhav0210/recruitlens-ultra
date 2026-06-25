import csv
with open('V4Vin.csv') as f:
    rows = list(csv.DictReader(f))

# Check ties with full precision
for i in range(len(rows)-1):
    r1, r2 = int(rows[i]['rank']), int(rows[i+1]['rank'])
    s1, s2 = float(rows[i]['score']), float(rows[i+1]['score'])
    c1, c2 = rows[i]['candidate_id'], rows[i+1]['candidate_id']
    if s1 == s2:
        print(f"EXACT tie {r1},{r2}: {c1}({s1}) vs {c2}({s2}) -- c1>c2={c1>c2}, expected={'OK' if c1<=c2 else 'FAIL'}")
    elif abs(s1-s2) < 0.0005:
        print(f"NEAR tie {r1},{r2}: {c1}({s1}) vs {c2}({s2}) diff={s1-s2}")
