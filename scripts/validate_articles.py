"""Static HTML fragment checks (not a browser rendering test)."""
from pathlib import Path
from html.parser import HTMLParser
import re
ROOT=Path(__file__).resolve().parents[1]
class Validator(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]; self.visible=[]; self.classes=set(); self.ids=set()
        self.details=0; self.summaries=0; self.root=0; self.h2=0
    def handle_starttag(self, tag, attrs):
        a=dict(attrs); cs=a.get("class","").split(); self.classes.update(cs)
        assert tag not in ("script","style","html","body","h1","iframe")
        if not self.stack:
            assert tag=="div" and "bookkeeping-series-article" in cs
            self.root+=1
        if "id" in a:
            assert a["id"] not in self.ids
            self.ids.add(a["id"])
        if tag=="h2": self.h2+=1
        if tag=="h3": assert self.h2
        if tag=="details": self.details+=1
        if tag=="summary":
            assert self.stack[-1]=="details"
            self.summaries+=1
        if tag=="th": assert a.get("scope") in ("col","row")
        if tag=="img": assert a.get("alt") and a.get("src")
        if tag=="a": assert a.get("href","").startswith("https://")
        if tag not in ("img","br","hr","wbr","input","meta","link"): self.stack.append(tag)
    def handle_endtag(self,tag):
        assert self.stack and self.stack[-1]==tag, (tag,self.stack)
        self.stack.pop()
    def handle_data(self,data): self.visible.append(data)
files=list((ROOT/"blog/posts").glob("*.html"))
assert [p.name for p in files] == ["001-bookkeeping-introduction.html"], "first phase must contain only episode 001"
css=(ROOT/"blog/assets/bookkeeping-series.css").read_text(encoding="utf-8")
for p in files:
    src=p.read_text(encoding="utf-8")
    parser=Validator(); parser.feed(src); parser.close()
    assert not parser.stack and parser.root==1
    chars=len(re.sub(r"\s","", "".join(parser.visible)))
    assert 3000<=chars<=6000
    assert parser.details==parser.summaries==3
    assert re.search(r"<!-- アイキャッチ挿入位置 -->\s*<h2>",src)
    for field in ("記事番号: 001","タイトル: 【簿記】","ファイル名: "+p.name,"パーマリンク: "+p.stem,"ラベル:","適用年度:"):
        assert field in src
    assert all(("."+c) in css for c in parser.classes)
    print("PASS",p.name,chars,"visible non-whitespace characters;",parser.details,"answers; classes, structure and metadata")
