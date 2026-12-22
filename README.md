# 簿記シリーズ「馬木まきの物語で学ぶラボ」

日商簿記3級・2級の学習者向けに、馬木まきとナビの物語を通じて会計を説明する全70話の独自教材です。公式試験問題は転載していません。2026年度と2027年度の出題範囲差を記事と補助教材で分けて扱います。

## 主な内容

- `blog/posts/`: Blogger用HTML全70話
- `blog/pages/index.html`: 70話の記事一覧固定ページ案
- `blog/supplements/`: 3級・2級×2026/2027年度の独自模試（問題編・解答編）
- `data/answer-keys.csv`: 全215問の解答キー
- `data/exercise-validation.csv`: 全215問の独立再検算記録
- `data/mock-exam-validation.csv`: 年度別模試63小問の独立再検算記録
- `data/syllabus-coverage.csv`: 公式出題区分から記事・見出し・演習への229行の対応証跡
- `data/article-quality-review.csv`: 全70話の五項目採点
- `docs/`: 年度差、校閲指摘、会計監査、品質評価・検証記録

## 検証

Python 3で次を実行します。

```bash
python3 scripts/validate_articles.py
python3 scripts/validate_accounting.py
python3 scripts/validate_supplements.py
python3 -m unittest discover -s scripts -p 'test_*.py' -v
git diff --check
```

公式範囲マッピングをMarkdown表からCSVへ再生成する場合：

```bash
python3 scripts/build_syllabus_coverage.py
```

## 現在の品質状態

全70話は指定の個別品質基準で90点以上、平均92.2点です。練習問題215問と年度別模試63小問の独立再検算はすべて一致し、静的記事・会計・補助模試の検証と15件の正常系/異常系テストが通過しています。詳細は [`docs/final-quality-report.md`](docs/final-quality-report.md) を参照してください。

BloggerテーマへのCSS登録後の実表示・モバイル表示、および公開記事への固定ページリンク着地は未確認です。静的検査の合格を公開環境での表示確認として扱っていません。アイキャッチ画像は未生成です。
