"""Сравнение цены одного товара на Wildberries, Ozon и Яндекс Маркете.

Порядок работы:
  1. python compare.py            — собрать данные и сравнить цены
  2. Если Ozon / Яндекс Маркет не отдали данные (они блокируют ботов),
     откройте data/marketplace_prices.csv, впишите name и price вручную
     и поставьте yes в same_model для строк с одной и той же моделью.
  3. python compare.py --no-fetch — только сравнить, не обращаясь к сайтам.
Ручные правки в CSV не затираются при повторном сборе.
"""
import json
import re
import sys
import time

import pandas as pd
import requests
from bs4 import BeautifulSoup

from common import COMPARISON_CSV, MARKETPLACE_CSV, ensure_dirs, read_csv_safe


PRODUCTS = [
   
    {
        "marketplace": "Ozon",
        "url": "https://ozon.ru/t/hWGc5sr",
    },
    {
        "marketplace": "Yandex Market",
        "url": "https://market.yandex.ru/cc/BgA8pp",
    },
]

COLUMNS = [
    "marketplace", "url", "name", "brand", "price", "final_url", "same_model",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9",
}


def parse_price(value):
    """Превращает '2 500 ₽', '2500,50' или 2500 в число (иначе None)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).replace("\xa0", "").replace(" ", "")
    match = re.search(r"\d+(?:[.,]\d+)?", text)
    return float(match.group().replace(",", ".")) if match else None


def is_filled(value):
    return value is not None and not pd.isna(value) and str(value).strip() != ""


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


def first_dict(value):
    if isinstance(value, list):
        value = value[0] if value else {}
    return value if isinstance(value, dict) else {}


def get_product_html(url):
    """Получает название и цену из открытой HTML-страницы."""
    response = requests.get(
        url, headers=HEADERS, timeout=20, allow_redirects=True
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    name = None
    brand = None
    price = None

    # Ищем данные в JSON-LD
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue

        product = find_product(data)

        if product:
            name = product.get("name")

            brand_data = product.get("brand")
            if isinstance(brand_data, dict):
                brand = brand_data.get("name")
            elif isinstance(brand_data, str):
                brand = brand_data

            offers = first_dict(product.get("offers"))
            price = offers.get("price") or offers.get("lowPrice")

            if price is None:
                price = first_dict(
                    offers.get("priceSpecification")
                ).get("price")

            break

    # Если название не найдено, проверяем метатеги
    if not name:
        tag = soup.find("meta", attrs={"property": "og:title"})
        if tag:
            name = tag.get("content")

    # Если цена не найдена, проверяем несколько вариантов метатегов
    if price is None:
        price_attributes = [
            {"property": "product:price:amount"},
            {"itemprop": "price"},
            {"name": "price"},
        ]

        for attributes in price_attributes:
            tag = soup.find("meta", attrs=attributes)

            if tag and tag.get("content"):
                price = tag.get("content")
                break

    return {
        "name": name,
        "brand": brand,
        "price": parse_price(price),
        "final_url": response.url,
    }


def get_product(item):
    """Получает данные о товаре из открытой HTML-страницы."""
    return get_product_html(item["url"])


def load_existing():
    """Ранее сохранённые строки (с ручными правками), по маркетплейсам."""
    df = read_csv_safe(MARKETPLACE_CSV)
    if df is None or "marketplace" not in df.columns:
        return {}
    return {
        str(row["marketplace"]): row.to_dict()
        for _, row in df.iterrows()
    }


def collect_data():
    """Собирает данные по всем ссылкам, не затирая ручные правки."""
    ensure_dirs()
    existing = load_existing()
    rows = []

    for index, item in enumerate(PRODUCTS):
        if index:
            time.sleep(1)
        print("\nОбрабатываем:", item["marketplace"])

        row = {col: "" for col in COLUMNS}
        row["same_model"] = "no"
        row.update({
            k: v for k, v in existing.get(item["marketplace"], {}).items()
            if k in COLUMNS and is_filled(v)
        })
        row["marketplace"] = item["marketplace"]
        row["url"] = item["url"]

        try:
            data = get_product(item)
            # Новые значения перезаписывают старые, пустые — нет
            row.update({k: v for k, v in data.items() if is_filled(v)})
            print("Название:", row["name"] or "—")
            print("Цена:", row["price"] if is_filled(row["price"]) else "—")
        except Exception as error:  # сайт мог вернуть что угодно
            print(f"Не удалось получить данные: {error}")

        if not is_filled(row["name"]) or not is_filled(row["price"]):
            print("Не все данные получены — впишите их вручную в CSV.")

        rows.append(row)

    pd.DataFrame(rows, columns=COLUMNS).to_csv(
        MARKETPLACE_CSV, index=False, encoding="utf-8-sig"
    )
    print("\nДанные сохранены в", MARKETPLACE_CSV)


def compare_prices():
    """Сравнивает цены у площадок, где модель подтверждена (yes) и есть цена."""
    df = read_csv_safe(MARKETPLACE_CSV)
    if df is None:
        print("Нет данных. Сначала выполните: python compare.py")
        return

    for column in COLUMNS:
        if column not in df.columns:
            df[column] = ""

    df["price"] = df["price"].map(parse_price)
    same = df["same_model"].astype(str).str.strip().str.lower().eq("yes")
    ready = df[same & df["price"].notna()]

    skipped = df[~df.index.isin(ready.index)]
    for _, row in skipped.iterrows():
        reason = (
            "нет цены" if pd.isna(row["price"])
            else "same_model не равно yes"
        )
        print(f"Пропущено: {row['marketplace']} ({reason})")

    if len(ready) < 2:
        print(
            "\nСравнение пока не выполнено: нужно минимум две площадки "
            "с ценой и same_model = yes."
            f"\nПроверьте и дополните {MARKETPLACE_CSV}"
        )
        return

    cheapest = ready.loc[ready["price"].idxmin()]
    priciest = ready.loc[ready["price"].idxmax()]
    difference = round(priciest["price"] - cheapest["price"], 2)

    first_name = ready["name"].dropna().astype(str)
    result = pd.DataFrame([{
        "product": first_name.iloc[0] if len(first_name) else "",
        "cheapest_marketplace": cheapest["marketplace"],
        "cheapest_price": cheapest["price"],
        "most_expensive_marketplace": priciest["marketplace"],
        "most_expensive_price": priciest["price"],
        "price_difference": difference,
    }])

    ensure_dirs()
    result.to_csv(COMPARISON_CSV, index=False, encoding="utf-8-sig")

    print("\nСРАВНЕНИЕ ЦЕН")
    print(ready[["marketplace", "name", "price"]].to_string(index=False))
    print("\nДешевле всего:", cheapest["marketplace"])
    print("Цена:", cheapest["price"], "руб.")
    print("Разница между минимальной и максимальной ценой:",
          difference, "руб.")
    print("\nРезультат сохранён в", COMPARISON_CSV)


if __name__ == "__main__":
    if "--no-fetch" not in sys.argv:
        collect_data()
    compare_prices()
