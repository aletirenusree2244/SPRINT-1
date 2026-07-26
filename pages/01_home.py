import streamlit as st
import pandas as pd

companies = pd.read_excel("data/companies.xlsx")

st.write("Sector File Columns")
st.write(companies.columns)
import streamlit as st
import pandas as pd

# Available years
years = [2019, 2020, 2021, 2022, 2023, 2024]

selected_year = st.selectbox(
    "Select Year",
    years
)

df = pd.read_csv("data/processed/final_dataset.csv")

years = sorted(df["year"].unique())

selected_year = st.selectbox(
    "Select Year",
    years
)

data = df[df["year"] == selected_year]
col1,col2,col3 = st.columns(3)
col4,col5,col6 = st.columns(3)

col1.metric("Average ROE", round(data["roe"].mean(),2))
col2.metric("Median P/E", round(data["pe"].median(),2))
col3.metric("Median D/E", round(data["de"].median(),2))

col4.metric("Companies", data["company_id"].nunique())
col5.metric("Median Revenue CAGR", round(data["revenue_cagr_5yr"].median(),2))
col6.metric("Debt Free", (data["de"]==0).sum())
sector = data.groupby("sector").size().reset_index(name="Companies")

fig = px.pie(
    sector,
    values="Companies",
    names="sector",
    hole=.5
)

st.plotly_chart(fig,use_container_width=True)
import pandas as pd

sectors = pd.read_excel("data/sectors.xlsx")

print(sectors.columns.tolist())
import pandas as pd

sectors = pd.read_excel("data/sectors.xlsx")

st.write("Sector File Columns")
st.write(sectors.columns.tolist())

st.write("Sector File Preview")
st.dataframe(sectors.head())