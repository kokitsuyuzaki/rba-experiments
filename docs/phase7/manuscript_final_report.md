# Phase 7f — Genome Biology 投稿に向けた原稿の最終修正

- 作業日: 2026-12-27
- 直前のコミット: `a663a4a`（Phase 7e, 日本語版）
- 目的: 著者が原稿全体の最終チェックを開始できる状態に整える
- **研究結果・主要結論・タイトルは変更していない。** 追加実験・再学習・GPU 計算・AWS 操作も行っていない。
- 変更はすべて正本（Markdown）と生成スクリプトに加え、PDF・DOCX は再生成した。

---

## 0. 要約

| 指示 | 状態 |
|:---|:---|
| 1. 生成 AI 利用の開示 | 完了。Methods と Declarations の両方に、モデル名・用途・著者の確認範囲・責任の所在を記載 |
| 2. Genome Biology 投稿規定への準拠 | 完了（規定本体は Wayback の保存版で確認。§2 に制約を明記） |
| 3. 曖昧な記述 2 件の修正 | 完了。出力ファイルと照合したうえで文面のみ変更。数値は不変 |
| 4. PDF の最終レイアウト | 完了。**末尾の空白ページは存在しなかった**（§4.1、私の前回報告の誤りを訂正） |
| 5. 成果物の再生成・検証 | 完了。全ページ目視、`pytest` 141 passed |
| 6. 作業報告 | 本ファイルと `docs/progress.md` |

ページ数: 英語版 **32 → 34**、日本語版 **35 → 37**（必須節の追加による）。

---

## 1. 投稿規定の確認結果

### 1.1 確認の方法と、その限界

**作業時点（2026-12-27）、Springer Nature のサイト全体が停止していた。**
`genomebiology.biomedcentral.com`、`link.springer.com`、`www.springernature.com`、
`www.biomedcentral.com` のいずれも `HTTP 503 Backend is unhealthy`（`Server: cache-nrt-rjaa8190062-NRT`）を
返し、複数回・複数経路で再試行しても回復しなかった。ボット遮断ではなくサービス障害である。

そのため **Internet Archive（Wayback Machine）の保存版**を一次情報として用いた。
**保存版であって、本日時点の最新版である保証はない。** 各項目の保存日を以下に明記する。

| 記号 | ページ | 保存日 (UTC) |
|:---|:---|:---|
| **A** | [Genome Biology — Research 記事タイプの投稿規定](http://web.archive.org/web/20251031090533/https://genomebiology.biomedcentral.com/submission-guidelines/preparing-your-manuscript/research) | **2025-10-31** |
| **B** | [Genome Biology — Preparing your manuscript](http://web.archive.org/web/20250904184119/https://genomebiology.biomedcentral.com/submission-guidelines/preparing-your-manuscript) | 2025-09-04 |
| **C** | [BMC — Editorial policies](http://web.archive.org/web/20251208163855/https://www.biomedcentral.com/getpublished/editorial-policies) | 2025-12-08 |
| **D** | [Springer Nature — Editorial policies](http://web.archive.org/web/20260805093312/https://www.springernature.com/gp/policies/editorial-policies) | 2026-08-05 |
| **E** | [BMC — Editorial policies（Springer Nature Link 移行後）](http://web.archive.org/web/20261213145058/https://link.springer.com/brands/bmc/editorial-policies) | **2026-12-13** |
| **F** | [Genome Biology — Submission guidelines（移行後）](http://web.archive.org/web/20251130142446/https://link.springer.com/journal/13059/submission-guidelines) | 2025-11-30 |

**取得できなかったもの（未確認）**:
- `link.springer.com/journal/13059/submission-guidelines/research`（移行後の**記事タイプ別**規定）は
  Wayback にスナップショットが無い。したがって記事タイプ別規定は A（2025-10-31、移行前）が最新である。
- Springer Nature 独自の AI 専用サブページは存在せず、D はブランド別ページへリンクするのみ。
- BMC の "AI guidance for peer reviewers" 詳細ガイダンスは未取得。

**本文献調査は現行版の規定を確認したものではない。投稿直前に著者が公式サイトで再確認する必要がある。**

### 1.2 確認できた要件と、本原稿の適合状況

| 要件 | 規定の内容（出典） | 本原稿 | 判定 |
|:---|:---|:---|:---|
| Abstract の構造化 | `Background` / `Results` / `Conclusions` の 3 節が必須（A） | 3 節に構造化した | ✅ |
| Abstract の語数 | 250 語以内（A） | **248 語** | ✅ |
| Abstract 内の引用 | 不可（A） | 引用なし | ✅ |
| Keywords | 3〜10 個、Abstract の直後（A） | **8 個**、Abstract の直後 | ✅ |
| 節の名称 | Introduction ではなく **Background**（A） | `Introduction` → `Background` に改称 | ✅ |
| Conclusions | **独立した節**として必須（A） | 新設（Discussion と Methods の間） | ✅ |
| Methods の位置 | **Conclusions の後**（A に "should be included after Conclusions"） | Conclusions の直後 | ✅ |
| Abbreviations | 構成に含まれる（A） | 新設（10 語） | ✅ |
| Declarations の小項目 | 8 項目を所定の順序で（A） | §1.3 のとおり全項目を所定順で | ✅ |
| 該当しない項目 | 見出しを残し "Not applicable" と書く（A） | 倫理承認・公表への同意に記載 | ✅ |
| 利益相反の文言 | Not applicable ではなく宣言文を書く（A） | "The author declares that there are no competing interests." | ✅ |
| 引用形式 | **Vancouver（番号順）**（A） | CSL を導入し番号・角括弧形式に変更（§3.1） | ✅ |
| Figure の提出 | **本文に埋め込まず個別ファイル**、legend は本文に（B/F） | 図ファイルは `manuscript/figures/` に PNG・PDF・SVG で存在。**PDF 本文への埋め込みは著者校閲用**（§2.3） | ⚠️ 投稿時に分離が必要 |
| Figure の解像度 | 最終サイズで約 300 dpi、全幅 170 mm、1 ファイル 10 MB 以下（B/F） | 4251 px 幅 = 170 mm 時 **635 dpi**、最大 **1.25 MB** | ✅ |
| Figure title / legend | title 15 語以内、legend 300 語以内（B/F） | title 8–14 語、legend 153–218 語 | ✅ |
| Table の形式 | **画像・スプレッドシート不可、Table object で**（B/F） | DOCX に `<w:tbl>` が 6 個。すべて編集可能な表 | ✅ |
| Table の色・網掛け | **使用不可**（B/F） | 使用なし | ✅ |
| Table の配置 | 1 ページ未満は本文中、超えるものは本文末、さらに大きいものは Additional file（B/F） | Table 1–5 はいずれも本文中。Table 4 は 2 ページにわたるため、**投稿時の扱いは著者判断**（§5） | ⚠️ |
| Additional files | `Additional file 1` 形式で連番、本文の独立節に file name / format / title / description を列挙（B/F） | `## Supplementary information` を新設し 3 ファイルを所定の形式で記載 | ✅ |
| Additional file のサイズ | 1 ファイル 20 MB 以下（B/F） | 最大 1.6 MB | ✅ |
| 本文の語数制限 | **記載なし**（A/B/F で確認） | — | 制限の不存在自体は未確認 |
| 自作スクリプトの公開 | **必須**（A） | GitHub リポジトリで公開 | ✅ |
| BMC Minimum Standards of Reporting Checklist | 投稿時に要求（A） | **未対応**（§5） | ⚠️ 著者対応事項 |

### 1.3 Declarations の構成（A の表記・順序どおり）

1. Ethics approval and consent to participate — Not applicable
2. Consent for publication — Not applicable
3. Availability of data and materials — リポジトリ URL、GEO GSE133344 / GSM4367984 / GSE213957、
   Zenodo DOI、「新規データは生成していない」
4. Competing interests — 宣言文
5. Funding — 助成 4 件＋「助成機関は設計・解析・執筆に役割を持たない」
6. Authors' contributions — 単著であること、K.T. が最終版を読み承認したこと
7. Acknowledgements — Data Science Core / Tomoyuki Nezu 氏
8. Authors' information — optional のため置いていない
9. **Use of generative AI and AI-assisted technologies** — §2 参照

Methods 節末尾にあった `Data and code availability` は、規定の
`Availability of data and materials` に統合し、GEO と Zenodo を完全な URL/DOI 形式に書き改めた。

---

## 2. 生成 AI 利用の開示

### 2.1 規定の確認結果（A/C/E）

- **AI は著者になれない。** 「LLM は著者資格基準を満たさない。著者資格には責任が伴い、それを LLM に
  適用することはできない」（A, C）。E でも Red（不許可）に
  "Assigning authorship or accountability to AI systems/tools" が入っている。
- **記載場所**: A（Genome Biology の記事タイプ規定、2025-10-31）は
  「LLM の使用は **Methods 節に適切に文書化**すること」と明記。
  E（BMC、2026-12-13）はリスク評価フレームワークに全面改訂され開示義務を課しているが、
  **記載場所を指定していない（未確認）**。したがって**両版と整合する Methods 節**を主たる記載場所とし、
  加えて Declarations にも独立した開示を置いた（指示 1 の要求）。
- **記載すべき内容**: A・C・E のいずれにも「**モデル名を書け**」「**バージョンを書け**」という
  明示的要求は**無い（未確認）**。確認できるのは「適切に文書化すること」「開示すること」
  「人間が最終的な責任を負うこと」のみである。本原稿がモデル名まで書いているのは、
  規定上の要求ではなく**ユーザーの指示による**。
- **AI 支援のコピーエディット**は宣言不要（A, C）。ただし本研究の使用はこれに当たらない。
- **査読での AI**: 査読者は原稿を生成 AI にアップロードしてはならず、AI を使った場合は報告書で
  開示すること（C, E）。**AI に査読を委任することは Red（不許可）**（E）。
- E は「AI が生成した存在しない文献（ハルシネーション）」を unreliable citations として明示的に禁止し、
  AI 使用後の引用の確認を要求している。本研究は Phase 7e で被引用 45 件を全件監査しており
  （`docs/phase7/reference_audit.tsv`、ハルシネーション 0 件）、この要求を満たす記録がある。

### 2.2 記載した内容

ユーザー提供の情報（2026-12-27）にもとづく。**推測した項目は無い。**

| 項目 | 記載内容 |
|:---|:---|
| ChatGPT | **モデル 6.2 Sol**。解析計画の草案作成、中間出力のレビュー、作業指示の生成 |
| Claude Code | **Claude Opus 5 を含む複数の Claude モデル**。コーディングエージェントとして、環境・データ処理・再現・ベースライン・評価尺度・統計・図・報告書の実装 |
| 人間が行ったこと | 研究の方向性、コホート、判定基準、計算負荷の大きい決定・不可逆な決定 |
| 著者の確認範囲 | **原稿の全文を読んだ／研究方針・コホート選定・主要な判断を承認した／報告した数値と図表を出力ファイルと照合した／コードを読んで検証した** |
| 責任の所在 | 著者が正確性と誠実性を含め内容のすべてについて全面的に責任を負う |
| AI の著者性 | 「いかなる AI システムも著者ではない」と明記 |
| AI レビューの位置づけ | 「**査読ではなく、独立した人間による検証でもない**」と明記 |

自己弁護的な記述は削った。旧版にあった
「そうであるとは主張しない（we do not claim one / we claim neither）」という繰り返しの否定は、
事実の記述（「〜ではない」）に一本化した。

### 2.3 Figure を本文に埋め込んでいることについて

Phase 7e のユーザー指示は「Figure を本文中に配置する」であり、現在の PDF はそれに従っている。
一方、投稿規定（B/F）は**図を本文に埋め込まず個別ファイルで提出する**ことを求めている。

**この 2 つは矛盾しない。** 現在の PDF・DOCX は**著者が全体を読んで確認するための版**であり、
投稿時にはシステムに
`manuscript/figures/fig1–6.pdf`（ベクタ、規定が推奨）または `fig1–6.png`（635 dpi 相当）を
個別にアップロードし、図の title と legend は本文に残す。**図ファイルはすでに存在し、規定を満たす。**
本文からの図の切り離し自体は投稿システム上の操作なので、今回は行っていない。

---

## 3. 原稿内の曖昧な記述の修正

いずれも**出力ファイルと照合したうえで、文面のみを変更した。数値は 1 つも変えていない。**

### 3.1 GenePert の RMSE（7.009 → 6.927）

**修正前**:
> for the Train-mean row selected on RMSE, test-fold selection is *worse* than nested selection
> (7.009 → 6.927, interval [−0.118, −0.047]).

RMSE は小さいほど良いため、矢印だけを見ると「改善している」と読めてしまい、"worse" と矛盾して見える。
矢印の向き（どちらが補正前か）が文中で定義されていなかった。

**出力ファイルによる確認**（`results/phase6/14_GenePert/factorial_cells_norman.tsv`）:

| row | variant | labels | scheme | n | rmse_x100 |
|:---|:---|:---|:---|:---|:---|
| Train mean | sum | correct | **test_rmse** | 131 | **7.0087942429853705** |
| Train mean | sum | correct | **nested_rmse** | 131 | **6.926972973551454** |

すなわち **7.009 = test フォールド選択**、**6.927 = 入れ子選択**。差は
6.927 − 7.009 = **−0.082** で、本文の区間 [−0.118, −0.047] と符号・大きさが整合する。
**本文の "worse" は正しかった。** 誤っていたのは矢印の向きが未定義だったことである。

**修正後**:
> for the Train-mean row selected on RMSE, selecting on the test fold gives a *worse* (higher) RMSE than
> nested selection — 7.009 with test-fold selection against 6.927 with nested selection, a difference of
> −0.082 (nested minus test-fold; interval [−0.118, −0.047]; lower RMSE is better).

どちらの値がどちらの手順か、差の符号が何引く何か、どちらが良い向きかを明示した。

なお、同じ節に `×10⁻²` スケールの値が混在する件（`docs/phase7/referee_review.md` 指摘 6）は、
本文に「本段落の RMSE 値はいずれも上記の 3.73/4.16 と同じスケールである」という注記が既にあり、
今回は変更していない。

### 3.2 Three reference models

**修正前**:
> Three reference models recur below and are defined once here: **No-Change** … **No-Perturb** is the same
> prediction under the name used in the GEARS lineage … **Ctrl** is the label the released evaluation code
> uses for it. **Train Mean** predicts the mean over the training conditions.

「3 つ」と書きながら 4 つの名称が定義され、しかも本文自身が No-Perturb と Ctrl は No-Change と
**同一の予測**だと述べている。相異なる予測は 2 つである。

**修正後**:
> Two distinct reference predictions recur below, under four names, and are defined once here. The first
> predicts the control mean for every condition (equivalently, zero effect): we call it **No-Change**, and
> the identical prediction appears as **No-Perturb** in the GEARS lineage, where it supplies the
> denominator of the normalised MSE, and as **Ctrl** in the released evaluation code. The second,
> **Train Mean**, predicts the mean over the training conditions. Where we quote a study's own table we
> keep that study's name for the first prediction, so all four names appear below; only two predictions do.

名称の数（4）と予測の数（2）を分離し、以降の本文に 4 つの名称が現れる理由も述べた。
**どの数値・判定・表も変更していない。**

---

## 4. レイアウト

### 4.1 末尾の空白ページ — **存在しなかった**

指示 4 の「末尾の不要な空白ページを削除する」は、**Phase 7e 報告書 §6.2 の私の記述の誤りに
由来する。訂正する。**

| 検査 | 結果 |
|:---|:---|
| 修正前の英語版 `pdfinfo` | `Pages: 32` |
| 第 32 ページのテキスト量 | 3,021 文字（参考文献 20 件超） |
| 第 32 ページの描画 | 参考文献リストの末尾。空白ではない |
| 修正前の日本語版 | 35 ページ、第 35 ページは 2,341 文字 |

**両版とも空白ページは無い。** 誤りの原因は、私が目視確認に使ったコンタクトシート（1 枚に 12 ページを
並べた一覧画像）が、ページ数が 12 の倍数でないときに**余ったマスを白で埋める**ことにある。
その白いマスを PDF の空白ページと取り違え、報告書にそう書いた。PDF 自体は一度も空白ページを
含んでいない。Phase 7e 報告書の該当記述もこの誤りを明示して訂正した。

### 4.2 図・表の確認（修正後）

英語版 34 ページ。全ページを 100 dpi で画像化して目視した。

| | 配置ページ |
|:---|:---|
| Figure 1–6 | p4, p8, p14, p18, p20, p22（各 1 回、Caption 完結） |
| Table 1 / 2 | p6 / p11–12 |
| Table 3 | p23–24（ヘッダー再掲） |
| Table 4 / Table 4 (continued) | p24–25 / p25–26（**全 15 項目**、ヘッダー再掲） |
| Table 5 | p26 |

見切れ・重ね刷り・行の途中での切断・はみ出しは無い。

日本語版 37 ページ。図 1–6 は p4, p9, p15, p20, p22, p24。Table 4 は p27–28 に全 15 項目。
豆腐（□）0 件。全 37 ページを目視した。

### 4.3 日英の同期

本 Phase の変更はすべて両版に反映した。構造（要旨の 3 節化、キーワード、背景への改称、結論、
補足資料、略語、宣言事項の 8 項目＋AI 開示）、GenePert の記述、参照モデルの記述、
Vancouver 形式の参考文献。**日本語版は引き続き著者確認用であり、英語版が投稿原稿の正本である。**
その旨は日本語版の表題ページ直後に明記してある。

---

## 5. 検証結果

| 検査 | 結果 |
|:---|:---|
| `pytest -q tests/` | **141 passed** |
| Abstract 語数 | 248 語（上限 250） |
| 本文中の番号引用 | 15 グループ、番号 1–30、**欠番・未使用なし** |
| 参考文献リスト | 30 件、すべて本文から引用されている |
| 未解決の引用 `[@` / `[?]` | 英 0 / 日 0 |
| 残存プレースホルダー | 0 |
| DOCX | 画像 6、編集可能な表 6、Table 4 の項目 15 を確認、`[@` 0 |
| 図ファイル | 6 図 × PNG/PDF/SVG。PNG は 170 mm 幅で 635 dpi、最大 1.25 MB |
| Figure title / legend 語数 | title 8–14 語、legend 153–218 語（上限 15 / 300） |
| Additional file サイズ | 最大 1.6 MB（上限 20 MB） |
| 目視確認 | 英 34 ページ・日 37 ページを全数 |

---

## 6. 残存する問題と著者確認事項

### 6.1 投稿前に著者の確認が必要

1. **投稿規定の再確認（最重要）。** 本調査は Springer Nature の全面停止のため Wayback の保存版に
   拠っている。**記事タイプ別規定（A）の保存日は 2025-10-31 で、約 14 か月前**である。
   サイト復旧後に公式サイトで再確認されたい。とくに AI ポリシーは A の保存後に全面改訂されている
   （E, 2026-12-13）。
2. **記事タイプの選択。** Genome Biology は原著を **Research / Methodology / Software** に分類する（A）。
   本研究はベンチマーク監査であり、どれに該当するかは判断を要する。**Methodology の規定は未取得**。
   Research として整形してあるが、記事タイプが変われば要求も変わる。
3. **BMC Minimum Standards of Reporting Checklist。** 投稿時に求められる（A）。**未対応。**
   これを欠く投稿は不完全として返送されうる。
4. **図の提出形態。** §2.3 のとおり、投稿システムには図を個別ファイルでアップロードする必要がある。
   ファイルは用意済みだが、アップロードは著者の操作である。
5. **Table 4 の扱い。** 規定は「1 ページを超える表は本文末に置く」としている（B/F）。
   Table 4 は 2 ページにわたる。現在は本文中に置いてあるため、投稿形式に合わせるかは著者判断。
6. **査読者用のプライベートアクセスリンク。** 規定は投稿時の用意を求めている（A）。
   リポジトリは既に公開なので該当しない可能性が高いが、確認されたい。
7. **ChatGPT のモデル名表記。** 「6.2 Sol」はユーザー提供の表記をそのまま用いた。
   公式な製品表記と異なる場合は修正が必要。

### 6.2 未確認のまま残した事項

| 事項 | 理由 |
|:---|:---|
| 現行（2026-12-27 時点）の Genome Biology Research 規定 | Springer Nature 全面停止。Wayback の 2025-10-31 版が最新 |
| 移行後（Springer Nature Link）の記事タイプ別規定 | Wayback にスナップショットなし |
| 本文中の番号引用の正確な書式（角括弧か上付きか） | A/B/C/E のいずれにも明記なし。Vancouver の一般的慣行と公式 CSL（角括弧）に従った |
| 本文の語数制限の有無 | 「制限がない」と明言する記述が無い。制限の不存在は未確認 |
| Declarations の Funding / Authors' contributions に "Not applicable" 規則があるか | A に明示なし |
| BMC の査読者向け AI 詳細ガイダンス | 未取得 |
| `docs/phase7/referee_review.md` の未対応指摘 | 指摘 4（cos の負割合 72.5% と 73%）、5（相関天井 91% と 92%）、7（90/254/32 の説明）、8（前処理の括弧内）、9（187 cells の適用対象数）、10（ε=0 帰無の 0.56 / 0.58 / 0.583）。いずれも本 Phase の指示範囲外 |
| 未引用の bib エントリ 23 件 | Phase 7e §5.5 のとおり。誤りではなく調査記録 |

### 6.3 本 Phase で行わなかったこと

タイトルの変更、研究結果・主要結論の変更、図そのものの変更、追加実験・再学習・GPU 計算、
AWS 環境・ストレージの変更、投稿操作。

---

## 7. 変更したファイル

| ファイル | 変更 |
|:---|:---|
| `manuscript/manuscript.md` | Abstract の 3 節化（248 語）、Keywords 新設、Introduction→Background、Conclusions 新設、Supplementary information 新設、Abbreviations 新設、Declarations を BMC の 8 項目＋AI 開示に全面改稿、Methods の AI 段落を改稿、GenePert と参照モデルの記述を明確化 |
| `manuscript/manuscript_jp.md` | 上記すべてを日本語で同期 |
| `manuscript/csl/springer-vancouver-brackets.csl` | 新規。Genome Biology の引用形式（CSL 公式リポジトリ、CC BY-SA 3.0） |
| `manuscript/csl/genome-biology.csl` | 新規。同誌の依存スタイル（親の対応関係を残すため） |
| `manuscript/csl/README.md` | 新規。2 ファイルの関係と取得日 |
| `scripts/phase7/build_manuscript.sh` | `--csl` を追加 |
| `scripts/phase7/build_manuscript_jp.sh` | `--csl` を追加 |
| `manuscript/manuscript.pdf` / `.docx` / `manuscript_jp.pdf` / `supplementary_methods.pdf` | 再生成 |
| `docs/phase7/manuscript_layout_report.md` | §6.2 の空白ページに関する誤りを訂正、§11.5 の 2 件を解決済みに更新 |
