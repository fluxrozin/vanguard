# API, UI, and Operational Safety Review

対象: `8557b64`（profile=code）。読解: `auth/hmac.py`（全文）・`middleware/auth.py`・`api/routes/internal_auth.py`・`dev.py`・`portfolio.py`・`admin_users.py`、`services/portfolio_mutation_service.py`（preview/commit）、`services/circuit_breaker_runtime.py`（state machine 部）・`circuit_breaker_state_service.py`、`release_b/runtime_guard.py`・`contract.py`、`services/auto_predict_service.py`、`middleware/request_logging.py`、`config.py`・`main.py`（CORS）、`artifacts/openapi/openapi.json`（99 schemas・53 paths）、`frontend/`（API プロキシ `route.ts`・`types.generated.ts`・`no-bet-reason-ui.ts`・`circuit-breaker-labels.ts`・fallback 表示コンポーネント）、`alembic_app/versions/001_initial_schema.py`、`.env.example`、`.github/workflows/ci.yml`/`cd.yml`。04（フェイルセーフ）・05（資金管理）の結論を前提に差分を監査した。秘密情報の表示・本番操作は行っていない。

## A. 総合判定

**PASS with follow-ups**（Major 2 件・Minor 5 件。新規 Blocker なし）

認証・mutation 二段階契約・UI の見送り理由提示・Release B の予算ガードは、個人運用システムとして異例に堅牢である。最大の残課題は新規バグではなく**構成上の事実**: 主レーンの「自動で縮小・停止する層」が、auto_halt=監視のみ（設計）、circuit breaker=monitor_only（設計・自動切替 OFF）、live shrink 乗数=未配線（05 BS-M3）、fallback circuit=既定 OFF（04 PL-m3）の重なりにより、実質「予算上限と手動運用」だけになっている点である（OS-M1）。各要素は個別に文書化された設計判断だが、合成結果としての防衛の薄さは一箇所にも明文化されていない。

## B. Blocker / Major / Minor / Nit

### OS-M1（Major）live 主レーンの自動防衛が「予算上限＋手動操作」に縮退している（複合所見）

- **該当**: ① auto_halt 監視専用（`analysis/auto_halt.py` docstring・system-design §3.4 — 設計どおり） ② circuit breaker monitor_only・自動切替 OFF（`circuit_breaker_runtime.py` 行 481–520・713、UI も明示） ③ shrink 乗数の live 未配線（05 BS-M3: `apply_combined_guardrail_multiplier` が operation_recommendation / auto_halt_status を**渡されず**、multiplier の消費箇所も live に無い） ④ fallback circuit 既定 OFF（`prediction_service._fallback_circuit_config` 行 973 `default=False`、`.env.example` に該当キー記載なし＝既定のまま）
- **内容**: 異常時に「人間が override TOML を書く」までの間、live を自動で縮小・停止させる仕組みは、per-race/per-day/per-user 予算上限と halt（multiplier≤0 → staking_mode=halt、これも runtime override 起点）に限られる。①②は明文化された段階導入（U4 で breaker 設計中）だが、③は配線欠落、④は既定値の選択であり、**4 つが同時に成立していることを示す文書が無い**。
- **なぜ危険か**: モデル劣化・オッズ異常・fallback 連発のいずれかが週末に起きた場合、検知（監視・通知）はできても賭け金が自動には縮まない。Release B（実資金レーン）には dd −10% halt・連敗 5 halt・日週月キャップが**ある**（runtime_guard 行 92–121）ため、主レーンとの防衛非対称が際立つ。
- **推奨修正**: (a) fallback circuit を既定 ON にする（窓 10/件 3/連続 2 は保守的で誤爆コストは NO_BET のみ）。(b) BS-M3 の修正（live への乗数配線 or spec の機序書き換え）。(c) system-design §3.4 に「現時点の自動防衛の全量」を 1 表で明文化し、U4 breaker 本配線までの暫定姿勢として合議。
- **最小確認**: `.env.example` に `VANGUARD_FALLBACK_CIRCUIT_ENABLED=1` が既定として載ること、live 経路テストで shrink が額に効くこと。

### OS-M2（Major）API 契約の rename 過渡期（v3: aggressive→参戦最大化・旧積極→gamble）の表示解決が未検証

- **該当**: `docs/spec/optimization-design.md` 行 540（v3 breaking change: 保存 snapshot の v2 `aggressive` は表示上「勝負（旧:積極）」として `gamble` に解決する、と規定）、`frontend/src/lib/types.generated.ts`（enum 5 値は同期済み）
- **内容**: enum・OpenAPI・生成型の三者同期は CI `api-schema-sync` で機械保証されているが、**意味の付け替え**（同じキー `aggressive` が v2 と v3 で別物）は型同期では守れない。過去 snapshot 表示時に v2 `aggressive` を v3 の参戦最大化として誤表示すれば、ユーザーは過去の「勝負」結果を「積極（現行）」の実績と誤認する。解決ロジックの所在（frontend mapper か API 側か）を本フェーズで特定できなかった（`prediction-result-mapper.ts` 深部未読 — **未確認**）。
- **なぜ危険か**: 02 レビュー SP-M3（プリセット数の揺れ）と合わさり、FPA001 の統合判断材料（UI 上の戦術別成績）が旧新混同で歪む余地がある。
- **推奨修正**: snapshot に `tactic_profile_version` を必須化（保存側は `single_race_opt 監査ログ` に既にある）し、表示は version で分岐。mapper の単体テストで「v2 aggressive → 表示 gamble（旧:積極）」を固定。
- **最小確認**: v2 形式 snapshot fixture を読ませた表示テスト。

### OS-m1（Minor）HMAC トークンの `jti` が任意扱いで、jti 無しトークンはリプレイ可能

`auth/hmac.py` 行 106–108: `if isinstance(jti, str) and jti:` のときのみ消費。署名鍵を持つ正規発行者（Next プロキシ）は常に jti を付けるため実害は限定的だが、検証側で jti を必須化（無ければ AuthTokenError）すべきである。TTL 300 秒・skew 検査・compare_digest・「exp が未来すぎる」検査は良い。

### OS-m2（Minor）認証ミドルウェアの適用範囲が `/api/` プレフィックス前提

`middleware/auth.py` 行 52: `/api/` で始まらないパスは素通し（公開パス指定とは別）。現状の router は全て `/api` 配下と思われるが、将来 `/metrics` 等を追加した際に無認証公開される構造。deny-by-default（許可リスト方式）への反転を推奨。

### OS-m3（Minor）preview ストアの TTL 後削除・容量管理が未確認

`portfolio_mutation_service.py` 行 440（`PREVIEW_TTL` 付与）はあるが、期限切れ preview ファイルの掃除経路を本フェーズで確認できなかった（ファイルストア肥大の可能性 — 未確認）。commit 時の検証自体は堅牢: hash 形式検証（`validate_preview_hash`）→ サーバ保存 payload 照合 → mutation_kind 一致 → per-user/global の書き込み分岐。

### OS-m4（Minor）app DB の明示的な二次インデックスが初期マイグレーションに見当たらない

`alembic_app/versions/001_initial_schema.py` は PK/UNIQUE/CHECK は適切だが、`prediction_history` 系・`user_daily_spend` の日付検索列への CREATE INDEX を確認できなかった（ファイル全文は未読 — 未確認）。履歴テーブル肥大時の admin 一覧・日次集計が全件走査になる懸念。

### OS-m5（Minor）リクエストログにレスポンスサイズ・user_id が無い

`request_logging.py` は method/path/query(256 切り)/status/duration/client を記録（ボディ・ヘッダを記録しないのは秘密漏洩防止として正しい）。事故調査用に `user_id`（認証後）と `request_id` の相関キーが無く、structlog の各サービスログと HTTP ログを突合しにくい。contextvars での request_id 付与を推奨。

### OS-n1（Nit）dev デバッグヘッダー名が定数 `DEV_DEBUG_HEADER` として共有されるのは良いが、404 偽装（dev_ui 無効時）と 403（ヘッダ無し）の出し分けが存在情報を漏らす

無効時 404・有効時 403 の差で dev UI の有効状態が外部から判別できる。実害は小さい。

## C. API契約レビュー

- **OpenAPI / Pydantic / frontend 型**: 三者同期は**機械化済み**。`artifacts/openapi/openapi.json`（コミット済み・99 schemas）→ `openapi-typescript` で `frontend/src/lib/types.generated.ts` を生成（package.json 行 14）→ CI `api-schema-sync` job が export+生成の差分を検査（ci.yml 行 98–139）。手元検証: openapi に `/play` パス 0 件、mutation preview/commit の 2 パス存在、preset enum（gamble 含む 5 値）・`single_race_preset`・`pro_race_tactic` 含有を確認。**判定: PASS**。
- **preview_hash → commit の二段階契約**: commit は (1) hash 形式検証 (2) サーバ側保存 preview の存在（=期限内） (3) `mutation_kind` 一致 (4) per-user 予算正本優先（D10）を全て通る（portfolio_mutation_service 行 470–510 相当）。クライアントが payload を改竄しても**サーバ保存版**が適用されるため、TOCTOU/改竄に強い。auto_halt 解除（`record_auto_halt_release`）は `require_active_admin` 必須（portfolio.py 行 95–99）。**判定: PASS**（OS-m3 の掃除のみ followup）。
- **命名・型・意味のズレ**: 型は同期済み。意味の v2/v3 付け替えが残課題（OS-M2）。`strategy_mode` / `single_race_preset` / `pro_race_tactic` / `PortfolioParams` の三層は api-contract §6 の契約どおり schemas に分離。
- **旧 /play・/pro 残骸**: ルートは削除済み（openapi 0 件・api-contract §4.13 と一致）。`session_mode=play` の**読み取り後方互換**（過去 snapshot 表示）と `pro_mode_stats_filter` は仕様明記済みの意図的残置で矛盾なし。**判定: PASS**。

## D. UI誤認リスクレビュー

- **推奨度/信頼度/期待値/勝率/回収率の分離**: 契約上分離（bet_recommendation_score 0–100/stars 0–5、prediction_confidence 別系、EV/ERI は内部値）。`no-bet-reason-ui.ts` は理由コードごとに見出し+説明+トーンを持ち、「下記の印・参考候補は分析結果である」「購入は見送る」を**明文表示** — 参考候補を推奨と誤認させない設計が一貫。**判定: PASS**（数値ラベルの実コンポーネント網羅は dashboard-ui-copy ルールの glob 拡大課題 = 01 CR-m2 と同根）。
- **monitor_only の可視化**: breaker バナーが「monitor_only: ON」「自動切替: OFF」「実効プリセットは自動変更していません」をバッジ表示（circuit-breaker-labels.ts 行 11–23、v2-breaker-state-banner.tsx 行 34）。「止まっているように見えて止まっていない」誤認を**正面から潰している**。auto_halt カードも別建て。**判定: PASS**。
- **gate 未達プリセットの見え方**: 封印機構（`Q4_SEALED_TACTICS`）は現在空集合で、封印時の UI 無効化表示は未実装/未確認（frontend に sealed 参照 0 件）。FPA001 統合期に向け、封印 tactic の選択 UI 無効化＋理由表示の追加を推奨（OS-M2 と併せ followup）。
- **リスク警告・停止理由・除外理由**: fallback_used バッジ（prediction-result-card 行 358・v2-prediction-result 行 145）、NO_BET 理由の券種別マップ、FALLBACK_CIRCUIT_OPEN「予測を停止している」表示、Release B は `ReleaseBExperimentalBanner` で実験レーン明示。**判定: PASS**。

## E. 運用安全性・フェイルセーフレビュー

04 レビューの失敗表（全経路 NO_BET 方向）を再確認のうえ、本フェーズの追加分:

| 異常                            | 挙動                                                                                                                                                                               | 判定               |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| DB 接続失敗                     | `DbConnectionError` → 5xx/診断、買い目生成へ進まない（auto_predict は次 poll 再試行）                                                                                              | PASS               |
| t6 オッズ未到着（auto_predict） | 「次 poll でリトライ」（auto_predict_service 行 193）、`minutes_retry_until < m ≤ minutes_before` の窓内のみ実行 — 締切後の実行を構造防止                                          | PASS               |
| 異常値オッズ                    | min/max オッズゲート + 流動性ハードキャップ（pool×share、`_apply_liquidity_hard_cap`）+ robust EV(q20) + kelly per-ticket cap。9999 センチネルのペア間接混入のみ残課題（04 PL-m2） | 条件付き PASS      |
| 極端 EV                         | EV はゲート条件であり stake へ線形寄与しない（Kelly は p と b から独立計算・cap あり）。MILP sim レーンのみ集中リスク（05 BS-M2）                                                  | 条件付き PASS      |
| 生成失敗時の UI                 | decision=NO_BET/ERROR + 理由コード必須、正常表示への偽装経路なし                                                                                                                   | PASS               |
| 自動縮小・停止                  | **OS-M1 のとおり薄い**（監視は厚い）                                                                                                                                               | **要改善**         |
| Release B（実資金）             | 日/週/月キャップ・bankroll floor・dd −10% halt・連敗 5 halt・rollback スイッチ・全イベント `append_release_b_event` 記録                                                           | **PASS（模範的）** |

## F. セキュリティレビュー

- **秘密情報**: リポジトリ内にハードコード secret なし（grep で AKIA/秘密鍵/直書きパスワード 0 件）。`.env.example` は全て placeholder（`change-me` 系）。`.env` は ZIP/Git 外。DSN 組み立ては config 内のみで、**ログへ DSN/パスワードを出す経路は確認されない**（request logging はボディ・ヘッダ非記録）。CD は `secrets.*` 参照＋事前検証ステップ。**IPAT・投票連携は不実装を明文宣言**（t6_native_ev_shadow_run_execution 行 103「IPAT / Playwright / 投票連携しない」）— 誤購入の最終防壁は「システムは購入しない」こと自体であり、これは堅い。
- **認証**: HMAC-SHA256 + `hmac.compare_digest`（タイミング安全）、TTL 300s + skew + 未来 exp 拒否、jti 一回性（OS-m1 の任意性のみ）、secret 未設定時は**全 API 拒否**（fail-close、middleware 行 56）。内部 API は別 secret を compare_digest（internal_auth 行 17–29、未設定時 503 で fail-close）。署名は Next サーバ側（`route.ts` → `signVanguardAuthHeader`）で行われブラウザに secret が出ない。admin 操作（ユーザー管理・auto_halt 解除・履歴 purge）は `require_active_admin`。dev API は `dev_ui_enabled` フラグ + 専用ヘッダの二重ゲート + read-only/dry-run 設計。
- **認証なし重要操作**: 公開パスは `/health`・OpenAPI docs のみ。mutation/予測/管理系はすべて認証必須を確認。**判定: PASS**（OS-m1/m2 の硬化提案のみ）。
- **CORS**: production では既定空・明示指定制（main.py 行 64–68）。
- **ローカル設定の本番混入**: `VANGUARD_ENV` 分岐 + `.env.example` の段階構成。BetTypeSpec の `.env.example` 既定 ON は 02 レビュー SP-B1 として既出（本フェーズでも最重要の env 系リスクであることを再確認）。

## G. 可観測性レビュー

- **どのモデル・preset・設定で出たか**: `single_race_opt 監査ログ`（prediction_service 行 1565–1605）が tactic_profile_version / selector_mode / 券種別実効 cap / gate_passed / gate_reasons / objective_score / 集中度を 1 行 JSON で記録 — **模範的**。snapshot ストアが prediction_version 単位で再表示・diff（dev-snapshot-diff-panel）可能。breaker は `append_breaker_audit_log`・`compute_config_hash` で設定改変を検知可能。
- **除外理由**: NO_BET 理由コードが API・ログ・UI の三層で同一コード体系。fallback は telemetry 辞書（窓内件数・連続数）付き。
- **auto_halt 発動理由**: status/トリガー値が週次 JSON とログに残る設計（auto_halt_monitoring_service + ruin MC 結果）。
- **中間値（EV・p・odds・stake）**: candidates 構造（p_hit / odds_raw / odds_adj / ev_adj / ev_threshold）が dev inspection（`build_race_inspection`）で露出。**判定: PASS**。
- **silent failure**: 既知 3 件（04 PL-M3 欠損列無警告・PL-m1 TE 0.0・03 DL-M3 旧形式素通し）が本フェーズでも唯一の沈黙経路。HTTP 層は未捕捉例外を exception ログ+再 raise で可視化。

## H. パフォーマンス・締切耐性レビュー

- **締切前完了**: auto_predict は分前窓（`minutes_retry_until < m ≤ minutes_before`）内のみ実行し、オッズ未到着は次 poll 再試行 — 締切後実行の構造防止あり。realtime 推論は LightGBM 1 レース（≤18 頭）で軽量、Meta も線形規模。PL レーティングの MC は 512 サンプル固定（定数 `_BET_RATING_MC_SAMPLES`）。**判定: PASS**（実測 SLA は logs 不在で未確認）。
- **MILP スケール**: 候補数は構造的に有界 — realtime 上位 10 頭、wide/quinella は `*_pair_topk` 組合せ、trio/trifecta は topk 順列。CBC `timeLimit` 1–30 秒 clamp + 失敗即 greedy フォールバック（有限時間保証）。タイムアウト時に部分解を使わない（非最適は捨てる）ため危険方向の破綻なし。fallback greedy は O(n log n) ソートで時間超過リスクなし。**判定: PASS**。
- **DB クエリ**: JV 側は race_id/期間で絞る параметризован SQL + `statement_timeout_ms` 対応（connection.py 行 23–40）。realtime は 1 レース分のみ取得で N+1 形にならない。JV DB 側のインデックス実態は外部（**未確認**）。app DB は OS-m4。
- **役割分担**: GitHub Actions=品質/契約検査、NAS=サービング（CD）、Windows=JV-Link 取り込み（README 記載・deploy.md は ZIP 外）。ビルドとサービングの分離は妥当。週次の重い分析を NAS 上で回す際のリソース競合（推論 SLA への影響）は運用文書側の論点として**未確認**。

## I. 不足テスト

1. **fallback circuit の遷移テスト**（既定 OFF→ON 化とセット。OPEN→NO_BET→理由コード表示まで）。
2. **auth 硬化**: jti 無しトークン拒否（OS-m1 修正後）、`/api/` 外パスの扱い固定（OS-m2）。
3. **v2 snapshot → v3 表示 mapper テスト**（OS-M2）。
4. **preview 期限切れ・kind 不一致・改竄 payload の commit 拒否**（実装は堅牢だがテスト所在未確認）。
5. **封印 tactic の API/UI 拒否テスト**（Q4_SEALED が非空になったときの 422 + UI 無効化）。
6. **request_id 相関**（OS-m5 実装とセット）。
7. **auto_predict の締切境界**: `m == minutes_retry_until` ちょうど・レース時刻欠損時の skip。

## J. 反証コマンド

1. **OS-M1 の構成事実（即時）**:

```bash
rg -n "default=False" src/vanguard/services/prediction_service.py | rg -i circuit
rg -n "FALLBACK_CIRCUIT" .env.example || echo ".env.example に未記載 (=既定OFF)"
rg -n "monitor_only" src/vanguard/services/circuit_breaker_runtime.py | head -3
rg -rn "\.guardrail_multiplier" src/vanguard --type py | rg -v tests

```

1. **認証 fail-close（即時）**:

```bash
rg -n "認証 secret 未設定|compare_digest" src/vanguard/middleware/auth.py src/vanguard/api/routes/internal_auth.py src/vanguard/auth/hmac.py

```

1. **契約三者同期（即時・ネットワーク不要部分）**:

```bash
python3 -c "import json; d=json.load(open('artifacts/openapi/openapi.json')); print(len(d['paths']), [p for p in d['paths'] if 'play' in p])"
rg -n "types:generate:api" frontend/package.json

```

1. **mutation 二段階（即時）**:

```bash
rg -n "validate_preview_hash|mutation_kind が一致しない|PREVIEW_TTL" src/vanguard/services/portfolio_mutation_service.py

```

1. **UI 文言（即時）**:

```bash
rg -n "monitorOnly|自動切替|参考候補" frontend/src/constants frontend/src/components/v2/v2-breaker-state-banner.tsx | head

```

1. **既存テスト実行（即時・DB 不要分）**:

```bash
uv run pytest tests/unit/test_auth_hmac.py tests/unit/test_auth_middleware.py tests/unit/test_internal_auth_api.py \
  tests/unit/services/test_portfolio_mutation_preview.py tests/unit/test_circuit_breaker_state_api.py -q

```

1. **dev API 二重ゲート（即時）**:

```bash
rg -n "require_dev_ui|dev_debug_requested" src/vanguard/api/routes/dev.py src/vanguard/services/dev_debug_service.py | head

```

## K. 次フェーズで重点確認すべき点

1. **総括フェーズ**: 全 7 レビューの Blocker/Major を「本番昇格（Phase T/U）前の必須修正リスト」へ統合し、依存順（DL-B1 guard 強化 → EV-B1 promotion gate → BS-M1/M2/M3 資金配線 → SP-B1 BetTypeSpec 状態確定 → OS-M1 既定 ON 化）で並べる。
2. **evidence プロファイル zip での追補**: 締切耐性の実測ログ、preview ストアの実 TTL 運用、JV DB インデックス、promotion evidence の人的 gate 確認痕跡。
3. **mapper 深掘り**（OS-M2）: `prediction-result-mapper.ts`・`bet-types.ts` の v2/v3 解決を frontend 専門レビューで確定。
4. **封印 UI**: FPA001 統合（5→3）で不採用 tactic を封印する際の API 422 + UI 無効化の実装計画。
5. **app DB 001 マイグレーション全文**と prediction_history 系インデックスの確認（OS-m4 の確定）。

---

**未確認事項の明示**: `.env` 実体、NAS/Windows の運用実態（deploy.md・operations-guide は ZIP 外）、JV DB インデックス、preview ストア掃除、`prediction-result-mapper.ts` 深部、alembic 001 全文、実測レイテンシ（logs 不在）は未確認である。
