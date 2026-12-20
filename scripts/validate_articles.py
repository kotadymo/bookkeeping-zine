"""Static quality checks for all 70 Blogger article fragments.

This checks source structure, metadata, character count, quiz interactions, and
CSS class references. It does not replace browser/Blogger rendering checks.
"""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
POSTS = ROOT / "blog" / "posts"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.root_count = 0
        self.visible = []
        self.classes = set()
        self.ids = set()
        self.questions = []
        self.answer_details = 0
        self.summaries = 0
        self.links = 0
        self.images = 0
        self.h2 = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        self.classes.update(classes)
        assert tag not in {"script", "style", "html", "body", "h1", "iframe"}, f"forbidden tag: {tag}"
        if not self.stack:
            assert tag == "div" and "bookkeeping-series-article" in classes, "article must have one wrapper"
            self.root_count += 1
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"duplicate id: {attrs['id']}"
            self.ids.add(attrs["id"])
        if "quiz-question" in classes:
            self.questions.append({"id": attrs.get("id"), "details_before_close": 0, "has_ai": False})
        if "quiz-answer" in classes:
            self.answer_details += 1
            assert tag == "details", "quiz-answer must use details"
            assert self.questions, "answer details must belong to a quiz question"
            self.questions[-1]["details_before_close"] += 1
        if tag == "summary":
            assert self.stack and self.stack[-1] == "details", "summary must be inside details"
            self.summaries += 1
        if tag == "th":
            assert attrs.get("scope") in ("col", "row"), "table header needs scope"
        if tag == "img":
            self.images += 1
            assert attrs.get("alt") and attrs.get("src"), "images need alt and src"
        if tag == "a":
            self.links += 1
            assert attrs.get("href", "").startswith("https://"), "links must use HTTPS"
        if tag == "h2":
            self.h2 += 1
        if tag == "h3":
            assert self.h2, "h3 cannot precede h2"
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        assert self.stack and self.stack[-1] == tag, f"unbalanced </{tag}>; stack={self.stack[-6:]}"
        self.stack.pop()

    def handle_data(self, data):
        self.visible.append(data)
        if self.questions and "dialogue-line--ai" in data:
            self.questions[-1]["has_ai"] = True


def stripped_visible_body(text):
    marker = re.search(r"参考資料|参考文献", text)
    if marker:
        text = text[:marker.start()]
    return len(re.sub(r"\s", "", text))


files = sorted(POSTS.glob("*.html"))
assert len(files) == 70, f"expected 70 files, found {len(files)}"
assert [p.name[:4] for p in files] == [f"{n:03d}-" for n in range(1, 71)], "episode numbering gap or duplicate"
css = (ROOT / "blog/assets/bookkeeping-series.css").read_text(encoding="utf-8")
css_classes = set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", css))
titles = Counter()
permalinks = Counter()
counts = []
total_questions = 0

for path in files:
    source = path.read_text(encoding="utf-8")
    assert not re.search(r"<h[23][^>]*>[^<]*<</h[23]>", source), f"truncated heading: {path.name}"
    assert not re.search(r"(?m)^(?:d|i)$", source), f"stray single-letter line: {path.name}"
    parser = ArticleParser()
    parser.feed(source)
    parser.close()
    assert not parser.stack and parser.root_count == 1, f"unclosed tags or wrapper count: {path.name}"
    assert parser.answer_details == parser.summaries == len(parser.questions), f"answer details/summaries mismatch: {path.name}"
    assert parser.images == 0, f"unexpected image reference: {path.name}"
    episode = int(path.name[:3])
    assert len(parser.questions) >= 3, f"fewer than 3 quizzes: {path.name}"
    expected_id_prefix = f"q{episode:03d}-"
    for qno, question in enumerate(parser.questions, 1):
        assert question["id"] == expected_id_prefix + str(qno), f"quiz IDs must be sequential in {path.name}: {question['id']}"
        assert question["details_before_close"] == 1, f"quiz needs one folded answer: {question['id']}"
        block = source.split(f'id="{question["id"]}"', 1)[1].split("</details>", 1)[0]
        prompt = block.split("<details", 1)[0]
        answer = block.split("<details", 1)[1]
        assert "dialogue-line--ai" in prompt, f"Navi's question is not in dialogue form: {question['id']}"
        assert not re.search(r"(?:正解|答え|解答)\s*[：:]", prompt), f"answer leaks into prompt: {question['id']}"
        assert "<summary>" in answer, f"missing summary: {question['id']}"
        assert "dialogue-line--maki" in answer and "dialogue-line--ai" in answer, f"answer lacks dialogue: {question['id']}"
    total_questions += len(parser.questions)
    text = "".join(parser.visible)
    count = stripped_visible_body(text)
    counts.append((episode, count))
    assert 3000 <= count <= 6000, f"visible body length {count}: {path.name}"
    for field, value in (("記事番号", f"{episode:03d}"), ("ファイル名", path.name), ("パーマリンク", path.stem)):
        assert f"{field}: {value}" in source, f"metadata mismatch {field}: {path.name}"
    for field in ("タイトル:", "ラベル:", "適用年度:"):
        assert field in source, f"missing metadata {field}: {path.name}"
    title = re.search(r"^タイトル:\s*(.+)$", source, re.M).group(1)
    permalink = re.search(r"^パーマリンク:\s*(.+)$", source, re.M).group(1)
    titles[title] += 1
    permalinks[permalink] += 1
    next_section = "シリーズの結び" if episode == 70 else "次回予告"
    for required in ("今日の振り返り", next_section, "参考資料"):
        assert required in text, f"missing required section {required}: {path.name}"
    numbered_sections = [int(n) for n in re.findall(r"<h2[^>]*>\s*(\d+)\.", source)]
    assert numbered_sections == list(range(1, len(numbered_sections) + 1)), f"section numbering is not sequential: {path.name}: {numbered_sections}"
    assert re.search(r"<!-- アイキャッチ挿入位置 -->\s*<h2>", source), f"eyecatch marker missing: {path.name}"
    assert not re.search(r"\b(?:TODO|FIXME|TBD|PLACEHOLDER|仮原稿)\b", source, re.I), f"unfinished marker: {path.name}"
    assert parser.classes <= css_classes, f"CSS classes missing for {path.name}: {sorted(parser.classes - css_classes)}"

assert all(v == 1 for v in titles.values()), f"duplicate titles: {[k for k,v in titles.items() if v>1]}"
assert all(v == 1 for v in permalinks.values()), f"duplicate permalinks: {[k for k,v in permalinks.items() if v>1]}"
assert total_questions == 215, f"expected 215 quizzes, found {total_questions}"
print(f"PASS: {len(files)} articles, {total_questions} quizzes, body chars total={sum(c for _,c in counts)}, mean={sum(c for _,c in counts)//len(counts)}, min={min(counts,key=lambda x:x[1])}, max={max(counts,key=lambda x:x[1])}")
print("Static HTML structure, metadata, quiz folding, visible lengths, and CSS class references passed.")
