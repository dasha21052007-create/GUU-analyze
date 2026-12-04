import pandas as pd
import streamlit as st

from common import CLEAN_CSV, COMPARISON_CSV, read_csv_safe

st.set_page_config(page_title="Анализ цен", layout="wide")


def show_table(df):
    """Таблица на всю ширину (работает в старых и новых версиях Streamlit)."""
    try:
        st.dataframe(df, width="stretch")
    except TypeError:
        st.dataframe(df, use_container_width=True)


st.title("Анализ цен на маркетплейсах")

df = read_csv_safe(CLEAN_CSV)

if df is None:
    st.info(
        "Данных для анализа пока нет. Сначала выполните в терминале: "
        "python scrape.py"
    )
else:
    for column in ("price", "old_price", "discount"):
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    if "discount" not in df.columns:
        df["discount"] = 0
    df["discount"] = df["discount"].fillna(0)
    for column in ("category", "brand"):
        if column not in df.columns:
            df[column] = "Не указано"

    col1, col2, col3 = st.columns(3)
    col1.metric("Количество товаров", len(df))
    col2.metric("Средняя цена", f'{df["price"].mean():.0f} ₽')
    col3.metric(
        "Товаров со скидкой", f'{(df["discount"] > 0).mean() * 100:.1f}%'
    )

    st.subheader("Список товаров")
    categories = ["Все"] + sorted(df["category"].dropna().astype(str).unique())
    selected = st.selectbox("Выберите категорию", categories)
    filtered = df if selected == "Все" else df[df["category"] == selected]
    show_table(filtered)

    st.subheader("Средняя цена по категориям")
    st.bar_chart(df.groupby("category")["price"].mean())

    st.subheader("Популярные бренды")
    st.bar_chart(df["brand"].value_counts().head(5))

st.divider()
st.header("Сравнение цен на маркетплейсах")

comparison = read_csv_safe(COMPARISON_CSV)

if comparison is None:
    st.info(
        "Сравнения пока нет. Выполните: python compare.py "
        "(при необходимости заполните data/marketplace_prices.csv вручную)"
    )
else:
    row = comparison.iloc[0]
    col1, col2, col3 = st.columns(3)
    col1.metric("Самая низкая цена", f'{row["cheapest_price"]:.2f} ₽')
    col2.metric("Самая высокая цена", f'{row["most_expensive_price"]:.2f} ₽')
    col3.metric("Разница", f'{row["price_difference"]:.2f} ₽')
    st.write("Самый выгодный маркетплейс:", row["cheapest_marketplace"])
    show_table(comparison)
