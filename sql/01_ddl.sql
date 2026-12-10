-- =====================================================================
-- Base hospitalar fictícia para portfólio
-- PostgreSQL 14+
-- Nenhum dado real: estrutura inspirada em um ERP hospitalar, com nomes
-- genéricos e conjunto reduzido de colunas.
-- =====================================================================

DROP SCHEMA IF EXISTS hospital CASCADE;
CREATE SCHEMA hospital;
SET search_path TO hospital;

-- ---------------------------------------------------------------------
-- Cadastros de apoio (dimensões de referência)
-- ---------------------------------------------------------------------

CREATE TABLE estabelecimento (
    estabelecimento_id  SMALLINT     PRIMARY KEY,
    nome                VARCHAR(100) NOT NULL,
    cidade_id           INTEGER      NOT NULL
);

CREATE TABLE cidade (
    cidade_id   INTEGER      PRIMARY KEY,
    nome        VARCHAR(100) NOT NULL,
    uf          CHAR(2)      NOT NULL
);

ALTER TABLE estabelecimento
    ADD CONSTRAINT fk_estab_cidade FOREIGN KEY (cidade_id) REFERENCES cidade;

CREATE TABLE convenio (
    convenio_id   SMALLINT     PRIMARY KEY,
    nome          VARCHAR(60)  NOT NULL,
    tipo          VARCHAR(12)  NOT NULL
                  CHECK (tipo IN ('SUS', 'CONVENIO', 'PARTICULAR')),
    fator_preco   NUMERIC(4,2) NOT NULL   -- multiplicador sobre a tabela de referência
);

CREATE TABLE plano (
    plano_id     SMALLINT    PRIMARY KEY,
    convenio_id  SMALLINT    NOT NULL REFERENCES convenio,
    nome         VARCHAR(60) NOT NULL
);

CREATE TABLE especialidade (
    especialidade_id  SMALLINT    PRIMARY KEY,
    nome              VARCHAR(60) NOT NULL
);

CREATE TABLE prestador (
    prestador_id      INTEGER      PRIMARY KEY,
    nome              VARCHAR(120) NOT NULL,
    registro_conselho VARCHAR(20)  NOT NULL,   -- fictício, prefixo FIC
    especialidade_id  SMALLINT     NOT NULL REFERENCES especialidade,
    ativo             BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE cid (
    cid_codigo  VARCHAR(6)   PRIMARY KEY,      -- CID-10 (classificação pública)
    descricao   VARCHAR(150) NOT NULL,
    capitulo    VARCHAR(80)  NOT NULL
);

CREATE TABLE origem_atendimento (
    origem_id  SMALLINT    PRIMARY KEY,
    nome       VARCHAR(40) NOT NULL
);

CREATE TABLE carater_atendimento (
    carater_id  SMALLINT    PRIMARY KEY,
    nome        VARCHAR(30) NOT NULL
);

CREATE TABLE motivo_alta (
    motivo_alta_id  SMALLINT    PRIMARY KEY,
    nome            VARCHAR(50) NOT NULL,
    sn_obito        BOOLEAN     NOT NULL DEFAULT FALSE
);

CREATE TABLE tipo_acomodacao (
    tipo_acomodacao_id  SMALLINT    PRIMARY KEY,
    nome                VARCHAR(40) NOT NULL,
    sn_uti              BOOLEAN     NOT NULL DEFAULT FALSE
);

CREATE TABLE unidade_internacao (
    unidade_id          SMALLINT    PRIMARY KEY,
    estabelecimento_id  SMALLINT    NOT NULL REFERENCES estabelecimento,
    nome                VARCHAR(60) NOT NULL,
    tipo_acomodacao_id  SMALLINT    NOT NULL REFERENCES tipo_acomodacao
);

CREATE TABLE leito (
    leito_id            INTEGER     PRIMARY KEY,
    unidade_id          SMALLINT    NOT NULL REFERENCES unidade_internacao,
    tipo_acomodacao_id  SMALLINT    NOT NULL REFERENCES tipo_acomodacao,
    codigo              VARCHAR(12) NOT NULL,
    sexo_permitido      CHAR(1)     NOT NULL CHECK (sexo_permitido IN ('M', 'F', 'A')),
    situacao            CHAR(1)     NOT NULL CHECK (situacao IN ('A', 'I')),  -- Ativo / Inativo
    dt_ativacao         DATE        NOT NULL,
    dt_desativacao      DATE,
    CONSTRAINT uq_leito_codigo UNIQUE (unidade_id, codigo)
);

CREATE TABLE procedimento (
    procedimento_codigo  VARCHAR(10)   PRIMARY KEY,
    descricao            VARCHAR(120)  NOT NULL,
    grupo                VARCHAR(30)   NOT NULL,  -- CONSULTA, EXAME, DIARIA, MATMED, CIRURGIA, TAXA
    valor_referencia     NUMERIC(12,2) NOT NULL
);

-- ---------------------------------------------------------------------
-- Paciente (dados pessoais 100% sintéticos; documento só como hash)
-- ---------------------------------------------------------------------

CREATE TABLE paciente (
    paciente_id      INTEGER      PRIMARY KEY,
    nome             VARCHAR(200) NOT NULL,
    nome_social      VARCHAR(200),
    sexo             CHAR(1)      NOT NULL CHECK (sexo IN ('M', 'F')),
    dt_nascimento    DATE         NOT NULL,
    estado_civil     CHAR(1)      CHECK (estado_civil IN ('S', 'C', 'D', 'V', 'U')),
    tipo_sanguineo   VARCHAR(3),
    cidade_id        INTEGER      REFERENCES cidade,
    documento_hash   CHAR(64)     NOT NULL,   -- SHA-256 de um documento fictício (pseudonimização)
    dt_cadastro      TIMESTAMP    NOT NULL,
    ativo            BOOLEAN      NOT NULL DEFAULT TRUE
);

-- ---------------------------------------------------------------------
-- Atendimento (ambulatorial, urgência, internação, externo)
-- ---------------------------------------------------------------------

CREATE TABLE atendimento (
    atendimento_id       BIGINT     PRIMARY KEY,
    paciente_id          INTEGER    NOT NULL REFERENCES paciente,
    estabelecimento_id   SMALLINT   NOT NULL REFERENCES estabelecimento,
    tipo_atendimento     CHAR(1)    NOT NULL
                         CHECK (tipo_atendimento IN ('A', 'U', 'I', 'E')),
                         -- A=Ambulatorial U=Urgência I=Internação E=Externo (exames)
    dh_atendimento       TIMESTAMP  NOT NULL,
    dh_alta              TIMESTAMP,              -- nulo = paciente ainda em atendimento
    convenio_id          SMALLINT   NOT NULL REFERENCES convenio,
    plano_id             SMALLINT   REFERENCES plano,
    prestador_id         INTEGER    REFERENCES prestador,
    especialidade_id     SMALLINT   REFERENCES especialidade,
    cid_principal        VARCHAR(6) REFERENCES cid,
    origem_id            SMALLINT   REFERENCES origem_atendimento,
    carater_id           SMALLINT   REFERENCES carater_atendimento,
    motivo_alta_id       SMALLINT   REFERENCES motivo_alta,
    leito_id             INTEGER    REFERENCES leito,    -- último leito (internação)
    atendimento_pai_id   BIGINT     REFERENCES atendimento,
    classificacao_risco  VARCHAR(10)
                         CHECK (classificacao_risco IN ('VERMELHO','LARANJA','AMARELO','VERDE','AZUL')),
    sn_obito             BOOLEAN    NOT NULL DEFAULT FALSE,
    CONSTRAINT ck_alta_apos_entrada CHECK (dh_alta IS NULL OR dh_alta >= dh_atendimento)
);

-- Movimentação de leitos (admissão e transferências durante a internação)
CREATE TABLE movimentacao_leito (
    movimentacao_id  BIGINT     PRIMARY KEY,
    atendimento_id   BIGINT     NOT NULL REFERENCES atendimento,
    leito_id         INTEGER    NOT NULL REFERENCES leito,
    tipo_movimento   VARCHAR(15) NOT NULL CHECK (tipo_movimento IN ('ADMISSAO', 'TRANSFERENCIA')),
    dh_entrada       TIMESTAMP  NOT NULL,
    dh_saida         TIMESTAMP,
    CONSTRAINT ck_mov_periodo CHECK (dh_saida IS NULL OR dh_saida >= dh_entrada)
);

-- ---------------------------------------------------------------------
-- Faturamento
-- ---------------------------------------------------------------------

CREATE TABLE conta (
    conta_id        BIGINT        PRIMARY KEY,
    atendimento_id  BIGINT        NOT NULL REFERENCES atendimento,
    convenio_id     SMALLINT      NOT NULL REFERENCES convenio,
    status          VARCHAR(10)   NOT NULL CHECK (status IN ('ABERTA', 'FECHADA', 'FATURADA')),
    dt_fechamento   DATE,
    vl_total        NUMERIC(14,2) NOT NULL DEFAULT 0,
    vl_glosa        NUMERIC(14,2) NOT NULL DEFAULT 0
);

CREATE TABLE conta_item (
    conta_item_id        BIGINT        PRIMARY KEY,
    conta_id             BIGINT        NOT NULL REFERENCES conta,
    procedimento_codigo  VARCHAR(10)   NOT NULL REFERENCES procedimento,
    dh_lancamento        TIMESTAMP     NOT NULL,
    quantidade           NUMERIC(10,2) NOT NULL,
    vl_unitario          NUMERIC(12,2) NOT NULL,
    vl_total             NUMERIC(14,2) NOT NULL
);

COMMENT ON SCHEMA hospital IS 'Base hospitalar 100% fictícia para portfólio (LGPD)';
COMMENT ON COLUMN paciente.documento_hash IS 'SHA-256 de documento sintético. Demonstra pseudonimização: o documento original nunca é armazenado.';
COMMENT ON COLUMN atendimento.tipo_atendimento IS 'A=Ambulatorial, U=Urgência, I=Internação, E=Externo';
