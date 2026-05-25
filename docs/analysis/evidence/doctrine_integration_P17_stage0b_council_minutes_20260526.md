# Doctrine Integration P17 — Stage 0b 設計凍結合議 議事録 — 2026-05-26

**準備資料**: [stage0b_council_pack](./doctrine_integration_P17_stage0b_council_pack_20260526.md)

---

## 開催情報

| 項目 | 内容                                             |
| ---- | ------------------------------------------------ |
| 日時 | 2026-05-26                                       |
| 論点 | §10 #18 P17 Stage 0b 設計凍結                    |
| 正本 | [`webui-guide.md`](../../spec/webui-guide.md) §9 |

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID       | 論点                        | 結果     |
| -------- | --------------------------- | -------- |
| P17-0b-1 | §9.1 新 UI ルート 8 本      | **可決** |
| P17-0b-2 | §9.2 セッションフロー       | **可決** |
| P17-0b-3 | §9.4 影響プレビュー 2 段    | **可決** |
| P17-0b-4 | §9.5 `single_race_opt` 廃止 | **可決** |
| P17-0b-5 | §9.6 統計連続性             | **可決** |

### P17-0b-3 補足

Stage 1 で `POST /api/portfolio/mutation/preview` と commit の `preview_hash` 強制を実装する。UI 3 項目（1 レース上限変更・4 週 stake 再計算・採用ゲート関係）は Stage 2 `/pro/settings` で必須表示とする。

### P17-0b-5 補足

Gate 4 は **P17 リリース + 新 PRO 統計 forward 1 週体制**までを射程とし、n_bets 不足時の PASS/FAIL 確定は次四半期合議に持ち越す（Plan §5.17.6.3）。

---

## 事後反映

- [x] `webui-guide.md` §9 Status → **Frozen**
- [x] checklist §5.13 Stage 0b 草案 → 合議可決
- [x] checklist §2 P17 Stage 0b 合議
- [ ] Stage 1 起票（`session_mode`・mutation preview API）
