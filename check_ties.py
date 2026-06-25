import csv
with open('V4Vin.csv') as f:
    rows = list(csv.DictReader(f))
for i in range(len(rows)-1):
    s1 = float(rows[i]['score'])
    s2 = float(rows[i+1]['score'])
    if abs(s1-s2) < 0.0001:
        print(f"Tie at {rows[i]['rank']},{rows[i+1]['rank']}: {rows[i]['candidate_id']}({s1:.6f}) vs {rows[i+1]['candidate_id']}({s2:.6f})")
