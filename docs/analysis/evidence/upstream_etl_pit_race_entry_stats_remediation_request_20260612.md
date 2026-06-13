# 上流 ETL 向け修正依頼 — `race_entry_stats` 累計出走数の PiT 整合

**起票日**: 2026-06-12  
**起票元**: Vanguard 開発（機械学習・予測システム）  
**宛先**: JV-Data 取込・ETL 担当（`jvstable_db` へ `race_entry_stats` を書き込む上流システム）  
**文書の性質**: **単独配布用**。Vanguard ソースコードリポジトリへのアクセスは不要である。本 Markdown 1 ファイルに背景・監査結果・依頼事項・再現 SQL を含む。

**管理番号（Vanguard 内部）**: データ品質監査 M-9 · 2026-06-12 起票

---

## 要点

- **この文書の目的**: 同一 LAN 上の PostgreSQL（`jvstable_db`）の `race_entry_stats` について、**レース当日時点**の累計出走数に論理矛盾があることを報告し、**上流 ETL 側の調査・修正**を依頼する。
- **読者が取る判断**: データ修正は ETL が正本である。**累計の定義確認**と、**欠落走・取消反映のバックフィル**要否を判断いただきたい。
- **いま関係ある数字**:
  - 2026-06-12 · ランダム 1000 頭 · 隣接走 8951 遷移のうち **違反 260 件（約 2.9%）**
  - 同日追試 · ランダム 100 頭 · 違反 25 件（約 2.4%）— 傾向は一致
- **修正後**: 付録 B の SQL で **違反 0 件**となることを確認したうえで、Vanguard 側にも完了連絡をいただきたい。

---

## 1. 依頼の概要

Vanguard は、同一 LAN 上の PostgreSQL（`jvstable_db`）から競馬データを **読取専用**で参照し、機械学習予測と運用 UI を提供するシステムである。  
**JV-Data の取込・正規化・`race_entry_stats` への書込は上流 ETL が担当**しており、Vanguard は当該テーブルを更新しない。

2026 年 6 月に実施したデータ品質監査（PiT · その時点の正しさ）の結果、**馬ごとの累計出走数が時系列で矛盾**するレコードが多数検出された。  
本件の根本原因調査とデータ修正は **上流 ETL 側**にお願いしたい。

ご多忙のところ恐縮であるが、本書末尾の **依頼事項（§6）** と **受け入れ基準（§7）** をご確認のうえ、ご対応いただけますと幸いである。

---

## 2. 背景

### 2.1 システム構成（データの流れ）

```text
JV-Data（JRA-VAN）
    ↓ 取込（Windows / JV-Link 等）
上流 ETL  ← 【本依頼の対応主体】
    ↓ INSERT / UPDATE
PostgreSQL（jvstable_db · 同一 LAN）
    ↓ SELECT（読取専用）
Vanguard（予測 · バックテスト · Web UI）
```

### 2.2 なぜ累計出走数の整合が重要か

Vanguard は `race_entry_stats` の **馬ごとの過去成績・累計値** を Layer1 特徴量の入力に用いる。

**PiT（Point-in-Time · その時点の正しさ）** とは、あるレースの出走表に載る数字が、**そのレースの発走前**に確定していた値と一致することを指す。

| 望ましい例                 | 問題の例                       |
| -------------------------- | ------------------------------ |
| 3 走目当日の累計が「2 走」 | 3 走目当日なのに累計が「4 走」 |

後者は **中間走の欠落**や **未来の走結果の混入**に相当し、予測モデルの学習・検証が実態より有利に見える方向へ歪む。  
Vanguard 側のコード検査では **DB 上の数値矛盾そのもの**は検出できない。ETL データ品質の問題として本依頼を起票する。

### 2.3 監査実施の経緯（参考）

2026 年 6 月、Vanguard 開発チーム内の品質レビュー（データリーク・PiT 項目）のフォローアップとして、  
`race_entry_stats` に対する **読取専用の自動監査**を実装し、本番相当 DB で実行した。  
結果は本書 §4 に記載する。依頼先への共有にあたり、**本ファイルのみ**を配布する。

---

## 3. 監査方法と判定基準

### 3.1 判定ルール（平易）

同一馬を **`race_date` の古い順**に並べ、隣接 2 走の累計出走数を比較する。

| #   | ルール  | 内容                        |
| --- | ------- | --------------------------- |
| 1   | 非減少  | 今走の累計 ≥ 前走の累計     |
| 2   | +1 以内 | 今走の累計 − 前走の累計 ≤ 1 |

通常、1 レース出走ごとに累計は **0 または 1** だけ増える。  
**+2 以上**のジャンプは、**中間走の行欠落**を強く示唆する。

### 3.2 対象テーブルとフィルタ

| 項目       | 内容                                                                  |
| ---------- | --------------------------------------------------------------------- |
| 主テーブル | `race_entry_stats`                                                    |
| 結合       | `race_entries`（`race_date` 取得）                                    |
| 累計の算出 | `horse_finish_total` JSON のキー `0`〜`5`（着順別回数）の合計         |
| 対象行     | `data_division = '7'` · `is_cancelled = false` · `exception_cd = '0'` |
| サンプル   | 2 走以上ある馬から `ORDER BY RANDOM()` で抽出（初回: 1000 頭）        |

### 3.3 累計出走数の算出式

監査および付録 B の SQL では、次の式を `horse_total_starts` として用いる。

```sql
COALESCE((horse_finish_total->>0)::int, 0)
  + COALESCE((horse_finish_total->>1)::int, 0)
  + COALESCE((horse_finish_total->>2)::int, 0)
  + COALESCE((horse_finish_total->>3)::int, 0)
  + COALESCE((horse_finish_total->>4)::int, 0)
  + COALESCE((horse_finish_total->>5)::int, 0)
```

**確認依頼**: 上流 ETL が書き込む累計の定義が上記と **同一か**を明示いただきたい。  
別カラム・別 JSON キー・全着順合算など **定義が異なる**場合は、どちらを PiT 正本とするか **事前に合意**が必要である。

### 3.4 違反の分類

| 種別       | 意味               | 想定原因（ETL）                                      |
| ---------- | ------------------ | ---------------------------------------------------- |
| `gap_gt_1` | 前走比 **+2 以上** | 中間走の行欠落 · 再取込漏れ · 累計の一括更新ミス     |
| `decrease` | 前走より **減少**  | 取消反映の順序ずれ · 重複行上書き · 部分バックフィル |

初回 1000 頭監査では **`gap_gt_1` が多数**であった。

---

## 4. 監査結果

### 4.1 2026-06-12 本番 DB（1000 頭 · ランダム）

| 指標             | 値                                 |
| ---------------- | ---------------------------------- |
| データベース     | `jvstable_db`（LAN 上 PostgreSQL） |
| 実行日時 (UTC)   | 2026-06-12T07:47:32 頃             |
| 検査頭数         | 1000                               |
| 隣接走遷移数     | 8951                               |
| **違反件数**     | **260**                            |
| 違反率（遷移比） | 約 **2.9%**                        |
| 判定             | **不合格**                         |

**傾向（先頭 20 件の共通パターン）**:

- 典型: `prev_starts` から **+2 以上**（例: 37→39 · 7→11）
- 少数: 累計の **減少**（`current < prev`）も混在
- 解釈: 当該馬の **中間走が `race_entry_stats` に存在しない**、または **ETL 累計定義が PiT 単調性と不一致**

### 4.2 2026-06-12 追試（100 頭 · 同一 SQL）

| 指標         | 値      |
| ------------ | ------- |
| 検査頭数     | 100     |
| 隣接走遷移数 | 1035    |
| 違反件数     | 25      |
| 違反率       | 約 2.4% |

サンプルは小さいが違反率は同程度であり、**一過性のノイズではない**可能性が高い。  
付録 A.2 に **馬コード付きの具体例 20 件**を記載する（ETL 調査の起点）。

---

## 5. 影響範囲（Vanguard 側の説明）

| 観点              | 内容                                                              |
| ----------------- | ----------------------------------------------------------------- |
| 直接影響          | Layer1 特徴量で `race_entry_stats` の累計・着別回数を参照する処理 |
| 間接影響          | 当該特徴量に依存する学習・バックテストの信頼性                    |
| Vanguard での回避 | **コードのみでは完全回避不可**（DB 値を正とするため）             |
| 本番購入ロジック  | 即時停止のトリガーではないが、**中長期の予測品質リスク**          |

---

## 6. お願いしたい対応（依頼事項）

### 依頼 1 — 累計出走数の PiT 定義の文書化

- 算出タイミング（レース前 / 成績確定後 等）を ETL 設計書に明記する。
- `horse_finish_total` の JSON 構造（キー `0`〜`5` の意味）を記載する。
- §3.3 の算出式との **一致 / 不一致**を回答する。

### 依頼 2 — 欠落走・取消走の調査とバックフィル

- 付録 A の `horse_cd` を起点に、JV-Data 原データと **中間走の欠落**を突合する。
- `data_division` 変更・取消で **行が落ちていないか**確認する。
- 必要に応じて **再取込**または **バックフィル**を実施する。

バックフィル後は **馬単位**で PiT 単調性を確認すること（全件一括上書きで別矛盾を生まないよう）。

### 依頼 3 — 再発防止（ETL パイプライン）

- 取込後に **馬単位の累計単調性チェック**（付録 B 相当）を ETL 側パイプラインに組み込めないか検討する。
- 違反検出時の **アラート / 取込停止**ポリシーを ETL 側で定義する。

### 依頼 4 — 完了連絡

修正またはバックフィル完了後、次を共有いただきたい。

| 項目         | 内容                                            |
| ------------ | ----------------------------------------------- |
| 完了日       | 本番 DB 反映日                                  |
| 定義文書     | §3.3 との関係（一致 / 変更内容）                |
| 自己検査結果 | 付録 B の SQL 実行結果（違反件数 0 であること） |
| 残存違反     | 0 件でない場合は馬コード一覧と理由              |

Vanguard 側でも **同一ロジック**で読取監査を再実行し、結果を突合する。

---

## 7. 完了条件（受け入れ基準）

| #   | 条件                                      | 確認方法                              |
| --- | ----------------------------------------- | ------------------------------------- |
| 1   | PiT 累計の **定義文書**が存在する         | ETL 設計メモ等を共有                  |
| 2   | 付録 B（1000 頭ランダム）で **違反 0 件** | ETL 側実行結果 + Vanguard 側再監査    |
| 3   | 0 件が困難な場合                          | 許容阈値と残存違反一覧を **書面合意** |

**第一目標は条件 2（違反 0 件）** とする。

---

## 8. 修正後の確認（ETL 側で実行可能）

依頼先は **本書付録 B の SQL のみ**で再現できる。Vanguard リポジトリは不要である。

**手順**:

1. `jvstable_db` に読取接続する。
2. 付録 B の SQL を実行する（パラメータ `sample_limit := 1000`）。
3. 結果の `violation_count` が **0** であることを確認する。
4. §6 依頼 4 のとおり結果を Vanguard に連絡する。

**Vanguard 側**: 修正連絡後、同一ロジックの読取監査を独立実行し、結果を突合する（詳細手順は Vanguard 内部管理）。

---

## 付録 A — 違反サンプル（調査起点）

`horse_cd` と `race_date` で JV-Data 原データと突合いただきたい。

### A.1 1000 頭監査 — 代表パターン（馬コード非掲載 · 数値のみ）

| prev_starts | horse_total_starts | 差分 | 推定種別 |
| ----------- | ------------------ | ---- | -------- |
| 37          | 39                 | +2   | gap_gt_1 |
| 7           | 11                 | +4   | gap_gt_1 |

### A.2 100 頭追試 — 具体例（先頭 20 件 · 全件）

| horse_cd   | race_date  | prev_starts | horse_total_starts | 差分 | 推定種別 |
| ---------- | ---------- | ----------- | ------------------ | ---- | -------- |
| 1999110025 | 2004-03-21 | 9           | 11                 | +2   | gap_gt_1 |
| 2003104030 | 2007-05-19 | 2           | 15                 | +13  | gap_gt_1 |
| 2003105521 | 2010-02-13 | 32          | 34                 | +2   | gap_gt_1 |
| 2003106436 | 2006-09-02 | 6           | 8                  | +2   | gap_gt_1 |
| 2004101664 | 2008-07-13 | 6           | 8                  | +2   | gap_gt_1 |
| 2004103289 | 2007-12-22 | 3           | 6                  | +3   | gap_gt_1 |
| 2007101789 | 2012-04-08 | 8           | 10                 | +2   | gap_gt_1 |
| 2009101788 | 2012-03-03 | 5           | 7                  | +2   | gap_gt_1 |
| 2009101788 | 2013-02-23 | 9           | 11                 | +2   | gap_gt_1 |
| 2009101788 | 2013-07-14 | 13          | 15                 | +2   | gap_gt_1 |
| 2009101788 | 2014-03-21 | 19          | 22                 | +3   | gap_gt_1 |
| 2009101788 | 2014-06-15 | 23          | 26                 | +3   | gap_gt_1 |
| 2011104707 | 2014-11-16 | 7           | 9                  | +2   | gap_gt_1 |
| 2011105072 | 2015-06-28 | 12          | 14                 | +2   | gap_gt_1 |
| 2011105072 | 2016-06-26 | 19          | 21                 | +2   | gap_gt_1 |
| 2015103404 | 2019-12-07 | 12          | 20                 | +8   | gap_gt_1 |
| 2015103802 | 2019-12-21 | 14          | 21                 | +7   | gap_gt_1 |
| 2015103835 | 2018-09-02 | 7           | 10                 | +3   | gap_gt_1 |
| 2016104091 | 2020-03-01 | 5           | 10                 | +5   | gap_gt_1 |
| 2017100455 | 2021-10-02 | 3           | 23                 | +20  | gap_gt_1 |

**優先調査候補**: `2017100455`（2021-10-02 · +20）— 欠落走が多数ある可能性が高い。

**単一馬の深掘り例**: `2009101788` は同一馬で 5 件の違反が連続しており、**特定时期の取込漏れ**の調査に適する。

---

## 付録 B — 監査 SQL（ETL 側再現用 · 読取専用）

以下を PostgreSQL で実行する。`sample_limit` は初回監査と同じ **1000** を推奨する。

### B.1 違反行の抽出（サンプル 1000 頭）

```sql
-- 累計出走数 = horse_finish_total キー 0〜5 の合算

WITH ordered AS (
    SELECT
        res.horse_cd,
        re.race_id,
        re.race_date,
        (
            COALESCE((res.horse_finish_total->>0)::int, 0)
          + COALESCE((res.horse_finish_total->>1)::int, 0)
          + COALESCE((res.horse_finish_total->>2)::int, 0)
          + COALESCE((res.horse_finish_total->>3)::int, 0)
          + COALESCE((res.horse_finish_total->>4)::int, 0)
          + COALESCE((res.horse_finish_total->>5)::int, 0)
        ) AS horse_total_starts,
        LAG(
            COALESCE((res.horse_finish_total->>0)::int, 0)
          + COALESCE((res.horse_finish_total->>1)::int, 0)
          + COALESCE((res.horse_finish_total->>2)::int, 0)
          + COALESCE((res.horse_finish_total->>3)::int, 0)
          + COALESCE((res.horse_finish_total->>4)::int, 0)
          + COALESCE((res.horse_finish_total->>5)::int, 0)
        ) OVER (
            PARTITION BY res.horse_cd
            ORDER BY re.race_date, re.race_id
        ) AS prev_starts
    FROM race_entry_stats res
    JOIN race_entries re
      ON res.race_id = re.race_id
     AND res.horse_cd = re.horse_cd
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND res.horse_cd IS NOT NULL
),
sample_horses AS (
    SELECT horse_cd
    FROM ordered
    GROUP BY horse_cd
    HAVING COUNT(*) >= 2
    ORDER BY RANDOM()
    LIMIT 1000  -- sample_limit
),
transitions AS (
    SELECT o.*
    FROM ordered o
    JOIN sample_horses s ON s.horse_cd = o.horse_cd
)
SELECT
    horse_cd,
    race_date,
    prev_starts,
    horse_total_starts,
    horse_total_starts - prev_starts AS delta,
    CASE
        WHEN horse_total_starts < prev_starts THEN 'decrease'
        WHEN horse_total_starts - prev_starts > 1 THEN 'gap_gt_1'
    END AS violation_kind
FROM transitions
WHERE prev_starts IS NOT NULL
  AND (
        horse_total_starts < prev_starts
     OR horse_total_starts - prev_starts > 1
  )
ORDER BY horse_cd, race_date;
```

**期待結果（修正後）**: 行数 **0**。

### B.2 違反件数の集計（サンプル 1000 頭）

```sql
WITH ordered AS (
    SELECT
        res.horse_cd,
        re.race_date,
        re.race_id,
        (
            COALESCE((res.horse_finish_total->>0)::int, 0)
          + COALESCE((res.horse_finish_total->>1)::int, 0)
          + COALESCE((res.horse_finish_total->>2)::int, 0)
          + COALESCE((res.horse_finish_total->>3)::int, 0)
          + COALESCE((res.horse_finish_total->>4)::int, 0)
          + COALESCE((res.horse_finish_total->>5)::int, 0)
        ) AS horse_total_starts,
        LAG(
            COALESCE((res.horse_finish_total->>0)::int, 0)
          + COALESCE((res.horse_finish_total->>1)::int, 0)
          + COALESCE((res.horse_finish_total->>2)::int, 0)
          + COALESCE((res.horse_finish_total->>3)::int, 0)
          + COALESCE((res.horse_finish_total->>4)::int, 0)
          + COALESCE((res.horse_finish_total->>5)::int, 0)
        ) OVER (
            PARTITION BY res.horse_cd
            ORDER BY re.race_date, re.race_id
        ) AS prev_starts
    FROM race_entry_stats res
    JOIN race_entries re
      ON res.race_id = re.race_id
     AND res.horse_cd = re.horse_cd
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND res.horse_cd IS NOT NULL
),
sample_horses AS (
    SELECT horse_cd
    FROM ordered
    GROUP BY horse_cd
    HAVING COUNT(*) >= 2
    ORDER BY RANDOM()
    LIMIT 1000
),
scoped AS (
    SELECT o.*
    FROM ordered o
    JOIN sample_horses s ON s.horse_cd = o.horse_cd
    WHERE o.prev_starts IS NOT NULL
),
violations AS (
    SELECT
        *,
        CASE
            WHEN horse_total_starts < prev_starts THEN 'decrease'
            WHEN horse_total_starts - prev_starts > 1 THEN 'gap_gt_1'
        END AS violation_kind
    FROM scoped
    WHERE horse_total_starts < prev_starts
       OR horse_total_starts - prev_starts > 1
)
SELECT
    COUNT(*) AS violation_count,
    COUNT(*) FILTER (WHERE violation_kind = 'gap_gt_1') AS gap_gt_1_count,
    COUNT(*) FILTER (WHERE violation_kind = 'decrease') AS decrease_count,
    MAX(horse_total_starts - prev_starts) AS max_positive_delta
FROM violations;
```

**2026-06-12 時点の参考値（修正前）**: `violation_count = 260`（1000 頭 · 8951 遷移中）。

### B.3 特定馬の調査（例: `2017100455`）

```sql
SELECT
    re.race_date,
    re.race_id,
    res.horse_cd,
    res.horse_finish_total,
    (
        COALESCE((res.horse_finish_total->>0)::int, 0)
      + COALESCE((res.horse_finish_total->>1)::int, 0)
      + COALESCE((res.horse_finish_total->>2)::int, 0)
      + COALESCE((res.horse_finish_total->>3)::int, 0)
      + COALESCE((res.horse_finish_total->>4)::int, 0)
      + COALESCE((res.horse_finish_total->>5)::int, 0)
    ) AS horse_total_starts
FROM race_entry_stats res
JOIN race_entries re
  ON res.race_id = re.race_id
 AND res.horse_cd = re.horse_cd
WHERE res.horse_cd = '2017100455'
  AND re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
ORDER BY re.race_date, re.race_id;
```

JV-Data 側の全出走履歴と **行数・日付の欠落**がないか比較する。

---

## 付録 C — 連絡・回答テンプレート

依頼先から Vanguard への回答例（コピー可）。

```text
【race_entry_stats PiT 修正依頼 · 回答】

1. 完了日:
2. 累計定義（§3.3 式との関係）:
3. 付録 B.2 実行結果（violation_count）:
4. 残存違反がある場合の馬コード一覧:
5. ETL 設計メモ / issue URL:
6. 備考:
```

---

## 改訂履歴

| 日付       | 版  | 内容                                                                                                                                                  |
| ---------- | --- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-12 | 1.0 | 初版 · 上流 ETL 向け修正依頼として起票                                                                                                                |
| 2026-06-12 | 1.1 | **単独配布用**に改訂 — リポジトリ参照削除 · SQL / サンプル全件を本文化                                                                                |
| 2026-06-13 | —   | 上流回答 — [`upstream_etl_pit_race_entry_stats_remediation_response_20260613.md`](upstream_etl_pit_race_entry_stats_remediation_response_20260613.md) |
