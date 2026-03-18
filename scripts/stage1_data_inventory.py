"""Stage 1: データインベントリ & Phase A-1 品質検証スクリプト.

feature-screening-plan.md §2.2 のデータ品質確認項目を網羅的に実行し、
6年間データの実測値を取得する。
"""
# ruff: noqa: T201, RUF001, RUF003

import psycopg2
import psycopg2.extras

from vanguard.config import settings_db


def main() -> None:
    """データインベントリと品質検証を実行する."""
    conn = psycopg2.connect(settings_db.dsn)
    conn.set_session(readonly=True)
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    print("=" * 90)
    print("Stage 1: データインベントリ & Phase A-1 品質検証")
    print("=" * 90)

    # =====================================================================
    # 1. DB 全体
    # =====================================================================
    cur.execute("SELECT pg_size_pretty(pg_database_size(current_database())) AS db_size")
    print(f"\n■ DB サイズ: {cur.fetchone()['db_size']}")

    # =====================================================================
    # 2. 主要テーブルの正確な行数と期間
    # =====================================================================
    print("\n■ 主要テーブル（正確な行数・期間）")
    print("-" * 90)
    print(f"  {'テーブル':<35} {'行数':>12}  {'期間'}")
    print("-" * 90)

    table_queries = [
        ("races", "SELECT count(*), min(race_date), max(race_date) FROM races"),
        (
            "race_entries",
            """
            SELECT count(*), min(r.race_date), max(r.race_date)
            FROM race_entries e JOIN races r ON r.race_id = e.race_id
        """,
        ),
        (
            "race_entry_stats",
            """
            SELECT count(*), min(r.race_date), max(r.race_date)
            FROM race_entry_stats s JOIN races r ON r.race_id = s.race_id
        """,
        ),
        (
            "odds",
            """
            SELECT count(*), min(r.race_date), max(r.race_date)
            FROM odds o JOIN races r ON r.race_id = o.race_id
        """,
        ),
        (
            "race_entries_odds_anomaly",
            """
            SELECT count(*), min(race_date), max(race_date)
            FROM race_entries
            WHERE data_division = '7'
              AND odds_anomaly IS NOT NULL
              AND odds_anomaly::text <> '{}'
        """,
        ),
        (
            "payouts",
            """
            SELECT count(*), min(r.race_date), max(r.race_date)
            FROM payouts p JOIN races r ON r.race_id = p.race_id
        """,
        ),
        (
            "dm_mining_predictions",
            """
            SELECT count(*), min(r.race_date), max(r.race_date)
            FROM dm_mining_predictions d JOIN races r ON r.race_id = d.race_id
        """,
        ),
        (
            "tm_mining_predictions",
            """
            SELECT count(*), min(r.race_date), max(r.race_date)
            FROM tm_mining_predictions t JOIN races r ON r.race_id = t.race_id
        """,
        ),
        (
            "race_entries_extra",
            """
            SELECT count(*), min(r.race_date), max(r.race_date)
            FROM race_entries_extra x JOIN races r ON r.race_id = x.race_id
        """,
        ),
        ("horses", "SELECT count(*), NULL::date, NULL::date FROM horses"),
        ("courses", "SELECT count(*), NULL::date, NULL::date FROM courses"),
    ]

    for name, sql in table_queries:
        try:
            cur.execute(sql)
            cnt, d_min, d_max = cur.fetchone()
            if d_min:
                print(f"  {name:<35} {cnt:>12,}  {d_min} ~ {d_max}")
            else:
                print(f"  {name:<35} {cnt:>12,}")
        except Exception as e:
            print(f"  {name:<35} ERROR: {e}")
            conn.rollback()

    # =====================================================================
    # 3. テーブルサイズ
    # =====================================================================
    print("\n■ テーブルサイズ")
    print("-" * 90)
    cur.execute("""
        SELECT c.relname,
               CASE c.relkind WHEN 'r' THEN 'TABLE' WHEN 'm' THEN 'MV' WHEN 'v' THEN 'VIEW' END AS kind,
               pg_size_pretty(pg_total_relation_size(c.oid)) AS size,
               pg_total_relation_size(c.oid) AS size_bytes
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'm')
        ORDER BY pg_total_relation_size(c.oid) DESC
    """)
    total_bytes = 0
    for r in cur.fetchall():
        total_bytes += r["size_bytes"]
        print(f"  {r['relname']:<40} {r['kind']:<5} {r['size']:>12}")
    print(f"  {'合計':<40} {'':5} {_pretty_size(total_bytes):>12}")

    # =====================================================================
    # 4. 年度別レース数・出走数（data_division='7' のみ）
    # =====================================================================
    print("\n■ 年度別レース数・出走数（JRA 確定: data_division='7'）")
    print("-" * 90)
    cur.execute("""
        SELECT
            extract(year FROM r.race_date)::int AS year,
            count(DISTINCT r.race_id) AS race_count,
            count(e.horse_cd) AS entry_count
        FROM races r
        JOIN race_entries e ON e.race_id = r.race_id
        WHERE e.data_division = '7'
        GROUP BY 1 ORDER BY 1
    """)
    print(f"  {'年度':>6}  {'レース数':>8}  {'出走数':>8}  {'平均頭数':>8}")
    total_races = 0
    total_entries = 0
    for r in cur.fetchall():
        avg = r["entry_count"] / r["race_count"] if r["race_count"] > 0 else 0
        print(f"  {r['year']:>6}  {r['race_count']:>8,}  {r['entry_count']:>8,}  {avg:>8.1f}")
        total_races += r["race_count"]
        total_entries += r["entry_count"]
    avg_total = total_entries / total_races if total_races > 0 else 0
    print(f"  {'合計':>6}  {total_races:>8,}  {total_entries:>8,}  {avg_total:>8.1f}")

    # =====================================================================
    # 5. data_division 別内訳
    # =====================================================================
    print("\n■ race_entries: data_division 別内訳")
    print("-" * 90)
    cur.execute("""
        SELECT e.data_division, count(*) AS cnt,
               min(r.race_date) AS d_min, max(r.race_date) AS d_max
        FROM race_entries e
        JOIN races r ON r.race_id = e.race_id
        GROUP BY 1 ORDER BY 1
    """)
    for r in cur.fetchall():
        label = _division_label(str(r["data_division"]))
        print(f"  div={r['data_division']} ({label:<10}): {r['cnt']:>10,}  ({r['d_min']} ~ {r['d_max']})")

    # =====================================================================
    # 6. 障害レース比率
    # =====================================================================
    print("\n■ レースタイプ別件数（race_type_cd）")
    print("-" * 90)
    cur.execute("""
        SELECT r.race_type_cd, count(*) AS cnt
        FROM races r
        WHERE r.race_date >= '2020-01-01'
        GROUP BY 1 ORDER BY 1
    """)
    for r in cur.fetchall():
        label = {"11": "芝", "12": "ダート", "13": "障害(芝)", "14": "障害(ダ)", "15": "芝→ダ", "17": "ダ→芝"}.get(
            str(r["race_type_cd"]), f"不明({r['race_type_cd']})"
        )
        print(f"  race_type_cd={r['race_type_cd']} ({label}): {r['cnt']:>8,}")

    # =====================================================================
    # 7. CK カバー率（race_entry_stats）
    # =====================================================================
    print("\n■ CK カバー率（race_entry_stats vs race_entries div=7）")
    print("-" * 90)
    cur.execute("""
        SELECT
            extract(year FROM r.race_date)::int AS year,
            count(DISTINCT e.race_id || '-' || e.horse_cd) AS entry_cnt,
            count(DISTINCT s.race_id || '-' || s.horse_cd) AS stats_cnt
        FROM race_entries e
        JOIN races r ON r.race_id = e.race_id
        LEFT JOIN race_entry_stats s ON s.race_id = e.race_id AND s.horse_cd = e.horse_cd
        WHERE e.data_division = '7'
        GROUP BY 1 ORDER BY 1
    """)
    print(f"  {'年度':>6}  {'出走数':>8}  {'CK件数':>8}  {'カバー率':>8}")
    for r in cur.fetchall():
        pct = r["stats_cnt"] / r["entry_cnt"] * 100 if r["entry_cnt"] > 0 else 0
        print(f"  {r['year']:>6}  {r['entry_cnt']:>8,}  {r['stats_cnt']:>8,}  {pct:>7.1f}%")

    # =====================================================================
    # 8. DM マイニング予想 カバー率（prediction_phase 別）
    # =====================================================================
    print("\n■ DM マイニング予想: prediction_phase 別件数")
    print("-" * 90)
    cur.execute("""
        SELECT prediction_phase, count(*) AS cnt
        FROM dm_mining_predictions
        WHERE race_id IN (SELECT race_id FROM races WHERE race_date >= '2020-01-01')
        GROUP BY 1 ORDER BY 1
    """)
    for r in cur.fetchall():
        print(f"  prediction_phase={r['prediction_phase']}: {r['cnt']:>10,}")

    print("\n■ TM マイニング予想: prediction_phase 別件数")
    print("-" * 90)
    cur.execute("""
        SELECT prediction_phase, count(*) AS cnt
        FROM tm_mining_predictions
        WHERE race_id IN (SELECT race_id FROM races WHERE race_date >= '2020-01-01')
        GROUP BY 1 ORDER BY 1
    """)
    for r in cur.fetchall():
        print(f"  prediction_phase={r['prediction_phase']}: {r['cnt']:>10,}")

    # =====================================================================
    # 9. post_dm_rank カバー率（年別）
    # =====================================================================
    print("\n■ post_dm_rank カバー率（年別、div=7）")
    print("-" * 90)
    cur.execute("""
        SELECT
            extract(year FROM race_date)::int AS year,
            count(*) AS total,
            count(post_dm_rank) AS has_dm,
            round(count(post_dm_rank)::numeric / count(*) * 100, 1) AS pct
        FROM race_entries
        WHERE data_division = '7' AND race_date >= '2020-01-01'
        GROUP BY 1 ORDER BY 1
    """)
    print(f"  {'年度':>6}  {'総数':>8}  {'DM有':>8}  {'率':>6}")
    for r in cur.fetchall():
        print(f"  {r['year']:>6}  {r['total']:>8,}  {r['has_dm']:>8,}  {r['pct']:>5.1f}%")

    # =====================================================================
    # 10. post_speed_figure & post_speed_figure_nishida カバー率
    # =====================================================================
    print("\n■ スピード指数カバー率（年別、div=7）")
    print("-" * 90)
    cur.execute("""
        SELECT
            extract(year FROM race_date)::int AS year,
            count(*) AS total,
            count(post_speed_figure) AS jvdata_sf,
            count(post_speed_figure_nishida) AS nishida_sf,
            round(count(post_speed_figure)::numeric / count(*) * 100, 1) AS jv_pct,
            round(count(post_speed_figure_nishida)::numeric / count(*) * 100, 1) AS ni_pct
        FROM race_entries
        WHERE data_division = '7' AND race_date >= '2020-01-01'
        GROUP BY 1 ORDER BY 1
    """)
    print(f"  {'年度':>6}  {'総数':>8}  {'JV-SF':>8} {'率':>6}  {'西田式':>8} {'率':>6}")
    for r in cur.fetchall():
        print(
            f"  {r['year']:>6}  {r['total']:>8,}  "
            f"{r['jvdata_sf']:>8,} {r['jv_pct']:>5.1f}%  "
            f"{r['nishida_sf']:>8,} {r['ni_pct']:>5.1f}%"
        )

    # =====================================================================
    # 11. post_time_diff_sec カバー率
    # =====================================================================
    print("\n■ post_time_diff_sec カバー率（年別、div=7）")
    print("-" * 90)
    cur.execute("""
        SELECT
            extract(year FROM race_date)::int AS year,
            count(*) AS total,
            count(post_time_diff_sec) AS has_val,
            round(count(post_time_diff_sec)::numeric / count(*) * 100, 1) AS pct
        FROM race_entries
        WHERE data_division = '7' AND race_date >= '2020-01-01'
        GROUP BY 1 ORDER BY 1
    """)
    print(f"  {'年度':>6}  {'総数':>8}  {'有':>8}  {'率':>6}")
    for r in cur.fetchall():
        print(f"  {r['year']:>6}  {r['total']:>8,}  {r['has_val']:>8,}  {r['pct']:>5.1f}%")

    # =====================================================================
    # 12. オッズ分布（確定単勝オッズの統計）
    # =====================================================================
    print("\n■ 確定単勝オッズ分布（div=7, odds > 0）")
    print("-" * 90)
    cur.execute("""
        SELECT
            count(*) AS total,
            round(avg(odds)::numeric, 1) AS avg_odds,
            percentile_cont(0.25) WITHIN GROUP (ORDER BY odds) AS p25,
            percentile_cont(0.50) WITHIN GROUP (ORDER BY odds) AS p50,
            percentile_cont(0.75) WITHIN GROUP (ORDER BY odds) AS p75,
            percentile_cont(0.90) WITHIN GROUP (ORDER BY odds) AS p90,
            percentile_cont(0.95) WITHIN GROUP (ORDER BY odds) AS p95,
            max(odds) AS max_odds
        FROM race_entries
        WHERE data_division = '7' AND odds > 0 AND race_date >= '2020-01-01'
    """)
    r = cur.fetchone()
    print(f"  総数: {r['total']:,}")
    print(f"  平均: {r['avg_odds']}  P25: {r['p25']:.1f}  P50: {r['p50']:.1f}  P75: {r['p75']:.1f}")
    print(f"  P90: {r['p90']:.1f}  P95: {r['p95']:.1f}  最大: {r['max_odds']:.1f}")

    # ゾーン別
    cur.execute("""
        SELECT
            CASE
                WHEN odds BETWEEN 1.0 AND 4.9 THEN 'A (1.0-4.9)'
                WHEN odds BETWEEN 5.0 AND 19.9 THEN 'B (5.0-19.9)'
                WHEN odds >= 20.0 THEN 'C (20.0+)'
            END AS zone,
            count(*) AS cnt,
            round(avg(CASE WHEN post_final_position = 1 THEN 1.0 ELSE 0.0 END)::numeric * 100, 2) AS win_rate_pct
        FROM race_entries
        WHERE data_division = '7' AND odds > 0 AND race_date >= '2020-01-01'
        GROUP BY 1 ORDER BY 1
    """)
    print(f"\n  {'ゾーン':<16} {'件数':>8}  {'勝率':>6}")
    for r in cur.fetchall():
        print(f"  {r['zone']:<16} {r['cnt']:>8,}  {r['win_rate_pct']:>5.2f}%")

    # =====================================================================
    # 13. 払戻データ: 券種別件数
    # =====================================================================
    print("\n■ 払戻データ: 券種別件数")
    print("-" * 90)
    cur.execute("""
        SELECT payout_type, count(*) AS cnt
        FROM payouts
        GROUP BY 1 ORDER BY 1
    """)
    for r in cur.fetchall():
        print(f"  {r['payout_type']:<20} {r['cnt']:>10,}")

    # =====================================================================
    # 14. odds_anomaly 詳細
    # =====================================================================
    print("\n■ odds_anomaly 詳細")
    print("-" * 90)
    cur.execute("""
        SELECT
            count(*) AS cnt,
            count(*) FILTER (WHERE odds_anomaly->'snapshots' ? 't6') AS has_t6,
            min(race_date) AS d_min,
            max(race_date) AS d_max
        FROM race_entries
        WHERE data_division = '7'
          AND odds_anomaly IS NOT NULL
          AND odds_anomaly::text <> '{}'
    """)
    r = cur.fetchone()
    print(f"  odds_anomaly 有: {r['cnt']:,}  t6有: {r['has_t6']:,}")
    print(f"  期間: {r['d_min']} ~ {r['d_max']}")

    # =====================================================================
    # 15. race_entries_extra 状態
    # =====================================================================
    print("\n■ race_entries_extra 状態")
    print("-" * 90)
    cur.execute("SELECT count(*) FROM race_entries_extra")
    extra_cnt = cur.fetchone()[0]
    print(f"  総件数: {extra_cnt:,}")
    if extra_cnt > 0:
        cur.execute("""
            SELECT
                count(kb_stable_comment) AS kb_sc,
                count(nk_stable_comment) AS nk_sc,
                count(kb_discourse_evaluation) AS kb_de,
                count(kb_training_brief) AS kb_tb,
                count(kb_training_analysis) AS kb_ta,
                count(nk_training_brief) AS nk_tb,
                count(nk_stable_evaluation) AS nk_se,
                count(nk_training_evaluation) AS nk_te
            FROM race_entries_extra
        """)
        r = cur.fetchone()
        cols = [
            ("kb_stable_comment", r["kb_sc"]),
            ("nk_stable_comment", r["nk_sc"]),
            ("kb_discourse_evaluation", r["kb_de"]),
            ("kb_training_brief", r["kb_tb"]),
            ("kb_training_analysis", r["kb_ta"]),
            ("nk_training_brief", r["nk_tb"]),
            ("nk_stable_evaluation", r["nk_se"]),
            ("nk_training_evaluation", r["nk_te"]),
        ]
        for col_name, cnt in cols:
            pct = cnt / extra_cnt * 100
            print(f"  {col_name:<30} {cnt:>8,} / {extra_cnt:>8,}  ({pct:5.1f}%)")

    # =====================================================================
    # 16. MV の行数と鮮度
    # =====================================================================
    print("\n■ マテリアライズドビュー")
    print("-" * 90)
    cur.execute("""
        SELECT c.relname
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind = 'm'
        ORDER BY c.relname
    """)
    mv_names = [r[0] for r in cur.fetchall()]
    print(f"  {'MV名':<40} {'行数':>10}  {'サイズ':>10}")
    for mv in mv_names:
        try:
            cur.execute(f"SELECT count(*) FROM {mv}")
            cnt = cur.fetchone()[0]
            cur.execute(
                "SELECT pg_size_pretty(pg_total_relation_size(c.oid)) "
                "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relname = %s",
                (mv,),
            )
            size = cur.fetchone()[0]
            print(f"  {mv:<40} {cnt:>10,}  {size:>10}")
        except Exception as e:
            print(f"  {mv:<40} ERROR: {e}")
            conn.rollback()

    # =====================================================================
    # 17. VIEW 一覧
    # =====================================================================
    print("\n■ ビュー一覧")
    print("-" * 90)
    cur.execute("""
        SELECT c.relname
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind = 'v'
        ORDER BY c.relname
    """)
    for r in cur.fetchall():
        print(f"  {r[0]}")

    # =====================================================================
    # 18. v_horse_previous_races ビュー存在確認
    # =====================================================================
    print("\n■ v_horse_previous_races ビュー確認")
    print("-" * 90)
    cur.execute("""
        SELECT EXISTS (
            SELECT 1 FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relname = 'v_horse_previous_races'
        )
    """)
    exists = cur.fetchone()[0]
    if exists:
        cur.execute("SELECT count(*) FROM v_horse_previous_races LIMIT 1")
        print("  存在する（ビューはカウント省略）")
    else:
        print("  存在しない ← data_loader.py の前走クエリに影響")

    # =====================================================================
    # 19. 勝率 ROI ベースライン（全馬単勝均等買い）
    # =====================================================================
    print("\n■ ベースライン: 全馬単勝均等買い ROI（年別）")
    print("-" * 90)
    cur.execute("""
        WITH base AS (
            SELECT
                extract(year FROM e.race_date)::int AS year,
                e.odds,
                CASE WHEN e.post_final_position = 1 THEN e.odds ELSE 0 END AS return_per_100
            FROM race_entries e
            WHERE e.data_division = '7'
              AND e.odds > 0
              AND e.race_date >= '2020-01-01'
              AND e.is_cancelled = false
              AND e.exception_cd = '0'
        )
        SELECT
            year,
            count(*) AS bets,
            round(sum(return_per_100) / count(*) * 100, 2) AS roi_pct
        FROM base
        GROUP BY 1 ORDER BY 1
    """)
    print(f"  {'年度':>6}  {'賭け数':>8}  {'ROI':>8}")
    for r in cur.fetchall():
        print(f"  {r['year']:>6}  {r['bets']:>8,}  {r['roi_pct']:>7.2f}%")

    # =====================================================================
    # 20. 馬場状態分布
    # =====================================================================
    print("\n■ 馬場状態分布（div=7, 2020~）")
    print("-" * 90)
    cur.execute("""
        SELECT
            CASE WHEN track_cd::int < 50 THEN '芝' ELSE 'ダート' END AS surface,
            track_condition_cd,
            count(*) AS cnt
        FROM race_entries
        WHERE data_division = '7' AND race_date >= '2020-01-01'
        GROUP BY 1, 2 ORDER BY 1, 2
    """)
    cond_map = {"1": "良", "2": "稍重", "3": "重", "4": "不良"}
    for r in cur.fetchall():
        cond = cond_map.get(str(r["track_condition_cd"]), str(r["track_condition_cd"]))
        print(f"  {r['surface']} {cond}: {r['cnt']:>8,}")

    # =====================================================================
    # 21. グレード分布
    # =====================================================================
    print("\n■ グレード別レース数（2020~）")
    print("-" * 90)
    cur.execute("""
        SELECT grade_cd, count(*) AS cnt
        FROM races
        WHERE race_date >= '2020-01-01'
        GROUP BY 1 ORDER BY 1
    """)
    for r in cur.fetchall():
        print(f"  grade_cd={r['grade_cd']}: {r['cnt']:>8,}")

    # =====================================================================
    # Done
    # =====================================================================
    cur.close()
    conn.close()
    print("\n" + "=" * 90)
    print("Stage 1 完了")
    print("=" * 90)


def _pretty_size(size_bytes: int) -> str:
    """バイト数を人間が読みやすい形式に変換する."""
    for unit in ["B", "kB", "MB", "GB", "TB"]:
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes //= 1024
    return f"{size_bytes} PB"


def _division_label(div: str) -> str:
    """data_division コードにラベルを付ける."""
    labels = {
        "0": "速報",
        "7": "JRA確定",
        "9": "削除",
        "A": "出走取消等",
        "B": "不明",
    }
    return labels.get(div, f"不明({div})")


if __name__ == "__main__":
    main()
