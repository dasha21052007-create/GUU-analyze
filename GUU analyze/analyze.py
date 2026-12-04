"""Анализ очищенных данных: цены по категориям, скидки, топ брендов."""
import sys

import pandas as pd

from common import CLEAN_CSV, REPORTS_DIR, ensure_dirs, read_csv_safe

REQUIRED = ["category", "price", "brand"]


def main():
    df = read_csv_safe(CLEAN_CSV)
    if df is None:
        print(
            f"Нет данных для анализа: {CLEAN_CSV.name} отсутствует или пуст.\n"
            "Сначала выполните: python scrape.py"
        )
        return 1

    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        print("В файле нет нужных столбцов:", ", ".join(missing))
        return 1

    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = df.dropna(subset=["price"])
    if "discount" not in df.columns:
        df["discount"] = 0
    df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0)

    category_prices = (
        df.groupby("category")["price"].mean().round(2).reset_index()
    )
    category_prices.columns = ["category", "average_price"]

    discount_share = (df["discount"] > 0).mean() * 100

    top_brands = df["brand"].value_counts().head(5).reset_index()
    top_brands.columns = ["brand", "products_count"]

    ensure_dirs()
    category_prices.to_csv(
        REPORTS_DIR / "category_prices.csv", index=False, encoding="utf-8-sig"
    )
    top_brands.to_csv(
        REPORTS_DIR / "brand_top.csv", index=False, encoding="utf-8-sig"
    )

    print("Средняя цена по категориям:")
    print(category_prices.to_string(index=False))
    print("\nДоля товаров со скидкой:")
    print(round(discount_share, 2), "%")
    print("\nТоп-5 брендов:")
    print(top_brands.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
