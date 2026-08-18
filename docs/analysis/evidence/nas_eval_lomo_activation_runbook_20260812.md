# NAS eval_lomo 本番反映 — 実行手順（2026-08-12）

## 要点

- **この文書の目的**: 本番 NAS で予測補正レイヤを `eval_lomo_platt` にする手順を固定する。
- **読者が取る判断**: ✅ **2026-08-12 反映完了** · ✅ **2026-08-16 1 開催観察完了** — ロールバックしない。
- **いま関係あること**: 開発ホスト・NAS とも `eval_lomo_platt`。買いが少ない主因は予測差ゲート。

合議: Q-CAL-LIVE-2b 可決 — [activation](./stage1_live_calibration_eval_lomo_prod_activation_20260730.md)  
正本: [`operations-guide.md`](../../guide/operations-guide.md) §5.1.3.2

---

## 0. 開発ホストからの制約（2026-08-12）

| 項目             | 状態                                                             |
| ---------------- | ---------------------------------------------------------------- |
| NAS アドレス     | `192.168.1.10`（`synology.local` / `DS1823xs`）                  |
| SSH 22/2222 等   | **Connection refused**（WSL・Windows 双方）                      |
| DSM Web          | 5000/5001 **OPEN**                                               |
| 本手順の実行場所 | **NAS 上のシェル**（`deploy@DS1823xs:/volume1/docker/vanguard`） |

---

## 1. NAS 上で実行するコマンド（コピペ用）

```bash
cd /volume1/docker/vanguard

# 1) 成果物確認（無い場合は開発ホストから models を同期してから続行）
test -f artifacts/models/stage1_calibrator_eval_lomo_platt.joblib && echo HAS_JOBLIB=yes

# 2) .env の校正レイヤだけ更新（他キーは触らない）
if grep -q '^VANGUARD_STAGE1_CALIBRATION_LAYER=' .env; then
  sed -i 's/^VANGUARD_STAGE1_CALIBRATION_LAYER=.*/VANGUARD_STAGE1_CALIBRATION_LAYER=eval_lomo_platt/' .env
else
  printf '\nVANGUARD_STAGE1_CALIBRATION_LAYER=eval_lomo_platt\n' >> .env
fi
grep -E '^VANGUARD_STAGE1_CALIBRATION_LAYER=' .env

# 3) API 再起動（キャッシュ破棄）
docker compose restart api
docker compose ps api

# 4) 検証（コンテナ内）
docker compose exec -T api uv run python scripts/verify_cal_live_1_shadow_dual.py
```

**期待**: 検証ログに `calibration_layer=eval_lomo_platt` · 全体 PASS。

---

## 2. 完了後の観察（Done）

1. 校正ラベルが eval_lomo であること
2. 空買い目由来の偽 EV が見えないこと
3. 買える割合が A4-3（約 26%）と大枠で矛盾しないこと
4. 問題時は当日中にロールバックできること

ロールバック: `.env` を `wf_default` または `shadow_dual` に戻し `docker compose restart api`。

**2026-08-16 開催で記録済** — [観察](./eval_lomo_prod_one_meet_observation_20260816.md)。1・2・4 は PASS。3 は BET 1/36（2.8%）で未達だが、主因は差ゲート（既知）のためロールバックしない。

---

## 3. 実施記録（2026-08-12 · NAS 手元）

| 項目                         | 結果                                                                                |
| ---------------------------- | ----------------------------------------------------------------------------------- |
| `HAS_JOBLIB`                 | yes                                                                                 |
| `.env`                       | `VANGUARD_STAGE1_CALIBRATION_LAYER=eval_lomo_platt`                                 |
| `docker compose restart api` | ✔ Started                                                                           |
| 検証                         | `overall_ok=true` · `calibration_layer=eval_lomo_platt`                             |
| 警告                         | 補助 ranker の特徴列不一致 → ブレンド無効化（本線 isotonic + eval_lomo はロード済） |

## 4. 更新履歴

| 日付       | 内容                                         |
| ---------- | -------------------------------------------- |
| 2026-08-12 | 初版 — SSH 不可のため NAS 手元実行手順を固定 |
| 2026-08-12 | NAS 実行完了 · 検証 PASS                     |
| 2026-08-18 | 1 開催観察完了（開催 2026-08-16）            |
