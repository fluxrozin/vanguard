# Doctrine Integration §10 合議ブリーフ — 2026-05-25

## 1. 合議の位置づけ

| 項目 | 内容 |
| ---- | ---- |
| 正本 | Plan §10（15 件）・checklist §4 |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者（三者合議） |
| 目的 | Gate 1 前ブロッカー解消と、四半期以降の可変条件の初期確定 |
| 本書の性質 | **論点整理・決議案提示**。合議結論は checklist §4 の各 `[ ]` に転記する |

**規律**: 層 B リハーサル結果（[gate1_rehearsal_20260525.md](./doctrine_integration_gate1_rehearsal_20260525.md)）は Gate 正式判定の代替ではない。§10 合議は数値・命名・運用ルールの**初期確定**が主目的である。

---

## 2. 優先度（合議アジェンダ案）

| 優先 | # | テーマ | Gate との関係 | 想定時間 |
| ---- | - | ------ | ------------- | -------- |
| **P0** | 1 | 命名統一 | Gate 1 前（資料・コード混在解消） | 10 分 |
| **P0** | 2 | Zone 境界・DOCTRINE_BOUNDS | Gate 1 前（P2 観測・P4 penalty の正本） | 25 分 |
| **P0** | 3 | bankroll 更新ルール | Gate 1 前（P1 ¼ Kelly 本番移行） | 15 分 |
| P1 | 9 | 中止判定の主体 | Gate 1 運用開始前 | 10 分 |
| P1 | 14 | UX 理由ラベル・上書き可否 | P16 W5 前 | 15 分 |
| P2 | 4–8, 12 | 保留・凍結・配線 | Gate 2 前後 | 各 5 分（一括確認） |
| 延期 | 10, 15 | 採用ゲート追加・DD 閾値 | Gate 2 四半期 | 議題に載せない |
| 常設 | 11, 13 | 心理規律・現在地トレース | 四半期合議 | 5 分 |

**第 1 回合議（W0 末〜W1）の最小セット**: **#1 + #2 + #3 + #9** を決議し、残りは「Plan 推奨を暫定採用」で記録する案を推奨する。

---

## 3. P0 論点詳細

### 3.1 #1 命名統一（Track A/B/C vs Stage1/Meta/Portfolio）

#### 現状

| 観点 | 状態 |
| ---- | ---- |
| Plan 推奨 | **Stage1 / Meta / Portfolio** を正とする（§6.4・§11.4） |
| コード | `meta_model/`・`portfolio_simulator`・Layer1 純粋レーン — Track 語は未使用 |
| Doctrine 素材 | Vol.I/V HTML に Track A/B/C/D 表記が残存（翻訳対象） |
| 混同リスク | `frontend` の `Track Condition` は馬場状態用で **Track A/B/C とは無関係** |

#### 争点

- Doctrine 読者向けに Track 語を残すか、Vanguard 正本だけに統一するか
- 翻訳辞書（Plan §11.4）の正本配置先（`glossary.md` 新設 vs `docs/README.md` 追記）

#### 決議案（推奨）

| 案 | 内容 | 賛否の目安 |
| -- | ---- | ---------- |
| **A（推奨）** | Vanguard 正本は Stage1/Meta/Portfolio に統一。Doctrine 資料は Track 語を**脚注・翻訳表のみ**で許容 | コード・運用ドキュメントと一致 |
| B | Track A/B/C をコードコメント・UI ラベルにも採用 | 二重命名が継続し onboarding コスト増 |

#### 決議後のアクション

- checklist §4.1 を `[x]`、結論を 1 行記録
- Plan §11.4 相当を `docs/README.md` または `docs/spec/system-design.md` §用語に転記（同期 PR）

---

### 3.2 #2 Zone 境界・signed KL・DOCTRINE_BOUNDS

#### 現状（コード正本）

| パラメータ | 初期値 | 定義場所 |
| ---------- | ------ | -------- |
| Zone A/B 境界 | **0.25 / 0.60** | `src/vanguard/analysis/zone.py` |
| `zone_share_min/max` | A:0.10–0.40, B:0.30–0.70, C:0.00–0.20 | `PortfolioParams` 既定 |
| `theta_high` / `gamma` | **0.10 / 2.0** | Plan §5.3（P3 未実装・設計値） |
| `DOCTRINE_BOUNDS` | quinella≥0.10, trio≥0.10, show≥0.05, exacta≤0.30, trifecta≤0.30, fq≤0.20 | `portfolio_optimizer.py` |

#### 層 B リハーサル実測（prod・10 週）

`zone_share_within_anchor`（現行 anchor）との照合:

| 週 | anchor 内外 | A | B | C | 備考 |
| -- | ----------- | - | - | - | ---- |
| w06 | **外** | 0.21 | 0.55 | **0.24** | C 上限 0.20 超 |
| w07 | 内 | 0.22 | 0.65 | 0.12 | |
| w08 | 内 | 0.20 | 0.70 | 0.10 | B が上限付近 |
| w10 | 内 | 0.20 | 0.65 | 0.14 | |
| w11 | **外** | 0.30 | **0.70** | 0.00 | B が上限超（float） |
| w12–w13, w18, w20 | 内 | — | — | — | |
| w19 | **外** | **0.63** | 0.36 | 0.01 | A 上限 0.40 超（レジーム外挿） |

**解釈**: Gate 1 時点では `zone_filter_enabled=False`（観測専用）のため anchor 違反は**警報のみ**でよい。P4 Soft penalty が anchor 外に罰則を課す設計と矛盾しないかを合議で確認する必要がある。

#### 争点

1. **Zone 境界 0.25/0.60** — Vol.II 思想値のまま確定するか
2. **`zone_share_min/max`** — 観測期は緩めるか（例: C_max 0.25、A_max 0.50）、それとも penalty だけ緩和するか
3. **`theta_high`/`gamma`** — P3 着手前に数値確定するか、P3 Gate 2 まで設計値のまま据置するか
4. **`DOCTRINE_BOUNDS`** — 現行 Optuna penalty と v2.1 主軸 7:3 の整合（Plan §6.4 #4 Defense/Core/Satellite 保留と連動）

#### 決議案（推奨）

| 論点 | 推奨案 | 理由 |
| ---- | ------ | ---- |
| Zone 境界 | **0.25 / 0.60 を確定**（変更なし） | Vol.II 正本・単体テスト済み。境界変更は P3 以降の WF 再検証が必要 |
| zone_share anchor | **観測期（Gate 1〜2）は anchor を「監視のみ」**と明文化。`doctrine_alignment.zone_share_within_anchor=false` は週次で記録するが Gate 不通過理由にしない | w06/w19 等で外れが観測済み。観測専用フェーズと整合 |
| anchor 数値 | **現行既定を維持**し、四半期合議（#2 副次）で WF 集計後に ±0.05 単位で調整 | Plan §8.2 可変条件 |
| theta/gamma | **P3 着手合議まで据置**（0.10 / 2.0）。#2 第 1 回では「据置」を決議 | 未実装パラメータの premature 確定を避ける |
| DOCTRINE_BOUNDS | **現行 `portfolio_optimizer.py` 値を確定**。Defense/Core/Satellite Enum 追加は **#4 と同時に保留** | Optuna Baseline/Soft と既存 penalty 実装が一致 |

#### 決議後のアクション

- checklist §4.2 `[x]` + 結論 1 行
- `operations-guide.md` に「zone_share anchor は観測期は警報のみ」節を追記（正本化）
- Gate 2 前: WF 集計で anchor 調整ルールを再合議

---

### 3.3 #3 bankroll 更新ルール

#### 現状

`operations-guide.md` §4.3.1 に **W0 キックオフ時点で文案は既に正本化済み**:

| 条件 | ルール |
| ---- | ------ |
| 更新タイミング | 毎月 1 日 |
| 増加 | 差分の **50%** 反映 |
| 減少 | 差分の **100%** 反映 |
| 下限 | 初期 × **0.5** 未満 → `staking_mode=fixed` + halt |
| ログ | `artifacts/monitoring/bankroll_log.jsonl` |

Plan §10 原文は「上限 2.0×・下限 0.5×」と記載。§4.3.1 は増分 50% 反映であり、**2.0× 上限の明示は未記載**。

#### 争点

- §4.3.1 文案をそのまま**合議確定**するか
- 増分 50% 反映の結果として実質上限がどこにあるか（シミュレーション要否）
- `bankroll_log.jsonl` のスキーマ・更新スクリプト未実装

#### 決議案（推奨）

| 案 | 内容 |
| -- | ---- |
| **A（推奨）** | §4.3.1 を合議確定とする。増分 50% は「急激な bankroll 拡大を抑える」意図として記録。絶対上限 2.0× は **四半期見直し**に回す |
| B | 2.0× ハードキャップを §4.3.1 に追記してから確定（より保守的） |

#### 決議後のアクション

- checklist §4.3 `[x]`
- P1 本番移行時: `bankroll_log.jsonl` 更新スクリプトを runbook §1.6 に接続

---

### 3.4 #9 中止判定の主体（P1 セット）

#### 現状

- Gate 1〜4 の通過条件は checklist §3 に定義済み
- 「4 Gate 全敗でロードマップ全体中止」は Plan §7.3 に記載、operations-guide への転記は未了

#### 決議案（推奨）

- **Gate 単位で三者合議**（各 Gate checklist の判定者欄どおり）
- **3 Gate 連続不通過**でロードマップ全体中止を検討するトリガとする（4 全敗は厳しすぎる場合の修正案）
- 文言を `operations-guide.md` 新節「Doctrine Integration Gate 中止規約」に正本化

---

## 4. P1 論点（第 1 回で暫定決議可）

| # | 推奨（Plan どおり） | 合議で確認すること | 延期可否 |
| - | ------------------- | ------------------ | -------- |
| 4 | Defense/Core/Satellite **保留** | Optuna penalty で代替する旨を再確認 | 可 |
| 5 | PAT Pure Function **準備のみ** | 本番接続禁止を再確認 | 可 |
| 6 | 調教タイム iii・iv **導入しない** | `strategy-and-roadmap.md` 凍結と連動 | 可 |
| 7 | A2 棄却項目 **P5-1 まで凍結** | `feature-selection-protocol.md` §6 追記 PR | 可 |
| 8 | 純粋関数モジュール共有 | `zone.py` 実装済みを前例として P3+ も同パターン | 可 |
| 12 | Hard α で ROI 低下 → **思想改訂**（Tenet iv） | W13 最終決闘の仲裁者を名指し | W13 まで延期可 |
| 14 | 理由ラベル 1:1 対応・**上書き機能なし** | W5 までに `guardrail_reasons` 一覧 PR | P16 前必須 |

---

## 5. 延期論点（第 1 回合議では「延期」を決議でよい）

| # | 延期理由 | 再開タイミング |
| - | -------- | -------------- |
| 10 | brier_per_zone 等の採用ゲート追加 | Gate 2 通過後の四半期合議 |
| 11 | 機会損失の文化的受容 | P12 装置化 + 四半期常設議題 |
| 13 | 現在地トレース様式 | 2026 Q3 四半期（`quarter_2026q3_present_position.md`） |
| 15 | DD 期間 8 週 / 回復 3 倍 | Gate 2 前 WF 集計 |

---

## 6. 決議記録テンプレート（checklist §4 転記用）

合議後、各 # について以下を checklist §4 にコピーする。

```markdown
### 4.x #N <タイトル>
- [x] 合議実施: YYYY-MM-DD
- [x] 結論: <1 文。採用案 A/B または Plan 推奨暫定>
- [x] 正本反映: <path>（PR #xxx または commit）
- [ ] フォローアップ: <未了タスク>
```

---

## 7. 第 1 回合議 決議案サマリ（事前ドラフト）

三者合議で**そのまま採決できるドラフト**である。 dissent があれば該当 # のみ再議。

| # | ドラフト決議 |
| - | ------------ |
| 1 | Stage1/Meta/Portfolio を Vanguard 正本命名とする。Track A/B/C は Doctrine 翻訳表のみで使用 |
| 2 | Zone 境界 0.25/0.60 確定。zone_share anchor は観測期警報のみ。DOCTRINE_BOUNDS は `portfolio_optimizer.py` 現行値確定。theta/gamma は P3 まで据置 |
| 3 | `operations-guide.md` §4.3.1 を bankroll 正本とする（合議確定） |
| 9 | Gate 単位三者合議。3 Gate 連続不通過でロードマップ中止検討 |
| 4–8, 12, 14 | Plan 推奨を**暫定採用**（異論なしで記録） |
| 10, 11, 13, 15 | **第 2 回（Gate 2 前後）に延期** |

---

## 8. 関連証跡

| 証跡 | パス |
| ---- | ---- |
| 層 B リハーサル | [doctrine_integration_gate1_rehearsal_20260525.md](./doctrine_integration_gate1_rehearsal_20260525.md) |
| P2 zone 観測 | [doctrine_integration_P2_20260525.md](./doctrine_integration_P2_20260525.md) |
| W0 キックオフ | [doctrine_integration_W0_kickoff_20260525.md](./doctrine_integration_W0_kickoff_20260525.md) |
| 進捗 checklist | [doctrine-integration-checklist.md](../../work/plan/doctrine-integration-checklist.md) §4 |
