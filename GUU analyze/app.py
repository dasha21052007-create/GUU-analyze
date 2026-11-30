import streamlit as st
import pandas as pd
import os

st.set_page_config(
    page_title="Анализ цен",
    layout="wide"
)

st.title("Анализ цен на маркетплейсах")

# Загружаем данные
df = pd.read_csv("data/clean_products.csv")

# Основные показатели
col1, col2, col3 = st.columns(3)

col1.metric(
    "Количество товаров",
    len(df)
)

col2.metric(
    "Средняя цена",
    f'{df["price"].mean():.0f} ₽'
)

col3.metric(
    "Товаров со скидкой",
    f'{(df["discount"] > 0).mean() * 100:.1f}%'
)

# Фильтр категорий
st.subheader("Список товаров")

categories = ["Все"] + sorted(
    df["category"].dropna().unique().tolist()
)

selected = st.selectbox(
    "Выберите категорию",
    categories
)

if selected != "Все":
    filtered = df[df["category"] == selected]
else:
    filtered = df

st.dataframe(
    filtered,
    use_container_width=True
)

# График средней цены
st.subheader("Средняя цена по категориям")

prices = df.groupby("category")["price"].mean()

st.bar_chart(prices)

# Топ брендов
st.subheader("Популярные бренды")

brands = df["brand"].value_counts().head(5)

st.bar_chart(brands)

st.success("Анализ данных завершён!")
st.divider()

st.title("Сравнение цен на маркетплейсах")

comparison_file = "reports/price_comparison.csv"

if os.path.exists(comparison_file):
    comparison = pd.read_csv(comparison_file)

    st.subheader("Результат сравнения")

    row = comparison.iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Самая низкая цена",
        f'{row["cheapest_price"]:.2f} ₽'
    )

    col2.metric(
        "Самая высокая цена",
        f'{row["most_expensive_price"]:.2f} ₽'
    )

    col3.metric(
        "Разница",
        f'{row["price_difference"]:.2f} ₽'
    )

    st.write(
        "Самый выгодный маркетплейс:",
        row["cheapest_marketplace"]
    )

    st.dataframe(comparison, use_container_width=True)

else:
    st.info(
        "Сначала выполните сравнение командой python compare.py"
    )
```