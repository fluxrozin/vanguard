# 次タスク精査 — 2026-09-25（w38 埋め戻し直後）

Status: **scrutiny** — 実行指示待ち（本文書は実行しない）  
Related: [`execution-backlog.md`](../../guide/execution-backlog.md) · [`v43_maintenance_and_research_plan_2026q3.md`](../../plan/active/v43_maintenance_and_research_plan_2026q3.md) · [`p0a_w38_prep_20260925.md`](./p0a_w38_prep_20260925.md)

**本番 TOML 自動反映禁止** · `ops-safety`: 本精査では `analysis:*` / 実 DB 書込を起動しない。

---

## 要点

- **結論**: いま回せる最優先は **Y1 月次保守（定例 2026-09-07 · 18 日遅れ）** である。第39週の週次全鎖は **週末データ未着のため不可**。
- **根拠**: 今日は ISO **2026w39 · 金曜**。DB は **9/21・9/22 のみ**（24 レース · 319 行）。土日（9/26・9/27）は 0。
- **次点**: 埋め戻し週の **運用継続バッチ B**（AUD-26 · Release B 等）が **w33 以降未実施**。

---

## 1. 候補の一覧と判定

| 優先  | 候補                        | 状態（2026-09-25 06:58 JST プローブ）                                 | 判定         |
| ----- | --------------------------- | --------------------------------------------------------------------- | ------------ |
| **1** | **Y1 月次保守**（9/7 定例） | 前回 2026-07-17（08-03 前倒し）· 次回予定 **2026-09-07** · **未実施** | **実行可**   |
| **2** | **運用継続 B**（w34〜w38）  | 直近 batch B は **2026-08-19（w33）** · 以降欠落                      | **実行可**   |
| **3** | **P0-A 2026w39**            | 319 行 · 24 レース · 開催日は 9/21–22 のみ · `mvp_weekly` なし        | **ブロック** |
| —     | Gate 1 正式                 | 採用ゲート **連続 2 週 PASS** 待ち · 現状 `stop` streak **16**        | **ブロック** |
| —     | P0-A 2026w40                | 0 行                                                                  | **ブロック** |

---

## 2. データ到達（実測）

`load_race_entries` による週次プローブ（アプリ経路）。

| 週          | 開催窓           |    rows |  races | `mvp_weekly` | action / streak |
| ----------- | ---------------- | ------: | -----: | ------------ | --------------- |
| 2026w34     | 08-17〜08-23     |     936 |     72 | ✅           | stop / 12       |
| 2026w35     | 08-24〜08-30     |     967 |     72 | ✅           | stop / 13       |
| 2026w36     | 08-31〜09-06     |     943 |     72 | ✅           | stop / 14       |
| 2026w37     | 09-07〜09-13     |     628 |     48 | ✅           | stop / 15       |
| 2026w38     | 09-14〜09-20     |     334 |     24 | ✅           | stop / **16**   |
| **2026w39** | **09-21〜09-27** | **319** | **24** | ❌           | —（未実行）     |
| 2026w40     | 09-28〜10-04     |       0 |      — | ❌           | —               |

**2026w39 の内訳**: `race_date` は **2026-09-21 · 2026-09-22 のみ**。金曜時点で土日分は未着。`TEST_END=2026-09-27` の全鎖は **週末日以降**が前提。

補足: 組み込み `analysis:probe-doctrine-forward-weeks` は Doctrine W1–W4 と古い `P0_WEEK_LABEL=2026w31` のみを見る。**w39 判定には使えない**（本表の直プローブを正とする）。

---

## 3. 推奨 #1 — Y1 月次保守（遅れ回収）

### 3.1 なぜ最優先か

1. **スケジュール正本**（毎月第1月曜）上、**2026-09-07 が未実施**で 18 日遅れ。
2. **週次 P0-A と独立** — w39 データ待ち中でも回せる。
3. v43 傘の **Y1 並行レーン**であり、埋め戻し完了後の「空き」に載せるのが自然。
4. 次の第1月曜は **2026-10-05**。9 月分を先に閉じないと二重滞留になる。

### 3.2 ラウンド対応

| 順  | 項目                | 今回 round     | 前回正本                                                                                    |
| --- | ------------------- | -------------- | ------------------------------------------------------------------------------------------- |
| 1   | preset trial        | **13**         | [R12](./stage1_preset_trial_observation_20260716_round12.md)                                |
| 2   | COMBO-87106         | **11**         | [R10](./combo87106_observation_20260717_round10.md) · JSON `..._20260717_round10.json`      |
| 3   | deploy shadow pilot | **8**          | [R7](./stage1_deploy_shadow_pilot_observation_20260716_round7.md) · prior JSON `..._round7` |
| 4   | FPA003/FPA004       | **2026-09-25** | [2026-07-17](./fpa003_fpa004_performance_audit_20260717.md)                                 |

### 3.3 実行コマンド（同一日 · 順序固定 · 実行は指示後）

チェックリスト未作成 → 実施前に `docs/analysis/plans/v43_y1_monthly_maintenance_checklist_20260907.md` を起こす（08-03 版を雛形）。

```bash
# 1 preset trial round 13
uv run python scripts/run_stage1_preset_p3_trial_observation.py --round 13

# 2 COMBO round 11（OOF バックアップ先）
uv run task analysis:run-combo87106-observation -- --round 11 --backup-oof-first \
  --previous-json artifacts/monitoring/combo87106_observation_20260717_round10.json \
  --json-path artifacts/monitoring/combo87106_observation_20260925_round11.json \
  --md-path docs/analysis/evidence/combo87106_observation_20260925_round11.md

# 3 deploy shadow pilot round 8
uv run task analysis:stage1-deploy-shadow-pilot-observation -- --round 8 \
  --prior-observation artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260716_round7.json

# 4 FPA
uv run task analysis:run-five-presets-performance-audit
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup legacy_five \
  --normalize-budget-jpy 3000 \
  --max-races-per-window 0 \
  --run-id fpa003
```

サマリ evidence: `docs/analysis/evidence/v43_y1_monthly_maintenance_batch_20260925.md`（形式は [20260717](./v43_y1_monthly_maintenance_batch_20260717.md)）。

### 3.4 Done 条件 / 禁止

| 項目     | Done                                                               | 禁止                       |
| -------- | ------------------------------------------------------------------ | -------------------------- |
| 4 件     | 同一日完走 · 各 evidence · バッチサマリ 1 枚                       | 本番 TOML 自動反映         |
| 判定     | 各レーン CONTINUE / continue_review 等を記録（採否合議は別）       | 月次結果で閾値・本番切替   |
| 文書同期 | backlog · posture · v43 plan の「次 round / 次回日」を 10/5 へ更新 | コミットはユーザ指示時のみ |

### 3.5 リスク

| リスク                          | 緩和                                                        |
| ------------------------------- | ----------------------------------------------------------- |
| `analysis:*` 長時間（特に FPA） | 同一日バッチ · ログを `/tmp/vanguard_ops/` 等へリダイレクト |
| COMBO OOF バックアップ容量      | `--backup-oof-first` 前提 · ディスク確認                    |
| ops-safety                      | 明示指示なしでは起動しない（本精査は起動していない）        |

---

## 4. 推奨 #2 — 運用継続バッチ B（w34〜w38 キャッチアップ）

w31–w33 形式: [`ops_weekly_batch_b_20260819.md`](./ops_weekly_batch_b_20260819.md)。

| ID  | タスク                           | メモ                                                           |
| --- | -------------------------------- | -------------------------------------------------------------- |
| B1  | AUD-26 戦術 v3 週次観察          | `ops:aud26-tactic-weekly-kpi` · 窓例: w34–w38                  |
| B2  | Release B 手動購入・dry-run 監査 | 手動ログ有無の確認（ホスト未起動なら記録のみ）                 |
| B3  | CAL-LIVE / eval_lomo             | 2026-08-16 1 開催観察済 · 追加開催がなければ「継続観察」と明記 |
| B4  | 停止判定（週次ヘルス）           | w34–w38 すべて `stop` · streak 12→16 を表で固定                |

**Y1 と並行可**だが、長時間ジョブ衝突を避けるなら **Y1 完走後**が安全。

---

## 5. ブロック中 — P0-A 2026w39

| 項目           | 値                                                                     |
| -------------- | ---------------------------------------------------------------------- |
| 週ラベル       | `2026w39`                                                              |
| 開催窓         | 2026-09-21〜09-27 · `TEST_END=2026-09-27`                              |
| 現時点 DB      | 319 行 · 24 レース · **月・火のみ**                                    |
| 再開条件       | 土日開催が DB に載った後（目安: **2026-09-28 以降**の再プローブ）      |
| 手順           | 4 TOML `test_end` → `p0a_w21_full_chain.sh` 型 · 層 A `--skip-primary` |
| 期待される注意 | `stop` streak が 17 に伸びうる · `--continue-on-primary-stop`          |

**早期実行は禁止**: 金曜時点の 24 レースは「週が短い」可能性もあるが、**週末日未達**のため全鎖の前提を満たさない。

---

## 6. 推奨実行順（指示が出たとき）

```text
1) Y1 月次保守（checklist 起票 → R13/R11/R8 → FPA → batch サマリ → guide 同期）
2) 運用継続 B（w34–w38 · AUD-26 / Release B / 停止表）
3) （週末後）P0-A 2026w39 全鎖 + 層 A + results-history
```

Gate 1 正式は **触らない**（連続 PASS 条件未達）。

---

## 7. 更新履歴

| 日付       | 内容                              |
| ---------- | --------------------------------- |
| 2026-09-25 | 初版 — w38 完走直後の次タスク精査 |
