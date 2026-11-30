import requests
import pandas as pd
import os

# Ссылка на товар Wildberries
PRODUCT_URL = "https://www.wildberries.ru/catalog/209673222/detail.aspx?size=335769028"

# Артикул товара и выбранный размер
PRODUCT_ID = 209673222
SIZE_ID = 335769028

# API Wildberries
API_URL = "https://card.wb.ru/cards/v4/detail"

params = {
    "appType": 1,
    "curr": "rub",
    "dest": -1257786,
    "spp": 30,
    "nm": PRODUCT_ID
}

headers = {
    "User-Agent": "Mozilla/5.0"
}

# Получаем информацию о товаре
response = requests.get(
    API_URL,
    params=params,
    headers=headers,
    timeout=20
)

response.raise_for_status()
data = response.json()

# Извлекаем карточку товара
products = data.get("products", [])

if not products:
    products = data.get("data", {}).get("products", [])

if not products:
    raise ValueError(
        "Wildberries не вернул данные о товаре. "
        "Возможно, товар недоступен или API изменился."
    )

product = products[0]

# Выбираем нужный размер, если он присутствует
sizes = product.get("sizes", [])

selected_size = next(
    (
        size for size in sizes
        if str(size.get("optionId")) == str(SIZE_ID)
    ),
    sizes[0] if sizes else {}
)

# Получаем информацию о ценах
size_price = selected_size.get("price", {})

old_price = (
    size_price.get("basic")
    or product.get("priceU")
)

current_price = (
    size_price.get("product")
    or product.get("salePriceU")
    or product.get("priceU")
)

# Переводим копейки в рубли
def to_rubles(value):
    if value is None:
        return None
    return round(float(value) / 100, 2)

old_price = to_rubles(old_price)
current_price = to_rubles(current_price)

# Формируем информацию о товаре
result = {
    "name": product.get("name", "Не указано"),
    "brand": product.get("brand", "Не указан"),
    "category": (
        product.get("subjectName")
        or product.get("subject")
        or "Не указана"
    ),
    "price": current_price,
    "old_price": old_price,
    "rating": (
        product.get("rating")
        or product.get("reviewRating")
    ),
    "wb_article": PRODUCT_ID,
    "url": PRODUCT_URL
}

# Создаём таблицу
df = pd.DataFrame([result])

# Создаём папку для данных
os.makedirs("data", exist_ok=True)

# Сохраняем исходные данные
df.to_csv(
    "data/products.csv",
    index=False,
    encoding="utf-8-sig"
)

# Подготавливаем данные для анализа
df["price"] = pd.to_numeric(df["price"], errors="coerce")
df["old_price"] = pd.to_numeric(
    df["old_price"], errors="coerce"
)
df["rating"] = pd.to_numeric(
    df["rating"], errors="coerce"
)

df = df.dropna(subset=["name", "category", "price"])
df = df[df["price"] > 0]

# Рассчитываем скидку
df["discount"] = (
    (df["old_price"] - df["price"])
    / df["old_price"] * 100
).where(df["old_price"] > df["price"], 0)

# Сохраняем обработанные данные
df.to_csv(
    "data/clean_products.csv",
    index=False,
    encoding="utf-8-sig"
)

print("Парсинг завершён!")
print("Название:", result["name"])
print("Бренд:", result["brand"])
print("Цена:", result["price"], "руб.")
print("Старая цена:", result["old_price"], "руб.")
print("Рейтинг:", result["rating"])
print("Собрано товаров:", len(df))