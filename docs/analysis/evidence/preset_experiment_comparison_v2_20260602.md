# プリセット実験比較 v2（予算スライド・候補標準）

Status: **完了**（2026-06-02）  
計画: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md) · 手順: [`candidate_standard_experiment_runbook_20260602.md`](./candidate_standard_experiment_runbook_20260602.md)

| ラン             | JSON                                                       | 内容                          |
| ---------------- | ---------------------------------------------------------- | ----------------------------- |
| 正本予算 + v1/v2 | `preset_experiment_comparison_v2_20260602.json`            | 候補 v1 固定 cap10 vs v2 slot |
| 全 3,000 円      | `preset_experiment_comparison_v2_budget3000_20260602.json` | v2 のみ                       |
| 全 5,000 円      | `preset_experiment_comparison_v2_budget5000_20260602.json` | **予算スライド検証**          |

## 1. 候補 v2 のルール

```text
max_tickets = clamp(floor(B_disp / 400), min=2, ceiling=15)
kelly_max   = 400 円/点
正本予算    = 3,000 円（normalize 時のみ全プリセット同額）
```

理論上限: **3,000→7点**、**5,000→12点**（実務の 6〜10/3k・スライドの期待どおり）。

## 2. 結果

### 2.1 正本予算（v1 vs v2 併記）

| プリセット  | 平均点数 | 消化 |   6〜10% |       ROI |        DD | 予算 |
| ----------- | -------: | ---: | -------: | --------: | --------: | ---: |
| 標準        |     1.22 | 0.63 |        0 |     0.836 |     -3.00 | 5000 |
| 分散        |     2.00 | 0.32 |        0 |     0.767 |     -7.99 | 5000 |
| 積極        |     1.20 | 0.43 |        0 | **0.920** |     -2.74 | 5000 |
| 候補 **v1** | **3.45** | 0.35 | **14.4** |     0.904 | **-1.25** | 3000 |
| 候補 **v2** |     2.93 | 0.39 |      1.6 |     0.894 |     -1.61 | 3000 |

v2 は cap=7 のため v1（cap=10）より平均点数はやや少ないが、**予算連動の設計**に切り替えた段階。

### 2.2 予算スライド（候補 v2 のみ・同一 OOF）

| 全プリセット予算 | 候補 v2 平均点数 | 理論 cap | 6〜10% |   ROI |    DD |
| ---------------- | ---------------: | -------: | -----: | ----: | ----: |
| **3,000 円**     |         **2.93** |        7 |   1.6% | 0.894 | -1.61 |
| **5,000 円**     |         **3.63** |       12 |  10.2% | 0.910 | -1.69 |

→ **予算を上げると点数・6〜10%率が増える**（2.93→3.63、1.6%→10.2%）。**「上限はスライドする」は確認できた。**

→ ただし **平均はまだ cap 遠くまで使えない**（5,000 円・cap12 でも実平均 3.6）。ボトルネックは **選抜目的・Kelly・ゲート** が残る。

### 2.3 参考: 全プリセット 5,000 円揃え

標準 1.22 点のまま（予算だけ揃えても標準は多点化しない）。候補 v2 だけが予算連動設計の恩恵を受ける。

## 3. 解釈

| 論点                         | 結論                                                                     |
| ---------------------------- | ------------------------------------------------------------------------ |
| 点数は予算にスライドすべきか | **はい** — v2 で上限は実装済み                                           |
| 実平均も比例するか           | **一部のみ** — 上限は上がるが満額・6〜10点平均には追加レバーが必要       |
| v1 vs v2                     | 3k 固定なら v1 の方が点数は多い（cap10）。**製品化は v2 + チューニング** |
| 標準置換                     | ROI/DD は依然 v2 有望。構造 KPI は **v3: 目的・min_tickets・kelly 連動** |

## 4. 再現

```bash
uv run task analysis:build-preset-experiment-comparison
uv run task analysis:build-preset-experiment-comparison-budget3000
uv run task analysis:build-preset-experiment-comparison-budget5000
```

## 5. 関連

- [`preset_experiment_comparison_20260602.md`](./preset_experiment_comparison_20260602.md)（v1 初回）
- [`candidate_standard_experiment_runbook_20260602.md`](./candidate_standard_experiment_runbook_20260602.md)
