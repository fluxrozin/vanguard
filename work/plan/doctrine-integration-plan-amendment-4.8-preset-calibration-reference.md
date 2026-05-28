# Plan §4.7 / §8.2 / §10 改定案 — プリセット検証の基準点 T（層 C）

## 0. 文書の位置づけ

| 項目 | 内容 |
| --- | --- |
| 対象正本 | [`doctrine-integration-plan.md`](./doctrine-integration-plan.md) §4.7 / §8.2 / §5.17.6.5 / §10 |
| 関連 | [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) §4.27 |
| 起票日 | 2026-05-28 |
| ステータス | **可決反映済**（2026-05-28 §10 #24 案 A）— [minutes](../docs/analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md) |
| 動機 | forward＝カレンダー新週のみ、では **§4.27 係数キャリブ**の完了時期が不明確。本番の基準点 **T** を過去に置いた検証窓を **層 A と分離**して正本化する |

---

## 1. 背景・課題

### 1.1 議論の整理

| 主張 | 本改定での扱い |
| --- | --- |
| forward は統計上「基準点 T より後」で定義できる | **認める** |
| だからカレンダー待ちは不要では | **Gate 層 A には依然必要**（§10 #22 維持） |
| 過去本番を係数確定に使ってよいか | **層 C として条件付きで可**（T 以降・PLAY 除外・合議クローズ） |

### 1.2 現状のギャップ

- **層 A**: 新週到達後の Gate 正式（w23 待ち）
- **層 B+**: replay 補強（Gate 代替不可）
- **OOF MILP BT**: UI 比較・連敗暫定（本番係数の正本ではない）
- **§4.27**: 「次クォーター forward」とあるが、**T を過去本番に置く手順が Plan に無い**

---

## 2. 改定の結論（要約）

| 区分 | 改定 |
| --- | --- |
| **層 C（新設）** | **プリセット本番検証窓** — `T_preset` 以降の実績 `portfolio_bets` で §4.27 を合議クローズ可能 |
| **層 A** | **変更しない** — Gate §A・Stage 5・新統計採用ゲートはカレンダー新週正本 |
| **層 B+** | **変更しない** — replay 補強のみ |
| **層 O（命名）** | 既存 **OOF preset MILP BT**（`preset_backtest_milp.json`）— 層 C の代替不可 |
| **Optuna** | 戦術プリセットを探索次元に**しない**（#19 維持） |

**推奨**: 案 **A** を §10 #24 として可決する。

---

## 3. 三層＋層 C モデル（§4.7.1 追補）

### 3.1 役割一覧（改定後）

| 層 | 名称 | 基準点 | Gate 正式 | §4.27 係数クローズ |
| --- | --- | --- | --- | --- |
| **A** | forward 正式判定 | 新週到達（`DOCTRINE_FORWARD_WEEKS`） | **正本** | 参考のみ（層 C と併用可） |
| **B** | 複数時期リハーサル | 過去週 replay | 代替不可 | 参考のみ |
| **B+** | 待機期補強 | 過去週 replay | 代替不可 | たたき台 |
| **C** | **プリセット本番検証窓** | **`T_preset` 固定（過去可）** | **代替不可** | **正本**（合議でクローズ） |
| **O** | OOF プリセット MILP BT | OOF CSV 固定 | 代替不可 | **不可**（UI-19 暫定・相対比較のみ） |

### 3.2 `T_preset` の定義

| 項目 | 内容 |
| --- | --- |
| 意味 | **この日時以降に発生した本番購入**だけを層 C の母集団とする |
| 初期値（推奨） | **2026-05-28**（TacticalPolicy + P17 Stage 4 以降の実行経路が揃った日） |
| 記録 | `docs/analysis/evidence/doctrine_integration_preset_T_preset_<yyyymmdd>.md` に週ラベル・根拠を固定 |
| 変更 | §10 合議または四半期合議（**前倒しのみ可** — 後ろ倒しはレジーム混在リスク） |

### 3.3 層 C で許可するデータ源

| 可 | 不可 |
| --- | --- |
| `mvp_weekly/*_portfolio_bets.csv` で `race_date >= T_preset` | Gate evidence **§A** への転記 |
| `pro_race_tactic` 列が付与された行（戦術別集計） | `DOCTRINE_FORWARD_WEEKS` の差し替え |
| PLAY 除外（`exclude_play_from_mvp_weekly_bet_rows` 同等） | OOF のみで §4.27 をクローズ |
| 層 B+ replay の **T 以降ラベル付き shadow**（出力分離） | Optuna 自動探索 |

### 3.4 §4.27 クローズ条件（合議で確定する数値案）

| ID | 条件 | 推奨初期値 |
| --- | --- | --- |
| **C-1** | OOF 層 O 更新済（`preset_backtest_milp` + dashboard） | 必須（2026-05-28 済） |
| **C-2** | 層 C 全体 `n_bets`（PRO・T 以降） | ≥ **50**（暫定。不足時はクローズ延期） |
| **C-3** | 戦術別 `n_bets`（conservative / diversify / aggressive 各） | 各 ≥ **10** または合議 waiver |
| **C-4** | 券種シェアがマトリクス意図と **著しく乖離**しないこと | 四半期レビュー継続 |
| **C-5** | 係数変更は **bounded**（`_ADOPTION_WEIGHT` 各段 ±0.15 以内等） | 合議パックに明記 |

**完了の定義**: §10 #24 可決後、**C-1〜C-5 を満たす合議**で `T_preset` 時点の係数束を **v1 凍結**と記録する。以降の変更は四半期または乖離トリガー。

---

## 4. Plan 条文パッチ（可決後正本）

### 4.1 §4.7.1 表に行追加 + §4.7.1b 新設

（`doctrine-integration-plan.md` に反映 — 下記 §5 参照）

### 4.2 §8.2 追補

- TacticalPolicy（③）: `tactical_policy.py` が正本。②+③ は **リクエストスコープ**のみ。
- ③ の `_ADOPTION_WEIGHT` / 目的関数重み / マトリクスセル: **層 C + 合議**で bounded 調整可。
- OOF 層 O の ROI は **係数決定の入力にしない**（C-5）。

### 4.3 §5.17.6.5 整合表

- 採用券種マトリクス行を **③ 実装済**（`tactical_policy._TACTIC_BET_MATRIX`）に更新。

### 4.4 §10 #24（新規）

| # | 論点 | 推奨 |
| --- | --- | --- |
| 24 | プリセット係数キャリブの基準点 **T_preset**（層 C） | **案 A 可決**: §4.7.1b 層 C 採用。`T_preset` 以降の本番 `portfolio_bets` で §4.27 クローズ可。層 A・Gate §A・層 O との役割分離を明文化 |

---

## 5. 合議バロット（§10 #24）

| 選択肢 | 内容 |
| --- | --- |
| **A（推奨）** | 層 C 採用。`T_preset=2026-05-28` 初期値。§4.27 は層 C 合議でクローズ可（C-1〜C-5）。層 A 代替は禁止 |
| B | 現状維持（§4.27 は次クォーター層 A forward のみ） |
| C | 層 C を Gate §A 代用に拡張 — **非推奨**（#22 と矛盾） |

---

## 6. 層 A との関係（誤解防止）

```text
層 C（T_preset 以降の本番）  →  「戦術プリセット係数 v1 を閉じるか」
層 A（新週 forward）         →  「Gate 通過・採用ゲート・Stage 5 統計」
層 O（OOF MILP）             →  「UI 比較・連敗暫定」
```

**実時間待ちが残るのは層 A 用**である。層 C は **過去に T を置ける**ため、w23 待ちなく **§4.27 だけ**前倒し可能（母集団が C-2/C-3 を満たす場合）。

---

## 7. 可決後タスク

- [x] §10 #24 合議可決 — [minutes](../docs/analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md)
- [x] `T_preset` evidence 起票 — [T_preset](../docs/analysis/evidence/doctrine_integration_preset_T_preset_20260528.md)
- [ ] 層 C 集計スクリプトまたは dashboard 拡張（`pro_race_tactic` 別・T 以降フィルタ）
- [x] checklist §4.27 / §4.28 同期
- [x] `optimization-design.md` §10.7 に層 C 1 段落
- [ ] §4.27 **v1 数値凍結**合議（C-2/C-3 充足後）

---

## 8. 関連証跡

- [TacticalPolicy impl](../docs/analysis/evidence/doctrine_integration_tactical_policy_impl_20260528.md)
- [preset BT rerun](../docs/analysis/evidence/doctrine_integration_tactical_policy_preset_bt_20260528.md)
- [§10 #22 minutes](../docs/analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md)
