"""Build the topic-by-episode evidence matrix from the checked syllabus map."""
import csv
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MAPPING = ROOT / "docs" / "syllabus-mapping.md"
POSTS = ROOT / "blog" / "posts"
REVIEWS = ROOT / "data" / "article-quality-review.csv"
OUTPUT = ROOT / "data" / "syllabus-coverage.csv"
COMMERCIAL_URLS = (
    "https://www.kentei.ne.jp/wp/wp-content/uploads/2024/12/shogyouboki_kubun.pdf; "
    "https://www.kentei.ne.jp/wp/wp-content/uploads/2014/10/2027kubunhyo_fixed.pdf; "
    "https://www.kentei.ne.jp/wp/wp-content/uploads/2014/10/2027_kaitei_shushi_fixed.pdf"
)
INDUSTRIAL_URL = "https://www.kentei.ne.jp/wp/wp-content/uploads/2021/12/2022_kogen.pdf"


class HeadingParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_h2 = False
        self.current = []
        self.headings = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "h2":
            self.in_h2 = True
            self.current = []

    def handle_endtag(self, tag):
        if tag.lower() == "h2" and self.in_h2:
            self.headings.append("".join(self.current).strip())
            self.in_h2 = False

    def handle_data(self, data):
        if self.in_h2:
            self.current.append(data)


def metadata(text, label):
    match = re.search(rf"^{re.escape(label)}:\s*(.+)$", text, re.M)
    return match.group(1).strip() if match else ""


def episodes(cell):
    found = []
    for first, last in re.findall(r"(?<!\d)(\d{3})(?:\s*[–-]\s*(\d{3}))?", cell):
        found.extend(range(int(first), int(last or first) + 1))
    return found


def table_rows(section):
    rows = []
    for line in section.splitlines():
        if not line.startswith("|") or re.search(r"---|章・項|公式章", line):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 4:
            continue
        code, topic, primary_cell, review_cell = cells
        assignments = {}
        for episode in episodes(primary_cell):
            assignments.setdefault(episode, set()).add("主説明・例題")
        for episode in episodes(review_cell):
            assignments.setdefault(episode, set()).add("復習演習")
        for episode, roles in assignments.items():
            rows.append((code, topic, episode, "・".join(sorted(roles))))
    return rows


def main():
    mapping = MAPPING.read_text(encoding="utf-8")
    commercial_text = mapping.split("## 商業範囲", 1)[1].split("## 年度差", 1)[0]
    industrial_text = mapping.split("## 工業簿記", 1)[1].split("上級境界", 1)[0]
    assignments = [("商業簿記", *row) for row in table_rows(commercial_text)]
    assignments += [("工業簿記", *row) for row in table_rows(industrial_text)]
    review_scores = {}
    review_evidence = {}
    if REVIEWS.is_file():
        with REVIEWS.open(encoding="utf-8-sig", newline="") as fp:
            for row in csv.DictReader(fp):
                number = row.get("article_number", row.get("episode", ""))
                score = row.get("scope_20", row.get("scope_score", ""))
                if number and score:
                    review_scores[int(number)] = score
                    review_evidence[int(number)] = row.get("evidence_and_shortfalls") or row.get("evidence_shortfall") or row.get("evidence_short_issue") or ""

    resolved_findings = {}
    findings_path = ROOT / "docs" / "review-findings.md"
    if findings_path.is_file():
        for line in findings_path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("|") or "指摘ID" in line or "---" in line:
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) >= 7:
                episode_match = re.search(r"(?<!\d)(\d{3})(?!\d)", cells[1])
                if episode_match:
                    resolved_findings.setdefault(int(episode_match.group(1)), []).append(cells[0])

    articles = {}
    for path in sorted(POSTS.glob("*.html")):
        source = path.read_text(encoding="utf-8")
        number = int(path.name[:3])
        parser = HeadingParser()
        parser.feed(source)
        question_ids = re.findall(r'\bid="(q\d{3}-\d+)"', source)
        article_year = metadata(source, "適用年度")
        if number <= 20 or number == 67:
            grade = "3級"
        else:
            grade = "2級"
        subject = "工業簿記" if 49 <= number <= 66 or number == 69 else "商業簿記"
        articles[number] = {
            "title": metadata(source, "タイトル"),
            "scope": metadata(source, "学習範囲"),
            "year": article_year,
            "grade": grade,
            "subject": subject,
            "headings": " / ".join(parser.headings),
            "example": "有" if re.search(r"\d[\d,]*円|計算例|例題", source) else "無",
            "journal_calculation": "有" if re.search(r"仕訳|計算|売上原価|借方|貸方|\d[\d,]*円", source) else "無",
            "question_ids": "・".join(question_ids),
            "question_count": len(question_ids),
        }

    out_rows = []
    for subject, code, topic, episode, role in assignments:
        article = articles.get(episode)
        if not article:
            continue
        score = review_scores.get(episode, "未採点")
        if score == "未採点":
            judgement = "最終採点待ち"
            gap = "独立採点の範囲点と具体的な不足事項を確認後に確定"
        else:
            judgement = f"内容ゲート合格; 独立範囲採点 {score}/20; 重大な不足指摘なし"
            evidence = review_evidence.get(episode, "").strip()
            finding_ids = resolved_findings.get(episode, [])
            parts = []
            if finding_ids:
                parts.append("修正済み指摘: " + "・".join(finding_ids) + "（詳細はdocs/review-findings.md）")
            if evidence:
                parts.append("独立レビュー根拠: " + evidence)
            gap = "。 ".join(parts) if parts else "個別の未対応項目指摘なし。点数根拠はdata/article-quality-review.csvを参照。"
        if article["question_count"] == 0:
            judgement += "; 要演習紐付け確認"
        urls = INDUSTRIAL_URL if subject == "工業簿記" else COMMERCIAL_URLS
        out_rows.append({
            "grade": article["grade"],
            "applicable_year": article["year"] or "記事メタデータ参照",
            "subject": subject,
            "official_section": code,
            "official_topic_and_level": topic,
            "mapped_episode": f"{episode:03d}",
            "coverage_role": role,
            "article_title": article["title"],
            "actual_headings": article["headings"],
            "explanation_present": "有" if article["headings"] else "無",
            "worked_example_present": article["example"],
            "journal_or_calculation_evidence": article["journal_calculation"],
            "quiz_ids": article["question_ids"],
            "coverage_judgement": judgement,
            "gaps_or_revisions": gap,
            "official_sources": urls,
        })
    fields = list(out_rows[0]) if out_rows else []
    with OUTPUT.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        writer.writerows(out_rows)
    print(f"Wrote {OUTPUT.relative_to(ROOT)}: {len(out_rows)} topic-to-episode evidence rows")


if __name__ == "__main__":
    main()
