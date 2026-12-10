# Base hospitalar fictícia (PostgreSQL + Python)

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-numpy-150458?logo=pandas&logoColor=white)
![LGPD](https://img.shields.io/badge/LGPD-dados%20100%25%20sint%C3%A9ticos-2ea44f)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow)

Banco de dados hospitalar **100% sintético**, criado para servir de base aos projetos do meu portfólio de Engenharia de Dados e BI: SQL avançado e tuning, pipeline ETL para Data Warehouse e dashboards em Power BI.

A estrutura foi inspirada na minha experiência com sistemas de gestão hospitalar em produção, mas **nenhum dado real foi usado**. Nomes de tabelas e colunas são genéricos, o conjunto de colunas foi reduzido ao essencial e todos os registros são gerados por algoritmo a partir de uma semente fixa.

**Destaques**

- 19 tabelas com PKs, FKs e CHECKs, cobrindo cadastro, atendimento, ocupação de leitos e faturamento.
- Gerador vetorizado: 1,5 milhão de linhas em ~10 segundos, escalável para mais de 15 milhões.
- Regras de negócio validadas por SQL: nenhum leito com dois pacientes ao mesmo tempo, nada depois do óbito, conta igual à soma dos itens.

## Por que uma base fictícia?

Dados de saúde são dados pessoais sensíveis pela LGPD (art. 5º, II e art. 11). Em vez de anonimizar uma extração real, que sempre carrega risco de reidentificação, a base foi gerada do zero, com distribuições realistas:

| Princípio | Como aparece na base |
|---|---|
| Nada vem de produção | Pacientes, médicos, convênios e valores são inventados por código |
| Minimização | Só as colunas necessárias para as análises (de centenas no sistema original para ~20 por tabela) |
| Pseudonimização | O documento do paciente existe apenas como hash SHA-256 (`paciente.documento_hash`) |
| Reprodutibilidade | Mesma semente, mesma base: `--seed 42` |

## Modelo de dados

```mermaid
erDiagram
    PACIENTE ||--o{ ATENDIMENTO : possui
    CIDADE ||--o{ PACIENTE : reside
    ATENDIMENTO ||--o{ MOVIMENTACAO_LEITO : ocupa
    ATENDIMENTO ||--o| ATENDIMENTO : "origina (PS → internação)"
    LEITO ||--o{ MOVIMENTACAO_LEITO : recebe
    UNIDADE_INTERNACAO ||--o{ LEITO : agrupa
    TIPO_ACOMODACAO ||--o{ LEITO : classifica
    CONVENIO ||--o{ PLANO : oferece
    CONVENIO ||--o{ ATENDIMENTO : cobre
    PRESTADOR ||--o{ ATENDIMENTO : realiza
    ESPECIALIDADE ||--o{ PRESTADOR : atua
    CID ||--o{ ATENDIMENTO : diagnostica
    ATENDIMENTO ||--|| CONTA : gera
    CONTA ||--o{ CONTA_ITEM : contem
    PROCEDIMENTO ||--o{ CONTA_ITEM : cobra
```

### Tabelas principais

| Tabela | Conteúdo |
|---|---|
| `paciente` | Cadastro sintético: nome, sexo, nascimento, cidade, tipo sanguíneo, hash do documento |
| `atendimento` | Todo contato do paciente com o hospital. `tipo_atendimento`: **A** ambulatorial, **U** urgência, **I** internação, **E** externo (exames) |
| `movimentacao_leito` | Entrada e saída de leito em cada internação, com transferências (ex.: UTI → enfermaria) |
| `leito` | Leitos por unidade e tipo de acomodação, incluindo leitos desativados |
| `conta` / `conta_item` | Faturamento por atendimento: diárias, exames, materiais, cirurgias e glosa |

Tabelas de apoio: `cidade`, `estabelecimento`, `convenio`, `plano`, `especialidade`, `prestador`, `cid` (CID-10, classificação pública), `procedimento`, `origem_atendimento`, `carater_atendimento`, `motivo_alta`, `tipo_acomodacao`, `unidade_internacao`.

## O que torna os dados realistas

- **Proporções de um hospital geral de grande porte**: em média ~7 atendimentos por paciente no período, com poucos pacientes concentrando muitos atendimentos (distribuição lognormal).
- **Perfil por tipo de atendimento**: ambulatório só em horário comercial e quase nada no fim de semana; pronto-socorro 24 horas com pico à noite e mais movimento às segundas.
- **Sazonalidade e tendência**: crescimento de ~6% ao ano e aumento de urgências respiratórias no inverno (maio a julho), com mais pneumonia e bronquiolite.
- **Coerência clínica**: obstetrícia só para mulheres em idade fértil, pediatria para menores de 14 anos, UTI neonatal para recém-nascidos, CID compatível com a especialidade e o sexo.
- **Fluxo PS → internação**: cerca de 40% das internações nascem de uma urgência, ligada por `atendimento_pai_id`.
- **Leitos sem conflito**: a alocação respeita ocupação real; se não há leito livre, o paciente espera (e isso aparece no tempo entre a entrada e a admissão no leito).
- **Desfechos**: mortalidade maior em idosos e em quem passou por UTI; depois do óbito o paciente não tem novos atendimentos.
- **Faturamento**: preço da tabela de referência ajustado por convênio, contas abertas, fechadas e faturadas, e glosa maior no SUS.
- **Dados "em aberto" na data de corte**: internações em curso, contas abertas e leitos ocupados no último dia, como em uma base viva.

## Volumes (configuração padrão)

| Tabela | Linhas |
|---|---:|
| paciente | 50.000 |
| atendimento | ~336.000 |
| movimentacao_leito | ~33.000 |
| conta | ~336.000 |
| conta_item | ~1,5 milhão |
| leito | ~120 ativos |

O período padrão é de 01/01/2021 a 31/12/2025. Para testar desempenho com volumes maiores, aumente `--pacientes` (a quantidade de leitos e de médicos acompanha a escala). Com `--pacientes 500000` a base chega a ~3,4 milhões de atendimentos e ~15 milhões de itens de conta (cerca de 1,5 minuto para gerar).

## Como rodar

Pré-requisitos: Python 3.10+ e PostgreSQL 14+ (ou Docker).

```bash
# 1. Dependências
pip install -r requirements.txt

# 2. Gerar os CSVs (pasta ./dados, ~10 segundos)
python gerador/gerar_dados.py
#    opções: --pacientes 50000 --atend-por-paciente 7 --inicio 2021-01-01 --fim 2025-12-31 --seed 42

# 3. Subir o PostgreSQL (opcional, via Docker)
docker compose up -d

# 4. Criar o schema, carregar e indexar (a partir da raiz do projeto)
psql -h localhost -U portfolio -d hospital_ficticio -f sql/01_ddl.sql
psql -h localhost -U portfolio -d hospital_ficticio -f sql/03_carga.sql
psql -h localhost -U portfolio -d hospital_ficticio -f sql/02_indices.sql

# 5. Conferir a consistência
psql -h localhost -U portfolio -d hospital_ficticio -f sql/04_validacao.sql
```

Usando o Docker, os passos 4 e 5 também podem rodar dentro do contêiner: `docker exec -it hospital_ficticio psql -U portfolio -d hospital_ficticio -f sql/01_ddl.sql` (e assim por diante).

## Validação

O script `sql/04_validacao.sql` confere regras que qualquer base hospitalar precisa respeitar. Na configuração padrão todas retornam zero:

- nenhum leito ocupado por dois pacientes ao mesmo tempo (`tsrange` com operador `&&`);
- nenhum atendimento antes do cadastro ou do nascimento do paciente;
- nenhum atendimento depois do óbito do paciente;
- valor da conta igual à soma dos itens.

Ele também mostra os indicadores de perfil: atendimentos por tipo e ano, tempo médio de permanência (~5,5 dias), taxa de mortalidade hospitalar (~4%), taxa de ocupação por tipo de leito e glosa por convênio (3% a 5%).

## Estrutura do projeto

```
├── gerador/
│   ├── gerar_dados.py     # gerador (numpy + pandas, vetorizado)
│   └── referencias.py     # cadastros de apoio: convênios, CID, procedimentos, nomes
├── sql/
│   ├── 01_ddl.sql         # schema "hospital" com PKs, FKs e CHECKs
│   ├── 02_indices.sql     # índices mínimos, criados após a carga
│   ├── 03_carga.sql       # \copy dos CSVs
│   └── 04_validacao.sql   # checagens de consistência e perfil
├── docker-compose.yml
├── requirements.txt
└── LICENSE
```

## Próximos passos do portfólio

1. **SQL avançado**: views, procedures, window functions e um caso de tuning com plano de execução antes e depois (os índices de `02_indices.sql` são propositalmente enxutos).
2. **ETL para Data Warehouse**: modelo dimensional (fatos de atendimento, ocupação e faturamento) carregado com Apache Hop ou Python.
3. **Dashboard Power BI**: ocupação de leitos, tempo de permanência, perfil de atendimento e faturamento.

---

## Autor

**Guilherme Pinheiro Latuque**, Engenheiro de Dados e BI · [GitHub](https://github.com/guilherme-latuque) · [LinkedIn](https://linkedin.com/in/guilherme-pinheiro-latuque)

Licença MIT. Todos os nomes de pessoas, médicos, convênios e hospitais desta base são fictícios. Qualquer semelhança com pessoas reais é coincidência.
