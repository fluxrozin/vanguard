# データ待ち — 推奨着手順バッチ完走 — 2026-06-25

## 要点

- **目的**: w26 DB 待ち中の推奨着手順（A1〜C1）を一括完走する。
- **ブロッカー継続**: `2026w26` DB 出走 **0 行**（プローブ 2026-06-25T17:36 JST 相当）
- **本番 TOML 自動反映**: **禁止**
- **第 2 パス**（17:35 JST）: P17 HTTP 完走 · Release B **PASS** · AUD-26 週次メモ起票

---

## 1. 実行サマリ

| #   | タスク                 | 結果    | 証跡 / 備考                                                                                     |
| --- | ---------------------- | ------- | ----------------------------------------------------------------------------------------------- |
| 1   | A1 日次プローブ        | ✅      | w26 **0 行**                                                                                    |
| 2   | A2 P6 スキッププローブ | ✅      | `any_skip=false`                                                                                |
| 3   | A3 Gate1 forward       | ✅      | `prod_forward_weeks_completed=3`                                                                |
| 4   | A4 P17 Stage5 監視     | ✅      | compose 起動後 **HTTP 応答確認** · pytest PASS                                                  |
| 5   | A5 戦術 v3 機械 smoke  | ✅      | 四戦術 Delta OK                                                                                 |
| 6   | B2 AUD-26 NAS 目視     | ✅      | **2026-06-25 運用者実施** — [NAS 証跡](./tactic_preset_v3_operator_observation_20260625_nas.md) |
| 7   | B1 T2-8 periodic smoke | ✅      | ゲート通過                                                                                      |
| 8   | B4 Release B dry-run   | ✅      | ログ整理後 **PASS** — [remediation](./phase_t_release_b_log_remediation_20260625.md)            |
| 9   | B3 Release B 手動購入  | ✅ 記録 | 6/8 アーカイブログ review **PASS** · 次開催日は追記継続                                         |
| 10  | B4 AUD-26 週次 KPI     | ✅      | [週次メモ](./tactic_preset_v3_operator_observation_20260625_weekly.md)                          |
| 11  | C1 付帯 smoke          | ✅      | `app:verify-bet-type-spec-staging` PASS                                                         |

---

## 2. コマンド証跡

### 2.1 プローブ（2026-06-25）

```bash
uv run task analysis:probe-doctrine-forward-weeks
uv run task analysis:probe-p6-skip-races
```

| 週      | db_entry_rows | db_ready |
| ------- | ------------- | -------- |
| 2026w23 | 687           | true     |
| 2026w24 | 975           | true     |
| 2026w25 | 1004          | true     |
| 2026w26 | **0**         | false    |

### 2.2 Gate1 forward

```bash
uv run task analysis:check-doctrine-gate1-forward
```

| 指標                         | 値   |
| ---------------------------- | ---- |
| prod_forward_weeks_completed | 3    |
| p1_shadow_pass_weeks         | 2    |
| p13_gate_ready               | true |
| gate1_layer_a_started        | true |

### 2.3 T2-8 ローカル欠落解消

```bash
mkdir -p artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426_budget5k/portfolio_out
gunzip -c tests/fixtures/t2_8_l2a/p44_t2_8v2_l1l2_aligned_20260426_budget5k_portfolio_bets.csv.gz \
  > artifacts/portfolio_opt/p44_t2_8v2_l1l2_aligned_20260426_budget5k/portfolio_out/portfolio_bets.csv
uv run task t2-8-l2a-periodic-smoke
```

- 復元行数: **39289**（ヘッダ除く）
- enforce 対象 `exacta` / `show` / `trio`: **ゲート通過**
- CI 凍結 gzip 突合: **PASS**

### 2.4 P17 Stage5 監視

```bash
docker compose up -d api frontend
uv run task analysis:monitor-p17-stage5
```

- PLAY 行除外 pytest: **PASS**
- Legacy API: HTTP **401**（認証要 · 410 相当の廃止経路）
- Frontend routes: **307/308** リダイレクト（想定内）
- forward プローブ: w26 **0 行**

### 2.5 Release B ログ整理（第 2 パス）

```bash
uv run task analysis:run-phase-t-release-b-dry-run-soak
uv run task analysis:run-phase-t-release-b-dry-run-log-review
uv run task analysis:run-phase-t-release-b-live-micro-readiness
```

- dry_run_log_review: **PASS** · live_micro_experiment_readiness: **allowed**
- 詳細: [`phase_t_release_b_log_remediation_20260625.md`](./phase_t_release_b_log_remediation_20260625.md)

### 2.6 付帯

```bash
uv run task app:verify-bet-type-spec-staging
uv run task analysis:p4-opt-gate10-audit -- --replay-id 20260625 --trials 1,36 --weeks 2026w24,2026w25
```

P4: `status=FAIL` · `prod_go=false`（6/23 復旧記録と同趣旨 · 本番判断変更なし）

---

## 3. Release B（解消済み · 2026-06-25 第 2 パス）

初回調査で特定した NG 4 件は、ログローテーション + baseline 再同期で **PASS** した。

証跡: [`phase_t_release_b_log_remediation_20260625.md`](./phase_t_release_b_log_remediation_20260625.md) · [`phase_t_release_b_dry_run_log_review_20260605.md`](./phase_t_release_b_dry_run_log_review_20260605.md)

---

## 4. 運用者作業

| 項目             | 内容                                                                                       |
| ---------------- | ------------------------------------------------------------------------------------------ |
| AUD-26 NAS 目視  | ✅ **2026-06-25 完了** — [証跡](./tactic_preset_v3_operator_observation_20260625_nas.md)   |
| AUD-26 週次 KPI  | ✅ **2026-06-25** — [週次メモ](./tactic_preset_v3_operator_observation_20260625_weekly.md) |
| Release B 実ログ | 次の実開催日に **追記** 継続（6/8 分はアーカイブで review PASS）                           |

---

## 5. w26 到達後（変更なし）

正本: [`p0a_w26_prep_20260623.md`](./p0a_w26_prep_20260623.md)

---

## 6. 更新履歴

| 日付       | 内容                                                           |
| ---------- | -------------------------------------------------------------- |
| 2026-06-25 | 第 2 パス — P17 HTTP · Release B PASS · AUD-26 週次メモ        |
| 2026-06-25 | AUD-26 activation §6 を U4 3 択に同期 · **NAS 目視 PASS** 記録 |
