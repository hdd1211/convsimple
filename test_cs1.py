import json
import os

q_dir = r"..\questionCS1"
t_dir = r"..\testcasesCS1"

with open(os.path.join(q_dir, "974.json"), "r", encoding="utf-8") as f:
    q = json.load(f)

with open(os.path.join(t_dir, "974.json"), "r", encoding="utf-8") as f:
    t = json.load(f)

print(q["problemName"])
tests = []
for k, v in t.items():
    if k.startswith("in_"):
        idx = k[3:]
        out_k = "out_" + idx
        if out_k in t:
            tests.append((v, t[out_k]))

print(f"Found {len(tests)} tests.")
