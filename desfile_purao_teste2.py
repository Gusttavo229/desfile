from pathlib import Path
import pandas as pd
import streamlit as st

# CONFIGURAÇÃO DA PÁGINA
st.set_page_config(
    page_title="Purão Interior | Apuração Oficial",
    page_icon="🏆",
    layout="wide",
)

# CAMINHO DO ARQUIVO DE VOTOS GERADO PELO purao_desfile.py
BASE_DIR = Path(__file__).resolve().parent
ARQUIVO_VOTOS = BASE_DIR / "dados_evento" / "votos_purao_interior.csv"

JURADOS_OFICIAIS = [
    "Jurado(a) 01 — Nome Completo",
    "Jurado(a) 02 — Nome Completo",
    "Jurado(a) 03 — Nome Completo",
    "Jurado(a) 04 — Nome Completo",
    "Jurado(a) 05 — Nome Completo",
]

MODELOS_OFICIAIS = [
    "Simara — Lagoa do Feijão",
    "Stefane Hellen — Purão Trairi",
    "Meciane — Passa Lição",
    "Patricia Garcêz — Várzea do Mundaú",
    "Maiza — Zeaires",
    "Laryssa — Cajazeiras Trairi",
    "Gabriele — Marregas",
    "Larissa Santo — Santana Córrego Fundo",
]

ETAPAS_DESFILE = [
    "Traje de banho",
    "Traje típico ou temático",
    "Traje de gala",
]


def carregar_votos() -> pd.DataFrame:
    if ARQUIVO_VOTOS.exists():
        df = pd.read_csv(ARQUIVO_VOTOS, encoding="utf-8-sig")
        if not df.empty:
            return df.reset_index(drop=True)
    return pd.DataFrame()


# CABEÇALHO E BOTÃO DE ATUALIZAÇÃO
col_titulo, col_atualizar = st.columns([4, 1])
with col_titulo:
    st.title("🏆 Apuração Oficial — Desfile Purão Interior")
    st.caption("Painel Exclusivo da Comissão Organizadora")
with col_atualizar:
    st.write("")
    if st.button("🔄 Atualizar Dados", use_container_width=True):
        st.rerun()

st.divider()

df_votos = carregar_votos()

if df_votos.empty:
    st.info("Nenhum voto registrado até o momento no arquivo `votos_purao_interior.csv`.")
else:
    # 1. FILTRO POR ETAPA
    filtro_etapa = st.radio(
        "Visualizar Ranking de:",
        options=["Todas as Etapas (Geral)"] + ETAPAS_DESFILE,
        horizontal=True,
    )

    df_filtrado = (
        df_votos
        if filtro_etapa == "Todas as Etapas (Geral)"
        else df_votos[df_votos["etapa"] == filtro_etapa]
    )

    if df_filtrado.empty:
        st.warning(f"Ainda não há votos registrados na etapa **{filtro_etapa}**.")
    else:
        ranking = (
            df_filtrado.groupby("modelo", as_index=False)
            .agg(
                avaliacoes=("nota_media", "count"),
                media_criatividade=("criatividade_identidade", "mean"),
                media_caimento=("caimento_acabamento", "mean"),
                media_passarela=("passarela_harmonia", "mean"),
                nota_final=("nota_media", "mean"),
            )
            .sort_values(by=["nota_final", "avaliacoes"], ascending=False)
            .reset_index(drop=True)
        )
        ranking.index = ranking.index + 1

        # PÓDIO TOP 3
        st.subheader(f"🥇 Pódio — {filtro_etapa}")
        cols_podio = st.columns(min(3, len(ranking)))
        medalhas = ["🥇 1º Lugar", "🥈 2º Lugar", "🥉 3º Lugar"]

        for idx, col in enumerate(cols_podio):
            linha = ranking.iloc[idx]
            nome_curto = linha["modelo"].split("—")[0].strip()
            with col:
                st.metric(
                    label=f"{medalhas[idx]} ({int(linha['avaliacoes'])} avaliação(ões))",
                    value=f"{linha['nota_final']:.2f} / 10",
                    delta=nome_curto,
                )

        st.divider()

        # GRÁFICO E TABELA GERAL
        col_graf, col_tab = st.columns([1, 1.3], gap="large")
        with col_graf:
            st.subheader("📊 Comparativo de Notas")
            st.bar_chart(ranking.set_index("modelo")["nota_final"])

        with col_tab:
            st.subheader("📋 Classificação Geral")
            st.dataframe(
                ranking.style.format({
                    "media_criatividade": "{:.2f}",
                    "media_caimento": "{:.2f}",
                    "media_passarela": "{:.2f}",
                    "nota_final": "{:.2f}",
                }),
                use_container_width=True,
            )

    st.divider()

    # 2. AUDITORIA POR ETAPA
    st.subheader("🕵️ Auditoria de Votos por Jurado")
    etapa_auditoria = st.selectbox(
        "Selecione a etapa para conferir pendências:",
        options=ETAPAS_DESFILE,
    )

    matriz_auditoria = pd.DataFrame(index=MODELOS_OFICIAIS, columns=JURADOS_OFICIAIS)
    for mod in MODELOS_OFICIAIS:
        for jur in JURADOS_OFICIAIS:
            voto_encontrado = df_votos[
                (df_votos["modelo"] == mod)
                & (df_votos["nome_jurado"] == jur)
                & (df_votos["etapa"] == etapa_auditoria)
            ]
            if not voto_encontrado.empty:
                nota_reg = float(voto_encontrado.iloc[0]["nota_media"])
                matriz_auditoria.loc[mod, jur] = f"✅ ({nota_reg:.2f})"
            else:
                matriz_auditoria.loc[mod, jur] = "⏳ Pendente"

    st.dataframe(matriz_auditoria, use_container_width=True)

    st.divider()

    # 3. LOG COMPLETO E EXCLUSÃO PONTUAL
    st.subheader("📄 Log Completo de Notas")
    df_log = df_votos.rename(columns={
        "data_hora": "Data / Hora",
        "nome_jurado": "Jurado Técnico",
        "categoria_votacao": "Categoria",
        "etapa": "Etapa",
        "modelo": "Modelo",
        "criatividade_identidade": "Criatividade",
        "caimento_acabamento": "Caimento",
        "passarela_harmonia": "Passarela",
        "nota_media": "Média Final",
        "comentario": "Observações",
    })
    st.dataframe(df_log, use_container_width=True, hide_index=True)

    with st.expander("✏️ Excluir um voto específico do log"):
        opcoes_exclusao = {
            i: (
                f"#{i + 1} | {row['data_hora']} — "
                f"{row['nome_jurado']} ➔ {row['modelo']} [{row['etapa']}] "
                f"(Média: {float(row['nota_media']):.2f})"
            )
            for i, row in df_votos.iterrows()
        }

        idx_escolhido = st.selectbox(
            "Selecione o voto que deseja remover:",
            options=list(opcoes_exclusao.keys()),
            format_func=lambda i: opcoes_exclusao.get(i, ""),
            key=f"select_excluir_{len(df_votos)}",
        )

        if idx_escolhido is not None and idx_escolhido in df_votos.index:
            if st.button("🗑️ Excluir voto selecionado", key=f"btn_excluir_{len(df_votos)}"):
                df_sem_voto = df_votos.drop(index=idx_escolhido).reset_index(drop=True)
                df_sem_voto.to_csv(ARQUIVO_VOTOS, index=False, encoding="utf-8-sig")
                st.success("Voto removido!")
                st.rerun()

    st.divider()

    # 4. EXPORTAÇÃO E LIMPEZA TOTAL
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        st.download_button(
            label="📥 Baixar Planilha Oficial (.CSV)",
            data=df_votos.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
            file_name="apuracao_purao_interior.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with col_btn2:
        confirmar_limpeza = st.checkbox("Confirmar limpeza de todas as notas")
        if st.button(
            "🗑️ Limpar Notas",
            type="primary",
            disabled=not confirmar_limpeza,
            use_container_width=True,
        ):
            if ARQUIVO_VOTOS.exists():
                ARQUIVO_VOTOS.unlink()
            st.rerun()
