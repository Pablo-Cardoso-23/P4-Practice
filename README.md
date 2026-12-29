<div align="center">

  # P4 Practice

  **Laboratório local e interativo de prática em Dados: SQL, Python, Excel, Power BI, IA e Visão de Negócio**

  <p>
    <a href="https://github.com/Pablo-Cardoso-23">
      <img src="https://img.shields.io/badge/Python-3.12+-0A192F?style=for-the-badge&logo=python&logoColor=00D4FF" alt="Python">
    </a>
    <a href="https://github.com/Pablo-Cardoso-23">
      <img src="https://img.shields.io/badge/SQLite-Local%20Lab-0A192F?style=for-the-badge&logo=sqlite&logoColor=00D4FF" alt="SQLite">
    </a>
    <a href="https://github.com/Pablo-Cardoso-23">
      <img src="https://img.shields.io/badge/Streamlit-Interface-0A192F?style=for-the-badge&logo=streamlit&logoColor=FFD60A" alt="Streamlit">
    </a>
    <a href="https://github.com/Pablo-Cardoso-23">
      <img src="https://img.shields.io/badge/Pandas-DataFrames-0A192F?style=for-the-badge&logo=pandas&logoColor=00D4FF" alt="Pandas">
    </a>
  </p>

  <p>
    <a href="#visao-geral">Visão Geral</a> •
    <a href="#trilhas-disponiveis">Trilhas</a> •
    <a href="#galeria">Galeria</a> •
    <a href="#arquitetura">Arquitetura</a> •
    <a href="#como-executar">Como Executar</a>
  </p>

  <br>

  <img src="assets/trilhas-de-pratica.png" alt="Tela de Trilhas de Prática do P4 Practice" width="100%">

</div>

---

## Visão Geral

O **P4 Practice** é um laboratório local desenvolvido em Python e Streamlit para consolidar habilidades práticas em Análise de Dados. Os desafios são organizados em camadas (**Trilhas -> Seções -> Desafios**) com execução de consultas SQL em SQLite, manipulação de DataFrames com Pandas e acompanhamento automático de progresso.

### Principais Recursos

* **163 desafios estruturados** em 6 trilhas temáticas, armazenados em JSON modular.
* **Execução e validação local:** runners dedicados para SQL (`runner_sql.py`) e Python (`runner_python.py`).
* **Filtros e navegação:** busca por dificuldade, status de conclusão e estado de estudo.
* **Painel de acompanhamento:** métricas de desafios resolvidos, taxa de acerto na primeira tentativa e progresso por trilha.
* **Schema e dicas integradas:** visualização prévia dos dados (`LIMIT 5`) e orientações expansíveis em cada exercício.

---

## Trilhas Disponíveis

| Trilha | Seções | Desafios | Foco |
| :--- | :---: | :---: | :--- |
| **SQL** | 10 | 45 | Consultas em SQLite com filtros, agregações, JOINs e datas |
| **Python** | 8 | 34 | Manipulação de DataFrames com Pandas sobre datasets locais |
| **Excel** | 6 | 28 | Fórmulas condicionais, buscas com PROCX e contagem de critérios |
| **Power BI** | 4 | 21 | Modelagem estrela (Star Schema) e medidas analíticas em DAX |
| **IA** | 4 | 20 | Engenharia de prompt para dados e auditoria crítica de queries |
| **Visão de Negócio** | 3 | 15 | Mini-cases de funil, ticket médio, margem e decisão executiva |

---

## Galeria

| Visão Geral de Progresso | Resolução de Desafio SQL |
| :---: | :---: |
| <img src="assets/visao-geral.png" alt="Dashboard Visão Geral" width="100%"> | <img src="assets/desafio-sql-001.png" alt="Tela de resolução do desafio SQL" width="100%"> |
| Métricas consolidadas de acertos, tentativas e progresso por trilha | Editor SQL com preview de schema, dicas e validação imediata |

<details>
  <summary><strong>Ver telas de navegação interna (Trilha e Seção)</strong></summary>
  <br>
  | Seções da Trilha SQL | Desafios e Filtros da Seção |
  | :---: | :---: |
  | <img src="assets/trilha-sql.png" alt="Seções da trilha SQL" width="100%"> | <img src="assets/secao-select-where.jpg" alt="Cards e filtros da seção SQL" width="100%"> |
</details>

---

## Arquitetura

```text
P4Practice/
├── assets/                   # Capturas de tela exibidas no README
├── challenges/
│   └── desafios.json         # Base modular com os 163 desafios
├── database/
│   ├── lab.db                # Banco SQLite local
│   └── seed_datasets.py      # Script para popular as tabelas de estudo
├── utils/
│   ├── runner_python.py      # Execução e validação dos desafios em Python/Pandas
│   └── runner_sql.py         # Execução e validação das queries SQL
├── app.py                    # Ponto de entrada da aplicação Streamlit
├── requirements.txt          # Dependências do projeto
└── README.md
```

---

## Como Executar

```bash
# 1. Clone o repositório
git clone [https://github.com/Pablo-Cardoso-23/P4Practice.git](https://github.com/Pablo-Cardoso-23/P4Practice.git)
cd P4Practice

# 2. Crie e ative o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. (Opcional) Recrie/popule o banco SQLite local
python database/seed_datasets.py

# 5. Inicie a aplicação
streamlit run app.py
```

---

## Próximos Passos

* [x] Fluxo de navegação em camadas (Trilhas -> Seções -> Desafios)
* [x] Runners locais para SQL (SQLite) e Python (Pandas)
* [x] Painel consolidado de progresso e taxa de acerto
* [ ] Integração futura com modelo de IA local para feedback automático nas soluções

---

<div align="center">
  Desenvolvido por <a href="https://github.com/Pablo-Cardoso-23">Pablo Cardoso</a>
</div>
