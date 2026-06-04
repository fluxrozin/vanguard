# 移行済み — レビュープロンプト

> **本書の内容は [`llm-comprehensive-review-prompts.md`](llm-comprehensive-review-prompts.md) に統合された（2026-06-04）。** 以降の更新は統合先のみで行うこと。

## 読み替え表

| 旧節（本書）                 | 統合先                                                                                               |
| ---------------------------- | ---------------------------------------------------------------------------------------------------- |
| §0 セッション開始            | [`llm-comprehensive-review-prompts.md` §9.2](llm-comprehensive-review-prompts.md)                    |
| §1 全体コードレビュー        | §3.7 優先ファイル + [**§4.11**](llm-comprehensive-review-prompts.md)                                 |
| §2 勝馬予測アルゴリズム      | [**§3.6.2**](llm-comprehensive-review-prompts.md) + [**§4.5**](llm-comprehensive-review-prompts.md)  |
| §3 馬券購入戦略              | [**§3.6.3**](llm-comprehensive-review-prompts.md) + [**§4.6**](llm-comprehensive-review-prompts.md)  |
| §4 データリーク              | [**§3.6.4**](llm-comprehensive-review-prompts.md) + [**§4.10**](llm-comprehensive-review-prompts.md) |
| §5 API・セキュリティ         | §3.7 + [**§4.12**](llm-comprehensive-review-prompts.md)                                              |
| 推奨実施順序                 | [**§9.4**](llm-comprehensive-review-prompts.md)                                                      |
| 不変条件クイックリファレンス | [**§3.3**](llm-comprehensive-review-prompts.md)                                                      |

## クイック起動（外部 LLM）

1. `uv run task review:package` で zip 生成
2. [`external-review-package-guide.md`](../guide/external-review-package-guide.md) §8 チェックリスト
3. [`llm-comprehensive-review-prompts.md` §9.2](llm-comprehensive-review-prompts.md) セッション開始 → §4 または §9.4 の起動文
