"""vanguard パッケージ共通の例外定義."""


class VanguardError(Exception):
    """vanguard パッケージの基底例外."""

    def __init__(self, message: str = "") -> None:
        self.message = message
        super().__init__(self.message)


# DB 関連
class DatabaseError(VanguardError):
    """データベース操作に関するエラー."""


class DbConnectionError(DatabaseError):
    """DB 接続に失敗した場合のエラー."""


class QueryError(DatabaseError):
    """クエリ実行に失敗した場合のエラー."""


# データ処理関連
class DataError(VanguardError):
    """データの取得・変換に関するエラー."""


class ParseError(DataError):
    """データのパースに失敗した場合のエラー."""
