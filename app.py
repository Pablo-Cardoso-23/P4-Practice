"""Aplicacao Streamlit local para pratica em Dados (P4 Practice)."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

from utils.runner_python import (
    PythonExecutionError,
    executar_codigo_python,
    validar_resposta_python,
)
from utils.runner_sql import (
    DEFAULT_DB_PATH,
    TRILHAS_ORDEM,
    SQLExecutionError,
    carregar_desafios,
    executar_query_sql,
    normalizar_tabelas_referencia,
    obter_estatisticas_gerais,
    obter_previa_tabela,
    obter_progresso_desafio,
    obter_schema_tabela,
    obter_todo_progresso,
    registrar_tentativa,
    salvar_ultima_resposta,
    validar_multipla_escolha,
    validar_query_usuario,
    validar_resposta_textual,
)

st.set_page_config(page_title="P4 Practice", layout="wide")

DESCRICOES_TRILHAS: dict[str, str] = {
    "SQL": "Consultas reais em SQLite com filtros, agregações, JOINs e datas.",
    "Python": "Manipulação de DataFrames com Pandas sobre os datasets locais.",
    "Excel": "Fórmulas condicionais, buscas com PROCX e contagem de critérios.",
    "Power BI": "Modelagem estrela (Star Schema) e medidas analíticas em DAX.",
    "IA": "Engenharia de prompt para dados e auditoria crítica de queries.",
    "Visao de Negocio": "Mini-cases de funil, ticket médio, margem e decisão executiva.",
}

ROTULOS_TRILHA: dict[str, str] = {
    "Visao de Negocio": "Visão de Negócio",
}

ROTULOS_DIFICULDADE: dict[str, str] = {
    "Todas": "Todas",
    "Facil": "Fácil",
    "Medio": "Médio",
    "Dificil": "Difícil",
}

ROTULOS_ESTUDO: dict[str, str] = {
    "Todos": "Todos",
    "Ja estudados": "Já estudados",
    "Ainda nao estudados": "Ainda não estudados",
}

ROTULOS_MODULO: dict[str, str] = {
    "Excel - CONT.SES e Criterios Numericos": "Excel - CONT.SES e Critérios Numéricos",
    "Excel - Funcoes Mercado de Trabalho": "Excel - Funções Mercado de Trabalho",
    "Excel - Funcoes de Texto": "Excel - Funções de Texto",
    "Excel - Tabela Dinamica": "Excel - Tabela Dinâmica",
    "Negocio - Funil e Conversao": "Negócio - Funil e Conversão",
    "Negocio - Margem e ROI Promocional": "Negócio - Margem e ROI Promocional",
    "Negocio - Ticket Medio vs Receita": "Negócio - Ticket Médio vs Receita",
    "Python - Dicionarios e Loops": "Python - Dicionários e Loops",
    "Python - Filtros e Ordenacao com Pandas": "Python - Filtros e Ordenação com Pandas",
    "Python - GroupBy e Agregacoes": "Python - GroupBy e Agregações",
    "Python - Pandas e Analise": "Python - Pandas e Análise",
    "SQL - Agregacoes e GROUP BY": "SQL - Agregações e GROUP BY",
}


def _exibir_trilha(trilha: str) -> str:
    """Retorna o nome formatado em PT-BR da trilha para exibicao na UI."""
    return ROTULOS_TRILHA.get(trilha, trilha)


def _exibir_dificuldade(dificuldade: str) -> str:
    """Retorna o nome formatado em PT-BR da dificuldade para exibicao na UI."""
    return ROTULOS_DIFICULDADE.get(dificuldade, dificuldade)


def _exibir_secao(secao: str) -> str:
    """Retorna o nome formatado em PT-BR da secao/modulo para exibicao na UI."""
    return ROTULOS_MODULO.get(secao, secao)


def _exibir_filtro_estudo(valor: str) -> str:
    """Retorna o rotulo formatado em PT-BR do filtro de estudo para exibicao na UI."""
    return ROTULOS_ESTUDO.get(valor, valor)


def _injetar_css() -> None:
    """Aplica estilizacao em tons de azul para cards, badges e hierarquia visual."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 4rem !important;
            padding-bottom: 2.5rem;
            max-width: 1320px;
        }
        .p4-back-spacer {
            margin-bottom: 0.75rem;
        }
        [data-testid="stSidebar"] {
            border-right: 1px solid #1E293B;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: linear-gradient(155deg, #111C33 0%, #0D1628 100%);
            border: 1px solid #1E3A5F !important;
            border-radius: 12px !important;
            padding: 0.35rem 0.45rem !important;
            transition: border-color 0.2s ease;
        }
        [data-testid="stVerticalBlockBorderWrapper"]:hover {
            border-color: #2563EB !important;
        }
        .p4-brand-title {
            font-size: 1.55rem;
            font-weight: 700;
            color: #F1F5F9;
            letter-spacing: -0.02em;
            margin-bottom: 0.1rem;
        }
        .p4-brand-sub {
            font-size: 0.82rem;
            color: #94A3B8;
            margin-bottom: 1rem;
        }
        .p4-sidebar-card {
            background: linear-gradient(145deg, #13203A 0%, #0F192E 100%);
            border: 1px solid #1E3A5F;
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin: 0.5rem 0 0.75rem 0;
        }
        .p4-sidebar-card-label {
            font-size: 0.74rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #93C5FD;
            margin-bottom: 0.2rem;
        }
        .p4-sidebar-card-value {
            font-size: 1.35rem;
            font-weight: 700;
            color: #F8FAFC;
        }
        .p4-sidebar-card-sub {
            font-size: 0.78rem;
            color: #94A3B8;
            margin-top: 0.15rem;
        }
        .p4-kpi-card {
            background: linear-gradient(145deg, #111C33 0%, #0D1628 100%);
            border: 1px solid #1E3A5F;
            border-radius: 12px;
            padding: 1.15rem 1.25rem;
            margin-bottom: 0.75rem;
        }
        .p4-kpi-label {
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #93C5FD;
            margin-bottom: 0.35rem;
        }
        .p4-kpi-value {
            font-size: 1.75rem;
            font-weight: 700;
            color: #F8FAFC;
            line-height: 1.15;
        }
        .p4-kpi-sub {
            font-size: 0.82rem;
            color: #94A3B8;
            margin-top: 0.35rem;
        }
        .p4-card-title {
            font-size: 1.1rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-bottom: 0.25rem;
        }
        .p4-card-desc {
            font-size: 0.88rem;
            color: #94A3B8;
            min-height: 2.6rem;
            line-height: 1.4;
            margin-bottom: 0.55rem;
        }
        .p4-card-meta {
            font-size: 0.82rem;
            color: #93C5FD;
            font-weight: 600;
            margin-bottom: 0.25rem;
        }
        .p4-challenge-id {
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #60A5FA;
            margin-bottom: 0.15rem;
        }
        .p4-challenge-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-bottom: 0.25rem;
        }
        .p4-challenge-mod {
            font-size: 0.83rem;
            color: #94A3B8;
            margin-bottom: 0.5rem;
        }
        .p4-next-card {
            background: linear-gradient(135deg, #132342 0%, #0F1C36 100%);
            border: 1px solid #2563EB;
            border-radius: 12px;
            padding: 1.2rem 1.35rem;
            margin-top: 0.5rem;
        }
        .p4-badge-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
            margin: 0.25rem 0 0.75rem 0;
        }
        .p4-badge {
            display: inline-block;
            padding: 0.2rem 0.62rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }
        .p4-badge-trilha {
            background-color: rgba(37, 99, 235, 0.22);
            color: #93C5FD;
            border: 1px solid rgba(59, 130, 246, 0.45);
        }
        .p4-badge-facil {
            background-color: rgba(6, 182, 212, 0.18);
            color: #67E8F9;
            border: 1px solid rgba(6, 182, 212, 0.4);
        }
        .p4-badge-medio {
            background-color: rgba(245, 158, 11, 0.18);
            color: #FCD34D;
            border: 1px solid rgba(245, 158, 11, 0.4);
        }
        .p4-badge-dificil {
            background-color: rgba(244, 63, 94, 0.18);
            color: #FDA4AF;
            border: 1px solid rgba(244, 63, 94, 0.4);
        }
        .p4-badge-resolvido {
            background-color: rgba(16, 185, 129, 0.18);
            color: #6EE7B7;
            border: 1px solid rgba(16, 185, 129, 0.4);
        }
        .p4-badge-pendente {
            background-color: rgba(148, 163, 184, 0.16);
            color: #CBD5E1;
            border: 1px solid rgba(148, 163, 184, 0.35);
        }
        .p4-badge-nao-estudado {
            background-color: #334155;
            color: #CBD5E1;
            border: 1px solid #475569;
        }
        .p4-enunciado-box {
            background: #111C33;
            border: 1px solid #1E3A5F;
            border-left: 4px solid #2563EB;
            border-radius: 8px;
            padding: 1.1rem 1.25rem;
            margin-bottom: 1.1rem;
            color: #E5EEF8;
            line-height: 1.6;
            white-space: pre-line;
        }
        .p4-feedback-card {
            background: #0F1A30;
            border: 1px solid #1E3A5F;
            border-radius: 10px;
            padding: 1rem 1.2rem;
            margin-top: 0.75rem;
        }
        .p4-feedback-title {
            font-size: 0.85rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #93C5FD;
            margin-bottom: 0.4rem;
        }
        .stButton > button[kind="primary"] {
            background-color: #2563EB;
            border: 1px solid #3B82F6;
            color: #FFFFFF;
            font-weight: 600;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #1D4ED8;
            border-color: #60A5FA;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _classe_dificuldade(dificuldade: str) -> str:
    """Retorna a classe CSS correspondente ao nivel de dificuldade."""
    mapa = {
        "Facil": "p4-badge-facil",
        "Medio": "p4-badge-medio",
        "Dificil": "p4-badge-dificil",
    }
    return mapa.get(dificuldade, "p4-badge-pendente")


def _renderizar_badges(
    dificuldade: str,
    trilha: str | None = None,
    status: str | None = None,
    tentativas: int | None = None,
    modulo: str | None = None,
    status_estudo: str = "estudado",
) -> None:
    """Renderiza faixa horizontal de badges de contexto do desafio."""
    partes: list[str] = []
    if trilha:
        partes.append(
            f'<span class="p4-badge p4-badge-trilha">{html.escape(_exibir_trilha(trilha))}</span>'
        )
    partes.append(
        f'<span class="p4-badge {_classe_dificuldade(dificuldade)}">{html.escape(_exibir_dificuldade(dificuldade))}</span>'
    )
    if status_estudo == "nao_estudado":
        partes.append(
            '<span class="p4-badge p4-badge-nao-estudado">Em breve / Não estudado</span>'
        )
    if modulo:
        partes.append(
            f'<span class="p4-badge p4-badge-pendente">{html.escape(_exibir_secao(modulo))}</span>'
        )
    if status:
        cls_st = "p4-badge-resolvido" if status == "Resolvido" else "p4-badge-pendente"
        partes.append(f'<span class="p4-badge {cls_st}">{html.escape(status)}</span>')
    if tentativas is not None:
        partes.append(
            f'<span class="p4-badge p4-badge-pendente">Tentativas: {tentativas}</span>'
        )

    st.markdown(
        f'<div class="p4-badge-row">{"".join(partes)}</div>',
        unsafe_allow_html=True,
    )


def _renderizar_kpi_card(titulo: str, valor: str, subtitulo: str) -> None:
    """Renderiza um card de KPI estilizado."""
    st.markdown(
        f"""
        <div class="p4-kpi-card">
            <div class="p4-kpi-label">{html.escape(titulo)}</div>
            <div class="p4-kpi-value">{html.escape(valor)}</div>
            <div class="p4-kpi-sub">{html.escape(subtitulo)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _renderizar_objeto_python(objeto: Any) -> None:
    """Exibe DataFrame, Series ou escalar de forma legivel no Streamlit."""
    if isinstance(objeto, pd.DataFrame):
        st.dataframe(objeto, width="stretch", hide_index=True)
    elif isinstance(objeto, pd.Series):
        st.dataframe(objeto.to_frame(), width="stretch")
    else:
        st.code(repr(objeto), language="python")


def _renderizar_referencias(tabelas: list[str]) -> None:
    """Exibe schema e previa de 5 linhas das tabelas do lab.db."""
    if not tabelas:
        return
    with st.expander("Schema e prévia dos dados (LIMIT 5)", expanded=False):
        for tabela in tabelas:
            st.markdown(f"**Tabela `{tabela}`**")
            try:
                schema_df = obter_schema_tabela(tabela)
                previa_df = obter_previa_tabela(tabela, limite=5)
            except SQLExecutionError as exc:
                st.error(str(exc))
                continue

            col_schema, col_previa = st.columns([1, 2])
            with col_schema:
                st.caption("Schema")
                st.dataframe(schema_df, width="stretch", hide_index=True)
            with col_previa:
                st.caption("Prévia (5 primeiras linhas)")
                st.dataframe(previa_df, width="stretch", hide_index=True)


def _ir_para_trilhas() -> None:
    """Navega para o Hub de Trilhas."""
    st.session_state["pagina"] = "trilhas"
    st.rerun()


def _obter_secao_desafio(desafio: dict[str, Any]) -> str:
    """Retorna o nome da secao do desafio (priorizando 'secao' e caindo em 'modulo')."""
    secao = desafio.get("secao") or desafio.get("modulo") or "Geral"
    return str(secao).strip()


def _agrupar_secoes_trilha(
    trilha: str,
    desafios: list[dict[str, Any]],
    progresso_geral: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Agrupa os desafios de uma trilha por secao preservando a ordem original."""
    grupos: dict[str, list[dict[str, Any]]] = {}
    for desafio in desafios:
        if desafio.get("trilha") != trilha:
            continue
        secao = _obter_secao_desafio(desafio)
        grupos.setdefault(secao, []).append(desafio)

    resultado: list[dict[str, Any]] = []
    for secao, itens in grupos.items():
        total = len(itens)
        resolvidos = sum(
            1
            for d in itens
            if progresso_geral.get(d["id"], {}).get("status") == "Resolvido"
        )
        facil = sum(1 for d in itens if d.get("dificuldade") == "Facil")
        medio = sum(1 for d in itens if d.get("dificuldade") == "Medio")
        dificil = sum(1 for d in itens if d.get("dificuldade") == "Dificil")
        todos_nao_estudados = total > 0 and all(
            d.get("status_estudo", "estudado") == "nao_estudado" for d in itens
        )
        resultado.append(
            {
                "secao": secao,
                "total": total,
                "resolvidos": resolvidos,
                "percentual": (resolvidos / total) if total > 0 else 0.0,
                "facil": facil,
                "medio": medio,
                "dificil": dificil,
                "todos_nao_estudados": todos_nao_estudados,
            }
        )
    return resultado


def _ir_para_secoes(trilha: str) -> None:
    """Navega para a tela de secoes de uma trilha."""
    st.session_state["trilha_ativa"] = trilha
    st.session_state["pagina"] = "secoes"
    st.rerun()


def _ir_para_lista_secao(trilha: str, secao: str) -> None:
    """Navega para a lista de desafios de uma secao especifica."""
    st.session_state["trilha_ativa"] = trilha
    st.session_state["secao_ativa"] = secao
    st.session_state["filtro_dificuldade_lista"] = "Todas"
    st.session_state["filtro_status_lista"] = "Todos"
    st.session_state["filtro_estudo_lista"] = "Todos"
    st.session_state["pagina"] = "lista_desafios"
    st.rerun()


def _ir_para_desafio(desafio: dict[str, Any]) -> None:
    """Navega diretamente para a tela de resolucao de um desafio."""
    st.session_state["trilha_ativa"] = desafio.get("trilha", "SQL")
    st.session_state["secao_ativa"] = _obter_secao_desafio(desafio)
    st.session_state["desafio_ativo_id"] = desafio["id"]
    st.session_state["pagina"] = "praticar"
    st.rerun()


def _renderizar_sidebar(stats: dict[str, Any]) -> None:
    """Renderiza sidebar limpa com titulo, resumo de progresso e navegacao rapida."""
    pagina_atual = st.session_state.get("pagina", "trilhas")

    with st.sidebar:
        st.markdown('<div class="p4-brand-title">P4 Practice</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="p4-brand-sub">Laboratório Local de Prática em Dados</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div class="p4-sidebar-card">
                <div class="p4-sidebar-card-label">Progresso Geral</div>
                <div class="p4-sidebar-card-value">{stats['resolvidos']} / {stats['total']}</div>
                <div class="p4-sidebar-card-sub">{stats['taxa_conclusao']:.1f}% concluído | {stats['tentativas_totais']} tentativa(s)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(stats["taxa_conclusao"] / 100.0 if stats["total"] > 0 else 0.0)

        st.divider()
        st.caption("Navegação rápida")

        em_trilhas = pagina_atual in {"trilhas", "secoes", "lista_desafios", "praticar"}
        if st.button(
            "Trilhas",
            type="primary" if em_trilhas else "secondary",
            width="stretch",
        ):
            _ir_para_trilhas()

        if st.button(
            "Visão Geral",
            type="primary" if pagina_atual == "visao_geral" else "secondary",
            width="stretch",
        ):
            st.session_state["pagina"] = "visao_geral"
            st.rerun()


def _renderizar_hub_trilhas(
    stats: dict[str, Any],
    desafios: list[dict[str, Any]],
) -> None:
    """Tela 1: Hub de Trilhas em grade de 3 colunas com cards interativos."""
    st.title("Trilhas de Prática")
    st.caption(
        "Selecione uma trilha abaixo para explorar as seções de conteúdo e praticar no laboratório local."
    )

    trilhas_info = stats["por_trilha"]
    for inicio in range(0, len(trilhas_info), 3):
        cols = st.columns(3, gap="medium")
        for idx, item in enumerate(trilhas_info[inicio : inicio + 3]):
            trilha = item["trilha"]
            trilha_ui = _exibir_trilha(trilha)
            resolvidos = item["resolvidos"]
            total = item["total"]
            percentual = item["percentual"]
            descricao = DESCRICOES_TRILHAS.get(
                trilha, "Exercícios práticos de análise de dados."
            )
            num_secoes = len(
                {
                    _obter_secao_desafio(d)
                    for d in desafios
                    if d.get("trilha") == trilha
                }
            )
            rotulo_secoes = "1 seção" if num_secoes == 1 else f"{num_secoes} seções"

            with cols[idx]:
                with st.container(border=True):
                    badge_trilha = (
                        '<div class="p4-badge-row" style="margin: 0 0 0.45rem 0;">'
                        '<span class="p4-badge p4-badge-nao-estudado">Ainda não estudado</span>'
                        "</div>"
                        if item.get("todos_nao_estudados")
                        else ""
                    )
                    st.markdown(
                        f"""
                        <div class="p4-card-title">{html.escape(trilha_ui)}</div>
                        {badge_trilha}
                        <div class="p4-card-desc">{html.escape(descricao)}</div>
                        <div class="p4-card-meta">{rotulo_secoes} | {resolvidos} / {total} resolvidos ({percentual * 100:.0f}%)</div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.progress(percentual)
                    if st.button(
                        f"Explorar {trilha_ui}",
                        key=f"btn_explorar_{trilha}",
                        type="primary",
                        width="stretch",
                    ):
                        _ir_para_secoes(trilha)


def _renderizar_visao_geral(stats: dict[str, Any]) -> None:
    """Tela auxiliar de KPIs gerais, barras por trilha e proximo desafio sugerido."""
    st.title("Visão Geral")
    st.caption(
        "Resumo consolidado do seu progresso nas seis trilhas do P4 Practice."
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        _renderizar_kpi_card(
            "Desafios Resolvidos",
            f"{stats['resolvidos']} / {stats['total']}",
            f"{stats['taxa_conclusao']:.1f}% da plataforma concluída",
        )
    with col2:
        _renderizar_kpi_card(
            "Taxa de Acerto",
            f"{stats['taxa_acerto']:.1f}%",
            f"{stats['acertos_primeira']} resolvido(s) na primeira tentativa",
        )
    with col3:
        _renderizar_kpi_card(
            "Tentativas Registradas",
            str(stats["tentativas_totais"]),
            f"{stats['pendentes']} desafio(s) ainda pendente(s)",
        )
    with col4:
        trilhas_concluidas = sum(
            1
            for t in stats["por_trilha"]
            if t["total"] > 0 and t["resolvidos"] == t["total"]
        )
        _renderizar_kpi_card(
            "Trilhas Concluídas",
            f"{trilhas_concluidas} / {len(stats['por_trilha'])}",
            "SQL, Python, Excel, Power BI, IA e Negócio",
        )

    st.subheader("Progresso por Trilha")
    cols_trilhas = st.columns(2, gap="medium")
    for idx, item in enumerate(stats["por_trilha"]):
        with cols_trilhas[idx % 2]:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="p4-card-title">{html.escape(_exibir_trilha(item['trilha']))}</div>
                    <div class="p4-card-meta">{item['resolvidos']} / {item['total']} resolvidos ({item['percentual'] * 100:.0f}%)</div>
                    """,
                    unsafe_allow_html=True,
                )
                st.progress(item["percentual"])

    st.subheader("Próximo Desafio Sugerido")
    proximo = stats.get("proximo_desafio")
    if proximo is None:
        st.success(
            "Todos os desafios cadastrados foram concluídos. "
            "Você pode revisitar qualquer trilha ou adicionar novos desafios em challenges/desafios.json."
        )
        return

    st.markdown(
        f"""
        <div class="p4-next-card">
            <div class="p4-kpi-label">Sugestão automática</div>
            <div style="font-size: 1.2rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.3rem;">
                {html.escape(proximo['id'])} - {html.escape(proximo['titulo'])}
            </div>
            <div style="color: #CBD5E1; font-size: 0.92rem;">
                Trilha: {html.escape(_exibir_trilha(proximo['trilha']))} | Módulo: {html.escape(_exibir_secao(proximo['modulo']))} | Dificuldade: {html.escape(_exibir_dificuldade(proximo['dificuldade']))}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    if st.button("Praticar agora", type="primary"):
        _ir_para_desafio(proximo)


def _renderizar_secoes_trilha(
    trilha: str,
    desafios: list[dict[str, Any]],
    progresso_geral: dict[str, dict[str, Any]],
) -> None:
    """Tela 2: Secoes / topicos da trilha selecionada em grade de cards."""
    if st.button("Voltar para Trilhas"):
        _ir_para_trilhas()
    st.markdown('<div class="p4-back-spacer"></div>', unsafe_allow_html=True)

    trilha_ui = _exibir_trilha(trilha)
    secoes = _agrupar_secoes_trilha(trilha, desafios, progresso_geral)
    total_trilha = sum(s["total"] for s in secoes)
    resolvidos_trilha = sum(s["resolvidos"] for s in secoes)

    st.title(f"Trilha: {trilha_ui}")
    descricao = DESCRICOES_TRILHAS.get(trilha, "")
    rotulo_qtd = "1 seção" if len(secoes) == 1 else f"{len(secoes)} seções"
    st.caption(
        f"{descricao} ({rotulo_qtd} | {resolvidos_trilha} / {total_trilha} resolvidos)"
    )

    if not secoes:
        st.info("Nenhuma seção cadastrada para esta trilha.")
        return

    st.write("")
    for inicio in range(0, len(secoes), 2):
        cols = st.columns(2, gap="medium")
        for idx, item in enumerate(secoes[inicio : inicio + 2]):
            nome_secao = item["secao"]
            nome_secao_ui = _exibir_secao(nome_secao)
            badge_secao = (
                '<div class="p4-badge-row" style="margin: 0 0 0.45rem 0;">'
                '<span class="p4-badge p4-badge-nao-estudado">Ainda não estudado</span>'
                "</div>"
                if item["todos_nao_estudados"]
                else ""
            )
            resumo_niveis = (
                f"Fácil: {item['facil']} | Médio: {item['medio']} | Difícil: {item['dificil']}"
            )
            with cols[idx]:
                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div class="p4-card-title">{html.escape(nome_secao_ui)}</div>
                        {badge_secao}
                        <div class="p4-challenge-mod">{html.escape(resumo_niveis)}</div>
                        <div class="p4-card-meta">{item['resolvidos']} / {item['total']} resolvidos ({item['percentual'] * 100:.0f}%)</div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.progress(item["percentual"])
                    if st.button(
                        "Abrir Seção",
                        key=f"btn_secao_{trilha}_{inicio + idx}",
                        type="primary" if item["resolvidos"] < item["total"] else "secondary",
                        width="stretch",
                    ):
                        _ir_para_lista_secao(trilha, nome_secao)


def _renderizar_lista_desafios(
    trilha: str,
    secao: str,
    desafios: list[dict[str, Any]],
    progresso_geral: dict[str, dict[str, Any]],
) -> None:
    """Tela 3: Lista de desafios da secao selecionada em grade de cards (2 colunas)."""
    trilha_ui = _exibir_trilha(trilha)
    secao_ui = _exibir_secao(secao)

    if st.button(f"Voltar para {trilha_ui}"):
        _ir_para_secoes(trilha)
    st.markdown('<div class="p4-back-spacer"></div>', unsafe_allow_html=True)

    desafios_secao = [
        d
        for d in desafios
        if d.get("trilha") == trilha and _obter_secao_desafio(d) == secao
    ]
    resolvidos_secao = sum(
        1
        for d in desafios_secao
        if progresso_geral.get(d["id"], {}).get("status") == "Resolvido"
    )

    st.title(secao_ui)
    st.caption(
        f"Trilha: {trilha_ui} | {resolvidos_secao} / {len(desafios_secao)} resolvidos nesta seção"
    )

    col_f1, col_f2, col_f3, _ = st.columns([1.2, 1.2, 1.4, 1.2])
    with col_f1:
        dificuldade_sel = st.selectbox(
            "Dificuldade",
            options=["Todas", "Facil", "Medio", "Dificil"],
            format_func=_exibir_dificuldade,
            key="filtro_dificuldade_lista",
        )
    with col_f2:
        status_sel = st.selectbox(
            "Status",
            options=["Todos", "Pendente", "Resolvido"],
            key="filtro_status_lista",
        )
    with col_f3:
        estudo_sel = st.selectbox(
            "Estudo",
            options=["Todos", "Ja estudados", "Ainda nao estudados"],
            format_func=_exibir_filtro_estudo,
            key="filtro_estudo_lista",
        )

    filtrados: list[dict[str, Any]] = []
    for desafio in desafios_secao:
        st_atual = progresso_geral.get(desafio["id"], {}).get("status", "Pendente")
        st_estudo = desafio.get("status_estudo", "estudado")
        if dificuldade_sel != "Todas" and desafio["dificuldade"] != dificuldade_sel:
            continue
        if status_sel != "Todos" and st_atual != status_sel:
            continue
        if estudo_sel == "Ja estudados" and st_estudo != "estudado":
            continue
        if estudo_sel == "Ainda nao estudados" and st_estudo != "nao_estudado":
            continue
        filtrados.append(desafio)

    st.write("")
    if not filtrados:
        st.info("Nenhum desafio encontrado para os filtros selecionados.")
        return

    for inicio in range(0, len(filtrados), 2):
        cols = st.columns(2, gap="medium")
        for idx, desafio in enumerate(filtrados[inicio : inicio + 2]):
            prog = progresso_geral.get(desafio["id"], {})
            status_item = prog.get("status", "Pendente")
            tentativas_item = int(prog.get("tentativas", 0))

            with cols[idx]:
                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div class="p4-challenge-id">{html.escape(desafio['id'])}</div>
                        <div class="p4-challenge-title">{html.escape(desafio['titulo'])}</div>
                        """,
                        unsafe_allow_html=True,
                    )
                    _renderizar_badges(
                        dificuldade=desafio["dificuldade"],
                        status=status_item,
                        tentativas=tentativas_item,
                        status_estudo=desafio.get("status_estudo", "estudado"),
                    )
                    if st.button(
                        "Praticar",
                        key=f"btn_praticar_{desafio['id']}",
                        type="primary" if status_item == "Pendente" else "secondary",
                        width="stretch",
                    ):
                        _ir_para_desafio(desafio)


def _renderizar_feedback_sql(feedback: dict[str, Any]) -> None:
    """Exibe feedback detalhado para desafios da trilha SQL."""
    tipo = feedback.get("tipo")
    if tipo == "execucao_erro":
        st.error(feedback["mensagem"])
        return
    if tipo == "execucao_ok":
        df = feedback["df"]
        st.info(f"Consulta executada com sucesso. Linhas retornadas: {len(df)}.")
        st.dataframe(df, width="stretch", hide_index=True)
        return

    if feedback["valido"]:
        st.success(feedback["mensagem"])
        if feedback.get("df_usuario") is not None:
            st.dataframe(feedback["df_usuario"], width="stretch", hide_index=True)
        return

    rotulos_erro = {
        "sintaxe": "Diagnóstico: Erro de sintaxe ou execução",
        "colunas": "Diagnóstico: Divergência de colunas",
        "linhas": "Diagnóstico: Divergência na quantidade de linhas",
        "ordem": "Diagnóstico: Ordenação incorreta (ORDER BY)",
        "valores": "Diagnóstico: Valores divergentes",
    }
    tipo_erro = feedback.get("tipo_erro", "")
    if tipo_erro in rotulos_erro:
        st.warning(rotulos_erro[tipo_erro])

    st.error(feedback["mensagem"])
    if feedback.get("erro"):
        st.code(feedback["erro"], language="text")

    col_u, col_e = st.columns(2)
    with col_u:
        st.markdown("**Resultado obtido**")
        if feedback.get("df_usuario") is not None:
            st.dataframe(feedback["df_usuario"], width="stretch", hide_index=True)
        else:
            st.warning("Nenhum resultado produzido devido ao erro na consulta.")
    with col_e:
        st.markdown("**Resultado esperado**")
        if feedback.get("df_esperado") is not None:
            st.dataframe(feedback["df_esperado"], width="stretch", hide_index=True)
        else:
            st.warning("Resultado esperado indisponível.")


def _renderizar_feedback_python(feedback: dict[str, Any]) -> None:
    """Exibe feedback detalhado para desafios da trilha Python/Pandas."""
    tipo = feedback.get("tipo")
    if feedback.get("stdout"):
        st.caption("Saída padrão (print)")
        st.code(feedback["stdout"], language="text")

    if tipo == "execucao_erro":
        st.error("Erro ao executar o código Python.")
        st.code(feedback["mensagem"], language="text")
        return

    if tipo == "execucao_ok":
        st.info("Código executado com sucesso. Objeto atribuído à variável resultado:")
        _renderizar_objeto_python(feedback["resultado"])
        return

    if feedback["valido"]:
        st.success(feedback["mensagem"])
        _renderizar_objeto_python(feedback["resultado_usuario"])
        return

    rotulos_erro = {
        "sintaxe": "Diagnóstico: Erro de sintaxe, segurança ou execução",
        "tipo": "Diagnóstico: Tipo de retorno divergente",
        "colunas": "Diagnóstico: Divergência de colunas",
        "linhas": "Diagnóstico: Divergência na quantidade de linhas",
        "ordem": "Diagnóstico: Ordenação incorreta",
        "valores": "Diagnóstico: Valores divergentes",
    }
    tipo_erro = feedback.get("tipo_erro", "")
    if tipo_erro in rotulos_erro:
        st.warning(rotulos_erro[tipo_erro])

    st.error(feedback["mensagem"])
    if feedback.get("traceback_formatado"):
        st.code(feedback["traceback_formatado"], language="text")

    col_u, col_e = st.columns(2)
    with col_u:
        st.markdown("**Resultado obtido**")
        if feedback.get("resultado_usuario") is not None:
            _renderizar_objeto_python(feedback["resultado_usuario"])
        else:
            st.warning("Nenhum objeto retornado devido ao erro de execução.")
    with col_e:
        st.markdown("**Resultado esperado**")
        if feedback.get("resultado_esperado") is not None:
            _renderizar_objeto_python(feedback["resultado_esperado"])
        else:
            st.warning("Resultado esperado indisponível.")


def _renderizar_feedback_conceitual(feedback: dict[str, Any]) -> None:
    """Exibe feedback estruturado para Excel, Power BI, IA e Visao de Negocio."""
    if feedback["valido"]:
        st.success(feedback["mensagem"])
        if feedback.get("solucao_comentada"):
            st.markdown(
                f"""
                <div class="p4-feedback-card">
                    <div class="p4-feedback-title">Parecer Técnico e Gabarito Comentado</div>
                    <div>{html.escape(feedback['solucao_comentada'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        pontos = feedback.get("pontos_analista_junior") or []
        if pontos:
            itens_html = "".join(f"<li>{html.escape(p)}</li>" for p in pontos)
            st.markdown(
                f"""
                <div class="p4-feedback-card">
                    <div class="p4-feedback-title">Pontos que um Analista Júnior Deveria Mencionar</div>
                    <ul style="margin: 0.35rem 0 0 1.2rem; color: #E2E8F0;">{itens_html}</ul>
                </div>
                """,
                unsafe_allow_html=True,
            )
        return

    st.error(feedback["mensagem"])
    if feedback.get("motivo_erro"):
        st.markdown(
            f"""
            <div class="p4-feedback-card">
                <div class="p4-feedback-title">Motivo Comum do Erro</div>
                <div>{html.escape(feedback['motivo_erro'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    if feedback.get("dica_progressiva"):
        st.warning(f"Dica progressiva: {feedback['dica_progressiva']}")


def _renderizar_solucao_comentada(desafio: dict[str, Any]) -> None:
    """Exibe o expander de solucao comentada adaptado ao tipo do desafio."""
    with st.expander("Solução comentada", expanded=False):
        tipo = desafio.get("tipo_resposta", "sql")
        if tipo == "sql":
            st.code(desafio["gabarito_sql"], language="sql")
        elif tipo == "python":
            st.code(desafio["gabarito_python"], language="python")
        elif tipo == "texto":
            aceitas = desafio.get("respostas_aceitas", [])
            if aceitas:
                st.code(aceitas[0], language="text")
        else:
            st.markdown(f"**Alternativa correta:** {desafio.get('resposta_correta', '')}")

        if desafio.get("solucao_comentada"):
            st.write(desafio["solucao_comentada"])

        pontos = desafio.get("pontos_analista_junior") or []
        if pontos:
            st.markdown("**Pontos-chave para a justificativa de negócio:**")
            for ponto in pontos:
                st.markdown(f"- {ponto}")


def _obter_proximo_desafio_secao(
    desafio_atual: dict[str, Any],
    desafios: list[dict[str, Any]],
    progresso_geral: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Retorna o proximo desafio pendente dentro da mesma secao, ou None se concluida."""
    trilha = desafio_atual.get("trilha", "SQL")
    secao = _obter_secao_desafio(desafio_atual)
    desafio_id = desafio_atual["id"]

    desafios_secao = [
        d
        for d in desafios
        if d.get("trilha") == trilha and _obter_secao_desafio(d) == secao
    ]
    if not desafios_secao:
        return None

    ids_secao = [d["id"] for d in desafios_secao]
    idx_atual = ids_secao.index(desafio_id) if desafio_id in ids_secao else -1

    candidatos_pendentes = (
        desafios_secao[idx_atual + 1 :] + desafios_secao[: max(idx_atual, 0)]
    )
    for item in candidatos_pendentes:
        if item["id"] == desafio_id:
            continue
        if progresso_geral.get(item["id"], {}).get("status", "Pendente") != "Resolvido":
            return item

    return None


def _renderizar_acoes_pos_conclusao(
    desafio: dict[str, Any],
    desafios: list[dict[str, Any]],
    progresso_geral: dict[str, dict[str, Any]],
) -> None:
    """Exibe navegacao para o proximo pendente da secao ou retorno as secoes da trilha."""
    trilha = desafio.get("trilha", "SQL")
    proximo = _obter_proximo_desafio_secao(
        desafio_atual=desafio,
        desafios=desafios,
        progresso_geral=progresso_geral,
    )

    st.write("")
    if proximo is not None:
        col_nav, _ = st.columns([2, 3])
        if col_nav.button(
            f"Próximo desafio ({proximo['id']} - {proximo['titulo']})",
            key=f"btn_proximo_{desafio['id']}",
            type="primary",
            width="stretch",
        ):
            _ir_para_desafio(proximo)
    else:
        col_nav, _ = st.columns([2, 3])
        if col_nav.button(
            f"Voltar para seções de {_exibir_trilha(trilha)}",
            key=f"btn_concluir_secao_{desafio['id']}",
            type="primary",
            width="stretch",
        ):
            _ir_para_secoes(trilha)


def _renderizar_pratica(
    desafio: dict[str, Any],
    progresso_atual: dict[str, Any],
    desafios: list[dict[str, Any]],
    progresso_geral: dict[str, dict[str, Any]],
) -> None:
    """Tela 4: Area de resolucao do desafio selecionado."""
    desafio_id = desafio["id"]
    trilha = desafio.get("trilha", "SQL")
    secao = _obter_secao_desafio(desafio)
    secao_ui = _exibir_secao(secao)
    tipo = desafio.get("tipo_resposta", "sql")
    feedback_key = f"feedback_{desafio_id}"

    if st.button(f"Voltar para {secao_ui}"):
        _ir_para_lista_secao(trilha, secao)
    st.markdown('<div class="p4-back-spacer"></div>', unsafe_allow_html=True)

    st.header(f"{desafio_id} - {desafio['titulo']}")
    _renderizar_badges(
        trilha=trilha,
        dificuldade=desafio["dificuldade"],
        modulo=desafio["modulo"],
        status=progresso_atual["status"],
        tentativas=progresso_atual["tentativas"],
        status_estudo=desafio.get("status_estudo", "estudado"),
    )

    st.markdown(
        f'<div class="p4-enunciado-box">{html.escape(desafio["enunciado"])}</div>',
        unsafe_allow_html=True,
    )

    tabelas_ref = normalizar_tabelas_referencia(desafio.get("tabela_referencia"))
    _renderizar_referencias(tabelas_ref)

    with st.expander("Dica", expanded=False):
        st.write(desafio.get("dica", "Sem dica cadastrada para este desafio."))

    if tipo == "sql":
        st.subheader("Consulta SQL")
        query_usuario = st.text_area(
            label="Escreva sua consulta SQL",
            value=progresso_atual["ultima_resposta"],
            height=180,
            key=f"editor_sql_{desafio_id}",
            placeholder="SELECT ...",
        )
        col_b1, col_b2, _ = st.columns([1, 1, 4])
        if col_b1.button("Executar Query", width="stretch"):
            salvar_ultima_resposta(desafio_id, query_usuario, trilha=trilha)
            try:
                df_res = executar_query_sql(query_usuario)
                st.session_state[feedback_key] = {"tipo": "execucao_ok", "df": df_res}
            except SQLExecutionError as exc:
                st.session_state[feedback_key] = {
                    "tipo": "execucao_erro",
                    "mensagem": str(exc),
                }
            st.rerun()
        if col_b2.button("Validar Resposta", type="primary", width="stretch"):
            res = validar_query_usuario(query_usuario, desafio["gabarito_sql"])
            registrar_tentativa(desafio_id, query_usuario, res.valido, trilha=trilha)
            st.session_state[feedback_key] = {
                "tipo": "validacao",
                "valido": res.valido,
                "tipo_erro": res.tipo_erro,
                "mensagem": res.mensagem,
                "df_usuario": res.df_usuario,
                "df_esperado": res.df_esperado,
                "erro": res.erro,
            }
            st.rerun()

        if feedback_key in st.session_state:
            st.divider()
            _renderizar_feedback_sql(st.session_state[feedback_key])

    elif tipo == "python":
        st.subheader("Código Python / Pandas")
        valor_inicial = (
            progresso_atual["ultima_resposta"]
            or desafio.get("codigo_inicial", "resultado = None\n")
        )
        codigo_usuario = st.text_area(
            label="Escreva seu código usando clientes, produtos e vendas e salve em resultado",
            value=valor_inicial,
            height=210,
            key=f"editor_py_{desafio_id}",
        )
        col_b1, col_b2, _ = st.columns([1, 1, 4])
        if col_b1.button("Executar Código", width="stretch"):
            salvar_ultima_resposta(desafio_id, codigo_usuario, trilha=trilha)
            try:
                obj_res, stdout = executar_codigo_python(codigo_usuario)
                st.session_state[feedback_key] = {
                    "tipo": "execucao_ok",
                    "resultado": obj_res,
                    "stdout": stdout,
                }
            except PythonExecutionError as exc:
                st.session_state[feedback_key] = {
                    "tipo": "execucao_erro",
                    "mensagem": str(exc),
                    "stdout": "",
                }
            st.rerun()
        if col_b2.button("Validar Resposta", type="primary", width="stretch"):
            res_py = validar_resposta_python(
                codigo_usuario=codigo_usuario,
                gabarito_python=desafio["gabarito_python"],
                exige_ordem=bool(desafio.get("exige_ordem", True)),
            )
            registrar_tentativa(desafio_id, codigo_usuario, res_py.valido, trilha=trilha)
            st.session_state[feedback_key] = {
                "tipo": "validacao",
                "valido": res_py.valido,
                "tipo_erro": res_py.tipo_erro,
                "mensagem": res_py.mensagem,
                "resultado_usuario": res_py.resultado_usuario,
                "resultado_esperado": res_py.resultado_esperado,
                "traceback_formatado": res_py.traceback_formatado,
                "stdout": res_py.stdout,
            }
            st.rerun()

        if feedback_key in st.session_state:
            st.divider()
            _renderizar_feedback_python(st.session_state[feedback_key])

    elif tipo == "texto":
        st.subheader("Resposta")
        resposta_texto = st.text_input(
            label="Informe a fórmula ou expressão esperada",
            value=progresso_atual["ultima_resposta"],
            key=f"input_txt_{desafio_id}",
            placeholder=desafio.get("placeholder", "Digite sua resposta"),
        )
        if st.button("Validar Resposta", type="primary"):
            res_txt = validar_resposta_textual(resposta_texto, desafio)
            registrar_tentativa(
                desafio_id, resposta_texto, res_txt["valido"], trilha=trilha
            )
            st.session_state[feedback_key] = res_txt
            st.rerun()

        if feedback_key in st.session_state:
            st.divider()
            _renderizar_feedback_conceitual(st.session_state[feedback_key])

    else:
        st.subheader("Decisão Analítica")
        opcoes = desafio.get("opcoes", [])
        indice_inicial = None
        if progresso_atual["ultima_resposta"] in opcoes:
            indice_inicial = opcoes.index(progresso_atual["ultima_resposta"])

        escolha = st.radio(
            label="Selecione a alternativa mais adequada",
            options=opcoes,
            index=indice_inicial,
            key=f"radio_{desafio_id}",
        )

        if tipo == "case_negocio":
            st.text_area(
                label="Justificativa executiva (opcional)",
                height=110,
                key=f"justificativa_{desafio_id}",
                placeholder="Descreva os indicadores, recortes e impactos que você apresentaria para a liderança...",
            )

        if st.button("Validar Resposta", type="primary"):
            res_mc = validar_multipla_escolha(escolha, desafio)
            registrar_tentativa(
                desafio_id, escolha or "", res_mc["valido"], trilha=trilha
            )
            st.session_state[feedback_key] = res_mc
            st.rerun()

        if feedback_key in st.session_state:
            st.divider()
            _renderizar_feedback_conceitual(st.session_state[feedback_key])

    if progresso_atual["status"] == "Resolvido":
        _renderizar_acoes_pos_conclusao(
            desafio=desafio,
            desafios=desafios,
            progresso_geral=progresso_geral,
        )

    st.divider()
    _renderizar_solucao_comentada(desafio)


def main() -> None:
    """Ponto de entrada principal da plataforma P4 Practice."""
    _injetar_css()

    if not DEFAULT_DB_PATH.exists():
        st.error(
            "Banco de dados database/lab.db não encontrado. "
            "Execute `python3 database/seed_datasets.py` antes de iniciar o app."
        )
        st.stop()

    try:
        desafios = carregar_desafios()
    except (FileNotFoundError, ValueError) as exc:
        st.error(f"Erro ao carregar desafios: {exc}")
        st.stop()

    st.session_state.setdefault("pagina", "trilhas")
    st.session_state.setdefault("trilha_ativa", TRILHAS_ORDEM[0])
    st.session_state.setdefault("secao_ativa", "")
    st.session_state.setdefault("desafio_ativo_id", desafios[0]["id"] if desafios else None)

    # Leitura fresca do banco a cada execucao/rerun para manter sidebar e cards sincronizados
    progresso_geral = obter_todo_progresso()
    stats = obter_estatisticas_gerais(desafios)

    _renderizar_sidebar(stats)

    pagina = st.session_state.get("pagina", "trilhas")
    mapa_desafios = {d["id"]: d for d in desafios}

    if pagina == "visao_geral":
        _renderizar_visao_geral(stats)
        return

    if pagina == "secoes":
        trilha_ativa = st.session_state.get("trilha_ativa", TRILHAS_ORDEM[0])
        _renderizar_secoes_trilha(
            trilha=trilha_ativa,
            desafios=desafios,
            progresso_geral=progresso_geral,
        )
        return

    if pagina == "lista_desafios":
        trilha_ativa = st.session_state.get("trilha_ativa", TRILHAS_ORDEM[0])
        secao_ativa = st.session_state.get("secao_ativa", "")
        if not secao_ativa:
            _ir_para_secoes(trilha_ativa)
            return
        _renderizar_lista_desafios(
            trilha=trilha_ativa,
            secao=secao_ativa,
            desafios=desafios,
            progresso_geral=progresso_geral,
        )
        return

    if pagina == "praticar":
        desafio_id = st.session_state.get("desafio_ativo_id")
        desafio = mapa_desafios.get(desafio_id)
        if desafio is None:
            _ir_para_trilhas()
            return
        progresso_atual = obter_progresso_desafio(
            desafio["id"],
            trilha=desafio.get("trilha", "SQL"),
        )
        _renderizar_pratica(
            desafio=desafio,
            progresso_atual=progresso_atual,
            desafios=desafios,
            progresso_geral=progresso_geral,
        )
        return

    _renderizar_hub_trilhas(stats, desafios)


if __name__ == "__main__":
    main()
