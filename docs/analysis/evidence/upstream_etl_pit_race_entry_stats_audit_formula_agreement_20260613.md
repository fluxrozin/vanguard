# 監査式合意書 — `race_entry_stats` PiT 定例監査（中央競馬累計）

**合意起票日**: 2026-06-13  
**起票元**: Vanguard 開発（機械学習・予測システム）  
**宛先**: JV-Data 取込・ETL 担当（上流 ETL · `jvstable_db` 書込側）  
**対象**: 修正依頼書（2026-06-12 起票）および回答書（2026-06-13 回答）に続く **§7 条件 3（監査式の書面合意）**

**管理番号（Vanguard 内部）**: データ品質監査 M-9 · PR-P2-8

**文書の性質**: **単独配布用**。Vanguard ソースコードリポジトリおよび上流 ETL リポジトリへのアクセスは不要である。本 Markdown 1 ファイルに合意条項・監査 SQL・残存違反一覧・確認テンプレートを含む。

---

## 要点

- **合意の目的**: `race_entry_stats` の PiT（その時点の正しさ）定例監査について、**PASS 判定に用いる累計カラムと SQL** を双方で固定する。
- **Vanguard の判断**: 上流回答 §6.2 の協議案（**`horse_finish_jra` を正本**）を **採用**する。
- **依頼書 §7 条件 2 の読み替え**: 総合累計（`horse_finish_total`）での違反 0 件要求は **廃止**し、**診断指標**に降格する。
- **新 PASS 基準**: 中央累計（`horse_finish_jra`）· 1000 頭ランダム · **violation_count = 0**（decrease は常に 0 必須）。
- **現状（2026-06-13 改訂後）**: 行欠落解消済み · 中央式 **violation_count = 0** 達成 — follow-up [`upstream_etl_pit_race_entry_stats_22_followup_20260613.md`](upstream_etl_pit_race_entry_stats_22_followup_20260613.md) · 再監査 [`pit_race_entry_stats_reaudit_pass_20260613.md`](pit_race_entry_stats_reaudit_pass_20260613.md)。

---

## 付録 A — 合意確認（ETL 記入テンプレート）

```text
【race_entry_stats PiT 監査式 · 合意確認】

1. 合意日:
   ____年__月__日

2. 監査式（PASS 正本）:
   horse_finish_jra（中央競馬累計 · 6 キー合算）— 本文 §3.1 参照

3. 依頼書 §7 条件 2（総合式 0 件）:
   廃止に同意 □  /  異議（理由: ________________）□

4. 行欠落（2004 年以降）:
   missing = 0 を確認 □  （ETL 回答 2026-06-13 時点で解消済み）

5. 中央式 残存違反（2026-06-13 · seed=0.20260613）:
   22 件 — 付録 C 一覧
   → 0 件達成予定日: ____年__月__日  /  許容合意（理由付き）□

6. 再発防止（ETL パイプライン）:
   検討中 □  /  実装予定 □  /  対象外 □

7. 記入者:
   氏名 / 所属: ________________________
```

---

## 1. 前提文書

| 文書            | 日付       | 内容概要                                                  |
| --------------- | ---------- | --------------------------------------------------------- |
| 修正依頼書      | 2026-06-12 | 総合式 260 件違反 · バックフィル依頼 · §7 受け入れ基準    |
| 上流 ETL 回答   | 2026-06-13 | 2019 行欠落解消 · 総合式 239 · 中央式 22 · 監査式協議希望 |
| Vanguard 再監査 | 2026-06-13 | seed 固定 — **239 / 22 が ETL 報告と一致**                |

---

## 2. 双方の合意事項

### 2.1 累計カラムの定義（ETL 回答 §2 と一致）

| カラム               | スコープ                   | PiT の意味                                       |
| -------------------- | -------------------------- | ------------------------------------------------ |
| `horse_finish_jra`   | 中央競馬（JRA）のみ        | 当該レース CK に記載の中央累計をそのまま保持     |
| `horse_finish_total` | 中央 + 地方 + 海外（総合） | 同上（総合着回数 JSON · 6 キー `0`〜`5` の合計） |

ETL は CK を **変換なし**で UPSERT する。Vanguard は DB を **読取専用**で参照する。

### 2.2 定例監査式（PASS 正本）

| 項目        | 内容                                                                           |
| ----------- | ------------------------------------------------------------------------------ |
| 累計カラム  | **`horse_finish_jra`**                                                         |
| 対象行      | `data_division = '7'` · 取消除外 · **`exception_cd IN ('0','4','5','6','7')`** |
| 判定ルール  | 同一馬を `race_date` 昇順 · 隣接 2 走で **非減少** かつ **差 ≤ 1**             |
| サンプル    | 2 走以上ある馬から `ORDER BY RANDOM()` · **1000 頭**                           |
| 再現用 seed | 突合時は `SELECT setseed(0.20260613);` を付与（付録 B 参照）                   |

### 2.3 総合式（参考 · PASS 対象外）

| 項目        | 合意内容                                                                  |
| ----------- | ------------------------------------------------------------------------- |
| 用途        | 診断 · ETL 突合 · Layer1 特徴量入力値の参考                               |
| PASS ゲート | **用いない**                                                              |
| 理由        | JRA 確定走系列 × 全競馬場累計では、地方・海外出走合間の **+2 以上が正当** |

依頼書 §3.3 式（`horse_finish_total`）の violation_count = 0 は **達成不要**とする。

### 2.4 Layer1 特徴量（Vanguard 側の説明）

Vanguard の `horse_total_starts` 特徴量は引き続き **`horse_finish_total`（総合）** を参照する。  
これは CK スナップショットとして PiT 正しい値であり、§2.2 の単調性監査とは **別の検証軸**である。

### 2.5 行欠落（2026-06-13 時点で合意）

| 区分            | 状態                   |
| --------------- | ---------------------- |
| 2004 年以降欠落 | **0 件** ✅            |
| 2019 年集中欠落 | **解消** ✅            |
| 2004 年以前     | CK 未提供 · 仕様上妥当 |

---

## 3. 受け入れ基準（依頼書 §7 の更新版）

| #   | 条件                                | 状態（2026-06-13）           | 確認方法     |
| --- | ----------------------------------- | ---------------------------- | ------------ |
| 1   | 累計定義の文書化                    | ✅ ETL 回答 §2               | 回答書       |
| 2   | ~~総合式 violation 0 件~~           | **廃止**（§2.3）             | —            |
| 3   | 監査式の書面合意                    | ✅ **本書**                  | 付録 A 記入  |
| A   | 2004 年以降 stats 行欠落 0 件       | ✅                           | 付録 D.2 SQL |
| B   | **中央式** violation_count **0 件** | ✅ **2026-06-13 改訂後達成** | 付録 B SQL   |
| B'  | decrease（減少型違反）              | ✅ **0 件**（必須維持）      | 付録 B SQL   |

**第一目標は条件 B（中央式 0 件）** とする。

---

## 4. 役割分担

| 主体     | 役割                                                               |
| -------- | ------------------------------------------------------------------ |
| 上流 ETL | stats 取込 · バックフィル · 残存 22 件の原データ突合 · 再発防止    |
| Vanguard | 読取監査の定例実行 · 本合意に基づく PASS/WARN 判定 · evidence 記録 |

---

## 5. 残存違反 follow-up（中央式 · 2026-06-13）

| 指標            | 値         |
| --------------- | ---------- |
| seed            | 0.20260613 |
| 遷移数          | 9539       |
| violation_count | **22**     |
| gap_gt_1        | 22         |
| decrease        | 0          |
| max Δ           | +3         |

**ETL 側**: 付録 C の馬コードを起点に JV-Data 原データと突合し、修正または **許容理由**を文書化する。  
**Vanguard 側**: 0 件達成（または許容合意）まで定例監査 exit code 2 を **WARN** として記録する。

---

## 付録 B — 定例 PASS 監査 SQL（horse_finish_jra · 読取専用）

### B.1 集計（violation_count）

```sql
-- 定例 PASS 監査（horse_finish_jra · 中央競馬 · seed 固定例）
SELECT setseed(0.20260613);

WITH ordered AS (
    SELECT
        res.horse_cd,
        re.race_date,
        re.race_id,
        (
            COALESCE((res.horse_finish_jra->>0)::int, 0)
          + COALESCE((res.horse_finish_jra->>1)::int, 0)
          + COALESCE((res.horse_finish_jra->>2)::int, 0)
          + COALESCE((res.horse_finish_jra->>3)::int, 0)
          + COALESCE((res.horse_finish_jra->>4)::int, 0)
          + COALESCE((res.horse_finish_jra->>5)::int, 0)
        ) AS horse_total_starts,
        LAG(
            COALESCE((res.horse_finish_jra->>0)::int, 0)
          + COALESCE((res.horse_finish_jra->>1)::int, 0)
          + COALESCE((res.horse_finish_jra->>2)::int, 0)
          + COALESCE((res.horse_finish_jra->>3)::int, 0)
          + COALESCE((res.horse_finish_jra->>4)::int, 0)
          + COALESCE((res.horse_finish_jra->>5)::int, 0)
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
      AND re.exception_cd IN ('0', '4', '5', '6', '7')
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
    (SELECT COUNT(*) FROM scoped) AS transition_count,
    COUNT(*) AS violation_count,
    COUNT(*) FILTER (WHERE violation_kind = 'gap_gt_1') AS gap_gt_1_count,
    COUNT(*) FILTER (WHERE violation_kind = 'decrease') AS decrease_count,
    MAX(horse_total_starts - prev_starts) AS max_positive_delta
FROM violations;
```

**2026-06-13 実行結果（ETL · Vanguard 双方一致）**: violation_count = **22**（9539 遷移中）。

### B.2 行欠落確認

```sql
SELECT
    COUNT(*) FILTER (WHERE re.race_date >= '2004-01-01') AS entries_2004_plus,
    COUNT(*) FILTER (
        WHERE re.race_date >= '2004-01-01' AND res.race_id IS NULL
    ) AS missing_2004_plus
FROM race_entries re
LEFT JOIN race_entry_stats res
  ON re.race_id = res.race_id AND re.horse_cd = res.horse_cd
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0';
```

**2026-06-13 実行結果**: missing_2004_plus = **0**。

---

## 付録 C — 中央式 残存違反 22 件（seed=0.20260613 · 全件）

| horse_cd   | race_date  | race_id      | prev | current | Δ   | 種別     |
| ---------- | ---------- | ------------ | ---- | ------- | --- | -------- |
| 1998104247 | 2004-08-28 | 200408280411 | 26   | 28      | +2  | gap_gt_1 |
| 1999105955 | 2004-12-25 | 200412250908 | 24   | 26      | +2  | gap_gt_1 |
| 2001100484 | 2005-06-05 | 200506050708 | 14   | 16      | +2  | gap_gt_1 |
| 2001101078 | 2004-09-25 | 200409250607 | 6    | 8       | +2  | gap_gt_1 |
| 2001106852 | 2004-09-25 | 200409250107 | 3    | 5       | +2  | gap_gt_1 |
| 2002100906 | 2006-02-18 | 200602180807 | 15   | 17      | +2  | gap_gt_1 |
| 2002110189 | 2007-12-22 | 200712220904 | 14   | 16      | +2  | gap_gt_1 |
| 2004100564 | 2008-06-07 | 200806070504 | 14   | 16      | +2  | gap_gt_1 |
| 2004100564 | 2008-10-18 | 200810180509 | 19   | 21      | +2  | gap_gt_1 |
| 2004102287 | 2008-03-22 | 200803220705 | 6    | 8       | +2  | gap_gt_1 |
| 2006100009 | 2010-08-14 | 201008141012 | 9    | 11      | +2  | gap_gt_1 |
| 2006100284 | 2009-04-26 | 200904260301 | 0    | 2       | +2  | gap_gt_1 |
| 2006101031 | 2009-01-25 | 200901250609 | 1    | 3       | +2  | gap_gt_1 |
| 2006106018 | 2011-01-23 | 201101231005 | 27   | 29      | +2  | gap_gt_1 |
| 2007104354 | 2012-03-18 | 201203180709 | 13   | 15      | +2  | gap_gt_1 |
| 2010104149 | 2014-01-13 | 201401130804 | 5    | 7       | +2  | gap_gt_1 |
| 2011105098 | 2014-09-28 | 201409280408 | 8    | 10      | +2  | gap_gt_1 |
| 2012106290 | 2015-09-05 | 201509050104 | 7    | 9       | +2  | gap_gt_1 |
| 2012106290 | 2017-10-21 | 201710210404 | 18   | 21      | +3  | gap_gt_1 |
| 2015101595 | 2019-05-18 | 201905180404 | 16   | 18      | +2  | gap_gt_1 |
| 2018100529 | 2021-05-23 | 202105230701 | 1    | 3       | +2  | gap_gt_1 |
| 2019101021 | 2024-06-02 | 202406020801 | 17   | 19      | +2  | gap_gt_1 |

---

## 付録 D — Vanguard 再監査確認（2026-06-13）

| 実行                     | 結果                                        |
| ------------------------ | ------------------------------------------- |
| seed 固定 · 総合式       | violation_count = **239** — ETL と **一致** |
| seed 固定 · 中央式       | violation_count = **22** — ETL と **一致**  |
| 定例 task（seed 未固定） | violation_count = **213** — 参考            |
| decrease                 | **0 件**（総合 · 中央とも）                 |

Vanguard は本合意起票日以降、定例監査の PASS 判定を **中央式** に切り替える。

---

## 改訂履歴

| 日付       | 版  | 内容                                                                                                                                                                     |
| ---------- | --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-06-13 | 1.0 | 初版 · 上流回答 §6.2 採用 · 単独配布用合意書                                                                                                                             |
| 2026-06-13 | 1.1 | exception_cd 改訂 — 22 件 follow-up 採用 · 再監査 PASS                                                                                                                   |
| 2026-06-13 | —   | Vanguard 状況報告 — [`upstream_etl_pit_race_entry_stats_vanguard_status_report_20260613.md`](upstream_etl_pit_race_entry_stats_vanguard_status_report_20260613.md)       |
| 2026-06-13 | —   | ETL 了承返信 · **双方クローズ** — [`upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md`](upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md) |
