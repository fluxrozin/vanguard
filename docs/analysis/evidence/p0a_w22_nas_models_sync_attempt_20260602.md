# P0 w22 本番 models 同期 — WSL 試行記録（2026-06-02）

## 目的

[`results-history.md` §6.26](../../history/results-history.md#626-週次-p0-a-2026w22-と-shrink-推奨2026-06-01) の follow-up: 開発ホストで更新済みの `artifacts/models/stage1_*`（c02 Run `20260601-184216`）を **NAS 本番**へ同期する。

## 試行結果

| 試行 | コマンド                                | 結果                                                         |
| ---- | --------------------------------------- | ------------------------------------------------------------ |
| 1    | `ssh deploy@DS1823xs`                   | **失敗** — `Could not resolve hostname ds1823xs`（WSL DNS）  |
| 2    | `ssh -p 15722 deploy@ssh.keiba-lab.com` | **未接続** — 本環境から NAS SSH 到達不可（LAN / 外部回線要） |

## 手動同期手順（運用者 · NAS 到達可能ホスト）

正本: [`operations-guide.md`](../../guide/operations-guide.md) **§5.1.3**。

1. 開発ホスト `artifacts/models/` の以下を NAS `/volume1/docker/vanguard/artifacts/models/` へ rsync:
   - `stage1_model.joblib` · `stage1_calibrator.joblib` · `stage1_te_maps.joblib`
   - `stage1_feature_columns.json` · （存在すれば）`stage1_ranker.joblib` · `stage1_ranking_aux.json`
   - 券種校正・`wide_cooccurrence.json` 等（週次パイプライン出力分）
2. NAS 上: `docker compose restart api`（`inference_engine` / Meta live キャッシュ破棄）
3. 監査: 予測 1 件 · §5.1.3 項 5

```bash
# 例（NAS 到達可能ホストから · パスは環境に合わせる）
rsync -av --delete \
  /path/to/vanguard/artifacts/models/stage1_* \
  deploy@DS1823xs:/volume1/docker/vanguard/artifacts/models/
ssh -p 15722 deploy@ssh.keiba-lab.com \
  'cd /volume1/docker/vanguard && docker compose restart api'
```

## 状態

- **WSL 自動同期**: **ブロック**（SSH 到達不可）
- **手動同期**: **完了**（2026-06-02 · 運用者実施 · DS1823xs `/volume1/docker/vanguard/artifacts/models/` · §5.1.3）
- **BetTypeSpec env**: **完了**（C25-GO-1 · [`doctrine_integration_bet_type_spec_prod_go_20260602.md`](./doctrine_integration_bet_type_spec_prod_go_20260602.md)）
- **OTP meta\_\* 同期**: **完了**（2026-06-01 · [`otp_ops_recommended_sequence_20260601.md`](./otp_ops_recommended_sequence_20260601.md)）

## 完了（2026-06-02）

運用者により P0 w22 由来の `stage1_*`（および週次パイプライン出力分の校正等）を NAS 本番へ同期し、`operations-guide.md` §5.1.3 に従い API 再起動を実施した。WSL からの自動 rsync は引き続き不可である。

## 関連

- **L1-3 NAS 反映**（2026-06-02 · L1 `stage1_*` + `meta_*`）— [`layer1_pure_l1_3_cutover_20260602.md`](./layer1_pure_l1_3_cutover_20260602.md)
- 総合レビュー R-repo_head follow-up · [`comprehensive_review_repo_head_20260602.md`](./comprehensive_review_repo_head_20260602.md)
- P0 証跡: [`p0a_w22_prep_20260601.md`](./p0a_w22_prep_20260601.md)
