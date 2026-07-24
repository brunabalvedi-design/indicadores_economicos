import streamlit as st
import requests
import pandas as pd

from io import StringIO, BytesIO
from functools import reduce

st.set_page_config(
    page_title="Indicadores Macroeconômicos",
    page_icon="🗂️",
    layout="wide"
)

st.title("🗂️ Indicadores econômicos | API Banco Central do Brasil")

serie_info = {
    433: 'IPCA',
    13522: 'IPCA_12M',
    189: 'IGPM',
    1178: 'Selic',
    12: 'CDI',
    1: 'PTAX_USD_BRL',
    24363: 'IBC_BR',
    21859: 'Producao_Industrial',
    1455: 'Varejo'
}


@st.cache_data
def carregar_dados():

    data_inicio = "01/01/2024"
    data_fim = "30/06/2026"

    lista_dfs = []

    for serie_codigo, serie_nome in serie_info.items():

        url = (
            f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie_codigo}/dados"
            f"?formato=csv&dataInicial={data_inicio}&dataFinal={data_fim}"
        )

        response = requests.get(url)

        if response.status_code == 200:

            df = pd.read_csv(
                StringIO(response.text),
                sep=';',
                decimal=','
            )

            if len(df) == 0:
                continue

            df['data'] = pd.to_datetime(
                df['data'],
                dayfirst=True,
                errors='coerce'
            )

            df.columns = ['Data', serie_nome]

            df['AnoMes'] = df['Data'].dt.to_period('M')

            df = (
                df.sort_values('Data')
                .groupby('AnoMes')
                .first()
                .reset_index()
            )

            df = df[['Data', serie_nome]]

            lista_dfs.append(df)

    df_final = reduce(
        lambda left, right: pd.merge(
            left,
            right,
            on='Data',
            how='outer'
        ),
        lista_dfs
    )

    df_final = (
        df_final
        .sort_values('Data')
        .reset_index(drop=True)
    )

    colunas = df_final.columns.drop('Data')
    df_final[colunas] = df_final[colunas].ffill()

    return df_final


if st.button("🔄 Atualizar Dados"):

    with st.spinner("Consultando Banco Central..."):

        df_final = carregar_dados()

    st.success("Dados carregados com sucesso!")

    tabela = df_final.copy()
    tabela['Data'] = tabela['Data'].dt.strftime('%Y-%m')

    st.dataframe(
        tabela,
        use_container_width=True
    )

    excel_buffer = BytesIO()

    with pd.ExcelWriter(
        excel_buffer,
        engine='openpyxl'
    ) as writer:

        tabela.to_excel(
            writer,
            sheet_name='Indicadores',
            index=False
        )

    st.download_button(
        label="📥 Baixar Excel",
        data=excel_buffer.getvalue(),
        file_name="indicadores_macro_bacen.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
