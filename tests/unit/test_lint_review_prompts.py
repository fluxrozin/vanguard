"""lint_review_prompts のユニットテスト."""

from scripts.lint_review_prompts import lint_prompt_file


def test_lint_prompt_file_no_unresolved_references() -> None:
    errors = lint_prompt_file()
    assert errors == [], f"未解決参照: {errors}"
