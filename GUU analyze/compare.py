import requests
import pandas as pd
import json
import os
import re
from bs4 import BeautifulSoup

# Три ссылки на один предполагаемый товар
PRODUCTS = [
    {
        "marketplace": "Wildberries",
        "url": "https://www.wildberries.ru/catalog/209673222/detail.aspx?size=335769028"
    },
    {
        "marketplace": "Ozon",
        "url": "https://ozon.ru/t/hWGc5sr"
    },
    {
        "marketplace": "Yandex Market",
        "url": "https://market.yandex.ru/cc/BgA8pp"
    }
]

CSV_FILE = "data/marketplace_prices.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
}

def find_product(data):
    """Ищет данные товара в JSON-LD."""

    if isinstance(data, list):
        for item in data:
            result = find_product(item)
            if result:
                return result

    if isinstance(data, dict):
        product_type = data.get("@type", "")

        if isinstance(product_type, list):
            is_product = "Product" in product_type
        else:
            is_product = product_type == "Product"

        if is_product:
            return data

        for value in data.values():
            result = find_product(value)
            if result:
                return result

    return None

def get_product(url):
    """Пытается получить название и цену со страницы."""

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=20,
        allow_redirects=True
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    name = None
    brand = None
    price = None

    # Ищем структурированные данные Product
    for script in soup.find_all(
        "script",
        type="application/ld+json"
    ):
        try:
            data = json.loads(script.string or script.get_text())
            product = find_product(data)

            if product:
                name = product.get("name")

                brand_data = product.get("brand")
                if isinstance(brand_data, dict):
                    brand = brand_data.get("name")
                elif isinstance(brand_data, str):
                    brand = brand_data

                offers = product.get("offers", {})

                if isinstance(offers, list):
                    offers = offers[0] if offers else {}

                if isinstance(offers, dict):
                    price = offers.get("price")

                    if price is None:
                        price_spec = offers.get("priceSpecification", {})
                        if isinstance(price_spec, list):
                            price_spec = price_spec[0] if price_spec else {}
                        if isinstance(price_spec, dict):
                            price = price_spec.get("price")

                break

        except (json.JSONDecodeError, TypeError):
            continue

    # Если JSON-LD не найден, пробуем метатеги
    if not name:
        tag = soup.find("meta", property="og:title")
        if tag:
            name = tag.get("content")

    if not price:
        tag = soup.find(
            "meta",
            attrs={"property": "product:price:amount"}
        )
        if tag:
            price = tag.get("content")

    # Преобразуем цену в число
    if price is not None:
        match = re.search(r"\d+(?:[.,]\d+)?", str(price))
        price = float(match.group().replace(",", ".")) if match else None

    return {
        "name": name,
        "brand": brand,
        "price": price,
        "final_url": response.url
    }

def collect_data():
    """Собирает информацию по всем трём ссылкам."""

    os.makedirs("data", exist_ok=True)

    rows = []

    for item in PRODUCTS:
        print("\nОбрабатываем:", item["marketplace"])

        row = {
            "marketplace": item["marketplace"],
            "url": item["url"],
            "name": "",
            "brand": "",
            "price": None,
            "final_url": "",
            "same_model": "no"
        }

        try:
            data = get_product(item["url"])
            row.update(data)

            print("Название:", row["name"])
            print("Цена:", row["price"])

            if not row["name"] or row["price"] is None:
                print("Не все данные получены. Проверьте CSV.")

        except requests.RequestException as error:
            print("Не удалось получить страницу:", error)

        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")

    print("\nДанные сохранены в", CSV_FILE)

def compare_prices():
    """Сравнивает цены только после подтверждения одинаковой модели."""

    df = pd.read_csv(CSV_FILE)

    df["price"] = pd.to_numeric(df["price"], errors="coerce")

    if not df["same_model"].astype(str).str.lower().eq("yes").all():
        print(
            "\nСравнение пока не выполнено."
            "\nПроверьте названия и характеристики товаров в CSV."
            "\nЕсли это одна и та же модель, поставьте yes "
            "в столбце same_model во всех трёх строках."
        )
        return

    if df["price"].isna().any():
        print(
            "\nНе у всех площадок получена цена."
            "\nЗаполните пропуски в столбце price в CSV."
        )
        return

    cheapest = df.loc[df["price"].idxmin()]
    most_expensive = df.loc[df["price"].idxmax()]

    difference = most_expensive["price"] - cheapest["price"]

    result = pd.DataFrame([{
        "product": df.iloc[0]["name"],
        "cheapest_marketplace": cheapest["marketplace"],
        "cheapest_price": cheapest["price"],
        "most_expensive_marketplace": most_expensive["marketplace"],
        "most_expensive_price": most_expensive["price"],
        "price_difference": difference
    }])

    os.makedirs("reports", exist_ok=True)

    result.to_csv(
        "reports/price_comparison.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nСРАВНЕНИЕ ЦЕН")
    print(df[["marketplace", "name", "price"]].to_string(index=False))
    print("\nДешевле всего:", cheapest["marketplace"])
    print("Цена:", cheapest["price"], "руб.")
    print("Разница между минимальной и максимальной ценой:",
          difference, "руб.")

    print("\nРезультат сохранён в reports/price_comparison.csv")
    
    if __name__ == "__main__":
    collect_data()
    compare_prices()
    CSV_FILE = "data/marketplace_prices.csv
    def collect_data():
    os.makedirs("data", exist_ok=True)
    df.to_csv(
    CSV_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("Файл сохранён!")
print("Путь:", os.path.abspath(CSV_FILE))
print("Количество строк:", len(df))
print("Количество столбцов:", len(df.columns))
print(df.to_string(index=False))
```
