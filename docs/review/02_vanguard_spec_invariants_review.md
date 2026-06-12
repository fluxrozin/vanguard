# Spec and Invariants Review

対象: `8557b64`（profile=code）同梱の `docs/spec/*`（12 本）、`docs/guide/docs-sync.md`、`docs/prompts/llm-comprehensive-review-prompts.md`、`README.md`、`.cursor/rules/*.mdc`、`artifacts/openapi/openapi.json`。必要箇所のみ実装（`ev_strategy.py`、`auto_halt.py`、`guardrail_multiplier.py`、`settlement_refund.py`、`correction_factor_estimator.py`、`bet_type_spec.py`、`config.py`）と突合した。モード=read-only。**本 ZIP には `docs/README.md`・`docs/guide/operations-guide.md`・`execution-backlog.md`・`results-history.md`・`development-posture.md`・`docs/history/plans/**`・evidence 群が含まれず\*\*、これらへの参照の真偽は「未確認」と明記する。

## A. 総合判定

**PASS with follow-ups**（仕様正本としての成熟度は高いが、Blocker 1 件 + Major 5 件の整合修正が実装レビュー前に必要）

仕様体系そのものは異例に良くできている。各 spec が自分の正本範囲を冒頭で宣言し、Layer1/Decision のタイムトラベル境界（layer1-decision-layer-spec §3）、採用ゲート数値（system-design §3.1.1 / §9.8）、Kelly/MILP/丸めの順序（optimization-design §10.8.1「順序固定」）は明文かつ複数文書で一致する。一方で、(1) BetTypeSpec の本番状態が 3 文書 + `.env.example` で四つ巴に矛盾しており（仕様正本破綻の実例）、(2) EV 式が分析系（capped_odds × alpha）と執行系（slippage 控除）の二系統で形式化され関係が未定義、(3) 戦術プリセットの個数・集合が 3/4/5 で揺れている。これらを確定しないまま実装レビューに入ると、突合の基準自体がぶれる。

## B. 正本候補一覧

| ファイル                                                                                                  | 役割                                                                                           | 正本性                 | 問題                                                                                                                                                                                                | 備考                                                                                            |
| --------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `docs/spec/system-design.md`                                                                              | 全体設計・不変条件・採用ゲートの正本（§1 自己宣言）                                            | **高**                 | BetTypeSpec「Prod GO・本番 ON・案 C」が他文書と矛盾（SP-B1）。開発姿勢 06-08 が docs-sync の 06-09 と不一致                                                                                         | 不変 8 原則（§3.1.1）・ゲート数値（§9.8）はここを基準にしてよい                                 |
| `docs/spec/layer1-decision-layer-spec.md`                                                                 | Layer1/Decision 境界・禁止列・タイムトラベル防止の正本（§1「実装前に固定する境界条件の正本」） | **高**                 | 行スキーマは「コードの `decision_contract.py` が正本」と宣言（doc→code 委譲は明示的で問題なし）                                                                                                     | リーク監査の判定基準はこの 1 本に集約されている。実装レビューの最重要正本                       |
| `docs/spec/optimization-design.md`                                                                        | EV・Kelly・MILP・BetTypeSpec・戦術の最適化正本                                                 | **高**                 | §10.8.1「実装済・層 B FAIL」と §10.8.2「実装未配線」「案 A 可決」が同一文書内および system-design と矛盾（SP-B1）。EV 式の表現が `ev_strategy.py` と別系統（SP-M2）                                 | 順序固定・「券種数は副産物」・¼ Kelly 段階表は明確                                              |
| `docs/spec/api-and-data-contract.md`                                                                      | API/データ契約の正本                                                                           | **高**                 | PLAY API は §4.13 で廃止明記済（良）。`bet_recommendation_score` の算出詳細は「サーバー実装を正とする」（§5.7、doc→code 委譲明示）                                                                  | openapi.json と突合した範囲（play パス 0 件・53 paths・preset enum 含有）で齟齬なし             |
| `docs/spec/methodology-and-metrics.md`                                                                    | 指標・評価プロトコル正本（§1 自己宣言）                                                        | **中**                 | `roi_proxy_corrected` を採用判定第一級指標に挙げるが**定義式がない**（SP-M4）。hit_rate ベースライン表に `gamble` がない（SP-M3 の一部）                                                            | 3% スリッページ 2 種の峻別（§3.3）は優秀                                                        |
| `docs/spec/feature-selection-protocol.md`                                                                 | 特徴量採否・リーク境界（§11）の正本                                                            | **高**                 | 「実装を変えたら本節を同じ PR で更新」と仕様追随方向を明示（良）                                                                                                                                    | min_bets=150 維持の取り違え防止記述（§5.3.2）が具体的                                           |
| `docs/spec/odds-time-pipeline-design.md`                                                                  | オッズ時点（τ）契約の正本                                                                      | **高**                 | 設計オプション併記型で「現行正本は t6（T-30）」が明確（§ 表）                                                                                                                                       | 確定オッズ/締切の扱いはここが基準                                                               |
| `docs/spec/glossary.md`                                                                                   | 用語翻訳辞書の spec 正本                                                                       | **中**                 | 「PRO = **4 戦術**全可」と書いて **5 値**を列挙（SP-M3）。BetTypeSpec「既定 OFF・層 B PASS 後 staging」が system-design と矛盾（SP-B1）                                                             | 8 券種正本順序は他文書と一致                                                                    |
| `docs/spec/webui-guide.md`                                                                                | UI 仕様正本（v3.0 Stable）                                                                     | **中**                 | §9 本文に現役文として「v3 PRO / PLAY 1 レース画面」が残存（行 140・1457。§1.1.6 の廃止宣言と不整合な文面）（SP-m2）                                                                                 | PLAY 廃止自体は冒頭・§1.1.6 で明確                                                              |
| `docs/spec/portfolio-budget.md`                                                                           | 予算プロファイル契約                                                                           | **中**                 | §「v2 ライブ予測（**PRO / PLAY** Web UI）」見出しが廃止後も無印で残存（行 32）（SP-m2）                                                                                                             | 70 行と薄く、Kelly 数値の正本は tactic_profile.py へ委譲                                        |
| `docs/spec/performance-dashboard-design.md`                                                               | ダッシュボード設計                                                                             | 中                     | §11.2 にバックテスト開示チェックリスト（取消・同着・不成立の扱い）を**要求**するが、その扱い自体の正本がどこか示さない（SP-F 系）                                                                   | 層 O「係数決定に使わない」は methodology と一致                                                 |
| `docs/prompts/llm-comprehensive-review-prompts.md`                                                        | レビュー実行正本                                                                               | **高**                 | PLAY 廃止を正本リスト #14 に反映済（鮮度良好）。ただし正本リスト 1・8・9・12・13 と実装入口の `scripts/*` は**本 ZIP に不在**で、profile=code では §4.2 レビューの前提が部分的に満たせない（SP-m4） | 古い仕様への参照は検出されなかった                                                              |
| `.cursor/rules/general.mdc` ほか                                                                          | AI 開発規約                                                                                    | 低（仕様正本ではない） | 「LLM による補助予測」が README・実装と乖離（01 レビュー CR-M1）。開発姿勢の重複（CR-B1）                                                                                                           | 仕様正本としては扱わないこと                                                                    |
| `src/vanguard/analysis/decision_contract.py` / `services/tactic_profile.py` / `analysis/bet_type_spec.py` | **コード正本**（spec から明示委譲）                                                            | 高                     | —                                                                                                                                                                                                   | 「docs が正本」と「コードが正本」の使い分けは各 spec が明示しており、方向性自体は混乱していない |

**実装と仕様の追随方向**: 文書ごとに宣言されている。layer1-decision-layer-spec は「実装前に固定」（実装が仕様に従う）、feature-selection-protocol §11 は「実装を変えたら同じ PR で spec 更新」（仕様が実装に追随、ただし同時更新義務つき）、api-contract §5.7 と glossary は数値正本をコードへ委譲。**方向は明確だが、BetTypeSpec で同時更新義務が破られた実例が出ている**（SP-B1）。

## C. 不変条件レビュー表

| 不変条件                                                                  | 明文化                                                                                                                                                                                                                            | 一貫性                                                                                                                                                                                           | 実装レビューで要確認の場所                                                                                                                                                                    | 判定                                                                           |
| ------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Layer1 に市場由来列・確定オッズ・払戻・人気・結果由来特徴を入れない       | ◎ layer1-spec §2.2（禁止列表）・§3（2 行固定表）・§4（pure レーン）、system-design §3.1.1「Layer1 純粋契約: 禁止列は増やすのみ」、glossary（rank_ratio=Layer1 禁止列）、performance-dashboard §11.3                               | ◎ 全文書一致                                                                                                                                                                                     | `layer1_pure_guard.py` が `all_feature_cols`（TE 列込み）へ掛かるか（spec §4.2 の契約どおりか）、`banned_feature_columns.json` の exact/prefixes 網羅、`get_feature_columns` の各フラグ既定値 | **PASS**                                                                       |
| banned feature guard を全学習経路で通す                                   | ○ spec §4.1「`layer1_pure=true` で必須・省略禁止」§4.2「ranking 経路も同契約」。ただし義務は「`layer1_pure=true` の TOML」に限定され、**全経路強制ではない**（テンプレ複製の運用規約 + 省略時は warning どまり）                  | △ 「省略 + include_odds=true は **warning**」(§4.1) — fail-close でない                                                                                                                          | `model.py` / `run_walk_forward*` で `layer1_pure` 未指定時の挙動、`decision_train` / `meta_model_runner` 経路にガードが掛からない設計意図の確認、warning で済む経路の列挙                     | **要確認**（仕様上の弱点）                                                     |
| Stage1 / Meta / Portfolio / Decision の責務分離                           | ◎ system-design §3.1.2「四段論法順序は不変」、layer1-spec §2（用語表・オッズを見るか列）、§4.4.1 Decision 段階配線                                                                                                                | ◎                                                                                                                                                                                                | `meta_inference_engine.py` と `decision_*` の境界、`portfolio_simulator` の `decision_score_threshold`（本番 >0 禁止 — system-design §4.4 の運用判断）が本番経路で 0 のままか                 | **PASS**                                                                       |
| 勝馬予測と馬券購入戦略を混同しない                                        | ◎ optimization-design §10.8「何を買うか ⊥ いくら買うか」、glossary「EV vs Stake 分離」                                                                                                                                            | ◎                                                                                                                                                                                                | `prediction_service._compute_bet_amount` と EV ゲートの分離、`tactic_stake_policy` が確率推定に触れていないか                                                                                 | **PASS**                                                                       |
| EV = pred_proba × capped_odds × alpha − 1                                 | △ **コードのみ**（`ev_strategy.compute_ev` docstring・実装、alpha 既定 0.85）。spec の正式 EV は `ev = p × o_adj − 1`・`o_adj = o × (1 − odds_slippage_rate)`（optimization-design §9.3.1）で **capped_odds・alpha が登場しない** | × 二系統並存。alpha と (1−slippage) の関係、キャッピング（`_cap_odds_for_analysis`）の正本上の位置づけが未定義                                                                                   | `ev_strategy.py`（分析系）と `portfolio_simulator.py` / `prediction_service.py`（執行系 §9.3 準拠）の EV 計算を突合し、どちらが採用判定・本番に効いているか確定する                           | **FAIL（文書化不足）** → SP-M2                                                 |
| Kelly / MILP / rounding / budget の順序を勝手に変えない                   | ◎ optimization-design §10.8.1「予算×倍率×点数: オッズ確認 → EV ゲート → Kelly が 1 レース上限 — **順序固定**」、§10.8.2「Kelly 出力 × multiplier → **100 円丸め**（丸め前に形状付与）」、§ 券別上限「100 円単位・type_cap」       | ◎                                                                                                                                                                                                | `milp_selector.py` の type_cap 計算と 100 円単位制約、`bet_type_spec.apply_stake_unit_multiplier` の呼び出し位置（丸め前か）、budget 縮小の適用順                                             | **PASS**                                                                       |
| adoption gate 未達を本番候補扱いしない                                    | ◎ system-design §3.1.1「`roi_proxy_corrected ≥ 1.00`・`max_drawdown ≥ -0.20`（複合 -0.30）・`n_bets ≥ 150` を緩めない」・§9.8（+ `p20_weekly_bets ≥ 2.0` 週次）、feature-selection-protocol §5.3.2「min_bets=150 維持」           | ○ 数値は全文書一致。ただし開発姿勢「Gate を完了条件にしない」（docs-sync）が運用上の効力を曖昧化（01 レビュー CR-B1）。**指標 `roi_proxy_corrected` の定義式が spec に無い**（SP-M4）            | `doctrine_gate1_forward.py`・`live_portfolio_gates.py`・`phase_t_u_production_promotion.py` の閾値ハードコードが §9.8 と一致するか                                                            | **PASS with follow-ups**                                                       |
| auto_halt は乗数としてのみ作用し staking_mode / tactic を直接書き換えない | ○ ただし**現行正本の表現は「auto_halt は監視のみ」**（system-design §3.4 ④・2026-06-09）であり、乗数は guardrail（shrink・`guardrail_multiplier.py`）の役割。コード docstring も「監視専用・staking_mode 上書きは行わない」       | ○ 文書・コード一致。ただしレガシー `resolve_staking_mode_with_auto_halt`（auto_halt.py 行 389）が **staking_mode="halt" へ上書きする実装のまま温存**（テストのみ使用・「レガシー・研究用」明記） | 本番経路（weekly pipeline・prediction_service）からレガシー関数への参照が無いこと、`resolve_guardrail_multiplier_from_auto_halt_status` の写像が「監視のみ」原則と矛盾しないこと              | **PASS**（不変条件の文言は「監視のみ＋shrink は guardrail 乗数」へ更新を推奨） |
| PLAY 廃止後の旧経路を復活させない                                         | ◎ system-design §7.3、api-contract §4.13（削除済・commit `393209c`）、webui-guide §1.1.6、glossary。openapi.json に `/play` パス 0 件を確認                                                                                       | ○ ほぼ一致。残存: portfolio-budget.md 行 32 の見出し「PRO / PLAY Web UI」（無印）、webui-guide 行 140・1457 の現役文「v3 PRO / PLAY」                                                            | `pro_mode_stats_filter.py`（歴史 PLAY 行除外）の維持、`session_mode=play` 後方互換読込（api-contract §4 記載）の境界                                                                          | **PASS with follow-ups** → SP-m2                                               |

## D. Blocker / Major / Minor / Nit

### SP-B1（Blocker）BetTypeSpec の本番状態が 3 文書 + `.env.example` で矛盾（仕様正本破綻の実例）

- **根拠**:
  - `docs/spec/system-design.md` §5.3（行 170）: 「**実装済** · env `VANGUARD_BET_TYPE_SPEC=1` + `..._BUDGET_NEUTRAL=1` で**本番 ON** · **案 C**」「2026-06-02 **Prod GO**」
  - `docs/spec/optimization-design.md` §10.8.2: 「**Status: Spec 正本確定 · 実装未配線**」「合議: **案 A 可決**」、§10.8.1 表: 「**実装済**（`VANGUARD_BET_TYPE_SPEC` 既定 OFF · **層 B FAIL 2026-06-02**）」— 同一文書内でも未配線/実装済が併記
  - `docs/spec/glossary.md` §5: 「フラグ: `VANGUARD_BET_TYPE_SPEC=1`（**既定 OFF · 層 B PASS 後 staging**）」
  - `.env.example` 行 90–91: `VANGUARD_BET_TYPE_SPEC=1` / `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`（**ON がテンプレ既定**）
  - コード `bet_type_spec.py` 行 38 docstring: 「既定 OFF」
- **問題**: 掛け金形状（②層）に直接効くフラグについて、「Prod GO・本番 ON・案 C」「層 B FAIL・未配線・案 A」「層 B PASS 後 staging」が並立する。どれを正とするかが文書からは決定不能であり、`.env.example` 準拠の新環境では ON で起動する。層 B FAIL が最新事実なら、ゲート FAIL の機能が env テンプレ経由で本番相当 ON になる構造で、採用ゲート不変条件と直接衝突する。
- **推奨修正**: 最新の合議事実（evidence は ZIP 外・未確認）を 1 つに確定し、system-design §5.3 を正本・他 2 文書は参照化する。`.env.example` の既定値を確定状態に合わせ、状態変更日と evidence リンクを 3 文書同一にする。
- **最小確認**: `grep -rn "BET_TYPE_SPEC" docs/spec/ .env.example` の全ヒットが同一状態・同一日付・同一案番号を指すこと。

### SP-M1（Major）開発姿勢の重複定義と日付乖離が仕様の有効性を曖昧化

system-design §1（2026-06-08）と docs-sync.mdc（2026-06-09）に「本番運用なし」が重複記載され日付が不一致。正本 `development-posture.md` は ZIP 外で未確認。「本書の週次運用契約は本番再開時に有効化する」（system-design §1）により、§9.8 採用ゲートや週次監査契約の**現在の効力**が読み手依存になる。01 レビュー CR-B1 と同根。推奨修正・確認方法は同レビュー参照。

### SP-M2（Major）EV 式が二系統で形式化され、関係が未定義

ユーザー提示の不変条件 `EV = pred_proba × capped_odds × alpha − 1` は `ev_strategy.compute_ev`（docstring・実装、alpha 既定 0.85 / 0.90、`_cap_odds_for_analysis` でキャッピング、`odds_slippage_alpha.effective_alpha_series` で行別 alpha）にのみ存在する。spec の正式 EV（optimization-design §9.3、「API とバックテストは同一推定式」）は `ev = p × o_adj − 1`・`o_adj = o × (1 − odds_slippage_rate)` で、**capped_odds・alpha の語が出てこない**。methodology §3.3 は Stage1 スリッページとポートフォリオ 3% ストレスを峻別するが、ev_strategy の alpha がそのどちらに属すか（または第三の係数か）を定義する文書がない。分析系 EV（スクリーニング）と執行系 EV（§9.3）の二層構成なら、その区分と「採用判定にどちらを使うか」を spec に 1 節立てるべきである。実装レビューでは `ev_strategy` の出力が gate / 本番経路に流入していないかを必ず確認する。

### SP-M3（Major）戦術プリセットの個数・集合が 3 / 4 / 5 で揺れている

- enum 正本（api-contract §4 行 143・glossary §3）: **5 値** `conservative | standard | diversify | aggressive | gamble`
- glossary §3 可用性行: 「PRO = **4 戦術**全可」と書いて **5 値を列挙**
- system-design §5.3 行 168: 「PRO **4 戦術**（保守・分散・積極）」— 4 と言って **3 つ**列挙
- optimization-design §10 行 527: 「**四戦術**（conservative / diversify / aggressive / gamble）」— standard を null 扱いで除外した 4
- methodology §3.5 hit_rate ベースライン表: `standard / conservative / diversify / aggressive` の **4 キーで gamble が無い** → gamble 運用時の hit_rate verdict・連敗指標の監視カバレッジが仕様上空白
- glossary「**三プリセット**の主力券種」: 保守・分散・積極の 3

FPA001（5 プリセット→3 タクティクス統合）が進行中であることを踏まえると、この揺れは統合作業の判定基準を直接壊す。推奨修正: glossary に「enum 5 値・standard=Delta なし・gamble=v2 積極相当」の単一正本表を置き、個数表記（三/四/5）を全文書でこの表に従って統一。gamble の hit_rate / 連敗ベースラインの扱い（対象外なら対象外と明記）を methodology §3.5 に追記。最小確認: `grep -rn "戦術\|プリセット" docs/spec/ | grep -E "三|四|4 |5 "` の全ヒットが同一の数え方になること。

### SP-M4（Major）採用ゲート第一級指標 `roi_proxy_corrected` の定義式が spec に存在しない

methodology §3.1 は名前を列挙するのみ。system-design §9.8 は閾値のみ。実装上は `correction_factor_estimator.py` 行 295–310 で「日次 ROI 比（t30/確定）のブートストラップ CI 下限を clip した保守係数 × 確定長期 ROI」として算出されるが、この導出・clip 範囲・CI 水準が文書化されていない。ゲートの判定対象そのものの定義が code+evidence（ZIP 外）にしかない状態は、「テストが通る＝仕様として正しい」混同の温床である。推奨修正: methodology §3.1 に定義式・パラメータ（`factor_clip_min/max`、bootstrap α）・実装参照を 1 段落追加。

### SP-M5（Major）banned feature guard が fail-close でない経路を仕様が許容

layer1-spec §4.1 は「省略 + `include_odds=true` は **structlog warning**」とし、ガード義務は `layer1_pure=true` の TOML に限られる（運用規約「テンプレ複製・省略禁止」で補完）。warning で走り切る経路が仕様上存在するため、「全学習経路で guard を通す」という不変条件は**現行仕様では保証されていない**。Decision / Meta 系学習（`decision_train`・`meta_model_runner`）にガードを掛けない設計意図（市場列は Decision で合法）は §3 の非対称表で説明可能だが、「Layer1 系経路の網羅リスト + 各経路のガード有無」を spec に表として固定すべきである。実装レビューで warning 経路の実在を確認する。

### SP-m1（Minor）auto_halt のレガシー上書き関数が温存

`auto_halt.py` 行 389 `resolve_staking_mode_with_auto_halt` は staking_mode を `"halt"` へ上書きする実装のまま残る（docstring で「レガシー・研究用」、参照はテストのみ — `tests/unit/analysis/test_auto_halt.py` 行 93）。spec（system-design §3.4「auto_halt は監視のみ」2026-06-09）と現役経路は一致。削除または deprecation 警告の付与を推奨。また、ユーザー提示の不変条件文「auto_halt は**乗数として**のみ作用」は現行仕様の表現（auto_halt=監視のみ、乗数=guardrail shrink）と語が乖離しており、不変条件リスト側の更新も推奨する。

### SP-m2（Minor）PLAY 残存表記 3 か所

`portfolio-budget.md` 行 32 見出し「v2 ライブ予測（PRO / PLAY Web UI）」（無印）、`webui-guide.md` 行 140・1457「v3 PRO / PLAY 1 レース…」（現役仕様文中）。廃止の本体宣言（§1.1.6）と矛盾はしないが、obsolete 注記なしの現役文は新規実装時の誤読源になる。「（PLAY は 2026-06-04 廃止）」の後置注記で足りる。

### SP-m3（Minor）BetTypeSpec の合議案番号の不一致

system-design「案 C」vs optimization-design「案 A 可決」。SP-B1 の状態確定と同時に解消すること（evidence は ZIP 外・未確認のためどちらが誤記かは判定不能）。

### SP-m4（Minor）レビュープロンプト正本リストと code プロファイル zip の不整合

prompts §3.4 の正本 1（docs/README.md）・8（operations-guide）・9（doctrine-integration-plan）・12-P（results-history・evidence）・13-T（tactic-preset-v3-design）と、実装入口の `scripts/*` が profile=code に含まれない。プロンプト自体に古い仕様参照は見つからなかった（PLAY 廃止は #14 で反映済）が、§4.2 起動文が前提とする読込が部分的に不能。`configs/review_package_profiles.toml` の profile.code に `docs/README.md` と最小限の guide を追加するか、プロンプトに「code プロファイル時の読込除外」を明記する。

### SP-n1（Nit）prompts §3.4 の Cursor ルール列挙が現行 13 本のうち 5 本のみ

plain-language 系・docs-sync 等が列挙外。「コードレビュー時は全文に準拠」の対象が曖昧になる。

### SP-n2（Nit）optimization-design §10.2 `phase2_unlock_min_bets` 150→120

採用ゲートの 150 とは別ノブだが、近接配置のため「件数条件の緩和」と誤読しやすい。ゲート本体と無関係である旨の 1 行注記を推奨。

## E. 古い仕様・矛盾仕様一覧

| #   | 内容                                                                                                                 | 該当                                                                                            | 種別                                 |
| --- | -------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------ |
| 1   | BetTypeSpec 状態: Prod GO / 本番 ON / 案 C ↔ 実装未配線 / 層 B FAIL / 案 A ↔ 既定 OFF・staging。`.env.example` は ON | system-design §5.3 / optimization-design §10.8.1–10.8.2 / glossary §5 / `.env.example` 90–91    | **矛盾**（SP-B1）                    |
| 2   | 開発姿勢の日付: 2026-06-08 ↔ 2026-06-09                                                                              | system-design §1 / docs-sync.mdc / general.mdc                                                  | 矛盾（SP-M1）                        |
| 3   | 戦術個数: 三 / 4（3 列挙）/ 4 戦術（5 列挙）/ 四（standard 除外）/ 5 enum。gamble が hit_rate 表に不在               | glossary §3 / system-design §5.3 / optimization-design §10 / methodology §3.5 / api-contract §4 | 矛盾＋用語揺れ（SP-M3）              |
| 4   | EV 式: `p × capped × alpha − 1`（コード）↔ `p × o×(1−slip) − 1`（spec §9.3）                                         | ev_strategy.py / optimization-design §9.3                                                       | 二系統未整理（SP-M2）                |
| 5   | PLAY 表記残存（無印 1・現役文 2）                                                                                    | portfolio-budget 32 / webui-guide 140・1457                                                     | 古い仕様の残骸（SP-m2）              |
| 6   | auto_halt レガシー上書き関数の温存                                                                                   | auto_halt.py 389                                                                                | 古い実装の残骸（SP-m1。spec は一致） |
| 7   | `.cursor/rules` の「LLM 補助予測」プロジェクト記述                                                                   | general.mdc / docstring.mdc 例示                                                                | 古い仕様（01 レビュー CR-M1）        |
| 8   | webui-guide §8.5「PRO/PLAY 2 vessel マップ」                                                                         | webui-guide 564                                                                                 | 歴史資料と明記済 — 問題なし（参考）  |

## F. 不足している仕様

1. **同着（デッドヒート）の払戻・的中判定**: performance-dashboard §11.2 が「同着の扱い」を開示項目として**要求する**が、その扱いを定義する spec が無い。`settlement_refund.py` は返還・取消・全返還のみ対応（行 1–96 で確認）。同着配当の按分・的中判定の正本（api-contract §7 か optimization-design §9）が必要。**実装に同着処理が無い場合は評価の歪み要因**であり、実装レビューでの確認必須。
2. **馬番変更・枠順変更・発走除外（出走後の競走除外と区別）**: spec 内に記述なし。feature-selection-protocol §11（行 313）が「取消・除外はビューに出てこない」と前走文脈でのみ言及。`frame_quinella` は枠番依存のため枠順確定タイミングの契約が必要。
3. **バックテスト期間の切り方の正本**: walk-forward は全域で前提とされるが、fold 境界・学習/検証窓の長さ・embargo・週次境界の定義が spec 内に無い（TOML と `t6_native_window.py` / operations-guide〔ZIP 外〕に分散と推測 — 推測と明記）。methodology に「期間分割契約」の節を新設すべきである。
4. **auto_halt 発火閾値の文書化**: 連敗 20・rolling50 ROI<0.85・weekly_roi warn 等の閾値はコード（auto_halt.py `_simulate_synthetic` ほか）にのみ存在。system-design §9.9 の監視最小集合は定性的。閾値表を methodology §3 に追加すべき。
5. **`roi_proxy_corrected` の定義式**（SP-M4 再掲）。
6. **データ除外条件の一覧化**: race_type=SKIP（layer1-spec §5A）、`data_division_mismatch`・`all_entries_cancelled`（api-contract §5 行 555–556）と分散しており、学習・評価・本番それぞれの除外集合を 1 表に統合した正本が無い。
7. **推奨買い目生成失敗時の挙動**: `decision=ERROR` と `no_bet_reason_*` 体系・`fallback_used`・`allow_fallback` は契約化済（api-contract §4–5）で**概ね充足**。不足は「ERROR 時の再試行・スケジューラ（auto_predict）側の扱い」の明文のみ。

## G. 次フェーズで重点確認すべき点

1. **リーク監査（最優先）**: `layer1_pure_guard.py` が layer1-spec §4.2 の契約（`all_feature_cols`＝静的+TE 列、ranking 経路同契約、補助 LambdaRank 同一列）どおりか。`layer1_pure` 未指定で warning のまま走る経路の実在と本番影響（SP-M5）。`banned_feature_columns.json` の prefixes が `implied_`・odds 系・人気系を網羅するか。
2. **EV 計算の系統確定**: 本番（`prediction_service` / `portfolio_simulator`）の EV が §9.3 準拠（slippage 控除）であること、`ev_strategy`（capped×alpha）の出力が gate・昇格判定に流入していないこと（SP-M2）。
3. **BetTypeSpec の実配線**: `apply_stake_unit_multiplier` の呼び出し有無・位置（100 円丸め前か）・env 既定値。SP-B1 のどの状態が実装上の真実かをコードで確定する。
4. **採用ゲート実装の数値突合**: `doctrine_gate1_forward.py`・`live_portfolio_gates.py`・`phase_t_u_production_promotion.py`・`check_rolling_acceptance.py` のハードコード閾値 vs system-design §9.8（1.00 / -0.20 / -0.30 / 150 / 2.0）。phase_t_u 系がこのゲートを参照しているか、独自ゲートを持つか。
5. **精算系の網羅**: `settlement_refund.py`・`single_race_backtest_settlement.py` に同着・枠連の枠順処理があるか（§F-1・F-2 の仕様不足はコード先行の可能性があるため、実装の現状を先に確定する）。
6. **auto_halt / guardrail の本番配線**: レガシー関数の非参照確認、`resolve_guardrail_multiplier_from_*` 2 系統（operation_recommendation 由来 / auto_halt_status 由来）の優先関係と「監視のみ」原則の整合。
7. **プリセット統合（FPA001）との整合**: `five_presets_performance_audit.py`・`phase_t_u4_*` が前提とするプリセット集合が SP-M3 のどの数え方か。統合後の enum・hit_rate ベースライン・採用券種マトリクスの更新先リストを先に確定しておく。
8. **walk-forward 窓契約**: `t6_native_window.py`・`p4_holdout_window.py`・`phase_r0_new_holdout_seal.py` の期間境界が、評価の再現性要件（seed/期間差分 — system-design §9.8）を満たす設計か。

---

**未確認事項**: `development-posture.md`・operations-guide・execution-backlog・results-history・doctrine-integration-plan・evidence 群・`scripts/`・`docs/README.md` は本 ZIP に不在。これらに依存する記述（BetTypeSpec 合議の最新状態、Gate の運用効力、週次契約の詳細）は profile=standard / docs の zip で再突合を要する。
