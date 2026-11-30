import pandas as pd
import os

# Загружаем обработанные данные
df = pd.read_csv("data/clean_products.csv")

# Средняя цена по категориям
category_prices = (
    df.groupby("category")["price"]
    .mean()
    .round(2)
    .reset_index()
)

category_prices.columns = [
    "category", "average_price"
]

# Доля товаров со скидкой
discount_share = (
    (df["discount"] > 0).mean() * 100
)

# Топ-5 брендов
top_brands = (
    df["brand"]
    .value_counts()
    .head(5)
    .reset_index()
)

top_brands.columns = ["brand", "products_count"]

# Сохранение результатов
os.makedirs("reports", exist_ok=True)

category_prices.to_csv(
    "reports/category_prices.csv",
    index=False,
    encoding="utf-8-sig"
)

top_brands.to_csv(
    "reports/brand_top.csv",
    index=False,
    encoding="utf-8-sig"
)

print("Средняя цена по категориям:")
print(category_prices)

print("\nДоля товаров со скидкой:")
print(round(discount_share, 2), "%")

print("\nТоп-5 брендов:")
print(top_brands)
```