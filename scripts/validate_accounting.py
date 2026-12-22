"""Verify seed data and answer-key coverage. Run from any directory."""
import csv
from collections import defaultdict
from pathlib import Path
import re
from validation_rules import (
    validate_answer_coverage,
    validate_answer_rows,
    validate_calculation,
    validate_manual_audit,
)
ROOT = Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as fp:
        return list(csv.DictReader(fp))
transactions = read("transactions.csv")
journal = read("journal-entries.csv")
master = {r["account"]: r["category"] for r in read("account-master.csv")}
ids = {(r["case"], r["id"]) for r in transactions}
assert len(ids) == len(transactions)
balances = defaultdict(lambda: defaultdict(int))
seen = set()
for r in journal:
    key = r["case"], r["id"]
    assert key in ids
    seen.add(key)
    n = int(r["amount"])
    assert n > 0 and r["debit"] in master and r["credit"] in master
    balances[r["case"]][r["debit"]] += n
    balances[r["case"]][r["credit"]] -= n
assert ids == seen
for case, b in balances.items():
    assert sum(b.values()) == 0
    assets = sum(v for k,v in b.items() if master[k] == "資産")
    liabilities_equity = -sum(v for k,v in b.items() if master[k] in ("負債","純資産"))
    profit = -sum(v for k,v in b.items() if master[k] in ("収益","費用"))
    assert all(v == 0 for k,v in b.items() if master[k] == "原価振替")
    assert assets == liabilities_equity + profit
    print(case, "assets", assets, "liabilities+equity before profit", liabilities_equity, "profit", profit)
b = balances["BK-3"]
assert b["現金"] == 145000 and b["売掛金"] == 4000 and b["繰越商品"] == 8000
assert b["仕入"] == 12000 and -b["売上"] == 21000 and b["水道光熱費"] == 2000
assert 10-4-2 == 4 and 4*2000 == 8000
assert sum(int(r["amount"]) for r in journal if r["case"]=="BK-3" and r["id"]!="T308") == 196000
assert -b["借入金"] == 50000 and -b["資本金"] == 100000
g = balances["BK-GROUP"]
assert g["普通預金"] == 212000 and g["のれん"] == 8000 and g["子会社株式"] == 0
assert -g["資本金"] == 200000 and -g["非支配株主持分"] == 20000
assert 88000-100000*80//100 == 8000
i = balances["BK-2I"]
assert i["製品"] == 24000 and i["売上原価"] == 36000
assert i["仕掛品"] == i["材料"] == 0
assert (30000+20000+10000)//100 == 600
answer_rows = read("answer-keys.csv")
answer_ids = validate_answer_rows(answer_rows)
answers = {r["id"]: r["answer"] for r in answer_rows}
answer_units = {r["id"]: r["unit"] for r in answer_rows}
seed_answers = {key: int(answers[key]) for key in ("Q001-1", "Q001-2", "Q001-3")}
validate_calculation(seed_answers, {"Q001-1":50000,"Q001-2":6*3500-6*2000-2000,"Q001-3":7000-3000}, "Q001 seed answers")
assert "利益変化なし" in answer_units["Q001-1"], "Q001-1 key must also state that profit is unchanged"
assert "新たな売上0円" in answer_units["Q001-3"], "Q001-3 key must also state that collection creates no new revenue"
article_ids = []
for path in (ROOT / "blog" / "posts").glob("*.html"):
    article_ids.extend(re.findall(r'\bid="(q\d{3}-\d+)"', path.read_text(encoding="utf-8")))
article_ids = ["Q001-" + qid.split("-", 1)[1] if qid.startswith("q001-") else qid for qid in article_ids]
assert len(article_ids) == 215, f"expected 215 quiz IDs, found {len(article_ids)}"
validate_answer_coverage(article_ids, answer_ids)
exercise_audit = read("exercise-validation.csv")
validate_manual_audit(article_ids, exercise_audit)
print("PASS:",len(ids),"transactions,",len(journal),"journal pairs; seed balances,",len(answers),"article answers, and",len(exercise_audit),"independently reviewed quiz answers")
