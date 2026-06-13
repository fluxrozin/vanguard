# Vanguard 状況報告書 — `race_entry_stats` PiT 監査完了連絡

**報告日**: 2026-06-13  
**報告元**: Vanguard 開発（機械学習・予測システム）  
**宛先**: JV-Data 取込・ETL 担当（上流 ETL · `jvstable_db` 書込側）  
**対象文書**:

- 修正依頼書（2026-06-12 起票）
- 上流 ETL 回答書（2026-06-13 回答）
- 監査式合意書 v1.0 / v1.1（2026-06-13）
- 22 件 follow-up（2026-06-13 送付）

**管理番号（Vanguard 内部）**: データ品質監査 M-9 · PR-P2-8

**文書の性質**: **単独配布用**。Vanguard ソースコードリポジトリおよび上流 ETL リポジトリへのアクセスは不要である。本 Markdown 1 ファイルに突合結果・改訂監査 SQL・ETL 確認テンプレートを含む。

---

## 要点

- **結論**: 22 件 follow-up の調査結果と **exception_cd 改訂提案に同意**した。改訂 SQL で **violation_count = 0** を **Vanguard 側でも確認**した。
- **ETL データ修正**: **不要**（2026-06-13 時点 DB · CK 整合済み）。
- **合意書**: 付録 B（監査 SQL）を **v1.1 改訂版**に差し替え済み。
- **定例監査**: PASS 判定を **改訂 SQL** に切り替え済み。
- **M-9**: Vanguard 側 **クローズ**（P2-full 完了報告に反映）。

---

## 付録 A — 状況報告（テンプレート · Vanguard 記入済み）

```text
【race_entry_stats PiT · Vanguard 状況報告】

1. 報告日:
   2026-06-13

2. 22 件 follow-up（調査 · §4 改訂提案）:
   確認・同意 ✅
   — 22 件すべて ETL 欠陥ではなく exception_cd フィルタ不一致（偽陽性）
   — 中間走: 競走中止(4) 21 件 · 失格(5) 1 件 · stats 行欠落 0 件

3. 改訂 SQL 再監査（付録 C 同等 · seed=0.20260613 · 1000 頭）:
   transition_count = 9765
   violation_count  = 0 ✅
   gap_gt_1         = 0
   decrease         = 0
   → ETL 自己検査（改訂後 0 件）と一致

4. 合意書:
   v1.1 — 付録 B exception_cd IN ('0','4','5','6','7') を反映済み

5. Vanguard 実装:
   定例 PiT 監査の PASS 基準を改訂 SQL に切り替え済み
   ML 学習母集団（exception_cd='0' のみ）は変更なし

6. ETL への追加依頼:
   なし（データ修正 · バックフィル不要）
   任意: 合意書付録 A の ETL 正式記入 · パイプライン監査組込の方針連絡

7. 記入者:
   Vanguard 開発（M-9 · PR-P2-8）
```

---

## 1. 経緯（要約）

| 日付       | 出来事                                              |
| ---------- | --------------------------------------------------- |
| 2026-06-12 | 初回監査 — 総合式 260 件違反 · 上流 ETL 修正依頼    |
| 2026-06-13 | 上流回答 — 2019 行欠落解消 · 中央式 22 件残存       |
| 2026-06-13 | 監査式合意 — PASS 正本 = `horse_finish_jra`         |
| 2026-06-13 | 22 件 follow-up — 偽陽性 · exception_cd 改訂提案    |
| 2026-06-13 | **本報告** — 改訂 SQL 採用 · 再監査 PASS · M-9 完走 |

---

## 2. 22 件 follow-up への回答

### 2.1 調査結果（§2〜§3）

| 項目                 | Vanguard 判断                          |
| -------------------- | -------------------------------------- |
| 22 件の原因          | **ETL 分析どおり** — 同意 ✅           |
| ETL stats 行欠落     | **0 件** — 同意 ✅                     |
| ETL データ修正の要否 | **不要** — 同意 ✅                     |
| 典型例 1998104247    | 付録 D SQL で **隣接 +0/+1** を確認 ✅ |

### 2.2 監査式改訂（§4）

| 項目           | 改訂前             | **採用（改訂後）**                 |
| -------------- | ------------------ | ---------------------------------- |
| exception_cd   | `'0'` のみ         | **`IN ('0', '4', '5', '6', '7')`** |
| 累計カラム     | `horse_finish_jra` | 変更なし                           |
| data_division  | `'7'`              | 変更なし                           |
| is_cancelled   | `false`            | 変更なし                           |
| seed（突合用） | —                  | `0.20260613`                       |

**根拠**: CK 累計は競走中止・失格等を出走として含む。レース前離脱（1〜3）のみ監査系列から除外する。

---

## 3. 再監査結果（Vanguard · 2026-06-13）

### 3.1 改訂 SQL（中央式 · seed 固定）

付録 C と同一ロジックを `jvstable_db`（読取専用）で実行した。

| 指標                | ETL 報告（改訂後） | **Vanguard 実行** | 突合 |
| ------------------- | ------------------ | ----------------- | ---- |
| seed                | 0.20260613         | 0.20260613        | ✅   |
| transition_count    | （同一サンプル）   | **9765**          | —    |
| **violation_count** | **0**              | **0**             | ✅   |
| gap_gt_1            | 0                  | 0                 | ✅   |
| decrease            | 0                  | 0                 | ✅   |

### 3.2 参考 — 総合式（PASS 対象外）

| 指標            | Vanguard 実行 |
| --------------- | ------------- |
| violation_count | 236           |

総合累計（`horse_finish_total`）は **診断指標**としてのみ参照する。依頼書 §7 条件 2（総合式 0 件）は **廃止**済み。

### 3.3 行欠落（再確認）

| 指標              | 値    |
| ----------------- | ----- |
| missing_2004_plus | **0** |

---

## 4. 合意書・定例監査の反映

| 項目              | 状態（2026-06-13）                                          |
| ----------------- | ----------------------------------------------------------- |
| 合意書版          | **v1.1** — 付録 B SQL を exception_cd 改訂版に差し替え      |
| 定例 PASS 基準    | `horse_finish_jra` + 改訂 exception_cd フィルタ             |
| NAS 月次 PiT 監査 | 同上（実装反映済み · 初回 scheduled 実行は secrets 設定後） |
| ML 学習データ条件 | **変更なし**（`exception_cd = '0'` 等 · 従来どおり）        |

---

## 5. ETL へのお願い（任意）

| #   | 内容                                                                   |
| --- | ---------------------------------------------------------------------- |
| 1   | 本報告 §2〜§3 の突合結果に **異論がなければ** 了承の返信をいただきたい |
| 2   | 監査式合意書 **付録 A** の ETL 記入（未記入の場合）                    |
| 3   | ETL パイプラインへの PiT 単調性チェック組込方針（検討中であれば共有）  |

**追加のデータ修正・バックフィル依頼はない。**

---

## 付録 B — 典型馬確認 SQL（1998104247 · 読取専用）

```sql
SELECT
    re.race_date,
    re.race_id,
    re.exception_cd,
    (
        COALESCE((res.horse_finish_jra->>0)::int, 0)
      + COALESCE((res.horse_finish_jra->>1)::int, 0)
      + COALESCE((res.horse_finish_jra->>2)::int, 0)
      + COALESCE((res.horse_finish_jra->>3)::int, 0)
      + COALESCE((res.horse_finish_jra->>4)::int, 0)
      + COALESCE((res.horse_finish_jra->>5)::int, 0)
    ) AS jra_starts
FROM race_entries re
JOIN race_entry_stats res
  ON res.race_id = re.race_id AND res.horse_cd = re.horse_cd
WHERE re.horse_cd = '1998104247'
  AND re.data_division = '7'
  AND re.is_cancelled = false
ORDER BY re.race_date, re.race_id;
```

**Vanguard 確認**: 2004-02-28（ex=4 · jra=27）が中間走として存在。全出走系列で隣接 +0/+1。

---

## 付録 C — 改訂 PASS 監査 SQL（Vanguard 再監査 · 全文）

22 件 follow-up 付録 C と同一。Vanguard は本 SQL で **violation_count = 0** を確認した。

```sql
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

**Vanguard 実行結果（2026-06-13）**: violation_count = **0** · transition_count = **9765**。

---

## 改訂履歴

| 日付       | 版  | 内容                                                                                                                                                  |
| ---------- | --- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-13 | 1.0 | 初版 · 22 件 follow-up 回答 · 再監査 PASS 報告                                                                                                        |
| 2026-06-13 | —   | ETL 了承返信 — [`upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md`](upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md) |
