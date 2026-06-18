# Vanguard 思想体系（Doctrine 原稿）

## 要点

- **この文書の目的**: 競馬予測・資金運用の思想を HTML 原稿として保管する
- **読者が取る判断**: 製品の契約は [`docs/spec/`](../spec/) と [`docs/overview/`](../overview/) を読む。ここは **原稿・比喩・設計史** である
- **いま関係あること**: 入門向け要約は overview が正本。実装と一致した部分だけがそちらに反映されている

---

## 1. 6 巻の構成

| 巻      | ファイル                                                                             | テーマ                         |
| ------- | ------------------------------------------------------------------------------------ | ------------------------------ |
| Vol.I   | [`vanguard_doctrine_vol1_perception.html`](vanguard_doctrine_vol1_perception.html)   | 認識                           |
| Vol.II  | [`vanguard_doctrine_vol2_metric.html`](vanguard_doctrine_vol2_metric.html)           | 計量                           |
| Vol.III | [`vanguard_doctrine_vol3_means.html`](vanguard_doctrine_vol3_means.html)             | 手段（券種・戦術プリセット等） |
| Vol.IV  | [`vanguard_doctrine_vol4_discipline.html`](vanguard_doctrine_vol4_discipline.html)   | 規律                           |
| Vol.V   | [`vanguard_doctrine_vol5_integration.html`](vanguard_doctrine_vol5_integration.html) | 統合                           |
| Vol.VI  | [`vanguard_doctrine_vol6_treasury.html`](vanguard_doctrine_vol6_treasury.html)       | 資金（補巻）                   |

---

## 2. 他レイヤとの関係

| レイヤ                                                                               | 役割                                                                                                 |
| ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| **本ディレクトリ**                                                                   | 思想の **全文原稿**（HTML）。比喩・説話はここに残す                                                  |
| [`docs/overview/`](../overview/)                                                     | 原稿のうち **実装と一致した部分** の入門要約                                                         |
| [`docs/spec/`](../spec/)                                                             | 採用済みの **契約・設計**                                                                            |
| [`docs/history/plans/doctrine-integration/`](../history/plans/doctrine-integration/) | 思想をシステムへ載せる **統合計画**（保管）                                                          |
| [`docs/plan/active/`](../plan/active/) · [`analysis/plans/`](../analysis/plans/)     | **進行中**の開発計画（四半期アーカイブは [`history/plans/quarterly/`](../history/plans/quarterly/)） |

改訂前スナップショットは `_archive/<yyyymmdd>/` に置く（統合 runbook § 素材集改訂手順）。

---

## 3. 関連正本

- ドキュメントハブ: [`docs/README.md`](../README.md)
- 思想統合計画: [`doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md)
- 用語翻訳: [`glossary.md`](../spec/glossary.md) §11.4 相当

---

## 4. 移行（2026-06-09）

2026-06-09 に `work/materials/` から本ディレクトリへ移した。
