"""Executor local controlado e validador de desafios Python/Pandas para o P4 Practice."""

from __future__ import annotations

import ast
import contextlib
import io
import sqlite3
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "lab.db"

BLOCKED_MODULES = frozenset(
    {
        "os",
        "sys",
        "subprocess",
        "shutil",
        "pathlib",
        "socket",
        "http",
        "urllib",
        "ctypes",
        "importlib",
        "builtins",
        "pickle",
        "tempfile",
        "glob",
        "signal",
        "multiprocessing",
        "threading",
        "webbrowser",
    }
)

ALLOWED_IMPORTS = frozenset(
    {
        "pandas",
        "numpy",
        "math",
        "statistics",
        "datetime",
        "collections",
        "itertools",
        "re",
    }
)

BLOCKED_CALLS = frozenset(
    {
        "open",
        "exec",
        "eval",
        "compile",
        "__import__",
        "input",
        "breakpoint",
        "globals",
        "locals",
        "vars",
        "getattr",
        "setattr",
        "delattr",
        "memoryview",
    }
)


class PythonExecutionError(Exception):
    """Erro controlado de seguranca, sintaxe ou execucao de codigo Python."""


@dataclass
class ResultadoPython:
    """Resultado estruturado da execucao e validacao de codigo Python/Pandas."""

    valido: bool
    mensagem: str
    tipo_erro: str | None = None
    resultado_usuario: Any = None
    resultado_esperado: Any = None
    traceback_formatado: str | None = None
    stdout: str = ""


def carregar_datasets_lab(
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, pd.DataFrame]:
    """Carrega clientes, produtos e vendas do lab.db como DataFrames Pandas."""
    if not db_path.exists():
        raise PythonExecutionError(
            f"Banco de dados nao encontrado em {db_path}. Execute database/seed_datasets.py."
        )

    uri = f"file:{db_path.resolve()}?mode=ro"
    datasets: dict[str, pd.DataFrame] = {}
    try:
        with sqlite3.connect(uri, uri=True) as conn:
            for tabela in ("clientes", "produtos", "vendas"):
                cursor = conn.execute(f'SELECT * FROM "{tabela}";')
                colunas = [desc[0] for desc in cursor.description] if cursor.description else []
                linhas = cursor.fetchall()
                datasets[tabela] = pd.DataFrame(linhas, columns=colunas)
    except sqlite3.Error as exc:
        raise PythonExecutionError(
            f"Erro ao carregar datasets do banco SQLite: {exc}"
        ) from exc

    return datasets


def validar_seguranca_python(codigo: str) -> None:
    """Inspeciona a AST para bloquear imports perigosos, open e escapes de sandbox."""
    if not codigo or not codigo.strip():
        raise PythonExecutionError("O código Python está vazio.")

    try:
        arvore = ast.parse(codigo)
    except SyntaxError as exc:
        raise PythonExecutionError(
            f"Erro de sintaxe na linha {exc.lineno}: {exc.msg}"
        ) from exc

    for node in ast.walk(arvore):
        if isinstance(node, ast.Import):
            for alias in node.names:
                raiz = alias.name.split(".")[0]
                if raiz in BLOCKED_MODULES or raiz not in ALLOWED_IMPORTS:
                    raise PythonExecutionError(
                        f"Importação não permitida neste ambiente: '{alias.name}'."
                    )
        elif isinstance(node, ast.ImportFrom):
            modulo = (node.module or "").split(".")[0]
            if modulo in BLOCKED_MODULES or modulo not in ALLOWED_IMPORTS:
                raise PythonExecutionError(
                    f"Importação não permitida neste ambiente: '{node.module}'."
                )
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
                raise PythonExecutionError(
                    f"Chamada de função não permitida neste ambiente: '{node.func.id}'."
                )
            if isinstance(node.func, ast.Attribute) and node.func.attr in {
                "to_csv",
                "to_excel",
                "to_pickle",
                "to_parquet",
                "to_sql",
                "read_csv",
                "read_excel",
                "read_pickle",
            }:
                raise PythonExecutionError(
                    f"Operação de I/O não permitida neste ambiente: '{node.func.attr}'."
                )
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr.endswith("__"):
                raise PythonExecutionError(
                    f"Acesso a atributo interno não permitido: '{node.attr}'."
                )


def _import_seguro(
    name: str,
    globals_dict: dict[str, Any] | None = None,
    locals_dict: dict[str, Any] | None = None,
    fromlist: tuple[str, ...] = (),
    level: int = 0,
) -> Any:
    """Versao restrita de __import__ que libera apenas bibliotecas analiticas seguras."""
    raiz = name.split(".")[0]
    if raiz in BLOCKED_MODULES or raiz not in ALLOWED_IMPORTS:
        raise ImportError(f"Importacao bloqueada: {name}")
    return __import__(name, globals_dict, locals_dict, fromlist, level)


def _builtins_seguros() -> dict[str, Any]:
    """Retorna conjunto seguro de funcoes embutidas para execucao controlada."""
    return {
        "__import__": _import_seguro,
        "abs": abs,
        "all": all,
        "any": any,
        "bool": bool,
        "dict": dict,
        "enumerate": enumerate,
        "filter": filter,
        "float": float,
        "int": int,
        "isinstance": isinstance,
        "len": len,
        "list": list,
        "map": map,
        "max": max,
        "min": min,
        "pow": pow,
        "print": print,
        "range": range,
        "reversed": reversed,
        "round": round,
        "set": set,
        "slice": slice,
        "sorted": sorted,
        "str": str,
        "sum": sum,
        "tuple": tuple,
        "type": type,
        "zip": zip,
        "Exception": Exception,
        "ValueError": ValueError,
        "KeyError": KeyError,
        "TypeError": TypeError,
    }


def executar_codigo_python(
    codigo: str,
    db_path: Path = DEFAULT_DB_PATH,
    datasets: dict[str, pd.DataFrame] | None = None,
) -> tuple[Any, str]:
    """Executa codigo Python/Pandas em ambiente controlado e retorna (resultado, stdout)."""
    validar_seguranca_python(codigo)
    base = datasets if datasets is not None else carregar_datasets_lab(db_path=db_path)

    namespace: dict[str, Any] = {
        "__builtins__": _builtins_seguros(),
        "pd": pd,
        "clientes": base["clientes"].copy(deep=True),
        "produtos": base["produtos"].copy(deep=True),
        "vendas": base["vendas"].copy(deep=True),
        "resultado": None,
    }

    buffer_stdout = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer_stdout):
            exec(compile(codigo, "<codigo_usuario>", "exec"), namespace, namespace)
    except Exception as exc:
        tb = traceback.format_exc(limit=4)
        raise PythonExecutionError(f"{type(exc).__name__}: {exc}\n\n{tb}") from exc

    if "resultado" not in namespace or namespace["resultado"] is None:
        raise PythonExecutionError(
            "A variável 'resultado' não foi definida ou permaneceu None. "
            "Atribua o resultado final à variável resultado."
        )

    return namespace["resultado"], buffer_stdout.getvalue()


def _normalizar_df(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza nomes de colunas para minusculas e remove nomes de indice."""
    copia = df.copy()
    copia.columns = [str(col).strip().lower() for col in copia.columns]
    return copia.reset_index(drop=True)


def _ordenar_df(df: pd.DataFrame) -> pd.DataFrame:
    """Ordena linhas de forma deterministica para comparacao sem ordem obrigatoria."""
    if df.empty or len(df.columns) == 0:
        return df.reset_index(drop=True)
    chaves = df.apply(
        lambda col: col.map(lambda v: "" if pd.isna(v) else str(v))
    )
    ordem = chaves.sort_values(by=list(chaves.columns), kind="mergesort").index
    return df.loc[ordem].reset_index(drop=True)


def _dfs_iguais(df_a: pd.DataFrame, df_b: pd.DataFrame) -> bool:
    """Compara dois DataFrames tolerando pequenas diferencas de ponto flutuante e dtype."""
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


def _comparar_dataframes(
    df_usuario: pd.DataFrame,
    df_esperado: pd.DataFrame,
    exige_ordem: bool,
    stdout: str,
) -> ResultadoPython:
    """Compara dois DataFrames gerando diagnostico detalhado por tipo de divergencia."""
    u_norm = _normalizar_df(df_usuario)
    e_norm = _normalizar_df(df_esperado)

    cols_u = list(u_norm.columns)
    cols_e = list(e_norm.columns)
    if cols_u != cols_e:
        ausentes = [c for c in cols_e if c not in cols_u]
        extras = [c for c in cols_u if c not in cols_e]
        partes = ["Estrutura de colunas divergente."]
        if ausentes:
            partes.append(f"Colunas ausentes: {ausentes}.")
        if extras:
            partes.append(f"Colunas extras ou renomeadas incorretamente: {extras}.")
        if not ausentes and not extras:
            partes.append(f"Ordem das colunas incorreta. Esperado: {cols_e}.")
        return ResultadoPython(
            valido=False,
            tipo_erro="colunas",
            mensagem=" ".join(partes),
            resultado_usuario=df_usuario,
            resultado_esperado=df_esperado,
            stdout=stdout,
        )

    if len(u_norm) != len(e_norm):
        return ResultadoPython(
            valido=False,
            tipo_erro="linhas",
            mensagem=(
                "Quantidade de linhas divergente. "
                f"Esperado: {len(e_norm)} linha(s) | Obtido: {len(u_norm)} linha(s)."
            ),
            resultado_usuario=df_usuario,
            resultado_esperado=df_esperado,
            stdout=stdout,
        )

    if exige_ordem:
        if _dfs_iguais(u_norm, e_norm):
            return ResultadoPython(
                valido=True,
                mensagem="Resposta correta. O DataFrame resultado corresponde ao gabarito.",
                resultado_usuario=df_usuario,
                resultado_esperado=df_esperado,
                stdout=stdout,
            )
        if _dfs_iguais(_ordenar_df(u_norm), _ordenar_df(e_norm)):
            return ResultadoPython(
                valido=False,
                tipo_erro="ordem",
                mensagem=(
                    "Os valores estão corretos, mas a ordenação das linhas diverge. "
                    "Revise o sort_values() e o parâmetro ascending."
                ),
                resultado_usuario=df_usuario,
                resultado_esperado=df_esperado,
                stdout=stdout,
            )
        return ResultadoPython(
            valido=False,
            tipo_erro="valores",
            mensagem=(
                "Colunas e contagem de linhas corretas, mas há divergência nos valores. "
                "Revise filtros, merges, agregações ou arredondamento."
            ),
            resultado_usuario=df_usuario,
            resultado_esperado=df_esperado,
            stdout=stdout,
        )

    if _dfs_iguais(_ordenar_df(u_norm), _ordenar_df(e_norm)):
        return ResultadoPython(
            valido=True,
            mensagem="Resposta correta. O DataFrame resultado corresponde ao gabarito.",
            resultado_usuario=df_usuario,
            resultado_esperado=df_esperado,
            stdout=stdout,
        )

    return ResultadoPython(
        valido=False,
        tipo_erro="valores",
        mensagem="Os valores do DataFrame diferem do gabarito esperado.",
        resultado_usuario=df_usuario,
        resultado_esperado=df_esperado,
        stdout=stdout,
    )


def validar_resposta_python(
    codigo_usuario: str,
    gabarito_python: str,
    exige_ordem: bool = True,
    db_path: Path = DEFAULT_DB_PATH,
) -> ResultadoPython:
    """Executa o codigo do usuario e o gabarito Python e compara o objeto resultado."""
    try:
        datasets = carregar_datasets_lab(db_path=db_path)
    except PythonExecutionError as exc:
        return ResultadoPython(
            valido=False,
            tipo_erro="ambiente",
            mensagem="Nao foi possivel carregar os datasets do banco local.",
            traceback_formatado=str(exc),
        )

    try:
        esperado, _ = executar_codigo_python(
            gabarito_python, db_path=db_path, datasets=datasets
        )
    except PythonExecutionError as exc:
        return ResultadoPython(
            valido=False,
            tipo_erro="gabarito",
            mensagem="Erro interno ao executar o gabarito Python do desafio.",
            traceback_formatado=str(exc),
        )

    try:
        obtido, stdout = executar_codigo_python(
            codigo_usuario, db_path=db_path, datasets=datasets
        )
    except PythonExecutionError as exc:
        return ResultadoPython(
            valido=False,
            tipo_erro="sintaxe",
            mensagem="Erro ao executar seu código Python.",
            resultado_esperado=esperado,
            traceback_formatado=str(exc),
        )

    if isinstance(esperado, pd.DataFrame):
        if not isinstance(obtido, pd.DataFrame):
            return ResultadoPython(
                valido=False,
                tipo_erro="tipo",
                mensagem=(
                    "Tipo de retorno divergente. "
                    f"Esperado: DataFrame | Obtido: {type(obtido).__name__}."
                ),
                resultado_usuario=obtido,
                resultado_esperado=esperado,
                stdout=stdout,
            )
        return _comparar_dataframes(obtido, esperado, exige_ordem, stdout)

    if isinstance(esperado, pd.Series):
        if not isinstance(obtido, pd.Series):
            return ResultadoPython(
                valido=False,
                tipo_erro="tipo",
                mensagem=(
                    "Tipo de retorno divergente. "
                    f"Esperado: Series | Obtido: {type(obtido).__name__}."
                ),
                resultado_usuario=obtido,
                resultado_esperado=esperado,
                stdout=stdout,
            )
        try:
            pd.testing.assert_series_equal(
                obtido.reset_index(drop=True),
                esperado.reset_index(drop=True),
                check_dtype=False,
                check_names=False,
                check_exact=False,
                rtol=1e-4,
                atol=1e-4,
            )
            return ResultadoPython(
                valido=True,
                mensagem="Resposta correta. A Series resultado corresponde ao gabarito.",
                resultado_usuario=obtido,
                resultado_esperado=esperado,
                stdout=stdout,
            )
        except AssertionError:
            return ResultadoPython(
                valido=False,
                tipo_erro="valores",
                mensagem="Os valores da Series diferem do gabarito esperado.",
                resultado_usuario=obtido,
                resultado_esperado=esperado,
                stdout=stdout,
            )

    # Comparacao para valores escalares (int, float, str, bool)
    try:
        if isinstance(esperado, (int, float)) and isinstance(obtido, (int, float)):
            igual = abs(float(obtido) - float(esperado)) <= 1e-4
        else:
            igual = obtido == esperado
    except Exception:
        igual = False

    if igual:
        return ResultadoPython(
            valido=True,
            mensagem="Resposta correta. O valor obtido corresponde ao gabarito.",
            resultado_usuario=obtido,
            resultado_esperado=esperado,
            stdout=stdout,
        )

    return ResultadoPython(
        valido=False,
        tipo_erro="valores",
        mensagem=(
            f"Valor divergente. Esperado: {esperado!r} | Obtido: {obtido!r}."
        ),
        resultado_usuario=obtido,
        resultado_esperado=esperado,
        stdout=stdout,
    )
