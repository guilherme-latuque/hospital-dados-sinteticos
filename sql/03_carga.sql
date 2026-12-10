-- Carga dos CSVs gerados. Rode a partir da raiz do projeto:
--   psql -d hospital_ficticio -f sql/03_carga.sql
-- Os CSVs precisam estar na pasta ./dados (saída padrão do gerador).
\set ON_ERROR_STOP on
SET search_path TO hospital;


\echo Carregando cadastros de apoio...
\copy cidade               FROM 'dados/cidade.csv' WITH (FORMAT csv, HEADER true)
\copy estabelecimento      FROM 'dados/estabelecimento.csv' WITH (FORMAT csv, HEADER true)
\copy convenio             FROM 'dados/convenio.csv' WITH (FORMAT csv, HEADER true)
\copy plano                FROM 'dados/plano.csv' WITH (FORMAT csv, HEADER true)
\copy especialidade        FROM 'dados/especialidade.csv' WITH (FORMAT csv, HEADER true)
\copy prestador            FROM 'dados/prestador.csv' WITH (FORMAT csv, HEADER true)
\copy cid                  FROM 'dados/cid.csv' WITH (FORMAT csv, HEADER true)
\copy origem_atendimento   FROM 'dados/origem_atendimento.csv' WITH (FORMAT csv, HEADER true)
\copy carater_atendimento  FROM 'dados/carater_atendimento.csv' WITH (FORMAT csv, HEADER true)
\copy motivo_alta          FROM 'dados/motivo_alta.csv' WITH (FORMAT csv, HEADER true)
\copy tipo_acomodacao      FROM 'dados/tipo_acomodacao.csv' WITH (FORMAT csv, HEADER true)
\copy unidade_internacao   FROM 'dados/unidade_internacao.csv' WITH (FORMAT csv, HEADER true)
\copy leito                FROM 'dados/leito.csv' WITH (FORMAT csv, HEADER true)
\copy procedimento         FROM 'dados/procedimento.csv' WITH (FORMAT csv, HEADER true)

\echo Carregando pacientes e atendimentos...
\copy paciente             FROM 'dados/paciente.csv' WITH (FORMAT csv, HEADER true)
\copy atendimento          FROM 'dados/atendimento.csv' WITH (FORMAT csv, HEADER true)
\copy movimentacao_leito   FROM 'dados/movimentacao_leito.csv' WITH (FORMAT csv, HEADER true)

\echo Carregando faturamento...
\copy conta                FROM 'dados/conta.csv' WITH (FORMAT csv, HEADER true)
\copy conta_item           FROM 'dados/conta_item.csv' WITH (FORMAT csv, HEADER true)

\echo Carga concluída.
