# P17 モード UX 改訂 — PRO 既定・PLAY 例外（2026-05-26）

Status: **仕様追補**（`webui-guide.md` §9.2.1 / §9.9.2 へ転記済み）

## 背景

Stage 2 初版では `/v2` に **PRO / PLAY 並列のモード選択** を置き、ナビに **本格 / 遊び** を常時並べていた。内部用語（`vessel`・`session:` ID・Stage 番号等）がユーザー画面に露出し、一般ユーザーにとって認知負荷が高かった。

Plan §5.17.3 では PRO/PLAY は **「たまに切り替えるもの」** とされ、PLAY 導線は **プロフィール／設定の浅い階層（補助）** が許容される。ヘッダー常時トグルは **不可** である。

## 決定事項

| #   | 決定                                                                                                                 |
| --- | -------------------------------------------------------------------------------------------------------------------- |
| 1   | **PRO（本格運用）を既定**とする。アプリ起動時は本格ホーム（`/pro`）へ直行する                                        |
| 2   | **PLAY（遊びモード）は例外起動**とする。本格画面からの二次導線（予算入力＋確認）でのみ開始                           |
| 3   | **並列モード選択ハブを廃止**する（Stage 2 並走 `/v2` の二択カードは過渡実装。仕様上は非推奨）                        |
| 4   | **ナビに PLAY を常時並べない**。PLAY セッション中のみ PLAY 用サブナビを表示                                          |
| 5   | PLAY 終了後は **本格ホームへ戻る**（一般ユーザー向けに「モード選択」中間画面は置かない）                             |
| 6   | PRO 開始は **暗黙宣言**可（初回 `/pro` アクセスで `declareProSession` 相当）。PLAY は **明示**（予算入力＋確認必須） |
| 7   | ユーザー向け表記は **本格運用 / 遊びモード** を正とし、内部キー・セッション ID は非表示                              |

## 不変（器分離）

- `session_mode=pro|play`・ストレージ分離・統計非混入・PLAY 購入確定分離は **変更しない**
- セッション中の vessel 切替は **原則禁止**（AlertDialog 確認は維持）
- PLAY 再予測・`play_race_stance`（通常/勝負）等の follow-up 仕様は **変更しない**

## 実装 follow-up（本 evidence 時点）

| 項目                               | 状態                                                        |
| ---------------------------------- | ----------------------------------------------------------- |
| 仕様転記（`webui-guide.md` §9 等） | 2026-05-26 追補済                                           |
| `/v2` → `/v2/pro` リダイレクト     | 実装済（`v2/page.tsx` + `v2-route-guards.ts`）              |
| ナビから PLAY 常時タブ削除         | 実装済（`v2-nav.tsx`）                                      |
| PLAY 開始を本格ホーム二次導線へ    | 実装済（`PlayModeStartDialog` — 本格ホーム・設定）          |
| ユーザー向け文言（§9.9）           | 一部適用済。本格ダッシュボードの週次表示などは follow-up 残 |

## 正本同期

- [`webui-guide.md`](../../spec/webui-guide.md) §9.1・§9.2.1・§9.9.2
- [`doctrine-integration-plan.md`](../../history/plans/doctrine-integration/doctrine-integration-plan.md) §5.17.3 追補
- [`doctrine-integration-checklist.md`](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §5.14 follow-up 行
