"""Check the four year-specific supplementary mock-exam pairs."""
import csv
from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SUPPLEMENTS = ROOT / "blog" / "supplements"
AUDIT = ROOT / "data" / "mock-exam-validation.csv"
SETS = [
    ("3級 2026年度", "mock-3kyu-2026-questions.md", "mock-3kyu-2026-solutions.md", 3, 60, "3題以内"),
    ("3級 2027年度", "mock-3kyu-2027-questions.md", "mock-3kyu-2027-solutions.md", 3, 60, "3題以内"),
    ("2級 2026年度", "bookkeeping-grade2-2026-problems.md", "bookkeeping-grade2-2026-answers.md", 5, 90, "5題以内"),
    ("2級 2027年度", "bookkeeping-grade2-2027-problems.md", "bookkeeping-grade2-2027-answers.md", 5, 90, "5題以内"),
]

for label, problem_name, solution_name, max_questions, minutes, official_question_text in SETS:
    problem_path = SUPPLEMENTS / problem_name
    solution_path = SUPPLEMENTS / solution_name
    assert problem_path.is_file(), f"missing problem file for {label}: {problem_name}"
    assert solution_path.is_file(), f"missing solution file for {label}: {solution_name}"
    problem = problem_path.read_text(encoding="utf-8")
    solution = solution_path.read_text(encoding="utf-8")
    sections = re.findall(r"^## 第\d+[題問][^\n]*（(\d+)点）\s*$", problem, flags=re.M)
    assert 1 <= len(sections) <= max_questions, f"{label}: question count outside official maximum"
    assert sum(map(int, sections)) == 100, f"{label}: custom points must add to 100"
    assert f"{minutes}分" in problem and "70%以上" in problem, f"{label}: time/pass reference is missing"
    assert official_question_text in problem, f"{label}: official question-count limit is missing"
    assert "独自" in problem and "配点" in problem, f"{label}: custom scoring must be identified"
    assert solution_name != problem_name, f"{label}: question and solution files must be separate"
    assert solution_name in solution or problem_name in solution, f"{label}: solution file does not link to its question file"
    assert "解答" in solution and "解説" in solution, f"{label}: answer/explanation section is missing"

# The annual paper-instrument boundary must remain visible in all four sets.
g3_2026 = (SUPPLEMENTS / SETS[0][1]).read_text(encoding="utf-8")
g3_2027 = (SUPPLEMENTS / SETS[1][1]).read_text(encoding="utf-8")
g2_2026 = (SUPPLEMENTS / SETS[2][1]).read_text(encoding="utf-8")
g2_2027 = (SUPPLEMENTS / SETS[3][1]).read_text(encoding="utf-8")
assert "約束手形" in g3_2026 and "小切手" in g3_2026
assert "2027年度" in g3_2027 and "出題しません" in g3_2027 and "小切手" in g3_2027
assert "手形" in g2_2026 and "2027年度" in g2_2027 and "含めていません" in g2_2027

assert AUDIT.is_file(), f"missing independent mock audit: {AUDIT.relative_to(ROOT)}"
with AUDIT.open(encoding="utf-8", newline="") as fp:
    audit_rows = list(csv.DictReader(fp))
expected_audit_counts = {
    "3級-2026": 15,
    "3級-2027": 14,
    "2級-2026": 18,
    "2級-2027": 16,
}
assert len(audit_rows) == 63, f"expected 63 independently audited mock items, found {len(audit_rows)}"
assert len({row["question_id"] for row in audit_rows}) == 63, "duplicate independent mock-audit ID"
assert Counter(row["exam"] for row in audit_rows) == Counter(expected_audit_counts), "mock-audit item count mismatch"
for row in audit_rows:
    assert row["independently_derived_key_results"].strip(), f"missing independent result: {row['question_id']}"
    assert row["comparison_result"] == "match", f"unresolved mock mismatch: {row['question_id']}"
    assert row["year_range_caveat"].strip(), f"missing year/range premise: {row['question_id']}"
print(f"PASS: four year-specific mock-exam pairs, official time/count limits, custom points, paper-year boundary, and {len(audit_rows)} independently matched items")
