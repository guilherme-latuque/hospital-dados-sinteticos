-- Índices criados DEPOIS da carga (carga mais rápida).
-- Propositalmente enxutos: o projeto de SQL avançado vai mostrar
-- o "antes e depois" de tuning em cima desta base.
SET search_path TO hospital;

CREATE INDEX ix_atend_paciente      ON atendimento (paciente_id);
CREATE INDEX ix_atend_dh            ON atendimento (dh_atendimento);
CREATE INDEX ix_mov_atendimento     ON movimentacao_leito (atendimento_id);
CREATE INDEX ix_conta_atendimento   ON conta (atendimento_id);
CREATE INDEX ix_item_conta          ON conta_item (conta_id);

ANALYZE;
