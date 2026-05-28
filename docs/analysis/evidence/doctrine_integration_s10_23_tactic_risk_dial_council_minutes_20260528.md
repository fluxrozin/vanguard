# §10 #23 戦術プリセット製品哲学 — リスクダイヤル可決 — 議事録 — 2026-05-28

## 論点

ゼロベース検討の結果、戦術プリセット（保守・標準・分散・積極）を次のどちらとして正本化するか。

| 案 | 定義 |
| -- | ---- |
| **A** | **リスクダイヤル** — ② 賭け金層の予算・点数・ERI・集中度・カバー通過のみを切替。券種・軸馬は週次 TOML / EV ゲートに委ねる |
| **B** | **買い方の型** — ③ 券種配分までプリセットで拘束（採用券種マトリクス ◎○△✗ をコード正本化） |

## 可決

| ID | 結論 |
| -- | ---- |
| **S10-23-TACTIC-PHILOSOPHY** | **案 A 可決** — 戦術プリセットは **リスクダイヤル** とする |

## 根拠（合議メモ）

1. 現行 `build_single_race_option_presets` / `_apply_pro_race_tactic_preset` は既に案 A である（② `single_race_*` のみ上書き）。
2. `optimization-design.md` §10.7（② のみ・③ 非接触）と整合する。
3. 標準（`pro_race_tactic=null`）＝週次 `long_horizon` 正本を壊さない。
4. 券種マトリクスを③ に接続する案 B は **本期スコープ外**（Gate / 層 A 優先・実装コスト大）。
5. Vol.III §07 の「主な券種」「軸馬数」は **思想・UX ガイダンス**として残し、**実行契約にはしない**。

## 否決・延期

| 項目 | 扱い |
| ---- | ---- |
| 案 B（`TacticalPolicy`・券種ハードフィルタ・プリセット別 `w_*`） | **本期否決** |
| v2.7「`build_single_race_option_presets` と採用券種マトリクスの完全整合」 | **撤回** — 文書上の過大表現を修正（本議事録以降） |
| 案 B の再審 | **次クォーター四半期合議**（新 PRO 統計・`preset_backtest` で券種構成乖離が顕著な場合のみ起票） |

## 正本への反映

| 対象 | 内容 |
| ---- | ---- |
| `webui-guide.md` §9.4.5.2 / §9.4.5.2a | リスクダイヤル定義・マトリクスを **UX ガイダンス**に格下げ |
| `doctrine-integration-plan.md` §5.17.6.5 / §8.2 / §10 #23 | 本可決を追記 |
| `optimization-design.md` §10.7 | 製品哲学の追記 |
| `doctrine-integration-checklist.md` §4.27 | 完了チェック |

## 実装への影響

- **コード変更**: **不要**（現状維持が正本）。
- **係数調整**（`VANGUARD_SINGLE_RACE_PRESET_PROFILE`）: 合議で再調整可（§8.2 可変条件・リスクダイヤル範囲内）。
- **UI**: 戦術ボタンは「予算・点数・リスク」のダイヤルとして説明可能。券種マトリクスを UI に出す場合は **「傾向の目安」** と注記する。

## 関連

- [P17 UI minutes](./doctrine_integration_P17_ui_council_minutes_20260528.md)（#21 切替・#19 BT 暫定）
- [optimization-design.md §10.7](../../docs/spec/optimization-design.md#107-milp-制約と戦術プリセットの分離原則plan-51765voliii-07)
