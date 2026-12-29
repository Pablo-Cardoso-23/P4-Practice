"""Script idempotente para criar e popular o banco SQLite database/lab.db."""

from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "lab.db"


def get_clientes_data() -> list[tuple[Any, ...]]:
    """Retorna 30 registros ficticios de clientes com nulos, UFs e datas em 2025/2026."""
    return [
        (1, "Ana Paula Ferreira", "ana.ferreira@email.com", "Brasilia", "DF", "2025-01-14", "Varejo"),
        (2, "Bruno Henrique Alves", "bruno.alves@empresa.com.br", "Sao Paulo", "SP", "2025-01-22", "Corporativo"),
        (3, "Camila Souza Lima", None, "Rio de Janeiro", "RJ", "2025-02-05", "Varejo"),
        (4, "Diego Martins Rocha", "diego.rocha@gov.br", "Brasilia", "DF", "2025-02-18", "Governo"),
        (5, "Eduarda Costa Nunes", "eduarda.nunes@pme.com.br", "Belo Horizonte", "MG", "2025-03-03", "PME"),
        (6, "Felipe Augusto Silva", "felipe.silva@email.com", None, "SP", "2025-03-19", "Varejo"),
        (7, "Gabriela Mendes Dias", "gabriela.dias@corp.com.br", "Curitiba", "PR", "2025-04-08", "Corporativo"),
        (8, "Henrique Oliveira Paz", None, "Salvador", "BA", "2025-04-21", "PME"),
        (9, "Isabela Ribeiro Castro", "isabela.castro@email.com", "Brasilia", "DF", "2025-05-11", "Varejo"),
        (10, "Joao Pedro Barbosa", "joao.barbosa@tech.com.br", "Campinas", "SP", "2025-05-27", "Corporativo"),
        (11, "Karina Teixeira Gomes", "karina.gomes@email.com", "Niteroi", "RJ", "2025-06-09", "PME"),
        (12, "Lucas Eduardo Moreira", None, None, "MG", "2025-06-24", "Varejo"),
        (13, "Mariana Cardoso Freitas", "mariana.freitas@gov.br", "Brasilia", "DF", "2025-07-15", "Governo"),
        (14, "Nathan Araujo Pinto", "nathan.pinto@email.com", "Porto Alegre", "RS", "2025-08-02", "Varejo"),
        (15, "Olivia Santana Lopes", "olivia.lopes@corp.com.br", "Sao Paulo", "SP", "2025-08-19", "Corporativo"),
        (16, "Paulo Roberto Correia", "paulo.correia@pme.com.br", "Recife", "PE", "2025-09-04", "PME"),
        (17, "Quezia Monteiro Vieira", None, "Rio de Janeiro", "RJ", "2025-09-28", "Varejo"),
        (18, "Rafael Nogueira Duarte", "rafael.duarte@email.com", "Goiania", "GO", "2025-10-12", "PME"),
        (19, "Sabrina Batista Moura", "sabrina.moura@corp.com.br", "Sao Paulo", "SP", "2025-10-30", "Corporativo"),
        (20, "Thiago Cesar Rezende", "thiago.rezende@gov.br", "Brasilia", "DF", "2025-11-16", "Governo"),
        (21, "Ursula Farias Machado", "ursula.machado@email.com", None, "RJ", "2025-12-03", "Varejo"),
        (22, "Vinicius Tavares Cunha", "vinicius.cunha@pme.com.br", "Florianopolis", "SC", "2025-12-19", "PME"),
        (23, "Wesley Borges Peixoto", "wesley.peixoto@email.com", "Fortaleza", "CE", "2026-01-09", "Varejo"),
        (24, "Yasmin Siqueira Ramos", "yasmin.ramos@corp.com.br", "Sao Paulo", "SP", "2026-01-25", "Corporativo"),
        (25, "Zuleica Prado Campos", None, "Brasilia", "DF", "2026-02-14", "Governo"),
        (26, "Arthur Medeiros Braga", "arthur.braga@pme.com.br", "Rio de Janeiro", "RJ", "2026-03-07", "PME"),
        (27, "Beatriz Lacerda Melo", "beatriz.melo@email.com", "Brasilia", "DF", "2026-04-11", "Varejo"),
        (28, "Caio Vitor Andrade", None, "Sao Paulo", "SP", "2026-05-03", "PME"),
        (29, "Daniela Coelho Fonseca", "daniela.fonseca@corp.com.br", None, "PR", "2026-06-18", "Corporativo"),
        (30, "Erick Nascimento Barros", "erick.barros@email.com", "Rio de Janeiro", "RJ", "2026-07-22", "Varejo"),
    ]


def get_produtos_data() -> list[tuple[Any, ...]]:
    """Retorna 15 registros ficticios de produtos com categorias, precos e custos."""
    return [
        (1, "Notebook Pro 14", "Eletronicos", 5499.90, 3850.00),
        (2, "Monitor Ultrawide 29", "Eletronicos", 1699.00, 1120.00),
        (3, "Tablet 11 Polegadas", "Eletronicos", 2199.00, 1480.00),
        (4, "Teclado Mecanico ABNT2", "Perifericos", 429.90, 240.00),
        (5, "Mouse Sem Fio Ergonomico", "Perifericos", 259.90, 135.00),
        (6, "Headset USB com Microfone", "Perifericos", 349.00, 190.00),
        (7, "Webcam Full HD 1080p", "Perifericos", 289.00, 155.00),
        (8, "SSD NVMe 1TB", "Armazenamento", 489.90, 310.00),
        (9, "HD Externo Portatil 2TB", "Armazenamento", 449.00, 285.00),
        (10, "Pen Drive USB-C 128GB", "Armazenamento", 99.90, 48.00),
        (11, "Cadeira Ergonomica Escritorio", "Mobiliario", 1299.00, 790.00),
        (12, "Mesa Ajustavel Home Office", "Mobiliario", 1899.00, 1210.00),
        (13, "Suporte Articulado Monitor", "Mobiliario", 219.90, 115.00),
        (14, "Roteador Wi-Fi 6 Dual Band", "Redes", 599.00, 360.00),
        (15, "Switch Gigabit 8 Portas", "Redes", 189.90, 102.00),
    ]


def get_vendas_data(clientes: list[tuple[Any, ...]]) -> list[tuple[Any, ...]]:
    """Gera 80 vendas deterministicas distribuidas entre 2025 e 2026.

    Mantem os clientes 27 a 30 sem compras para exercicios de LEFT JOIN.
    """
    rng = random.Random(42)
    status_opcoes = ["pago", "pago", "pago", "pendente", "cancelado"]
    canais = ["Site", "App", "Loja Fisica", "Marketplace"]

    cadastro_por_cliente = {
        c[0]: date.fromisoformat(c[5]) for c in clientes
    }
    clientes_ativos = [c[0] for c in clientes if c[0] <= 26]
    data_limite = date(2026, 11, 30)

    vendas: list[tuple[Any, ...]] = []
    for id_venda in range(1, 81):
        # Distribui metade das vendas em 2025 e metade em 2026 para consultas com strftime
        if id_venda <= 40:
            elegiveis = [cid for cid in clientes_ativos if cadastro_por_cliente[cid].year == 2025]
            id_cliente = rng.choice(elegiveis)
            inicio = cadastro_por_cliente[id_cliente]
            fim = date(2025, 12, 31)
        else:
            id_cliente = rng.choice(clientes_ativos)
            inicio = max(cadastro_por_cliente[id_cliente], date(2026, 1, 1))
            fim = data_limite

        intervalo_dias = max((fim - inicio).days, 0)
        data_venda = inicio + timedelta(days=rng.randint(0, intervalo_dias))
        id_produto = rng.randint(1, 15)
        quantidade = rng.randint(1, 5)
        status_pagamento = rng.choice(status_opcoes)
        canal_venda = rng.choice(canais)

        vendas.append(
            (
                id_venda,
                id_cliente,
                id_produto,
                data_venda.isoformat(),
                quantidade,
                status_pagamento,
                canal_venda,
            )
        )

    return vendas


def create_tables(conn: sqlite3.Connection) -> None:
    """Cria as tabelas de negocio e de acompanhamento de progresso."""
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS clientes (
            id_cliente INTEGER PRIMARY KEY,
            nome TEXT NOT NULL,
            email TEXT,
            cidade TEXT,
            uf TEXT NOT NULL,
            data_cadastro TEXT NOT NULL,
            segmento TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS produtos (
            id_produto INTEGER PRIMARY KEY,
            nome_produto TEXT NOT NULL,
            categoria TEXT NOT NULL,
            preco_unitario REAL NOT NULL,
            custo_unitario REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS vendas (
            id_venda INTEGER PRIMARY KEY,
            id_cliente INTEGER NOT NULL,
            id_produto INTEGER NOT NULL,
            data_venda TEXT NOT NULL,
            quantidade INTEGER NOT NULL,
            status_pagamento TEXT NOT NULL,
            canal_venda TEXT NOT NULL,
            FOREIGN KEY (id_cliente) REFERENCES clientes (id_cliente),
            FOREIGN KEY (id_produto) REFERENCES produtos (id_produto)
        );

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
    migrate_progresso_table(conn)


def migrate_progresso_table(conn: sqlite3.Connection) -> None:
    """Garante migracao idempotente da tabela progresso para o schema atual."""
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
        conn.execute(
            """
            UPDATE progresso
            SET acertou_primeira = 1
            WHERE status = 'Resolvido' AND tentativas = 1;
            """
        )


def seed_database(db_path: Path = DB_PATH) -> dict[str, int]:
    """Popula o banco de dados de forma idempotente preservando a tabela progresso."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    clientes = get_clientes_data()
    produtos = get_produtos_data()
    vendas = get_vendas_data(clientes)

    with sqlite3.connect(db_path) as conn:
        create_tables(conn)

        conn.execute("DELETE FROM vendas;")
        conn.execute("DELETE FROM produtos;")
        conn.execute("DELETE FROM clientes;")

        conn.executemany(
            """
            INSERT INTO clientes (
                id_cliente, nome, email, cidade, uf, data_cadastro, segmento
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            clientes,
        )
        conn.executemany(
            """
            INSERT INTO produtos (
                id_produto, nome_produto, categoria, preco_unitario, custo_unitario
            ) VALUES (?, ?, ?, ?, ?);
            """,
            produtos,
        )
        conn.executemany(
            """
            INSERT INTO vendas (
                id_venda, id_cliente, id_produto, data_venda,
                quantidade, status_pagamento, canal_venda
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            vendas,
        )
        conn.commit()

    return {
        "clientes": len(clientes),
        "produtos": len(produtos),
        "vendas": len(vendas),
    }


def main() -> None:
    """Executa o seed e exibe a contagem de registros carregados."""
    resumo = seed_database()
    print(f"Banco populado com sucesso em: {DB_PATH}")
    for tabela, total in resumo.items():
        print(f" - {tabela}: {total} registros")


if __name__ == "__main__":
    main()
