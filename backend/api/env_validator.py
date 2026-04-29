import os
import logging

logger = logging.getLogger(__name__)

REQUIRED_VARS = ["TIINGO_API"]
OPTIONAL_VARS = ["ALPHA_VANTAGE_API_KEY", "FINNHUB_API_KEY", "SEC_API_KEY", "FMP_API_KEY"]


def validate_env() -> dict[str, bool]:
    """
    Verifica la presencia de las variables de entorno requeridas y opcionales.
    Retorna un dict {VAR_NAME: True/False} — True si presente y no vacía.
    Loguea WARNING por cada variable requerida ausente; INFO para opcionales.
    No lanza excepciones; permite arranque degradado del servidor.
    """
    result: dict[str, bool] = {}
    for var in REQUIRED_VARS:
        value = os.environ.get(var, "")
        present = bool(value and value.strip())
        result[var] = present
        if not present:
            logger.warning("WARNING: %s is not set. Some features will be degraded.", var)
    for var in OPTIONAL_VARS:
        value = os.environ.get(var, "")
        present = bool(value and value.strip())
        result[var] = present
        if not present:
            logger.info("INFO: Optional %s is not set.", var)
        else:
            logger.info("INFO: Optional %s is set.", var)
    return result
