# Meta `popularity` — 再学習要否判断（2026-06-12）

## 要点

- **前提**: [`meta_popularity_column_audit_20260612.md`](./meta_popularity_column_audit_20260612.md) — 2026w23 primary CSV に `popularity` 列あり
- **結論**: **即時の緊急再学習は不要**。次回 meta 再学習は **exclude 済みコード** で実行する。

## 判断根拠

| 観点       | 内容                                                                                      |
| ---------- | ----------------------------------------------------------------------------------------- |
| コード     | PR #10 で `_build_feature_columns` / optimizer 双方が `popularity` を **常時 exclude**    |
| 影響範囲   | 列が載ったのは **2026w23 の 1 週**（2026w22 は列なし）                                    |
| リーク型   | 確定人気は T-30 Meta 契約に反するが、**以降の学習経路は遮断済み**                         |
| 開発姿勢   | 本番運用なし — 本番 TOML 自動反映なし · shadow/開発レーン中心                             |
| 既存成果物 | 2026-06-08 stepe 再学習は M-6 **前**。w23 週次が当該モデルで走った可能性はあるが **限局** |

## 決定

| 項目                 | 方針                                                                                     |
| -------------------- | ---------------------------------------------------------------------------------------- |
| **即時再学習**       | **不要** — exclude で再発防止を優先                                                      |
| **次回 meta 再学習** | 通常スケジュール（週次/stepe 更新）で **M-6 マージ後コード** を使用                      |
| **任意フォロー**     | `build_meta_dataset` 出力から `popularity` 列自体を落とす（P1 · ホワイトリスト化の一部） |
| **本番再開時**       | 再開合議で **直近 N 週の meta モデル再生成** をチェックリストに含める                    |

## 確認コマンド（再掲）

```bash
head -1 artifacts/monitoring/mvp_weekly/2026w23_predictions_meta_week.csv | tr ',' '\n' | rg -x popularity
uv run pytest tests/unit/test_meta_model_runner_popularity_exclude.py -q
```

## 参照

- M-6 監査: [`meta_popularity_column_audit_20260612.md`](./meta_popularity_column_audit_20260612.md)
- P0 完了: [`p0_closure_report_20260612.md`](./p0_closure_report_20260612.md)
