"""Сбор данных о товарах Wildberries через публичный API карточки товара."""
import re
import sys
import time

import pandas as pd
import requests

from common import CLEAN_CSV, PRODUCTS_CSV, ensure_dirs

# Товары для сбора. Можно добавить сколько угодно ссылок.
PRODUCT_URLS = [
    "https://www.wildberries.ru/catalog/209673222/detail.aspx?size=335769028",
]

# Разные версии API: если одна перестанет работать, пробуем следующую.
API_URLS = [
    "https://card.wb.ru/cards/v4/detail",
    "https://card.wb.ru/cards/v2/detail",
    "https://card.wb.ru/cards/detail",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ru-RU,ru;q=0.9",
    "Origin": "https://www.wildberries.ru",
    "Referer": "https://www.wildberries.ru/",
}

RETRIES = 3
TIMEOUT = 20


class ScrapeError(Exception):
    """Не удалось получить данные о товаре."""


def parse_url(url):
    """Достаёт артикул и (если есть) id размера из ссылки Wildberries."""
    match = re.search(r"/catalog/(\d+)", url)
    if not match:
        raise ScrapeError(f"В ссылке не найден артикул: {url}")
    size = re.search(r"[?&]size=(\d+)", url)
    return int(match.group(1)), (int(size.group(1)) if size else None)


def to_rubles(value):
    """Wildberries отдаёт цены в копейках."""
    try:
        if value is None:
            return None
        return round(float(value) / 100, 2)
    except (TypeError, ValueError):
        return None


def request_json(api_url, params):
    """GET-запрос с повторами при временных ошибках."""
    last_error = None
    for attempt in range(1, RETRIES + 1):
        try:
            response = requests.get(
                api_url, params=params, headers=HEADERS, timeout=TIMEOUT
            )
            if response.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"HTTP {response.status_code}")
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError) as error:
            last_error = error
            if attempt < RETRIES:
                time.sleep(2 * attempt)
    raise ScrapeError(f"{api_url}: {last_error}")


def extract_products(data):
    """Достаёт список товаров из ответа любой версии API."""
    if not isinstance(data, dict):
        return []
    products = data.get("products")
    if not products and isinstance(data.get("data"), dict):
        products = data["data"].get("products")
    return products if isinstance(products, list) else []


def fetch_product(article, size_id=None):
    """Возвращает словарь с данными товара или поднимает ScrapeError."""
    params = {
        "appType": 1,
        "curr": "rub",
        "dest": -1257786,
        "spp": 30,
        "nm": article,
    }

    errors = []
    product = None
    for api_url in API_URLS:
        try:
            products = extract_products(request_json(api_url, params))
        except ScrapeError as error:
            errors.append(str(error))
            continue
        if products:
            product = products[0]
            break
        errors.append(f"{api_url}: пустой ответ")

    if product is None:
        raise ScrapeError(
            "Wildberries не вернул данные о товаре. Возможно, товар "
            "недоступен, сайт блокирует запросы или API изменился.\n  "
            + "\n  ".join(errors)
        )

    sizes = [s for s in (product.get("sizes") or []) if isinstance(s, dict)]
    selected = next(
        (
            s for s in sizes
            if size_id is not None
            and str(s.get("optionId")) == str(size_id)
        ),
        None,
    )
    if selected is None:
        # Выбираем первый размер, у которого есть цена
        selected = next(
            (s for s in sizes if isinstance(s.get("price"), dict)),
            sizes[0] if sizes else {},
        )

    size_price = selected.get("price")
    if not isinstance(size_price, dict):
        size_price = {}

    old_price = to_rubles(size_price.get("basic") or product.get("priceU"))
    price = to_rubles(
        size_price.get("product")
        or product.get("salePriceU")
        or product.get("priceU")
    )

    return {
        "name": product.get("name") or "Не указано",
        "brand": product.get("brand") or "Не указан",
        "category": (
            product.get("subjectName")
            or product.get("subject")
            or product.get("entity")
            or "Не указана"
        ),
        "price": price,
        "old_price": old_price,
        "rating": (
            product.get("rating")
            or product.get("reviewRating")
            or product.get("nmReviewRating")
        ),
        "wb_article": article,
    }


def clean(df):
    """Подготовка данных для анализа."""
    for column in ("price", "old_price", "rating"):
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df = df.dropna(subset=["name", "category", "price"])
    df = df[df["price"] > 0].copy()

    df["discount"] = (
        (df["old_price"] - df["price"]) / df["old_price"] * 100
    ).where(df["old_price"] > df["price"], 0).round(2)
    return df


def main():
    rows = []
    for url in PRODUCT_URLS:
        try:
            article, size_id = parse_url(url)
            row = fetch_product(article, size_id)
            row["url"] = url
            rows.append(row)
            print(f"OK: {row['name']} — {row['price']} руб.")
        except ScrapeError as error:
            print(f"Ошибка для {url}:\n  {error}")

    if not rows:
        print(
            "\nНи один товар не получен. Существующие файлы данных "
            "не изменены."
        )
        return 1

    ensure_dirs()
    raw = pd.DataFrame(rows)
    raw.to_csv(PRODUCTS_CSV, index=False, encoding="utf-8-sig")

    df = clean(raw.copy())
    if df.empty:
        print("После очистки не осталось товаров с корректной ценой.")
        return 1
    df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")

    print("\nПарсинг завершён!")
    print("Собрано товаров:", len(df))
    return 0


if __name__ == "__main__":
    sys.exit(main())
