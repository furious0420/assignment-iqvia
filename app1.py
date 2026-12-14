from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from wordcloud import WordCloud

st.set_page_config(page_title="CSV Visualizer", page_icon="📊")
st.title("CSV Data Visualizer")


uploaded_file = st.file_uploader("Upload a CSV file", type="csv")
use_sample = st.toggle("No file? Try it with sample data")

st.markdown(
    """
A simple web application that lets you upload a CSV file and visualize the data.
"""
)

if uploaded_file is not None:
    source = uploaded_file
elif use_sample:
    source = Path(__file__).parent / "sample.csv"
else:
    st.stop()

df = pd.read_csv(source)

numeric_cols = df.select_dtypes(include="number").columns.tolist()
categorical_cols = []
text_cols = []

for col in df.select_dtypes(exclude="number").columns:
    if df[col].nunique() <= 20:
        categorical_cols.append(col)
    else:
        text_cols.append(col)

st.header("Data")
st.write(f"{df.shape[0]} rows, {df.shape[1]} columns")
st.dataframe(df)

if numeric_cols:
    st.header("Numerical columns")
    col = st.selectbox("Column", numeric_cols, key="num")

    values = df[col].dropna()
    stats = {
        "Count": len(values),
        "Mean": values.mean(),
        "Median": values.median(),
        "Min": values.min(),
        "Max": values.max(),
        "Std": values.std(),
    }

    def short_number(value):
        if pd.isna(value):
            return "-"
        for limit, letter in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
            if abs(value) >= limit:
                return f"{value / limit:.3g}{letter}"
        return f"{value:.3g}"

    for card, (label, value) in zip(st.columns(len(stats)), stats.items()):
        card.metric(label, short_number(value))

    if df[col].nunique() <= 20:
        counts = df[col].value_counts().sort_index().reset_index()
        counts.columns = [col, "count"]
        fig = px.bar(counts, x=col, y="count", template="plotly_white")
        fig.update_xaxes(type="category")
    else:
        fig = px.histogram(df, x=col, nbins=30, template="plotly_white")
    fig.update_layout(bargap=0.1)
    st.plotly_chart(fig)

if categorical_cols:
    st.header("Categorical columns")
    col = st.selectbox("Column", categorical_cols, key="cat")
    counts = df[col].value_counts().reset_index()
    counts.columns = [col, "count"]
    st.plotly_chart(px.bar(counts, x=col, y="count", template="plotly_white"))

if numeric_cols and categorical_cols:
    st.header("Compare by group")
    left, right = st.columns(2)
    num = left.selectbox("Number", numeric_cols, key="cmp_num")
    group = right.selectbox("Group by", categorical_cols, key="cmp_group")
    fig = px.box(df, x=group, y=num, color=group, template="plotly_white")
    fig.update_traces(boxmean=True)
    fig.update_layout(showlegend=False, hovermode=False)
    for name, mean in df.groupby(group)[num].mean().items():
        fig.add_annotation(x=name, y=mean, text=f"Mean: {short_number(mean)}",
                           showarrow=False, yshift=12)
    st.plotly_chart(fig)

if text_cols:
    st.header("Text columns")
    col = st.selectbox("Column", text_cols, key="text")
    all_text = " ".join(df[col].dropna().astype(str))
    if all_text.strip():
        cloud = WordCloud(width=800, height=400, background_color="white").generate(all_text)
        st.image(cloud.to_array())
    else:
        st.info("This column has no text to show.")
