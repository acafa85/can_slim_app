"""LEAN data bridge — converts normalized DataFrames to/from LEAN CSV format."""

from pathlib import Path

import pandas as pd

LEAN_MIN_ROWS: int = 30
LEAN_DATE_FORMAT: str = "%Y%m%d %H:%M"
LEAN_COLUMNS: list[str] = ["Date", "Open", "High", "Low", "Close", "Volume"]


class InsufficientDataError(Exception):
    """Raised when a DataFrame has fewer than the minimum required rows for LEAN."""

    def __init__(self, ticker: str, rows: int) -> None:
        self.ticker = ticker
        self.rows = rows
        super().__init__(
            f"Insufficient data for ticker '{ticker}': got {rows} rows, need at least 30"
        )


class LeanDataBridge:
    """Converts normalized DataFrames to/from LEAN CSV format."""

    def convert_to_lean_csv(
        self, df: pd.DataFrame, ticker: str, base_dir: Path
    ) -> Path:
        """Convierte DataFrame a CSV LEAN en <base_dir>/equity/usa/daily/<ticker>.csv.

        Valida mínimo 30 filas. Formato: Date,Open,High,Low,Close,Volume con fecha yyyyMMdd HH:mm.

        Args:
            df: DataFrame normalizado con columnas date, open, high, low, close, volume.
            ticker: Símbolo del activo (se convierte a minúsculas para el nombre de archivo).
            base_dir: Directorio base donde se creará la estructura de directorios LEAN.

        Returns:
            Path al archivo CSV generado.

        Raises:
            InsufficientDataError: Si el DataFrame tiene menos de 30 filas.
        """
        row_count: int = len(df)
        if row_count < LEAN_MIN_ROWS:
            raise InsufficientDataError(ticker, row_count)

        lean_df: pd.DataFrame = pd.DataFrame()
        lean_df["Date"] = pd.to_datetime(df["date"]).dt.strftime(LEAN_DATE_FORMAT)
        lean_df["Open"] = df["open"].values
        lean_df["High"] = df["high"].values
        lean_df["Low"] = df["low"].values
        lean_df["Close"] = df["close"].values
        lean_df["Volume"] = df["volume"].values

        output_dir: Path = base_dir / "equity" / "usa" / "daily"
        output_dir.mkdir(parents=True, exist_ok=True)

        csv_path: Path = output_dir / f"{ticker.lower()}.csv"
        lean_df.to_csv(csv_path, index=False)

        return csv_path

    def parse_lean_csv(self, csv_path: Path) -> pd.DataFrame:
        """Parsea CSV LEAN de vuelta a DataFrame para validación round-trip.

        Args:
            csv_path: Path al archivo CSV en formato LEAN.

        Returns:
            DataFrame con columnas date, open, high, low, close, volume.
        """
        lean_df: pd.DataFrame = pd.read_csv(csv_path)

        result: pd.DataFrame = pd.DataFrame()
        result["date"] = pd.to_datetime(lean_df["Date"], format=LEAN_DATE_FORMAT)
        result["open"] = lean_df["Open"].astype(float)
        result["high"] = lean_df["High"].astype(float)
        result["low"] = lean_df["Low"].astype(float)
        result["close"] = lean_df["Close"].astype(float)
        result["volume"] = lean_df["Volume"]

        return result
