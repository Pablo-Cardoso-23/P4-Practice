"""Utilitarios de execucao SQL, validacao por trilha e gestao de progresso no SQLite."""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "lab.db"
DEFAULT_CHALLENGES_PATH = PROJECT_ROOT / "challenges" / "desafios.json"

TRILHAS_ORDEM = (
    "SQL",
    "Python",
    "Excel",
    "Power BI",
    "IA",
    "Visao de Negocio",
)

FORBIDDEN_KEYWORDS = (
    "DROP",
    "DELETE",
    "UPDATE",
    "ALTER",
    "INSERT",
    "TRUNCATE",
    "ATTACH",
    "DETACH",
    "PRAGMA",
)

_FORBIDDEN_PATTERN = re.compile(
    r"\b(" + "|".join(FORBIDDEN_KEYWORDS) + r")\b",
    flags=re.IGNORECASE,
)
_ORDER_BY_PATTERN = re.compile(r"\border\s+by\b", flags=re.IGNORECASE)


class SQLExecutionError(Exception):
    """Erro controlado de validacao ou execucao de consulta SQL."""


@dataclass
class ResultadoValidacao:
    """Resultado estruturado da validacao de uma consulta SQL contra o gabarito."""

    valido: bool
    mensagem: str
    tipo_erro: str | None = None
    df_usuario: pd.DataFrame | None = None
    df_esperado: pd.DataFrame | None = None
    erro: str | None = None


def carregar_desafios(
    challenges_path: Path = DEFAULT_CHALLENGES_PATH,
) -> list[dict[str, Any]]:
    """Carrega a lista de desafios de todas as trilhas a partir do arquivo JSON."""
    if not challenges_path.exists():
        raise FileNotFoundError(
            f"Arquivo de desafios nao encontrado: {challenges_path}"
        )

    with challenges_path.open("r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    if not isinstance(dados, list):
        raise ValueError("O arquivo desafios.json deve conter uma lista de objetos.")

    for item in dados:
        item.setdefault("trilha", "SQL")
        item.setdefault("tabela_referencia", [])

        status_estudo = item.get("status_estudo")
        if status_estudo not in {"estudado", "nao_estudado"}:
            item["status_estudo"] = "estudado"

        if "tipo_resposta" not in item:
            if "gabarito_python" in item:
                item["tipo_resposta"] = "python"
            elif "gabarito_sql" in item:
                item["tipo_resposta"] = "sql"
            elif "opcoes" in item:
                item["tipo_resposta"] = "multipla_escolha"
            else:
                item["tipo_resposta"] = "texto"

        tipo = item["tipo_resposta"]
        if tipo == "texto" and "respostas_aceitas" not in item:
            aceitas: list[str] = []
            if item.get("resposta_esperada"):
                aceitas.append(str(item["resposta_esperada"]))
            for alt in item.get("alternativas_aceitas", []):
                if str(alt) not in aceitas:
                    aceitas.append(str(alt))
            item["respostas_aceitas"] = aceitas

        if tipo in {"multipla_escolha", "case_negocio"} and "resposta_correta" not in item:
            if item.get("resposta_esperada"):
                item["resposta_correta"] = str(item["resposta_esperada"])

    return dados


def normalizar_tabelas_referencia(
    tabela_referencia: str | list[str] | None,
) -> list[str]:
    """Normaliza o campo tabela_referencia para uma lista de nomes de tabelas."""
    if not tabela_referencia:
        return []
    if isinstance(tabela_referencia, str):
        return [tabela_referencia]
    return list(tabela_referencia)


def _limpar_sql_para_inspecao(query: str) -> str:
    """Remove comentarios e literais de texto para inspecao de palavras-chave."""
    sem_bloco = re.sub(r"/\*.*?\*/", " ", query, flags=re.DOTALL)
    sem_linha = re.sub(r"--[^\n]*", " ", sem_bloco)
    sem_strings = re.sub(r"'(?:''|[^'])*'", "''", sem_linha)
    return sem_strings


def validar_seguranca_sql(query: str) -> None:
    """Garante que a query seja apenas de leitura e nao contenha comandos destrutivos."""
    if not query or not query.strip():
        raise SQLExecutionError("A consulta SQL está vazia.")

    sql_inspecao = _limpar_sql_para_inspecao(query).strip()
    if not sql_inspecao:
        raise SQLExecutionError("A consulta SQL contém apenas comentários ou espaços.")

    sem_ponto_virgula_final = sql_inspecao.rstrip(";").strip()
    if ";" in sem_ponto_virgula_final:
        raise SQLExecutionError(
            "Execute apenas uma consulta SQL por vez (múltiplos comandos bloqueados)."
        )

    match = _FORBIDDEN_PATTERN.search(sem_ponto_virgula_final)
    if match:
        comando = match.group(1).upper()
        raise SQLExecutionError(
            f"Comando não permitido em consultas de leitura: {comando}."
        )

    primeira_palavra = sem_ponto_virgula_final.split()[0].upper()
    if primeira_palavra not in {"SELECT", "WITH"}:
        raise SQLExecutionError(
            "Apenas consultas de leitura iniciadas com SELECT ou WITH são permitidas."
        )


def _conectar_somente_leitura(db_path: Path) -> sqlite3.Connection:
    """Abre conexao SQLite em modo somente leitura."""
    if not db_path.exists():
        raise SQLExecutionError(
            f"Banco de dados nao encontrado em {db_path}. Execute database/seed_datasets.py."
        )
    uri = f"file:{db_path.resolve()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def executar_query_sql(
    query: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    """Executa uma consulta SQL de leitura no lab.db e retorna um DataFrame."""
    validar_seguranca_sql(query)

    try:
        with _conectar_somente_leitura(db_path) as conn:
            cursor = conn.execute(query)
            colunas = [desc[0] for desc in cursor.description] if cursor.description else []
            linhas = cursor.fetchall()
            return pd.DataFrame(linhas, columns=colunas)
    except sqlite3.Error as exc:
        raise SQLExecutionError(f"Erro de sintaxe ou execução SQLite: {exc}") from exc


def _normalizar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna copia do DataFrame com nomes de colunas em minusculas."""
    copia = df.copy()
    copia.columns = [str(col).strip().lower() for col in copia.columns]
    return copia


def _gabarito_exige_ordem(gabarito_sql: str) -> bool:
    """Verifica se o gabarito possui clausula ORDER BY."""
    sql_limpo = _limpar_sql_para_inspecao(gabarito_sql)
    return bool(_ORDER_BY_PATTERN.search(sql_limpo))


def _ordenar_linhas_para_comparacao(df: pd.DataFrame) -> pd.DataFrame:
    """Ordena linhas de forma deterministica quando a ordem nao e exigida."""
    if df.empty or len(df.columns) == 0:
        return df.reset_index(drop=True)

    chaves = df.apply(
        lambda col: col.map(lambda v: "" if pd.isna(v) else str(v))
    )
    ordem = chaves.sort_values(by=list(chaves.columns), kind="mergesort").index
    return df.loc[ordem].reset_index(drop=True)


def _frames_iguais(df_a: pd.DataFrame, df_b: pd.DataFrame) -> bool:
    """Verifica igualdade numerica e textual entre dois DataFrames normalizados."""
    try:
        pd.testing.assert_frame_equal(
            df_a.reset_index(drop=True),
            df_b.reset_index(drop=True),
            check_dtype=False,
            check_exact=False,
            rtol=1e-4,
            atol=1e-4,
        )
        return True
    except AssertionError:
        return False


def validar_query_usuario(
    query_usuario: str,
    gabarito_sql: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> ResultadoValidacao:
    """Compara o resultado da query do usuario com o gabarito e diagnostica o tipo de erro."""
    try:
        df_esperado = executar_query_sql(gabarito_sql, db_path=db_path)
    except SQLExecutionError as exc:
        return ResultadoValidacao(
            valido=False,
            tipo_erro="gabarito",
            mensagem="Erro ao executar o gabarito do desafio.",
            erro=str(exc),
        )

    try:
        df_usuario = executar_query_sql(query_usuario, db_path=db_path)
    except SQLExecutionError as exc:
        return ResultadoValidacao(
            valido=False,
            tipo_erro="sintaxe",
            mensagem="Erro de sintaxe ou execução na consulta SQL.",
            df_esperado=df_esperado,
            erro=str(exc),
        )

    usuario_norm = _normalizar_colunas(df_usuario)
    esperado_norm = _normalizar_colunas(df_esperado)

    cols_usuario = list(usuario_norm.columns)
    cols_esperado = list(esperado_norm.columns)

    if cols_usuario != cols_esperado:
        ausentes = [c for c in cols_esperado if c not in cols_usuario]
        extras = [c for c in cols_usuario if c not in cols_esperado]
        partes: list[str] = ["Estrutura de colunas divergente."]
        if ausentes:
            partes.append(f"Colunas ausentes: {ausentes}.")
        if extras:
            partes.append(f"Colunas extras ou com alias diferente: {extras}.")
        if not ausentes and not extras:
            partes.append(
                f"As colunas estão em ordem diferente. Esperado: {cols_esperado}."
            )
        return ResultadoValidacao(
            valido=False,
            tipo_erro="colunas",
            mensagem=" ".join(partes),
            df_usuario=df_usuario,
            df_esperado=df_esperado,
        )

    if len(usuario_norm) != len(esperado_norm):
        return ResultadoValidacao(
            valido=False,
            tipo_erro="linhas",
            mensagem=(
                "Quantidade de linhas divergente. "
                f"Esperado: {len(esperado_norm)} linha(s) | "
                f"Obtido: {len(usuario_norm)} linha(s). "
                "Revise filtros WHERE, HAVING, JOIN ou LIMIT."
            ),
            df_usuario=df_usuario,
            df_esperado=df_esperado,
        )

    exige_ordem = _gabarito_exige_ordem(gabarito_sql)
    if exige_ordem:
        if _frames_iguais(usuario_norm, esperado_norm):
            return ResultadoValidacao(
                valido=True,
                mensagem="Resposta correta. O resultado corresponde exatamente ao gabarito.",
                df_usuario=df_usuario,
                df_esperado=df_esperado,
            )

        u_ord = _ordenar_linhas_para_comparacao(usuario_norm)
        e_ord = _ordenar_linhas_para_comparacao(esperado_norm)
        if _frames_iguais(u_ord, e_ord):
            return ResultadoValidacao(
                valido=False,
                tipo_erro="ordem",
                mensagem=(
                    "Os dados estão corretos, mas a ordenação das linhas diverge do esperado. "
                    "Revise a cláusula ORDER BY (colunas e direção ASC/DESC)."
                ),
                df_usuario=df_usuario,
                df_esperado=df_esperado,
            )

        return ResultadoValidacao(
            valido=False,
            tipo_erro="valores",
            mensagem=(
                "As colunas e a quantidade de linhas estão corretas, mas os valores divergem. "
                "Revise cálculos, agregações, arredondamentos ou filtros."
            ),
            df_usuario=df_usuario,
            df_esperado=df_esperado,
        )

    u_ord = _ordenar_linhas_para_comparacao(usuario_norm)
    e_ord = _ordenar_linhas_para_comparacao(esperado_norm)
    if _frames_iguais(u_ord, e_ord):
        return ResultadoValidacao(
            valido=True,
            mensagem="Resposta correta. O resultado corresponde ao gabarito do desafio.",
            df_usuario=df_usuario,
            df_esperado=df_esperado,
        )

    return ResultadoValidacao(
        valido=False,
        tipo_erro="valores",
        mensagem=(
            "Os valores retornados diferem do gabarito. "
            "Compare seu resultado com o resultado esperado lado a lado."
        ),
        df_usuario=df_usuario,
        df_esperado=df_esperado,
    )


def _normalizar_formula_ou_texto(texto: str) -> str:
    """Normaliza formula Excel/DAX ou texto para comparacao tolerante."""
    limpo = texto.strip()
    limpo = re.sub(r"\s+", "", limpo)
    limpo = limpo.replace(",", ";")
    return limpo.upper()


def validar_resposta_textual(
    resposta_usuario: str,
    desafio: dict[str, Any],
) -> dict[str, Any]:
    """Valida desafios de formula Excel ou expressao DAX com feedback detalhado."""
    if not resposta_usuario or not resposta_usuario.strip():
        return {
            "valido": False,
            "mensagem": "Digite uma resposta antes de validar.",
            "motivo_erro": "Nenhuma fórmula ou expressão foi informada.",
            "dica_progressiva": desafio.get("dica", ""),
        }

    norm_usuario = _normalizar_formula_ou_texto(resposta_usuario)
    aceitas = [
        _normalizar_formula_ou_texto(item)
        for item in desafio.get("respostas_aceitas", [])
    ]

    if norm_usuario in aceitas:
        return {
            "valido": True,
            "mensagem": "Resposta correta. A sintaxe e a lógica atendem ao desafio.",
            "solucao_comentada": desafio.get("solucao_comentada", ""),
        }

    return {
        "valido": False,
        "mensagem": "A fórmula ou expressão ainda não corresponde ao gabarito esperado.",
        "motivo_erro": desafio.get(
            "motivo_erro_comum",
            "Verifique o nome da função, a ordem dos argumentos e os delimitadores.",
        ),
        "dica_progressiva": desafio.get("dica_progressiva") or desafio.get("dica", ""),
    }


def validar_multipla_escolha(
    escolha_usuario: str | None,
    desafio: dict[str, Any],
) -> dict[str, Any]:
    """Valida desafios de multipla escolha (Power BI, IA e Visao de Negocio)."""
    if not escolha_usuario:
        return {
            "valido": False,
            "mensagem": "Selecione uma alternativa antes de validar.",
            "motivo_erro": "Nenhuma alternativa foi marcada.",
            "dica_progressiva": desafio.get("dica", ""),
        }

    correta = desafio.get("resposta_correta", "")
    if escolha_usuario == correta:
        return {
            "valido": True,
            "mensagem": "Alternativa correta. Excelente leitura técnica e de negócio.",
            "solucao_comentada": desafio.get("solucao_comentada", ""),
            "pontos_analista_junior": desafio.get("pontos_analista_junior", []),
        }

    explicacoes = desafio.get("explicacao_por_opcao", {})
    motivo = explicacoes.get(
        escolha_usuario,
        "A alternativa escolhida não resolve a causa principal apresentada no cenário.",
    )
    return {
        "valido": False,
        "mensagem": "Alternativa incorreta. Analise o diagnóstico abaixo e tente novamente.",
        "motivo_erro": motivo,
        "dica_progressiva": desafio.get("dica_progressiva") or desafio.get("dica", ""),
    }


def _validar_nome_tabela(conn: sqlite3.Connection, tabela: str) -> str:
    """Confirma que a tabela existe no banco antes de consultar schema ou previa."""
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?;",
        (tabela,),
    )
    row = cursor.fetchone()
    if row is None:
        raise SQLExecutionError(f"Tabela '{tabela}' nao encontrada no banco de dados.")
    return str(row[0])


def obter_schema_tabela(
    tabela: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    """Retorna o schema (colunas e tipos) de uma tabela de referencia."""
    try:
        with _conectar_somente_leitura(db_path) as conn:
            nome_seguro = _validar_nome_tabela(conn, tabela)
            cursor = conn.execute(f'PRAGMA table_info("{nome_seguro}");')
            linhas = cursor.fetchall()
    except sqlite3.Error as exc:
        raise SQLExecutionError(f"Erro ao obter schema da tabela {tabela}: {exc}") from exc

    registros = [
        {
            "coluna": row[1],
            "tipo": row[2],
            "obrigatorio": "Sim" if row[3] else "Nao",
            "chave_primaria": "Sim" if row[5] else "Nao",
        }
        for row in linhas
    ]
    return pd.DataFrame(registros)


def obter_previa_tabela(
    tabela: str,
    limite: int = 5,
    db_path: Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    """Retorna as primeiras linhas (padrao LIMIT 5) de uma tabela de referencia."""
    try:
        with _conectar_somente_leitura(db_path) as conn:
            nome_seguro = _validar_nome_tabela(conn, tabela)
            cursor = conn.execute(
                f'SELECT * FROM "{nome_seguro}" LIMIT ?;',
                (int(limite),),
            )
            colunas = [desc[0] for desc in cursor.description] if cursor.description else []
            linhas = cursor.fetchall()
            return pd.DataFrame(linhas, columns=colunas)
    except sqlite3.Error as exc:
        raise SQLExecutionError(f"Erro ao obter previa da tabela {tabela}: {exc}") from exc


def _garantir_tabela_progresso(conn: sqlite3.Connection) -> None:
    """Garante criacao e migracao idempotente da tabela progresso."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS progresso (
            desafio_id TEXT PRIMARY KEY,
            trilha TEXT NOT NULL DEFAULT 'SQL',
            status TEXT NOT NULL,
            tentativas INTEGER NOT NULL DEFAULT 0,
            ultima_resposta TEXT,
            acertou_primeira INTEGER NOT NULL DEFAULT 0,
            data_conclusao TEXT
        );
        """
    )
    colunas = {
        row[1]
        for row in conn.execute("PRAGMA table_info(progresso);").fetchall()
    }
    if "trilha" not in colunas:
        conn.execute(
            "ALTER TABLE progresso ADD COLUMN trilha TEXT NOT NULL DEFAULT 'SQL';"
        )
    if "ultima_resposta" not in colunas:
        conn.execute("ALTER TABLE progresso ADD COLUMN ultima_resposta TEXT;")
        if "ultima_query" in colunas:
            conn.execute(
                """
                UPDATE progresso
                SET ultima_resposta = ultima_query
                WHERE ultima_resposta IS NULL AND ultima_query IS NOT NULL;
                """
            )
    if "acertou_primeira" not in colunas:
        conn.execute(
            "ALTER TABLE progresso ADD COLUMN acertou_primeira INTEGER NOT NULL DEFAULT 0;"
        )


def registrar_tentativa(
    desafio_id: str,
    resposta: str,
    resolvido: bool,
    trilha: str = "SQL",
    db_path: Path = DEFAULT_DB_PATH,
) -> None:
    """Registra tentativa de resolucao, salva ultima resposta e atualiza status."""
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(db_path) as conn:
        _garantir_tabela_progresso(conn)
        atual = conn.execute(
            """
            SELECT status, tentativas, acertou_primeira, data_conclusao
            FROM progresso
            WHERE desafio_id = ?;
            """,
            (desafio_id,),
        ).fetchone()

        if atual is None:
            novo_status = "Resolvido" if resolvido else "Pendente"
            acertou_primeira = 1 if resolvido else 0
            data_conclusao = agora if resolvido else None
            conn.execute(
                """
                INSERT INTO progresso (
                    desafio_id, trilha, status, tentativas,
                    ultima_resposta, acertou_primeira, data_conclusao
                )
                VALUES (?, ?, ?, 1, ?, ?, ?);
                """,
                (
                    desafio_id,
                    trilha,
                    novo_status,
                    resposta,
                    acertou_primeira,
                    data_conclusao,
                ),
            )
        else:
            status_anterior, tentativas_anterior, acertou_ant, data_anterior = atual
            tentativas_novas = int(tentativas_anterior) + 1
            ja_resolvido = status_anterior == "Resolvido"
            novo_status = "Resolvido" if (resolvido or ja_resolvido) else "Pendente"
            acertou_primeira = int(acertou_ant)
            if tentativas_anterior == 0 and resolvido:
                acertou_primeira = 1
            data_conclusao = data_anterior or (agora if resolvido else None)
            conn.execute(
                """
                UPDATE progresso
                SET trilha = ?,
                    status = ?,
                    tentativas = ?,
                    ultima_resposta = ?,
                    acertou_primeira = ?,
                    data_conclusao = ?
                WHERE desafio_id = ?;
                """,
                (
                    trilha,
                    novo_status,
                    tentativas_novas,
                    resposta,
                    acertou_primeira,
                    data_conclusao,
                    desafio_id,
                ),
            )
        conn.commit()


def salvar_ultima_resposta(
    desafio_id: str,
    resposta: str,
    trilha: str = "SQL",
    db_path: Path = DEFAULT_DB_PATH,
) -> None:
    """Salva rascunho da ultima resposta sem alterar contagem de tentativas."""
    with sqlite3.connect(db_path) as conn:
        _garantir_tabela_progresso(conn)
        atual = conn.execute(
            "SELECT 1 FROM progresso WHERE desafio_id = ?;",
            (desafio_id,),
        ).fetchone()
        if atual is None:
            conn.execute(
                """
                INSERT INTO progresso (
                    desafio_id, trilha, status, tentativas,
                    ultima_resposta, acertou_primeira, data_conclusao
                )
                VALUES (?, ?, 'Pendente', 0, ?, 0, NULL);
                """,
                (desafio_id, trilha, resposta),
            )
        else:
            conn.execute(
                """
                UPDATE progresso
                SET trilha = ?, ultima_resposta = ?
                WHERE desafio_id = ?;
                """,
                (trilha, resposta, desafio_id),
            )
        conn.commit()


def obter_progresso_desafio(
    desafio_id: str,
    trilha: str = "SQL",
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Consulta o estado de progresso de um desafio especifico."""
    padrao = {
        "desafio_id": desafio_id,
        "trilha": trilha,
        "status": "Pendente",
        "tentativas": 0,
        "ultima_resposta": "",
        "acertou_primeira": False,
        "data_conclusao": None,
    }
    if not db_path.exists():
        return padrao

    with sqlite3.connect(db_path) as conn:
        _garantir_tabela_progresso(conn)
        row = conn.execute(
            """
            SELECT desafio_id, trilha, status, tentativas,
                   ultima_resposta, acertou_primeira, data_conclusao
            FROM progresso
            WHERE desafio_id = ?;
            """,
            (desafio_id,),
        ).fetchone()

    if row is None:
        return padrao

    return {
        "desafio_id": row[0],
        "trilha": row[1],
        "status": row[2],
        "tentativas": int(row[3]),
        "ultima_resposta": row[4] or "",
        "acertou_primeira": bool(row[5]),
        "data_conclusao": row[6],
    }


def obter_todo_progresso(
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, dict[str, Any]]:
    """Retorna um dicionario indexado por desafio_id com o progresso registrado."""
    if not db_path.exists():
        return {}

    with sqlite3.connect(db_path) as conn:
        _garantir_tabela_progresso(conn)
        rows = conn.execute(
            """
            SELECT desafio_id, trilha, status, tentativas,
                   ultima_resposta, acertou_primeira, data_conclusao
            FROM progresso;
            """
        ).fetchall()

    return {
        row[0]: {
            "desafio_id": row[0],
            "trilha": row[1],
            "status": row[2],
            "tentativas": int(row[3]),
            "ultima_resposta": row[4] or "",
            "acertou_primeira": bool(row[5]),
            "data_conclusao": row[6],
        }
        for row in rows
    }


def obter_estatisticas_gerais(
    desafios: list[dict[str, Any]],
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Calcula KPIs gerais, progresso por trilha e sugestao do proximo desafio."""
    progresso = obter_todo_progresso(db_path=db_path)
    total = len(desafios)
    resolvidos = 0
    tentativas_totais = 0
    acertos_primeira = 0
    proximo_desafio: dict[str, Any] | None = None

    contagem_trilhas: dict[str, dict[str, int]] = {
        trilha: {"total": 0, "resolvidos": 0, "estudados": 0, "nao_estudados": 0}
        for trilha in TRILHAS_ORDEM
    }
    proximo_qualquer: dict[str, Any] | None = None

    for desafio in desafios:
        desafio_id = desafio["id"]
        trilha = desafio.get("trilha", "SQL")
        status_estudo = desafio.get("status_estudo", "estudado")
        if trilha not in contagem_trilhas:
            contagem_trilhas[trilha] = {
                "total": 0,
                "resolvidos": 0,
                "estudados": 0,
                "nao_estudados": 0,
            }
        contagem_trilhas[trilha]["total"] += 1
        if status_estudo == "nao_estudado":
            contagem_trilhas[trilha]["nao_estudados"] += 1
        else:
            contagem_trilhas[trilha]["estudados"] += 1

        reg = progresso.get(desafio_id, {})
        tentativas_totais += int(reg.get("tentativas", 0))
        if reg.get("status") == "Resolvido":
            resolvidos += 1
            contagem_trilhas[trilha]["resolvidos"] += 1
            if reg.get("acertou_primeira"):
                acertos_primeira += 1
        else:
            if proximo_qualquer is None:
                proximo_qualquer = desafio
            if proximo_desafio is None and status_estudo == "estudado":
                proximo_desafio = desafio

    if proximo_desafio is None:
        proximo_desafio = proximo_qualquer

    taxa_conclusao = (resolvidos / total * 100.0) if total > 0 else 0.0
    taxa_acerto = (resolvidos / tentativas_totais * 100.0) if tentativas_totais > 0 else 0.0

    por_trilha: list[dict[str, Any]] = []
    for trilha, dados in contagem_trilhas.items():
        tot_t = dados["total"]
        res_t = dados["resolvidos"]
        pct_t = (res_t / tot_t) if tot_t > 0 else 0.0
        por_trilha.append(
            {
                "trilha": trilha,
                "total": tot_t,
                "resolvidos": res_t,
                "estudados": dados["estudados"],
                "nao_estudados": dados["nao_estudados"],
                "todos_nao_estudados": tot_t > 0 and dados["estudados"] == 0,
                "percentual": pct_t,
            }
        )

    return {
        "total": total,
        "resolvidos": resolvidos,
        "pendentes": max(total - resolvidos, 0),
        "tentativas_totais": tentativas_totais,
        "acertos_primeira": acertos_primeira,
        "taxa_conclusao": taxa_conclusao,
        "taxa_acerto": taxa_acerto,
        "por_trilha": por_trilha,
        "proximo_desafio": proximo_desafio,
    }
