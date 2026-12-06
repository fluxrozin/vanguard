# Vanguard

English text is first. Japanese text starts at the second heading.

## Horse-racing prediction and betting-decision support system

Vanguard reads Japan Racing Association (JRA) race data that another system has already loaded into PostgreSQL. It estimates each horse's chance, compares that chance with the price, and proposes ticket type, combination, and stake. A person decides whether to bet. The system does not place bets, does not ingest raw JV-Data, and does not promise a profit.

### In brief

- **What this file is for:** What the system does, how it is built, and how to run it.
- **Where to go next:** A first run starts at [Run](#run). Version updates are under [Versions](#versions).
- **What matters now:** Python is 3.13. Node.js is 22 when a lockfile is rewritten. A push to `main` deploys to the production NAS. A fresh clone has no trained models.

### The problem

Picking the winner is not the same as keeping a bankroll. A favorite can be the most likely winner and still return less than the stake. A rare longshot can look brilliant and still lose over a season. A test that accidentally sees the future looks better than any live week will.

Vanguard is built so those three failures stay visible. Ability, price, and stake are separate stages. A change is scored on races the fit did not use. The screen is allowed to say "do not bet."

### What a person receives

The production screen is a single PRO path at `/`. A development UI exists only when `VANGUARD_DEV_UI_ENABLED=1`, under `/dev`.

| On screen                      | What it means                                         | What the person does                                    |
| ------------------------------ | ----------------------------------------------------- | ------------------------------------------------------- |
| **Analysis stars**             | How trustworthy the prediction itself is              | Treat a thin rating as a reason to be careful           |
| **Conviction stars**           | How strong this proposed bet is                       | A thin rating is a reason to pass                       |
| **Cannot analyze**             | Debut, thin data, or a halt — nothing to rate         | Do not bet that race                                    |
| **Ticket, combination, stake** | A concrete proposal across the eight JRA ticket types | Place it, or leave it                                   |
| **Tactic**                     | A risk dial, not a pile of raw thresholds             | Choose standard, max-profit, or an alternate ticket mix |

There are two roles. A member sees their own budget, predictions, and settings. An admin also approves users and can open the diagnostic UI. "Operator" and "developer" are jobs an admin does, not extra account types.

About 30 to 5 minutes before post time, an automatic prediction can refresh the proposal. A race the user has locked by hand is left alone. Odds still move; the person does not have to press the button for every refresh.

### Technical design

The points below describe the structure. Measured results are kept in the weekly monitoring files.

**Ability and the market are different questions.** The first-stage model estimates win probability from facts known before the race: past runs, times, margins, distance, course, going, rider, trainer, pedigree, age, weight, and days since the last start. It does not see that race's odds, the finishing order, or popularity used as a stand-in for ability. A later stage asks whether the price is short of that probability. Mixing the two questions makes a model that rediscovers the favorite.

**Expected value keeps the probability that was calibrated.** Since 2026-06-13 the production path does not treat the second-stage score as a win probability. The calibrated first-stage probability prices the ticket. The second-stage score only ranks which candidates are worth executing. Using the ranker as if it were a probability makes "edge" meaningless.

**Validation follows time order.** Training and testing move forward in time. A random split would leak later races into earlier tests. Each live prediction freezes one pre-race odds snapshot: the latest history row, or, if history is missing, the snapshot nearest the decision time. The full path of odds movement is research-only. Weekly refits use a fixed pre-off time. Live inference uses the odds at the moment of the decision. The two questions stay separate.

**The stake is an optimization under a budget.** Full Kelly sizing is too violent when probabilities are noisy and tickets share the same horses. Production stakes one-eighth of Kelly. That is stricter than the one-quarter fraction written as the design target. A mixed-integer program then chooses ticket types and combinations inside the race budget, per-type caps, and 100-yen units. Place and wide are sized thicker than trifectas. That shape is budget-neutral: the race total does not grow just because a longshot ticket exists. Turning the shape off returns stake sizing to Kelly alone. Candidates under the expected-value floor are dropped. Zero candidates is a valid result.

**Passing is a normal result.** Internally a race is labeled bet or no-bet. The screen does not show that label. It shows stars, and an explicit state when there is nothing to rate. Guardrails, when they fire, multiply the stake already chosen. They do not silently replace the ticket logic. When the book recovers, the multiplier returns to 1. The automatic halt watches the book. It does not itself switch tactics or staking. A production setting changes by preview, then commit.

**One probability scale from a debut to a Grade 1.** There is one ability model. Class, distance, and the class of the last race are features. A separate maiden model was rejected. It would split an already thin sample and break the scale the staking layer assumes.

**Eight ticket types share one policy.** The supported order is win, place, bracket quinella, quinella, wide, exacta, trio, trifecta. Combination tickets are priced from the ability distribution. They are not a copy of the win probability. WIN5 is out of scope.

**Missing model files use the same staking rules.** If model files are present, inference runs in process. If they are not, the service can read the weekly prediction file instead. Either path uses the same expected-value gate, Kelly fraction, optimizer caps, and guardrails.

**Adoption criteria come before a live configuration.** On races the fit did not use, adoption requires a corrected return of at least 100% of stake, a drawdown no worse than 20% (30% on the composite check), and at least 150 bets. A short winning streak is not enough. New thresholds run as a recorded trial before they enter the live configuration. An experiment does not overwrite that configuration by itself. The numbers are the requirement for adoption. They are not a summary of every week already in production.

Three different scores are kept apart on purpose. Ranking quality asks whether the better horse is placed higher. Pricing quality asks whether a stated 20% wins about one time in five. Betting quality asks whether the stakes that were actually proposed return more than they cost, and whether a losing stretch stays inside the drawdown bound. A model can pass the first and fail the third.

### Out of scope

The current product does not include the following.

| Item                                                         | Notes                                                                                                                |
| ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| **No profit guarantee**                                      | The output is a probability and a stake rule. Losses remain possible                                                 |
| **No automatic purchase**                                    | The person bets at a JRA terminal or equivalent                                                                      |
| **No JV-Data ingest**                                        | Loading the feed is another system's job                                                                             |
| **No WIN5**                                                  | Support covers the eight ordinary ticket types                                                                       |
| **No large language model in the live prediction path**      | Research may use one later. Production does not                                                                      |
| **The extra bet-or-pass model is off**                       | Its threshold stays at zero until a recorded trial and an explicit decision allow it                                 |
| **Race-level pace and bias models are not on the live path** | They must not be fed back into the ability model                                                                     |
| **Live tactics are three, not six**                          | Standard, max-profit, and alternate-ticket. The other three profiles exist for backtests and are rejected by the API |
| **Production Kelly is one-eighth**                           | The one-quarter fraction is a design target, not the live setting                                                    |
| **PLAY mode is gone**                                        | Statistics and gates read the PRO record only                                                                        |

### Path from race to proposal

```text
[JV-Data and related feeds]
        │  another system loads them
        ▼
[Racing PostgreSQL, on the same LAN]  ← DB_*
        │
        ▼
[Feature row for this race only]
        │  no odds, no result
        ▼
[Stage 1: calibrated win probability]
        │  odds enter here, as one frozen snapshot
        ▼
[Stage 2: rank for execution]     [expected value from stage-1 probability × price]
        │
        ▼
[Eight ticket types → Kelly stake → integer program → guardrail multiplier]
        │
        ▼
[Web UI: stars, ticket, stake]  →  a person bets, or passes

[App database] holds users, approvals, and history. It is not the racing database.
```

Weekly jobs refit models, write the monitoring file, and can recommend continue, shrink, or stop. They do not place bets either.

### Stack

| Layer    | Choice                                                                                              |
| -------- | --------------------------------------------------------------------------------------------------- |
| Language | Python 3.13, managed by uv                                                                          |
| API      | FastAPI, Uvicorn, pydantic, structlog                                                               |
| UI       | Next.js 16, React 19, NextAuth, shadcn/ui, TanStack Table                                           |
| Data     | Remote PostgreSQL for races. PostgreSQL 18 in Compose (`app-db`) for the application                |
| Models   | LightGBM, CatBoost, XGBoost, scikit-learn, PyTorch. Optuna for search. PuLP for the integer program |
| Runtime  | Docker Compose: `api`, `frontend`, `app-db`, `log-collector`, `cloudflared`                         |

Python commands go through `uv run`. `print()` is rejected by the linter; logs go through structlog. SQL uses bound parameters. Secrets stay in `.env`, which is gitignored. The HTTP contract is exported and generated into the UI types, so the screen and the API do not drift quietly.

### Repository

| Path            | Role                                                                                        |
| --------------- | ------------------------------------------------------------------------------------------- |
| `src/vanguard/` | API, prediction, staking, analysis                                                          |
| `frontend/`     | Web UI                                                                                      |
| `configs/`      | Backtest and portfolio settings, in TOML                                                    |
| `scripts/`      | Weekly jobs, checks, exports                                                                |
| `tests/`        | Unit and integration tests                                                                  |
| `docs/`         | Design, operations, and the introductory catalog. Index: [`docs/README.md`](docs/README.md) |
| `artifacts/`    | Trained models and weekly monitor files. Most of this tree is gitignored                    |
| `var/`          | Runtime writes: prediction snapshots, setting previews                                      |

### Run

Requirements: [uv](https://github.com/astral-sh/uv), Docker Compose for the full stack, and Node.js 22 when installing or updating JavaScript dependencies. The project Python is 3.13 even if the host `python3` is newer. uv selects it from `.python-version`.

```bash
git clone <this repository>
cd vanguard
uv sync
cp -n .env.example .env
```

Fill at least the racing database (`DB_*` or `DATABASE_URL` / `VANGUARD_DATABASE_URL`), the app database (`VANGUARD_APP_DB_*`, `VANGUARD_APP_DATABASE_URL` — do not leave `change-me`), `VANGUARD_INTERNAL_AUTH_SECRET`, the Google OAuth values (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `AUTH_SECRET`, `AUTH_URL`), and `VANGUARD_HOST_UID` / `VANGUARD_HOST_GID` (`id -u` / `id -g` on WSL). The commented list in [`.env.example`](.env.example) is the full set of variables. `VANGUARD_AUTH_BYPASS=1` is for development only.

For frontend and docs checks:

```bash
npm ci
npm ci --prefix frontend
```

API only, with reload, once the racing database is reachable:

```bash
uv run task dev
```

The default listen address is `http://127.0.0.1:8000`. Interactive docs require `VANGUARD_API_DOCS_ENABLED=1`.

Full stack for WSL development. The dev overlay publishes the app database and points OAuth at localhost. Register `http://localhost:3000/api/auth/callback/google` in the Google console.

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
uv run task app:verify-app-db
```

| Service                    | Default                 |
| -------------------------- | ----------------------- |
| UI                         | <http://localhost:3000> |
| API                        | <http://127.0.0.1:8000> |
| App database from the host | `127.0.0.1:15433`       |

**A clone has no trained models.** `*.joblib` and related artifacts are gitignored. Place them in `artifacts/models/` (`VANGUARD_MODELS_DIR`). Until then, live inference can fall back to the weekly CSV. The file list is in the operations guide.

**A push to `main` deploys to the production NAS** after CI. Do not push an experiment straight to `main`.

Quality gate, covering Python, the UI, docs, and HTML:

```bash
uv run task quality
```

| Task                             | Use                                                            |
| -------------------------------- | -------------------------------------------------------------- |
| `uv run task dev`                | API on the host                                                |
| `uv run task test`               | pytest                                                         |
| `uv run task quality`            | All local checks                                               |
| `uv run task api:export-openapi` | Write the OpenAPI document under `artifacts/openapi/`          |
| `uv run task app:verify-app-db`  | Check the app database and migrations                          |
| `uv run task review:package`     | Build a zip of the tree for an outside reader                  |
| `uv run task analysis:*`         | Weekly and research jobs. Definitions live in `pyproject.toml` |

### Versions

The host may be newer. The versions below are the ones this repository supports. A major upgrade changes the version file, the image, and CI in the same change.

| What            | Pin                        | Where it is declared                                              |
| --------------- | -------------------------- | ----------------------------------------------------------------- |
| Python          | 3.13 only (`>=3.13,<3.14`) | `.python-version`, `pyproject.toml`, `Dockerfile.api`, CI         |
| Python packages | The lock                   | `uv.lock`                                                         |
| Node.js         | 22, npm 10 in the image    | `frontend/Dockerfile` (`node:22-alpine`), CI `node-version: "22"` |
| JS packages     | The locks                  | `package-lock.json`, `frontend/package-lock.json`                 |

Rewrite a lockfile on Node 22. A lockfile written by a newer npm makes Docker `npm ci` fail. Prefer `npm ci` over `npm install` for a clean tree. After a Python lock change, rebuild the API image: it installs with `uv sync --frozen`. The command-level upgrade procedure is in the Japanese section under [版と更新](#版と更新).

### Read next

| Need                                        | Document                                                                   |
| ------------------------------------------- | -------------------------------------------------------------------------- |
| The map, in plain language                  | [`docs/overview/README.md`](docs/overview/README.md)                       |
| Whether production operation is on          | [`docs/guide/development-posture.md`](docs/guide/development-posture.md)   |
| Day-to-day operation, including model files | [`docs/guide/operations-guide.md`](docs/guide/operations-guide.md)         |
| System design                               | [`docs/spec/system-design.md`](docs/spec/system-design.md)                 |
| HTTP API                                    | [`docs/spec/api-and-data-contract.md`](docs/spec/api-and-data-contract.md) |
| Web UI                                      | [`docs/spec/webui-guide.md`](docs/spec/webui-guide.md)                     |
| Current work queue                          | [`docs/guide/execution-backlog.md`](docs/guide/execution-backlog.md)       |

## 競馬予測・投票判断支援システム

競馬の予測と、馬券を買うかどうかの判断を支援する。

### 要点

- **この文書の目的**: 何をするシステムか、どう作られているか、どう起動するかを示す。
- **読者が取る判断**: 初回は[起動](#起動)へ進む。版を上げるときは[版と更新](#版と更新)へ進む。
- **いま関係あること**: Python は 3.13 系である。依存一覧を書き換えるときは Node.js 22 系を使う。`main` への push は本番の NAS へ届く。clone 直後に学習済みモデルは無い。

同一 LAN 上の PostgreSQL に、別システムが格納した競馬データ（JRA-VAN の JV-Data 由来）を読む。各馬の勝つ見込みを数値にし、その時点のオッズと突き合わせ、券種・買い目・金額を提案する。買うかどうかは人が決める。馬券の自動購入はしない。データの取り込みもしない。利益の保証もしない。

### 解く問題

勝ち馬を当てることと、資金を守ることは別である。人気馬は当たりやすくても、オッズが低ければ元本を下回りやすい。たまに大穴が当たっても、期間を延ばすとマイナスになりうる。未来の情報が検証に混ざると、本番より良く見えてしまう。

Vanguard は、この三つが隠れないように分けている。能力、値段、金額は別段階である。学習に使っていない期間で採点する。画面は「買わない」と言える。

### 人が受け取るもの

本番の画面は `/` だけである。開発用画面は `VANGUARD_DEV_UI_ENABLED=1` のときだけ `/dev` に出る。

画面の意味は次のとおりである。

| 画面                   | 意味                                             | 人がすること                   |
| ---------------------- | ------------------------------------------------ | ------------------------------ |
| **分析の星**           | 予測そのものの確かさ                             | 星が少なければ慎重にする       |
| **勝負の星**           | その買い目の強さ                                 | 星が少なければ見送ってよい     |
| **分析できない**       | 新馬、データ不足、停止など、星を付ける材料が無い | そのレースは買わない           |
| **券種・買い目・金額** | JRA の 8 券種での具体案                          | 買うか、見送る                 |
| **戦術**               | 危険度の切替である。生の閾値ではない             | 標準、利益最大、別券種から選ぶ |

利用者は 2 種類である。一般ユーザーは自分の予算、予測、設定を扱う。管理者は利用者の承認と診断画面も扱う。「運用者」「開発者」は管理者の作業の呼び方であり、別の口座種別ではない。

発走のおよそ 30 分前から 5 分前まで、自動予測が提案を更新できる。人が手でロックしたレースは上書きしない。オッズは動く。毎回ボタンを押さなくても、直前に近い提案が得られる。

### 技術上の強み

次は作りの説明である。計測した成績は、週次の監視ファイルに残る。

**能力と市場は、別の問いである。** 第 1 段階は、レース前に分かっている事実だけから勝つ確率を推定する。過去の着順、タイム、着差、距離、コース、馬場、騎手、調教師、血統、馬齢、斤量、前走からの間隔が材料である。そのレースのオッズ、着順、人気そのものは入れない。人気を能力の代わりにすると、モデルは本命を再発見するだけになる。値段が安いかは、後の段階が問う。

**期待値には、補正済みの勝率を使う。** 2026-06-13 以降、本番は第 2 段階の点数を勝率として使わない。馬券の値段づけには、第 1 段階の補正済み勝率を使う。第 2 段階の点数は、どの候補を実行候補の上位にするか、という順位のためだけである。順位用の点数を確率のふりして使うと、期待値の意味が崩れる。

**検証は時間順である。** 学習とテストは時間順に進む。日付を混ぜて無作為に分けると、後のレースが前のテストに漏れる。ライブの予測は、その 1 回ぶんのオッズを 1 点だけ固定する。履歴の最新行を優先し、履歴が無ければ予測時刻に最も近いスナップショットを使う。オッズの動き全体は、本番の入力にしない。週次の学習は発走前の決まった時点を使う。ライブは、判断した瞬間のオッズを使う。この二つは分けたままである。

**金額は、予算の中の最適化である。** ケリー法を満額で使うと、確率の誤差と買い目同士の重なりで振れが大きすぎる。本番はケリー法の 8 分の 1 だけ賭ける。設計上の目標である 4 分の 1 より、さらに控えめである。そのあと、混合整数計画で券種と買い目を選ぶ。1 レースの上限、券種ごとの上限、100 円単位を同時に満たす。複勝とワイドは厚く、三連系は薄くする。この形は予算を中立に保つ。穴馬の券があるだけで、レース合計が膨らまない。この形を切ると、金額はケリー法だけに戻る。期待値が基準未満の候補は落ちる。候補が 0 件でも、それは正常な結果である。

**見送りは正常な結果である。** 内部では買う／買わないのラベルが付く。画面はそのラベルを出さない。星と、「材料が無い」という状態を出す。安全装置が働くときは、すでに決めた金額に倍率を掛ける。買い目のロジックを黙って差し替えない。回復すれば倍率は 1 に戻る。自動停止は監視である。戦術や賭け方の切替には使わない。本番の設定変更は、プレビューのあと確定する。

**新馬から G1 まで、確率の尺度は一つである。** 能力モデルは一つである。クラス、距離、前走のクラスは特徴量として渡す。新馬専用モデルは採用していない。標本を割ると、すでに薄いデータがさらに薄くなる。金額計算が前提にする尺度も壊れる。

**8 券種を、一つの方針で扱う。** 順序は単勝、複勝、枠連、馬連、ワイド、馬単、三連複、三連単である。組み合わせ券の確率は、能力の分布から作る。単勝確率のコピーではない。WIN5 は対象外である。

**モデルファイルが無いときも、賭け方の規則は同じである。** 学習済みファイルがあれば、その場で推論する。無ければ、週次の予測ファイルを読める。どちらの経路も、期待値の下限、ケリーの割合、最適化の上限、安全装置は同じである。

**本番の設定にする前に、採用条件を満たす。** 学習に使っていないレースで、補正後の回収が賭け金の 100% 以上、下落が 20% 以内（複合条件では 30%）、賭け数が 150 以上である。短い連勝だけでは採用しない。新しい閾値は、本番に入れる前に、記録だけの試行で確認する。実験は、ライブの設定ファイルを自分では上書きしない。この数値は採用前の基準である。すでに動いている週の成績一覧ではない。

点数は三つに分けて見る。順位の良さは、強い馬を上に置けているかである。確率の良さは、20% と言った馬がおおよそ 5 回に 1 回勝つかである。馬券の良さは、実際に提案した金額が元本を上回るか、負けが続いても下落の範囲に収まるかである。最初だけ良くて、最後が悪いことはある。

### 対象外

現在の製品に含まれないものは、次のとおりである。

| 項目                                                       | 補足                                                                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------- |
| **利益の保証は無い**                                       | 出力は確率と金額の規則である。損失は残りうる                                |
| **自動購入は無い**                                         | 人が JRA の端末等で買う                                                     |
| **JV-Data の取り込みは無い**                               | 配信の格納は別システムの仕事である                                          |
| **WIN5 は無い**                                            | 対象は通常の 8 券種である                                                   |
| **本番予測に大規模言語モデルは無い**                       | 研究の余地はあっても、本番経路には載せていない                              |
| **追加の買い判断モデルはオフである**                       | 閾値は 0 のままである。記録だけの試行と、採用の決定があるまで本番へ入れない |
| **ペースや馬場偏向のレース単位モデルは、ライブ経路に無い** | 能力モデルへ逆流させない                                                    |
| **画面の戦術は 3 択である**                                | 標準、利益最大、別券種。ほかの 3 プロファイルは過去検証用で、API は拒否する |
| **本番のケリー割合は 8 分の 1 である**                     | 4 分の 1 は設計目標であり、ライブの値ではない                               |
| **遊びモードは廃止した**                                   | 統計と採用条件は PRO の記録だけを読む                                       |

### 処理の流れ

```text
[JV-Data 等]
        │  別システムが格納する
        ▼
[競馬用 PostgreSQL（同一 LAN）]  ← DB_*
        │
        ▼
[そのレースだけの特徴量]
        │  オッズも結果も入れない
        ▼
[第 1 段階: 補正済みの勝率]
        │  オッズはここで、1 回につき 1 点だけ入る
        ▼
[第 2 段階: 実行の順位]     [期待値は第 1 段階の勝率 × 値段]
        │
        ▼
[8 券種 → ケリーの金額 → 整数計画 → 安全装置の倍率]
        │
        ▼
[Web 画面: 星、券種、金額]  →  人が買うか、見送る

[アプリ用データベース] は利用者、承認、履歴を持つ。競馬データベースではない。
```

週次の仕事は、モデルの更新、監視ファイル、続行・縮小・停止の推奨である。馬券は買わない。

### 技術構成

| 層     | 選択                                                                               |
| ------ | ---------------------------------------------------------------------------------- |
| 言語   | Python 3.13。管理は uv                                                             |
| API    | FastAPI、Uvicorn、pydantic、structlog                                              |
| 画面   | Next.js 16、React 19、NextAuth、shadcn/ui、TanStack Table                          |
| データ | レースは遠隔の PostgreSQL。アプリ用は Compose 内の PostgreSQL 18（`app-db`）       |
| モデル | LightGBM、CatBoost、XGBoost、scikit-learn、PyTorch。探索は Optuna。整数計画は PuLP |
| 実行   | Docker Compose。`api`、`frontend`、`app-db`、`log-collector`、`cloudflared`        |

Python は `uv run` 経由で実行する。`print()` はリンタが拒否する。ログは structlog である。SQL はパラメータで渡す。秘密は `.env` に置き、git には入れない。HTTP の定義を書き出し、画面側の型を生成する。画面と API が静かにずれないためである。

### リポジトリ

| パス            | 役割                                                        |
| --------------- | ----------------------------------------------------------- |
| `src/vanguard/` | API、予測、金額、分析                                       |
| `frontend/`     | Web 画面                                                    |
| `configs/`      | バックテストと配分の設定。TOML                              |
| `scripts/`      | 週次、検証、書き出し                                        |
| `tests/`        | 単体テストと結合テスト                                      |
| `docs/`         | 設計、運用、入門。索引は [`docs/README.md`](docs/README.md) |
| `artifacts/`    | 学習済みモデルと週次監視。多くは git の対象外               |
| `var/`          | 実行時の書き込み。予測の写し、設定のプレビュー              |

### 起動

必要であるものは、[uv](https://github.com/astral-sh/uv)、フル起動なら Docker Compose、JavaScript の依存を入れるか更新するなら Node.js 22 系である。ホストの `python3` が新しくても、このリポジトリの Python は 3.13 である。uv が `.python-version` に従って選ぶ。

```bash
git clone <このリポジトリ>
cd vanguard
uv sync
cp -n .env.example .env
```

少なくとも次を実値にする。競馬データベース（`DB_*` または `DATABASE_URL` / `VANGUARD_DATABASE_URL`）。アプリ用データベース（`VANGUARD_APP_DB_*`、`VANGUARD_APP_DATABASE_URL`。`change-me` のままにしない）。`VANGUARD_INTERNAL_AUTH_SECRET`。Google ログイン（`GOOGLE_CLIENT_ID`、`GOOGLE_CLIENT_SECRET`、`AUTH_SECRET`、`AUTH_URL`）。`VANGUARD_HOST_UID` / `VANGUARD_HOST_GID`（WSL では `id -u` / `id -g`）。コメント付きの全項目は [`.env.example`](.env.example) にある。`VANGUARD_AUTH_BYPASS=1` は開発専用である。

画面と文書の検査もするなら、依存を lock どおりに入れる。

```bash
npm ci
npm ci --prefix frontend
```

API だけ、競馬データベースへ届く状態で、再読込付きで起動する。

```bash
uv run task dev
```

既定は `http://127.0.0.1:8000` である。対話的な API 文書は `VANGUARD_API_DOCS_ENABLED=1` のときだけ出る。

WSL で画面まで含めて起動する。開発用の上書きが、アプリ用データベースのポートと、localhost 向けのログイン設定を足す。Google のコンソールには `http://localhost:3000/api/auth/callback/google` を登録する。

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
uv run task app:verify-app-db
```

| サービス                           | 既定                    |
| ---------------------------------- | ----------------------- |
| 画面                               | <http://localhost:3000> |
| API                                | <http://127.0.0.1:8000> |
| ホストから見たアプリ用データベース | `127.0.0.1:15433`       |

**clone に学習済みモデルは含まれない。** `*.joblib` などは git の対象外である。別途用意したファイルを `artifacts/models/`（`VANGUARD_MODELS_DIR`）へ置く。置くファイルの一覧は運用手順にある。未配置のときは、週次の CSV へ落ちうる。

**`main` への push は、CI のあと本番 NAS へ自動で配備される。** 検証だけの変更を `main` に直接載せない。

品質の一括検査は、Python、画面、文書、HTML を連続で実行する。

```bash
uv run task quality
```

| タスク                           | 用途                                         |
| -------------------------------- | -------------------------------------------- |
| `uv run task dev`                | ホスト上の API                               |
| `uv run task test`               | pytest                                       |
| `uv run task quality`            | ローカルの品質一式                           |
| `uv run task api:export-openapi` | OpenAPI を `artifacts/openapi/` へ書く       |
| `uv run task app:verify-app-db`  | アプリ用データベースとマイグレーションの確認 |
| `uv run task review:package`     | 外部向けに、一式を zip にする                |
| `uv run task analysis:*`         | 週次と研究のジョブ。定義は `pyproject.toml`  |

### 版と更新

ホストが新しくても、このリポジトリが使う版は下表である。メジャー版を上げるときは、指定ファイル、イメージ、CI を同じ変更で揃える。

| 対象              | 使う版                      | 記載場所                                                              |
| ----------------- | --------------------------- | --------------------------------------------------------------------- |
| Python            | 3.13 のみ（`>=3.13,<3.14`） | `.python-version`、`pyproject.toml`、`Dockerfile.api`、CI             |
| Python パッケージ | lock                        | `uv.lock`                                                             |
| Node.js           | 22。イメージの npm は 10 系 | `frontend/Dockerfile`（`node:22-alpine`）、CI の `node-version: "22"` |
| JS パッケージ     | lock                        | `package-lock.json`、`frontend/package-lock.json`                     |

lock を書き換える作業は Node 22 上で行う。より新しい npm が書いた lock は、Docker の `npm ci` で落ちることがある。入れ直しは `npm install` より `npm ci` を使う。Python の lock を変えたら API イメージを再ビルドする。イメージは `uv sync --frozen` で入れるためである。

uv 本体を更新する。

```bash
uv self update
uv sync
uv run python --version
```

表示は 3.13.x であること。未導入なら `uv python install 3.13` を先に実行する。3.13 から 3.14 へ上げる場合は、`.python-version`、`requires-python`、ruff の `target-version`、`Dockerfile.api`、CI の `python-version` を同じ変更で直し、`uv lock` のあと `uv sync`、それから `uv run task quality:backend` を実行する。

Python パッケージを上げる。

```bash
uv lock --upgrade
uv sync
uv run task audit
uv run task deps
uv run task quality:backend
```

一つのパッケージだけなら `uv lock --upgrade-package <name>` である。追加と削除は `uv add` と `uv remove` である。`pip install` は使わない。`uv.lock` はコミットする。

Node と npm のパッケージを上げる。先に `node --version` が v22 であることを確認する。ルートと `frontend/` の lock は混ぜない。

```bash
npm ci
npm ci --prefix frontend
```

ホストが 22 以外で、フロントの lock だけ直す例は次である。

```bash
docker run --rm -v "$PWD/frontend:/app" -w /app node:22-alpine \
  sh -c 'rm -rf node_modules && npm install'
```

更新後は `uv run task quality:frontend` と、文書・HTML の検査を実行する。フロントを変えたあとは、依存の入ることをイメージでも確認する。

```bash
docker build -f frontend/Dockerfile --target deps frontend
```

ベースイメージや依存を変えたあとは、キャッシュを外して組み直す。

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml build --no-cache
docker compose -f docker-compose.yml -f docker-compose.dev.yml up
```

本番相当は `docker compose build --no-cache` と `docker compose up -d` である。API は `Dockerfile.api`（Python 3.13 と uv）、画面は `frontend/Dockerfile`（Node 22）である。

PR の前は、画面の build と、API 型の同期も CI に合わせる。`uv run task api:export-openapi` のあと、`npm --prefix frontend run types:generate:api` を実行する。

### 次に読む文書

| 必要                                 | 文書                                                                       |
| ------------------------------------ | -------------------------------------------------------------------------- |
| 平易な全体図                         | [`docs/overview/README.md`](docs/overview/README.md)                       |
| 本番運用がオンか                     | [`docs/guide/development-posture.md`](docs/guide/development-posture.md)   |
| 日々の運用と、モデルファイルの置き場 | [`docs/guide/operations-guide.md`](docs/guide/operations-guide.md)         |
| システム設計                         | [`docs/spec/system-design.md`](docs/spec/system-design.md)                 |
| HTTP API                             | [`docs/spec/api-and-data-contract.md`](docs/spec/api-and-data-contract.md) |
| Web 画面                             | [`docs/spec/webui-guide.md`](docs/spec/webui-guide.md)                     |
| いまの作業キュー                     | [`docs/guide/execution-backlog.md`](docs/guide/execution-backlog.md)       |
