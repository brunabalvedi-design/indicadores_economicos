
import streamlit as st
import requests
import pandas as pd

from io import StringIO, BytesIO
from functools import reduce


# =====================================================
# Configuração da página
# =====================================================

st.set_page_config(
    page_title="Indicadores Macroeconômicos",
    page_icon="🗂️",
    layout="wide"
)

st.title("🗂️ Indicadores econômicos | Banco Central do Brasil")

st.markdown(
    "Consulta automática de indicadores econômicos do Banco Central."
)

# Parâmetros

serie_info = {
    1178: 'Selic',
    432: 'Meta Selic Copom',
    13522: 'IPCA_12M',
    189: 'IGPM',
    12: 'CDI',
    24363: 'IBC_BR',
    24364: 'IBC_BR_Ajuste_Sazonal',
    29603: 'IBC_BR_Industria',
    29604: 'IBC_BR_Industria_Ajuste_Sazonal',
    21859: 'Producao_Industrial',
    1455: 'Varejo',
    1: 'PTAX_USD_BRL'
}

col1, col2 = st.columns(2)

with col1:
    data_inicio = st.text_input(
        "Data Inicial (dd/mm/aaaa)",
        value="01/01/2026"
    )

with col2:
    data_fim = st.text_input(
        "Data Final (dd/mm/aaaa)",
        value="01/07/2026"
    )


# Função principal

@st.cache_data
def carregar_dados(data_inicio, data_fim):

    lista_dfs = []

    for serie_codigo, serie_nome in serie_info.items():

        url = (
            f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie_codigo}/dados"
            f"?formato=csv"
            f"&dataInicial={data_inicio}"
            f"&dataFinal={data_fim}"
        )

        response = requests.get(
            url,
            timeout=30
        )

        if response.status_code != 200:
            continue

        try:

            df = pd.read_csv(
                StringIO(response.text),
                sep=";",
                decimal=","
            )

            if df.empty:
                continue

            df["data"] = pd.to_datetime(
                df["data"],
                dayfirst=True,
                errors="coerce"
            )

            df.columns = ["Data", serie_nome]

            df["AnoMes"] = (
                df["Data"]
                .dt
                .to_period("M")
            )

            # Primeiro valor disponível do mês
            df = (
                df
                .sort_values("Data")
                .groupby("AnoMes")
                .first()
                .reset_index()
            )

            df = df[["Data", serie_nome]]

            lista_dfs.append(df)

        except Exception:
            pass

    if len(lista_dfs) == 0:
        return pd.DataFrame()

    df_final = reduce(
        lambda left, right: pd.merge(
            left,
            right,
            on="Data",
            how="outer"
        ),
        lista_dfs
    )

    df_final = (
        df_final
        .sort_values("Data")
        .reset_index(drop=True)
    )

    colunas = df_final.columns.drop("Data")

    df_final[colunas] = (
        df_final[colunas]
        .ffill()
    )

    return df_final


# =====================================================
# Botão de atualização
# =====================================================

if st.button("🔄 Atualizar Dados"):

    with st.spinner("Consultando Banco Central..."):

        df_final = carregar_dados(
            data_inicio,
            data_fim
        )

    if df_final.empty:

        st.error(
            "Nenhum dado encontrado para o período informado."
        )

    else:

        st.success("Dados carregados com sucesso.")

        df_exibicao = df_final.copy()

        df_exibicao["Data"] = (
            df_exibicao["Data"]
            .dt
            .strftime("%Y-%m")
        )

        st.subheader("Tabela de Indicadores")

        st.dataframe(
            df_exibicao,
            use_container_width=True
        )

        # Excel para download
        
        excel_buffer = BytesIO()

        with pd.ExcelWriter(
            excel_buffer,
            engine="openpyxl"
        ) as writer:

            df_exibicao.to_excel(
                writer,
                sheet_name="Indicadores",
                index=False
            )

            worksheet = writer.sheets["Indicadores"]

            for column in worksheet.columns:

                max_length = max(
                    len(str(cell.value))
                    if cell.value is not None
                    else 0
                    for cell in column
                )

                worksheet.column_dimensions[
                    column[0].column_letter
                ].width = max_length + 2

        st.download_button(
            label="💾 Baixar Excel",
            data=excel_buffer.getvalue(),
            file_name="indicadores_macro_bacen.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
