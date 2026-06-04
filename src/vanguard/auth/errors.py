"""認証トークン例外."""


class AuthTokenError(ValueError):
    """HMAC トークンの検証エラー."""
