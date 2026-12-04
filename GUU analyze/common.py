"""Общие пути и безопасное чтение CSV для всех скриптов проекта."""
from pathlib import Path

import pandas as pd

# Все пути считаем от папки проекта, а не от текущей папки терминала,
# поэтому скрипты работают при запуске из любого места.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"

PRODUCTS_CSV = DATA_DIR / "products.csv"
CLEAN_CSV = DATA_DIR / "clean_products.csv"
MARKETPLACE_CSV = DATA_DIR / "marketplace_prices.csv"
COMPARISON_CSV = REPORTS_DIR / "price_comparison.csv"


def read_csv_safe(path):
    """Читает CSV. Если файла нет или он пустой, возвращает None."""
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return None
    try:
        df = pd.read_csv(path, encoding="utf-8-sig")
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
        return None
    return df if not df.empty else None


def ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
