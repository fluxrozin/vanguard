# Vanguard Integrated Final Review

対象: `8557b64`（profile=code・2026-06-11 生成 ZIP）。入力: フェーズ 00〜08 の各レビュー Markdown（本統合はそれらの統合・矛盾解消・優先順位付けであり、新規調査は ID の突合確認に限定した）。**evidence / artifacts / scripts / 一部 docs は ZIP 外**であり、それに依存する判定は「未検証」と明記する。

## A. 総合判定

**FAIL**

判定理由（最終判定ルールへの適用）:

1. **Blocker が 5 件残存**（B-1〜B-5）— ルール上この時点で FAIL。
2. **データリーク疑いが未解消** — ガードの穴は再現済み（B-1）、Meta の確定人気混入（M-6）は artifacts 不在で白黒未確定。
3. **adoption gate 未達を本番候補扱いしうる** — 昇格ツールが gate を検査しない（B-2）。
4. **資金管理の不変条件が複数レーンで不成立** — 予算超過の再現バグ（M-12）、MILP レーンの guardrail/halt/per-ticket cap 不適用（M-13）、live shrink 未配線(M-14)。誤購入の最終防壁は「投票非連携」だが、推奨額の過大化リスクは実在する。
5. **Cursor rules が中核仕様の防衛をゼロ件しか持たず**（B-5）、存在しない機能を規範化（M-1）— 今後の誤実装を誘導する状態。

ただし、本システムの土台（walk-forward 設計、t6 オッズ契約、封印 holdout、実払戻決済、認証、UI の誠実な見送り表示、L2a 凍結ゲート回帰）は高水準であり、**FAIL の大半は「柵の穴」であって「構造の腐り」ではない**。P0 修正は局所的で、修正可能性は高い。

### A'. P0/P1 完了後の総合判定（`bb16a0f` · 2026-06-12 追記）

**PASS with follow-ups**

上記 §A の FAIL は **`8557b64` 外部レビュー当時のスナップショット**として維持する。P0-full（§K）· P1-full（§L）完了後の再判定は次のとおり。

1. **Blocker B-1〜B-5** — P0 で解消済み。
2. **P1 Major M-13〜M-22** — コード・文書・テスト上は解消済み（PR #15）。M-10 は spec 正本のみ · コード分離は中期 follow-up。
3. **M-9 PiT 監査** — 定例実行完了。260 違反検出 · 上流 ETL データ品質は follow-up（[`pit_race_entry_stats_audit_20260612.md`](../analysis/evidence/pit_race_entry_stats_audit_20260612.md)）。
4. **残キュー** — 09 §F **P2**（M-2〜M-5 文書統一 · 同着 fixture · 認証硬化等）。

## B. Blocker 統合一覧

| ID  | 領域               | 問題名                                                                                                                                                                                                                                                              | 根拠フェーズ                                | 影響                                                                                                           | 修正方針                                                                                                                       | 最小確認テスト                                                   |
| --- | ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| B-1 | データリーク       | banned feature guard が現行世代の市場列（`*_t6` 12 本・軌道 13 本）を素通し。spec 外の `allowed_exact` で市場列 2 本を pure 適格化済み。pure×市場フラグ併用を禁ずる validator なし。**再現済み（実関数で 27 本中検出 1 本のみ。allowed_exact 2 本は許可側に消化）** | 03 DL-B1（02 SP-M5・layer1-spec §5 と連動） | `layer1_pure=true` の保証が崩壊。pure 比較・U0 三模型・FPA001・採用判定の前提無効化                            | prefixes/suffixes 拡充、`allowed_exact` の spec 正式化（合議必須）、ModelConfig validator 追加                                 | guard に現行市場列 27 本を通し allowed 以外全件検出を assert     |
| B-2 | 評価妥当性 / gate  | 本番昇格ツール `phase_t_u_production_promotion(promote=True)` が **採用ゲートを一切検査せず** Optuna best TOML を PRODUCTION_TOML へ昇格（checks=戦術定数・reopt ファイル存在・サイズのみ）                                                                         | 06 EV-B1                                    | 多重比較の頂点（in-sample best）が gate なしで本番化 → ライブ ROI 系統下振れ・採用判定無効化                   | promotion に `evaluate_gate1`（後期窓 summary 対象）を必須 check 化、未達は blocked + 書き込み禁止                             | gate FAIL summary で promote=True が TOML を書かないこと         |
| B-3 | 仕様正本           | BetTypeSpec の状態が四つ巴矛盾: system-design「Prod GO・本番 ON・案 C」/ optimization-design「実装未配線・層 B FAIL・案 A」/ glossary「既定 OFF・staging」/ `.env.example`=ON                                                                                       | 02 SP-B1（07 でも env 系最重要と再確認）    | 掛け金形状フラグの正本が決定不能。層 B FAIL が真なら「FAIL 機能が env テンプレで ON」= gate 不変条件と直接衝突 | 最新合議事実を 1 つに確定 → system-design を正本化・他は参照化・`.env.example` 同期・日付/案番号統一                           | `grep BET_TYPE_SPEC docs/spec .env.example` の全ヒットが同一状態 |
| B-4 | ガバナンス / CI/CD | 「本番運用なし・Gate を完了条件にしない」開発姿勢が rules/docs に重複・日付 drift（正本 ZIP 外）したまま、**CD が CI 成功にゲートされず main push で即デプロイ**、昇格コードと無防備同居                                                                            | 01 CR-B1 + 08 TC-M1                         | 姿勢の効力が読み手依存のまま、壊れたコミット・gate 未検証変更が自動で本番へ届く最短経路が成立                  | development-posture 正本一本化 + 参照化、cd.yml を CI 成功条件（workflow_run）化 or ブランチ保護必須化                         | CI 故意失敗コミットで CD が起動しないこと                        |
| B-5 | Cursor rules       | ドメイン不変条件（リーク禁止・EV 式・Kelly 順序・gate・auto_halt・禁止操作）を守る `.mdc` ルールが **0 件**。かわりに実在しない「LLM 補助予測」を規範化                                                                                                             | 01 CR-B2（+CR-M1）                          | AI 駆動開発の防衛線が文体ルールのみ。B-1/B-2 型の誤実装を Cursor が再生産する構造                              | data-leak-guard / betting-math-invariants / adoption-gate / ops-safety 等 8 本の .mdc 追加（01 §G 案）、LLM 補助予測記述の削除 | 新規 .mdc が CI の docs 検査対象に含まれること                   |

## C. Major 統合一覧

| ID   | 領域                 | 問題名                                                                                                                                                                                              | 根拠フェーズ                        | 影響                                                       | 修正方針                                                        | 最小確認テスト                                    |
| ---- | -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------- | ------------------------------------------------- |
| M-1  | Cursor rules         | 実在しない「LLM 補助予測」の規範化                                                                                                                                                                  | 01 CR-M1                            | 誤実装誘導                                                 | 該当記述削除                                                    | rules grep 0 件                                   |
| M-2  | Cursor rules         | plain-language 最優先が spec 契約・レビュー出力と衝突                                                                                                                                               | 01 CR-M2/M3                         | 仕様文の意図しない書換え                                   | 適用除外 glob 明記                                              | —                                                 |
| M-3  | 仕様正本             | 開発姿勢の重複・日付乖離（B-4 の文書側）                                                                                                                                                            | 01/02 SP-M1                         | 週次契約の効力曖昧                                         | 正本一本化                                                      | 日付一致 grep                                     |
| M-4  | 仕様正本             | EV 式二系統（分析系 capped×alpha vs 執行系 §9.3 slippage）の関係未定義                                                                                                                              | 02 SP-M2 / 04 / 05 で用途分離は確認 | 閾値の意味の取り違え                                       | spec に 1 節新設（両系統の定義と使用先）                        | 系統別数値固定テスト                              |
| M-5  | 仕様正本             | 戦術プリセット個数 3/4/5 揺れ・gamble の hit_rate ベースライン不在                                                                                                                                  | 02 SP-M3                            | FPA001 判定基準の崩れ・監視空白                            | glossary 単一正本表 + 全文書統一                                | 個数表記 grep 統一                                |
| M-6  | データリーク         | Meta 学習特徴に**確定人気** `popularity` 混入しうる（blacklist 方式・primary drop_columns 空・live は実行時人気）— **確認次第 Blocker**                                                             | 03 DL-M1                            | T-30 契約違反・ROI 上振れ                                  | exclude 追加 or t30 人気置換、ホワイトリスト化                  | `_build_feature_columns` が popularity を返さない |
| M-7  | データリーク         | レガシー確定オッズ学習レーンが warning のみで存続                                                                                                                                                   | 03 DL-M2（02 SP-M5）                | pure 比較汚染                                              | 明示 opt-in + run 名強制                                        | opt-in なしで ValueError                          |
| M-8  | データリーク         | 旧形式 meta CSV（odds_t30_source なし）でリーク除外が無音フェイルオープン                                                                                                                           | 03 DL-M3                            | 確定オッズ proxy 行混入                                    | strict 既定 ON                                                  | 列なしで例外                                      |
| M-9  | データ品質           | race_entry_stats の PiT 正しさが外部 ETL 信頼のみ・未検証                                                                                                                                           | 03 DL-M4                            | 全特徴が結果由来になる最悪ケース                           | PiT 監査スクリプト定例化（要DB）                                | starts 単調性サンプル検査                         |
| M-10 | 勝馬予測             | Meta live が校正済み確率を min-shift スコアで置換し下流が勝率として EV 計算                                                                                                                         | 04 PL-M1                            | 確率と期待値スコアの混同・閾値意味変化                     | スコアは選抜重みに限定 or 確率写像の校正器                      | 一様 return で擬似一様化を固定                    |
| M-11 | 勝馬予測             | 保存キャリブレータの fit 入力が rank blend 抜き vs 推論は blend 込み適用                                                                                                                            | 04 PL-M2                            | ranking_aux 配備時の系統的確率歪み                         | calib_for_save に blend 分岐追加                                | fit/適用合成一致 assert                           |
| M-12 | 資金管理             | `_scale_down_to_budget` が 100 円下駄で**予算超過のまま返る**（再現済み: b_disp300・5 券 → 500）                                                                                                    | 05 BS-M1                            | stake 過大計上・関数契約違反                               | 縮小文脈は 100 円未満ドロップ + 最終 assert                     | 再現ケースで合計 ≤ b_disp                         |
| M-13 | 資金管理             | simulator MILP レーンが halt・guardrail 乗数・kelly per-ticket cap を**いずれも不適用**（docstring は保護を主張）                                                                                   | 05 BS-M2                            | 高 EV 低確率 1 点集中・shrink/halt 無視のバックテスト      | MILP に halt 分岐・per-ticket 制約・解後乗数                    | halt 空・cap 反映・乗数半減の 3 assert            |
| M-14 | 資金管理 / auto_halt | live shrink が guardrail_multiplier フィールド経由で**一切効かない**（消費箇所は sim greedy のみ・service 呼出は recommendation/auto_halt_status 未指定）。実機序は runtime override の予算キー縮小 | 05 BS-M3（07 OS-M1 と連動）         | auto_halt warn 由来 shrink が live で不発・spec と機序乖離 | 乗数配線 or spec 書換えで一本化                                 | multiplier=0.5 が推奨額へ到達                     |
| M-15 | 資金管理             | greedy 縮小・guardrail 乗算後の 100 円再丸め欠落（BT 忠実度）                                                                                                                                       | 05 BS-M4                            | ゲート境界の判定揺れ                                       | 縮小後 floor_100 追加                                           | 0.5×300→100 or 0                                  |
| M-16 | 評価妥当性           | best-of-grid → gate の選択後検定（封印/forward 確認が機械強制でない）                                                                                                                               | 06 EV-M1                            | PASS の楽観化                                              | PASS_PENDING_FORWARD 中間状態の機械化                           | run_meta 必須フィールド                           |
| M-17 | 再現性               | run_meta に git hash・config 内容・データ母数・依存版なし                                                                                                                                           | 06 EV-M2                            | 過去結果の完全再現不能                                     | git_sha/config_sha256/全文コピー追加                            | run_meta スキーマテスト                           |
| M-18 | 評価指標             | gate 第一級指標 `roi_proxy_corrected` の定義式が spec 不在                                                                                                                                          | 02 SP-M4 / 06 EV-M3                 | 係数再推定の自由度 = gate 操作余地                         | methodology に定義・更新凍結条件を明文化                        | summary に係数+evidence 必須                      |
| M-19 | banned guard 義務    | guard 義務が `layer1_pure=true` 限定・省略 +include_odds は warning（fail-open）                                                                                                                    | 02 SP-M5 / 03                       | 「全経路で guard」不変条件の不成立                         | 経路網羅表の spec 固定 + opt-in 必須化（M-7 と統合）            | —                                                 |
| M-20 | 運用安全性           | live 主レーンの自動防衛が「予算上限＋手動」に縮退（auto_halt 監視のみ＋breaker monitor_only＋M-14＋fallback circuit 既定 OFF の合成）。Release B より薄い非対称                                     | 07 OS-M1                            | 週末異常時に自動縮小なし                                   | circuit 既定 ON・M-14 修正・防衛全量の 1 表明文化               | circuit 遷移テスト                                |
| M-21 | API/UI               | v2→v3 preset 意味付替え（aggressive→参戦最大化・旧積極→gamble）の snapshot 表示解決が未検証                                                                                                         | 07 OS-M2                            | 過去成績の戦術誤認                                         | version 分岐 mapper + テスト                                    | v2 fixture 表示テスト                             |
| M-22 | テスト/CI            | artifacts 前提テスト（batch↔realtime 回帰・昇格 TOML ガード）が CI で恒常 skip                                                                                                                      | 08 TC-M3                            | 「存在しないものは検査しない」                             | skip ベースライン検査 + NAS scheduled 実行 + promotion フック化 | skip 件数一致                                     |
| M-23 | デプロイ             | stop→build 順・失敗時自動ロールバックなし（旧コンテナ削除済・コードは全削除同期）                                                                                                                   | 08 TC-M2                            | デプロイ失敗 = サービス停止継続                            | build 先行 + :previous タグ復帰 + 手順明文化                    | 故意ビルド失敗で旧サービス生存                    |
| M-24 | 推論フェイルオープン | 推論時欠損特徴列の無警告 NaN 充填（+TE 欠如時 0.0）                                                                                                                                                 | 04 PL-M3/m1                         | 劣化予測の無警告本番流入                                   | warning + 閾値超で失敗化                                        | 欠損 1 列で warning assert                        |

## D. Minor / Nit 統合一覧

各フェーズの Minor/Nit は原典を正とし、ここでは横断テーマのみ列挙する（個票は各フェーズ §B 参照）。

- **PLAY 残骸 3 箇所**（portfolio-budget 行 32、webui-guide 行 140・1457）— obsolete 注記で解消（02 SP-m2）。CI に `rg "PRO / PLAY" docs/spec` を追加すれば再発防止（08）。
- **auto_halt レガシー上書き関数の温存**（auto_halt.py 行 389・テスト専用）— 削除推奨（02 SP-m1）。不変条件の文言も「監視のみ＋shrink は guardrail 乗数」へ更新。
- **沈黙劣化の小経路群**: TE 欠如 0.0（04 PL-m1）・9999 オッズセンチネルのペア間接混入（04 PL-m2）・pipeline fallback の鮮度ゲート不在（04 PL-m3）・simulator 近似決済の spec 明文不足（05 BS-m1）。
- **認証硬化**: jti 任意（07 OS-m1）・`/api/` 前提ミドルウェア（OS-m2）・preview 掃除未確認（OS-m3）。
- **重複定義**: `_normalize_weights` ×2 + 券種重み第三列挙（08 TC-m2）— 新券種追加 12〜15 触点の主リスク。
- **同着の仕様・テスト不足**（02 F-1 / 03 / 05）— 実払戻レーンは構造上正しいが fixture が無い。
- **TE 自己エンコード・calib 小データ fallback・odds>0 行フィルタ**（03 DL-m1〜m3）— 軽微・記録済み。
- Nit: pulp ピン根拠、coverage 閾値、evidence ファイル名日付固定、dev UI 404/403 差分、ほか各フェーズ参照。

## E. 本番昇格可否

| 観点               | 判定                                       | 根拠                                                                                             | 残課題                                                                       |
| ------------------ | ------------------------------------------ | ------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| データリーク       | **FAIL**                                   | B-1 再現済み。時点整合設計（WF 分割・fold 内 TE・t6 契約・決済分離）自体は PASS 水準             | B-1 修正、M-6 の artifacts 確認（Blocker 昇格判定）、M-9 の PiT 監査（要DB） |
| 仕様正本           | **FAIL**                                   | B-3 四つ巴矛盾。正本自己宣言・相互参照様式は高水準                                               | B-3 確定、M-3/M-4/M-5/M-18                                                   |
| 勝馬予測           | PASS with follow-ups                       | 失敗時 fail-close 網羅・確率範囲構造保証（04）                                                   | M-10/M-11/M-24、Stage1 エンジン直接テスト不在                                |
| 馬券購入戦略       | PASS with follow-ups                       | EV 式 spec 一致・8 券種的中判定正確・実払戻厳密（05 §C/F）                                       | M-13（MILP 柵）、M-15、同着 fixture                                          |
| 資金管理           | **FAIL**                                   | M-12 再現バグ + M-13/M-14 の柵欠落で「乗数のみ」「予算内」不変条件が不成立                       | M-12〜M-15 修正と回帰固定                                                    |
| 評価妥当性         | **FAIL**                                   | B-2。封印 holdout・1x1 再現正本・L2a 凍結回帰は優秀                                              | B-2、M-16/M-18                                                               |
| 再現性             | PASS with follow-ups                       | seed/period/decision 記録・成果物一式保存・trial 監査可能                                        | M-17（git hash・config 凍結・データ母数）                                    |
| adoption gate      | **FAIL**                                   | 閾値定数は spec 完全一致（doctrine_layer_a_config 24–28）だが、昇格経路が gate を呼ばない（B-2） | B-2、p20 欠損 fail-open の合議、gate1 境界テスト                             |
| auto_halt          | PASS with follow-ups                       | 監視専用の設計どおり・直接書換え経路なし                                                         | M-14（warn shrink 不発）・レガシー関数削除                                   |
| API/UI             | PASS with follow-ups                       | 契約三者同期 CI 化・二段階 mutation 堅牢・見送り理由の誠実表示・monitor_only 明示                | M-21、封印 tactic の UI 無効化                                               |
| 運用安全性         | PASS with follow-ups（昇格判断上は要修正） | 失敗→NO_BET 網羅・Release B ガード模範的                                                         | M-20（自動防衛の縮退）、M-23                                                 |
| セキュリティ       | **PASS**                                   | compare_digest・fail-close・CORS 本番空・サーバ側署名・IPAT 非連携明文・secret 混入なし          | OS-m1/m2 の硬化のみ                                                          |
| テスト品質         | PASS with follow-ups                       | xfail 0・assert 欠落 0・mock 適正・L2a 回帰                                                      | M-22、P0 テスト 5 本の不在                                                   |
| CI/CD              | **FAIL**                                   | B-4（CD 非ゲート）+ M-23                                                                         | workflow_run 化・ロールバック                                                |
| Cursor rules       | **FAIL**                                   | B-5 + M-1/M-2                                                                                    | 8 本の不変条件 .mdc 追加                                                     |
| ドキュメント整合性 | PASS with follow-ups                       | docs-sync 規律・証跡相互参照は強い                                                               | PLAY 残骸・個数揺れ・リンク検査 CI                                           |
| （未検証群）       | 未検証                                     | evidence/artifacts/scripts/operations-guide/DB 実体が ZIP 外                                     | M-6 確定・PiT 監査・promotion evidence の人的 gate 痕跡・実測 SLA            |

### E'. P0/P1 完了後の再判定（`bb16a0f` · 2026-06-12）

§E 上表は `8557b64` 当時の判定。P0（§K）· P1（§L）後の **残 FAIL 観点**のみ再掲する。

| 観点               | P0/P1 後                 | 根拠（要約）               | 残 follow-up                 |
| ------------------ | ------------------------ | -------------------------- | ---------------------------- |
| データリーク       | **PASS with follow-ups** | B-1 · M-6 · M-7 · M-8 解消 | M-9 ETL 260 違反             |
| 仕様正本           | **PASS with follow-ups** | B-3 Prod GO 一本化         | P2: M-2〜M-5 · M-18 定義凍結 |
| 勝馬予測           | PASS with follow-ups     | M-11 · M-24 解消           | M-10 コード分離（中期）      |
| 馬券購入戦略       | PASS with follow-ups     | M-13 · M-15 解消           | P2: 同着 fixture             |
| 資金管理           | **PASS with follow-ups** | M-12〜M-15 · M-14 解消     | —                            |
| 評価妥当性         | **PASS with follow-ups** | B-2 · M-16〜18 解消        | —                            |
| 再現性             | PASS                     | M-17 解消                  | —                            |
| adoption gate      | **PASS**                 | B-2 昇格 gate 必須化       | p20 fail-open は合議済み     |
| auto_halt          | PASS with follow-ups     | M-14 解消                  | P2: レガシー関数削除         |
| API/UI             | PASS with follow-ups     | M-21 解消                  | 封印 tactic UI               |
| 運用安全性         | PASS with follow-ups     | M-20 · M-23 解消           | —                            |
| セキュリティ       | PASS                     | （変更なし）               | P2: jti 必須等               |
| テスト品質         | PASS with follow-ups     | M-22 解消                  | P2 · NAS scheduled           |
| CI/CD              | **PASS with follow-ups** | B-4 · M-23 解消            | ブランチ保護は運用側         |
| Cursor rules       | **PASS**                 | B-5 · M-1 解消             | P2: M-2 plain-language 除外  |
| ドキュメント整合性 | PASS with follow-ups     | PLAY 残骸等は P2 キュー    | P2 grep CI                   |

## F. 修正優先順位

### P0: 評価不能または本番不可を解消する修正

1. **B-1**: guard の suffix/prefix 拡充 + `allowed_exact` spec 正式化 + pure×市場 validator（+ M-19 統合）。
2. **B-2**: promotion への `evaluate_gate1` 必須化（後期窓 summary・blocked 時書込禁止）。
3. **B-3**: BetTypeSpec 状態の単一確定と 3 文書 + `.env.example` 同期。
4. **B-4**: cd.yml の CI ゲート化（workflow_run）+ 開発姿勢正本一本化。
5. **B-5**: ドメイン不変条件 .mdc 8 本の追加（01 §G 案）+ LLM 補助予測削除（M-1）。
6. **M-6**: 週次 primary meta CSV の popularity 列確認（要 artifacts）→ 混入なら即修正（exclude 追加）。リーク疑い解消は P0 扱い。
7. **M-12**: `_scale_down_to_budget` の縮小ドロップ化 + 最終 assert。

### P1: 本番リスクを下げる修正

M-13（MILP 柵 3 点）→ M-14（shrink 配線 or spec 改定）→ M-20（fallback circuit 既定 ON + 防衛全量の明文化）→ M-24（欠損列 fail-loud）→ M-8（strict odds_source）→ M-7（レガシーレーン opt-in）→ M-11（calib 合成一致）→ M-16/M-17/M-18（評価・再現性メタ）→ M-23（デプロイロールバック）→ M-15（100 円再丸め）→ M-10（Meta スコア意味論の設計確定）→ M-21（v2/v3 mapper）→ M-9（PiT 監査・要DB）→ M-22（CI skip ベースライン + NAS scheduled）。

### P2: 保守性・説明性を上げる修正

M-2/M-3/M-4/M-5（文書統一）、`_normalize_weights` 一本化、PLAY 残骸注記 + docs grep CI、同着 fixture、auto_halt レガシー削除、preview 掃除、認証硬化（jti 必須・deny-by-default）、coverage 閾値、evidence ファイル名タイムスタンプ化。

## G. 最小確認テストセット（P0 修正後に必ず実行）

1. guard 全量検出: 現行市場列 27 本 → allowed 以外全件 violation（B-1）。
2. pure×市場フラグ併用 TOML のロードが ValueError（B-1 validator）。
3. gate FAIL summary で `run_phase_t_u_production_promotion(promote=True)` が TOML 非書込・status=blocked（B-2）。
4. `evaluate_gate1` 境界 4 点（1.00 / −0.20 / 150 / p20=None）（B-2 付随）。
5. `grep BET_TYPE_SPEC` 全ヒット同一状態 + `.env.example` 既定が確定値（B-3）。
6. CI 故意失敗コミットで CD 不起動（B-4 — リポジトリ設定検証）。
7. `_build_feature_columns` に popularity 入り DF → 戻り値に不含（M-6）。
8. `_scale_down_to_budget(1000×5, b_disp=300)` → 合計 ≤ 300（M-12）。
   あわせて既存回帰: `uv run task quality:backend` と `uv run task t2-8-l2a-gate-check-ci` を緑で維持すること。

## H. 反証コマンド集

```bash
# B-1（即時・DB 不要・再現済み）
PYTHONPATH=src python3 - <<'EOF'
from pathlib import Path
from vanguard.analysis.layer1_pure_guard import collect_layer1_pure_violations
from vanguard.analysis.layer1_t6_market_features import T6_NATIVE_MARKET_FEATURE_NAMES
from vanguard.analysis.odds_trajectory_features import ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS
cols = list(T6_NATIVE_MARKET_FEATURE_NAMES) + list(ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS)
bad = collect_layer1_pure_violations(cols, banned_path=Path("configs/layer1_pure/banned_feature_columns.json"))
print(f"{len(bad)}/{len(cols)} detected")   # 実測 1/27 (implied_prob_t6 のみ) = 穴の実証
EOF

# B-2（即時）
rg -n "ADOPTION_GATE|evaluate_gate1" src/vanguard/analysis/phase_t_u_production_promotion.py || echo "gate 参照なし"

# B-3（即時）
rg -n "BET_TYPE_SPEC" docs/spec/ .env.example

# B-4（即時）
rg -n "workflow_run|needs:" .github/workflows/cd.yml || echo "CI ゲートなし"
rg -n "本番運用なし" .cursor/rules/ docs/

# B-5（即時）
rg -ln "リーク|banned|Kelly|adoption|auto_halt" .cursor/rules/ || echo "ドメイン不変条件ルール 0 件"

# M-6（任意・要 artifacts）: 週次 primary meta CSV ヘッダ
head -1 <meta_dataset_csv> | tr ',' '\n' | rg -x "popularity"
rg -n -A12 "drop_columns" configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml

# M-12（即時・再現済み）: 05 レビュー §I-1 のスクリプト（合計 500 > 300 を出力）

# M-13 / M-14（即時）
rg -n "guardrail_multiplier|staking_mode|kelly_max" src/vanguard/analysis/milp_selector.py
rg -n "\.guardrail_multiplier" src/vanguard --type py | rg -v tests

# M-9（任意・要DB）: horse_total_starts の race_date 昇順単調性をサンプル 1,000 頭で SQL 検査
# 既存回帰（中時間・DB 不要）
uv run task quality:backend && uv run task t2-8-l2a-gate-check-ci
```

## I. 最も危険な論理破綻トップ10

1. **「pure」の名の下に市場列が通る**（B-1）— ガードを信じる全評価・全比較の前提が崩れる。再現済み。
2. **gate なし本番昇格**（B-2）— Optuna best ＝多重比較の頂点をそのまま本番化できる。採用判定の存在意義を無効化。
3. **Meta が締切時点の確定人気で学習しうる**（M-6）— T-30 判断への微小未来情報。オフライン ROI を静かに上振れさせる型のリーク。
4. **確率とリターンスコアの取り違え**（M-10）— Meta 配置で「win_probability」の意味が変わり、EV ゲートの閾値が別物になる。
5. **掛け金フラグの正本不在**（B-3）— 「層 B FAIL の機能が env テンプレで ON」になりうる構成は、gate 思想そのものへの反例。
6. **縮小処理が増額する**（M-12）— 資金管理関数の契約違反。防壁が一枚（finalize）しかない。
7. **MILP レーンに柵がない**（M-13）— halt 中でも、shrink 中でも、1 点全張りでも、MILP バックテストは平然と通る。preset 比較の損益は柵なし世界の数字。
8. **shrink が live に届かない**（M-14 + M-20）— 監視は厚いのに自動防衛は予算上限のみ。Release B より主レーンが薄い非対称。
9. **CI を通らない変更が本番へ**（B-4）— 上記 1〜8 の修正をすり抜けて再導入する経路が開いている。
10. **AI 開発規約に競馬ドメインの禁則がない**（B-5）— 1〜9 を将来再生産する母体。文体は守られ、不変条件は守られない。

## J. 次の依頼プロンプト案

> Vanguard の外部レビュー結果（`00`〜`09_vanguard_*.md`、特に `09_vanguard_integrated_final_review.md`）を読み、**P0 修正計画**を作成せよ。実装はまだ行わない。
> 各 P0 項目（B-1〜B-5・M-6・M-12）について、(1) 修正対象ファイルと関数、(2) 変更方針の要点（5 行以内）、(3) 追加・変更するテスト（09 §G の最小確認テストを必ず含める）、(4) 影響範囲と再生成が必要な evidence / artifacts、(5) docs 同期箇所（同一 PR で更新する spec 節）、を表で示せ。
> 制約: 採用ゲート閾値（1.00 / −0.20 / −0.30 / 150 / p20 2.0）と Layer1 純粋契約は変更しない。`allowed_exact` の扱いは「spec へ正式定義し合議必須とする」案を既定とする。BetTypeSpec の状態確定は人間の合議事項として「確認質問」をリスト化するに留めよ。
> 出力: `docs/analysis/plans/p0_fix_plan_<date>.md`（読み取りのみ・コード変更なし）。

## K. P0 対応完了（2026-06-12 追記）

**対象レビュー時点**: `8557b64`（本書 §A の FAIL 判定は当時のスナップショット）。

**P0-full 完了**: B-1〜B-5 · M-6 · M-12 · B-3 合議 — PR #7〜#13 · 完了報告 [`p0_closure_report_20260612.md`](../analysis/evidence/p0_closure_report_20260612.md)。

| 09 ID | P0 後の状態（2026-06-12）                                                                                         |
| ----- | ----------------------------------------------------------------------------------------------------------------- |
| B-1   | ✅ guard · validator · [`allowed_exact` 合議](../analysis/evidence/layer1_pure_allowed_exact_council_20260612.md) |
| B-2   | ✅ 昇格 gate · p20 fail-open 合議                                                                                 |
| B-3   | ✅ Prod GO 文書一本化                                                                                             |
| B-4   | ✅ CD × CI                                                                                                        |
| B-5   | ✅ ドメイン `.mdc` 8 本                                                                                           |
| M-6   | ✅ exclude · [再学習不要判断](../analysis/evidence/meta_popularity_retrain_decision_20260612.md)                  |
| M-12  | ✅ 予算縮小修正                                                                                                   |

**§G 8 項目**: 完了報告 §G 表参照 — `quality:backend` · `t2-8-l2a-gate-check-ci` 緑。

**P1-full 完了**: §L 参照 — 09 §A **`bb16a0f` 追記**で PASS with follow-ups。

## L. P1 対応完了（2026-06-12 追記）

**対象レビュー時点**: `8557b64`（§A FAIL は当時スナップショット）。

**P1-full 完了**: M-13〜M-22 — PR #15 · 完了報告 [`p1_closure_report_20260612.md`](../analysis/evidence/p1_closure_report_20260612.md) · PiT 監査 [`pit_race_entry_stats_audit_20260612.md`](../analysis/evidence/pit_race_entry_stats_audit_20260612.md)。

| 09 ID    | P1 後の状態（2026-06-12）                                        |
| -------- | ---------------------------------------------------------------- |
| M-13     | ✅ MILP halt · kelly cap · guardrail 乗数                        |
| M-14     | ✅ live `guardrail_multiplier` 配線                              |
| M-15     | ✅ greedy 縮小後 floor_100                                       |
| M-7      | ✅ legacy odds opt-in 必須                                       |
| M-8      | ✅ strict `odds_t30_source`                                      |
| M-9      | ✅ 監査スクリプト + 定例実行 — **260 違反** · ETL follow-up      |
| M-10     | ✅ spec（`meta-score-semantics.md`）— コード分離は中期 follow-up |
| M-11     | ✅ calib rank blend 合成一致                                     |
| M-16〜18 | ✅ run_meta 再現性 · gate 中間状態                               |
| M-20     | ✅ fallback circuit 既定 ON · 防衛一覧                           |
| M-21     | ✅ v2/v3 tactic mapper CI                                        |
| M-22     | ✅ pytest skip ベースライン                                      |
| M-23     | ✅ deploy `--rollback`                                           |
| M-24     | ✅ 推論欠損 fail-loud                                            |

**検証**: `quality:backend` · `ci:pytest-skip-baseline` · `check_pro_race_tactic_mapper.mjs` · PiT 監査（要 DB）— 完了報告 §検証表参照。

**残課題（P2 へ）**: 09 §F P2 — M-2/M-3/M-4/M-5 文書統一から。M-10 コード分離 · M-9 ETL は follow-up。

## M. P2 対応待ち（2026-06-12 追記）

**対象レビュー時点**: `8557b64`（§A' PASS with follow-ups は P0/P1 完了後の再判定）。

**P2 未完了**: 09 §F P2 · §D · §E' follow-up — 計画 [`p2_fix_plan_20260612.md`](../analysis/plans/p2_fix_plan_20260612.md) · v40 草案 [`v40_post_external_review_plan_2026q4.md`](../plan/active/v40_post_external_review_plan_2026q4.md)。

| 09 ID / テーマ                      | P2 前の状態（2026-06-12）        | バッチ    | 状態                       |
| ----------------------------------- | -------------------------------- | --------- | -------------------------- |
| M-2                                 | plain-language と spec 衝突      | A         | ✅ PR-P2-1                 |
| M-3                                 | 開発姿勢日付 drift               | A         | ✅ PR-P2-1                 |
| M-4                                 | EV 式二系統未定義                | A         | ✅ PR-P2-2                 |
| M-5                                 | 戦術プリセット個数揺れ           | A         | ✅ PR-P2-2                 |
| M-18                                | `roi_proxy_corrected` 定義未凍結 | A         | ✅ PR-P2-2                 |
| PLAY 残骸 · grep CI                 | docs 3 箇所 · CI 未追加          | A         | ✅ PR-P2-2                 |
| 同着 fixture                        | テストなし                       | B         | ✅ PR-P2-3                 |
| TC-m2                               | `_normalize_weights` 二重        | B         | ✅ PR-P2-4                 |
| DL-m4 · 外側 fold                   | テスト不足                       | C         | ✅ PR-P2-5                 |
| OS-m1〜m3                           | jti 任意 · auth 範囲 · preview   | D（合議） | ✅ PR-P2-6                 |
| M-9 ETL                             | PiT 260 違反 — 上流 follow-up    | E         | 🔄 PR-P2-8 Vanguard 側完了 |
| M-10 コード分離                     | spec のみ完了                    | G（中期） | v41 以降                   |
| auto_halt レガシー · 封印 tactic UI | レガシー削除 · UI 無効化         | B/C       | ✅ PR-P2-7                 |

**メタ（PR-P2-0）**: ✅ 2026-06-12 — 本計画 · guide 同期 · 本 §M · v40 合議起票。

**PR-P2-1（M-2 · M-3）**: ✅ 2026-06-12 — `plain-language-docs.mdc` / `plain-language-responses.mdc` 適用除外 · `development-posture.md` §1.1 時系列表 · guide 参照整理。

**PR-P2-2（M-4 · M-5 · M-18 · PLAY · grep CI）**: ✅ 2026-06-12 — `methodology-and-metrics.md` §3.1.1 / §3.6 · `glossary.md` §3.1 正本表 · PLAY obsolete 注記 · `ci:docs-spec-pro-play-residual`。

**PR-P2-3（同着 fixture · 枠順 spec）**: ✅ 2026-06-12 — `test_settlement_dead_heat.py` 4 件 · `optimization-design.md` §6.3 同着・枠連注記。

**PR-P2-4（`_normalize_weights` · TC-m3）**: ✅ 2026-06-12 — `bet_type_budget_caps.normalize_portfolio_weights` 一本化 · `test_milp_per_ticket_cap` 空解 PASS 修正。

**PR-P2-5（DL-m4 · 外側 fold · guard CI）**: ✅ 2026-06-12 — realtime defaults 対照表 · 外側 fold テスト · guard CI 組込 · NAS scheduled 設計。

**PR-P2-6（OS-m1〜m3 · 認証硬化）**: ✅ 2026-06-12 — jti 必須 · deny-by-default auth · preview TTL 掃除（v40 合議可決）。

**PR-P2-7（auto_halt レガシー · 封印 tactic UI）**: ✅ 2026-06-12 — `resolve_staking_mode_with_auto_halt` 削除 · `q4_sealed_pro_race_tactics` API/UI · 422 拒否。

**PR-P2-8（M-9 ETL follow-up）**: 🔄 2026-06-12 — 違反分類 · `analysis:audit-pit-race-entry-stats` · [`pit_etl_remediation_entry_20260612.md`](../analysis/evidence/pit_etl_remediation_entry_20260612.md) · 上流依頼 [`upstream_etl_pit_race_entry_stats_remediation_request_20260612.md`](../analysis/evidence/upstream_etl_pit_race_entry_stats_remediation_request_20260612.md)（**上流 ETL 再監査待ち**）。

**P2-code-complete 条件**: `p2_fix_plan` §3.1（バッチ A〜C + quality + docs lint）。

**P2-full 条件**: §3.2 + [`p2_closure_report_*`](../analysis/evidence/) 起票 — **下書き** [`p2_closure_report_20260612_draft.md`](../analysis/evidence/p2_closure_report_20260612_draft.md)（ETL 待ち）。

**P2 残（ETL 不要 · 2026-06-12）**: NAS scheduled · EV-m1 · TC-n1 — ✅ 完走（下書き報告 §参照）。

## N. P2 外 follow-up 深掘り（2026-06-12 完走）

P0/P1 で解消済みだった項目について、09 §G · 個別レビュー BS-M3 / OS-M2 の **残テストギャップ** を埋めた。

| ID   | 深掘り内容                      | 主な追加                                                                                   |
| ---- | ------------------------------- | ------------------------------------------------------------------------------------------ |
| M-12 | 予算超過縮小 · 100 円未満除外   | `test_tactic_stake_policy.py` — `test_g8_scale_down_drops_tickets_below_100_yen`           |
| M-14 | live 推奨額への shrink 到達     | `test_prediction_service_guardrail.py` — `_compute_bet_amount` end-to-end                  |
| M-20 | 自動防衛一覧 · fallback 既定 ON | 既存 `operations-guide.md` §4.2.4 · `test_prediction_api` circuit — 追加は gate 境界テスト |
| M-21 | v2/v3 mapper · 表示ラベル       | `check_pro_race_tactic_mapper.mjs` 拡充 · **CI 常時実行**                                  |
| B-4  | CD × CI ゲート構成              | `check_cd_workflow_ci_gate.py` · **CI 常時実行**                                           |

**採用ゲート境界（§G-4 付随）**: `test_doctrine_gate1_boundaries.py` — roi 1.00 · dd −0.20/−0.30 · n_bets 150 · p20 2.0 / 欠損 fail-open。

**検証**: `quality:backend` · `ci:cd-workflow-gate` · `node scripts/ci/check_pro_race_tactic_mapper.mjs` 緑。

---

**矛盾解消メモ**: (a) 「auto_halt は乗数としてのみ作用」というレビュー依頼側の不変条件文は、現行正本（auto_halt=監視のみ・乗数は guardrail shrink）と語が乖離している — 実装・spec は相互一致しており、不変条件リスト側の文言更新を推奨（02 §C・05 §G）。(b) 05 で「sim は常に MILP」とした件と 07 の greedy 記述は「MILP 失敗時のみ greedy フォールバック」で整合。(c) `ev_strategy`（capped×alpha）は分析専用で執行系に未流入であることを 04/05 で確認済み — 02 SP-M2 は「文書化不足」であり「実装誤り」ではない。
