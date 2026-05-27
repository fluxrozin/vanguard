# Doctrine Integration P9 — pace_scenario Brier ablation — 2026-05-27

## 目的

Phase 1 OOF Brier **0.328**（参考 < 0.20 未達）の主因（クラス不均衡・閾値）を ablation で検証し、Gate 3 合議材料とする。

## 実行

```bash
uv run task analysis:race-meta-brier-ablation -- --start 2024-01-01 --end 2025-12-31
```

- データ: PostgreSQL `192.168.1.10`、**6,863** レース（Phase 1 と同範囲）
- 成果物 JSON: `artifacts/race_meta/ablation/race_meta_brier_ablation_20260527.json`
- 実装: `src/vanguard/analysis/race_meta_ablation.py` / `scripts/run_race_meta_brier_ablation.py`

## OOF Brier 結果

| ablation                        | Brier     | 参考 <0.20 | 備考                                  |
| ------------------------------- | --------- | ---------- | ------------------------------------- |
| **baseline_5class**（既定閾値） | **0.328** | 未達       | Phase 1 と一致                        |
| class_weight_balanced           | 0.355     | 未達       | 5 値 + `class_weight=balanced` — 悪化 |
| merge_3class_fast_middle_slow   | 0.325     | 未達       | SUPER_HIGH+HIGH→FAST 等               |
| **threshold_relaxed_middle**    | **0.160** | **達成**   | MIDDLE 帯拡大（下表）                 |
| threshold_tight_middle          | 0.373     | 未達       | MIDDLE 帯縮小 — 悪化                  |
| merge_3class + class_weight     | 0.352     | 未達       | 3 値 + balanced — 悪化                |

### threshold_relaxed_middle の閾値

| パラメータ | 既定 (Vol.II §06) | relaxed |
| ---------- | ----------------- | ------- |
| super_high | 1.20              | 1.25    |
| high       | 1.05              | 1.08    |
| middle_low | 0.95              | 0.92    |
| slow       | 0.80              | 0.78    |

### ラベル分布の変化（threshold_relaxed_middle）

| ラベル     | baseline | relaxed   |
| ---------- | -------- | --------- |
| MIDDLE     | 4,704    | **6,158** |
| HIGH       | 2,153    | **705**   |
| SLOW       | 4        | **0**     |
| SUPER_HIGH | 2        | **0**     |
| SUPER_SLOW | 0        | **0**     |

**所見**: relaxed 閾値は実質 **2 有効クラス**（MIDDLE / HIGH のみ）に収束し、Brier 改善の主因は希少クラス消滅である。5 値契約（Vol.II §06 / DECISION READ 01/02）との整合を Gate 3 合議で判定する必要がある。

## 合議推奨（Gate 3）

| 案  | 内容                                                                                                   | 推奨                                   |
| --- | ------------------------------------------------------------------------------------------------------ | -------------------------------------- |
| A   | **既定 5 値閾値を維持**し、Brier 参考 <0.20 は **参考値として許容**（race-meta は Decision READ 補助） | 現実的（Phase 1 所見と整合）           |
| B   | **relaxed 閾値を採用**し Vol.II §06 / `race_meta_labels.py` を改訂。SLOW/SUPER_SLOW 出力は常に ~0      | Brier 達成だが 5 値意味が薄れる        |
| C   | **3 値分類（FAST/MIDDLE/SLOW）**へ契約変更 + Decision READ 閾値の再定義                                | 中長期。ablation 単体では Brier 未改善 |

**暫定結論**: 本 ablation では **案 A を維持**し、Phase 2 配線後に Decision 寄与で評価する。案 B/C は Gate 3 三者合議で明示可決が必要。

## 合議確定（2026-05-27）

**案 A 可決** — 5 値閾値維持；Brier < 0.20 は参考値のみ（ハードゲート対象外）；Phase 2 配線 proceed — [minutes](doctrine_integration_gate3_p9_council_minutes_20260527.md) / [ballot](doctrine_integration_gate3_council_ballot_20260527.md)

## 次アクション

- [x] Gate 3 部分合議で Brier 参考値の扱い（案 A）を確定
- [ ] Phase 2: `decision_race_meta_wiring.py` 配線 + 学習済みモデル接続
- [ ] 案 B/C（閾値改訂）は次クォーター再検討 — 本合議では不採用

## 参照

- [Phase 1 evidence](doctrine_integration_P9_phase1_20260527.md)
- runbook §9 / Plan §5.9
