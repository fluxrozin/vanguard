"""データベースの基本情報チェックスクリプト.

各テーブルの行数・サイズ・日付範囲などを一覧表示する。
"""
# ruff: noqa: T201

import psycopg2
import psycopg2.extras

from vanguard.config import settings_db


def main() -> None:
    """データベースの基本統計を出力する."""
    conn = psycopg2.connect(settings_db.dsn)
    conn.set_session(readonly=True)
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    print("=" * 80)
    print("データベース基本情報チェック")
    print("=" * 80)

    # --- 1. DB 全体サイズ ---
    cur.execute("SELECT pg_size_pretty(pg_database_size(current_database())) AS db_size")
    row = cur.fetchone()
    print(f"\n■ データベースサイズ: {row['db_size']}")

    # --- 2. 全テーブル・MVのサイズと行数 ---
    cur.execute("""
        SELECT
            n.nspname AS schema,
            c.relname AS table_name,
            CASE c.relkind
                WHEN 'r' THEN 'TABLE'
                WHEN 'm' THEN 'MATVIEW'
                WHEN 'v' THEN 'VIEW'
            END AS type,
            c.reltuples::bigint AS estimated_rows,
            pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size,
            pg_total_relation_size(c.oid) AS total_size_bytes
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relkind IN ('r', 'm', 'v')
        ORDER BY
            CASE c.relkind WHEN 'r' THEN 1 WHEN 'm' THEN 2 WHEN 'v' THEN 3 END,
            pg_total_relation_size(c.oid) DESC
    """)
    rows = cur.fetchall()

    print("\n■ テーブル / マテリアライズドビュー / ビュー 一覧")
    print("-" * 80)
    print(f"{'名前':<40} {'種別':<8} {'推定行数':>12} {'合計サイズ':>12}")
    print("-" * 80)
    total_bytes = 0
    for r in rows:
        print(f"{r['table_name']:<40} {r['type']:<8} {r['estimated_rows']:>12,} {r['total_size']:>12}")
        total_bytes += r["total_size_bytes"]
    print("-" * 80)
    print(f"{'合計':<40} {'':8} {'':>12} {_pretty_size(total_bytes):>12}")

    # --- 3. 主要テーブルの正確な行数と日付範囲 ---
    print("\n■ 主要テーブルの正確な行数と日付範囲")
    print("-" * 80)

    main_tables = [
        ("races", "race_date", None),
        ("race_entries", "race_id", "races"),
        ("race_entry_stats", "race_id", "races"),
        ("payouts", "race_id", "races"),
        ("odds", "race_id", "races"),
        ("race_entries_odds_anomaly", "race_date", None),
        ("race_entries_extra", "race_id", "races"),
        ("dm_mining_predictions", "race_id", "races"),
        ("tm_mining_predictions", "race_id", "races"),
        ("race_events", None, None),
        ("horses", None, None),
        ("jockeys", None, None),
        ("trainers", None, None),
        ("owners", None, None),
        ("breeders", None, None),
        ("breeding_horses", None, None),
        ("courses", None, None),
        ("course_records", None, None),
        ("pedigree_closure", None, None),
    ]

    for table_name, date_col, join_table in main_tables:
        # テーブルが存在するか確認
        cur.execute(
            "SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = %s)",
            (table_name,),
        )
        if table_name == "race_entries_odds_anomaly":
            cur.execute("""
                SELECT
                    count(*) AS cnt,
                    min(race_date) AS min_date,
                    max(race_date) AS max_date
                FROM race_entries
                WHERE data_division = '7'
                  AND odds_anomaly IS NOT NULL
                  AND odds_anomaly::text <> '{}'
            """)
            row = cur.fetchone()
            print(f"  {table_name:<35} {row['cnt']:>12,} 件  ({row['min_date']} ~ {row['max_date']})")
            continue

        if not cur.fetchone()[0]:
            print(f"  {table_name}: テーブルが存在しない")
            continue

        cur.execute(f"SELECT count(*) FROM {table_name}")
        count = cur.fetchone()[0]

        if date_col == "race_date":
            cur.execute(f"SELECT min({date_col}), max({date_col}) FROM {table_name}")
            min_date, max_date = cur.fetchone()
            print(f"  {table_name:<35} {count:>12,} 件  ({min_date} ~ {max_date})")
        elif date_col == "race_id" and join_table == "races":
            cur.execute(f"""
                SELECT min(r.race_date), max(r.race_date)
                FROM {table_name} t
                JOIN races r ON r.race_id = t.race_id
            """)
            min_date, max_date = cur.fetchone()
            if min_date:
                print(f"  {table_name:<35} {count:>12,} 件  ({min_date} ~ {max_date})")
            else:
                print(f"  {table_name:<35} {count:>12,} 件")
        else:
            print(f"  {table_name:<35} {count:>12,} 件")

    # --- 4. race_entries の data_division 別集計 ---
    print("\n■ race_entries: data_division 別集計")
    print("-" * 80)
    cur.execute("""
        SELECT
            e.data_division,
            count(*) AS cnt,
            min(r.race_date) AS min_date,
            max(r.race_date) AS max_date
        FROM race_entries e
        JOIN races r ON r.race_id = e.race_id
        GROUP BY e.data_division
        ORDER BY e.data_division
    """)
    for r in cur.fetchall():
        label = _division_label(str(r["data_division"]))
        print(
            f"  data_division={r['data_division']} ({label}): {r['cnt']:>10,} 件  ({r['min_date']} ~ {r['max_date']})"
        )

    # --- 5. odds_anomaly の t6 カバー率 ---
    print("\n■ race_entries.odds_anomaly: t6 カバー率")
    print("-" * 80)
    cur.execute("""
        SELECT
            count(*) AS total,
            count(*) FILTER (WHERE odds_anomaly IS NOT NULL AND odds_anomaly::text <> '{}') AS has_anomaly,
            count(*) FILTER (
                WHERE odds_anomaly IS NOT NULL
                  AND odds_anomaly::text <> '{}'
                  AND odds_anomaly->'snapshots' ? 't6'
            ) AS has_t6
        FROM race_entries
        WHERE data_division = '7'
    """)
    r = cur.fetchone()
    total = int(r["total"]) if r and r["total"] else 0
    has_anomaly = int(r["has_anomaly"]) if r else 0
    has_t6 = int(r["has_t6"]) if r else 0
    t6_pct = (has_t6 / total * 100.0) if total > 0 else 0.0
    print(f"  対象総数: {total:,} 件")
    print(f"  odds_anomaly 有: {has_anomaly:,} 件")
    print(f"  snapshots.t6 有: {has_t6:,} 件 ({t6_pct:.1f}%)")

    # --- 6. race_entries_extra の充填率 ---
    print("\n■ race_entries_extra: カラム充填率")
    print("-" * 80)
    cur.execute("""
        SELECT EXISTS (SELECT 1 FROM information_schema.tables
                       WHERE table_schema = 'public' AND table_name = 'race_entries_extra')
    """)
    if cur.fetchone()[0]:
        cur.execute("SELECT count(*) FROM race_entries_extra")
        total = cur.fetchone()[0]
        if total > 0:
            cur.execute("""
                SELECT
                    count(kb_stable_comment) AS kb_stable,
                    count(nk_stable_comment) AS nk_stable,
                    count(kb_discourse_evaluation) AS kb_discourse,
                    count(kb_training_brief) AS kb_training_brief,
                    count(nk_training_brief) AS nk_training_brief,
                    count(kb_training_analysis) AS kb_training_analysis,
                    count(nk_stable_evaluation) AS nk_stable_eval,
                    count(nk_training_evaluation) AS nk_training_eval
                FROM race_entries_extra
            """)
            r = cur.fetchone()
            cols = [
                ("kb_stable_comment", r["kb_stable"]),
                ("nk_stable_comment", r["nk_stable"]),
                ("kb_discourse_evaluation", r["kb_discourse"]),
                ("kb_training_brief", r["kb_training_brief"]),
                ("nk_training_brief", r["nk_training_brief"]),
                ("kb_training_analysis", r["kb_training_analysis"]),
                ("nk_stable_evaluation", r["nk_stable_eval"]),
                ("nk_training_evaluation", r["nk_training_eval"]),
            ]
            for col_name, cnt in cols:
                pct = cnt / total * 100
                print(f"  {col_name:<30} {cnt:>10,} / {total:>10,}  ({pct:5.1f}%)")
        else:
            print("  データなし")
    else:
        print("  race_entries_extra テーブルが存在しない")

    # --- 7. マテリアライズドビューの行数 ---
    print("\n■ マテリアライズドビューの行数")
    print("-" * 80)
    cur.execute("""
        SELECT c.relname
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind = 'm'
        ORDER BY c.relname
    """)
    mv_names = [r[0] for r in cur.fetchall()]
    for mv in mv_names:
        cur.execute(f"SELECT count(*) FROM {mv}")
        cnt = cur.fetchone()[0]
        print(f"  {mv:<40} {cnt:>12,} 件")

    # --- 8. 年度別レース数・出走数 ---
    print("\n■ 年度別レース数・出走数")
    print("-" * 80)
    cur.execute("""
        SELECT
            extract(year FROM r.race_date)::int AS year,
            count(DISTINCT r.race_id) AS race_count,
            count(e.horse_cd) AS entry_count
        FROM races r
        JOIN race_entries e ON e.race_id = r.race_id
        WHERE e.data_division = '7'
        GROUP BY extract(year FROM r.race_date)::int
        ORDER BY year
    """)
    print(f"  {'年度':>6}  {'レース数':>10}  {'出走数':>10}  {'平均頭数':>8}")
    for r in cur.fetchall():
        avg = r["entry_count"] / r["race_count"] if r["race_count"] > 0 else 0
        print(f"  {r['year']:>6}  {r['race_count']:>10,}  {r['entry_count']:>10,}  {avg:>8.1f}")

    cur.close()
    conn.close()
    print("\n" + "=" * 80)
    print("チェック完了")
    print("=" * 80)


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
        "1": "成績(中間)",
        "2": "成績",
        "3": "前日",
        "4": "出馬表",
        "5": "JRA確定前",
        "6": "地方確定前",
        "7": "JRA確定",
        "8": "地方確定",
        "9": "削除",
        "A": "出走取消等",
    }
    return labels.get(div, f"不明({div})")


if __name__ == "__main__":
    main()
