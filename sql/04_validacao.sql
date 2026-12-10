-- Checagens de consistência e perfil da base gerada.
SET search_path TO hospital;

\echo '1) Volume por tabela'
SELECT 'paciente' AS tabela, count(*) FROM paciente
UNION ALL SELECT 'atendimento', count(*) FROM atendimento
UNION ALL SELECT 'movimentacao_leito', count(*) FROM movimentacao_leito
UNION ALL SELECT 'conta', count(*) FROM conta
UNION ALL SELECT 'conta_item', count(*) FROM conta_item
UNION ALL SELECT 'leito (ativos)', count(*) FROM leito WHERE situacao = 'A';

\echo '2) Atendimentos por tipo e ano'
SELECT extract(year FROM dh_atendimento)::int AS ano,
       count(*) FILTER (WHERE tipo_atendimento = 'A') AS ambulatorial,
       count(*) FILTER (WHERE tipo_atendimento = 'U') AS urgencia,
       count(*) FILTER (WHERE tipo_atendimento = 'I') AS internacao,
       count(*) FILTER (WHERE tipo_atendimento = 'E') AS externo
FROM atendimento GROUP BY 1 ORDER BY 1;

\echo '3) Leito ocupado por dois pacientes ao mesmo tempo (esperado: 0)'
SELECT count(*) AS conflitos
FROM movimentacao_leito a
JOIN movimentacao_leito b
  ON a.leito_id = b.leito_id
 AND a.movimentacao_id < b.movimentacao_id
 AND tsrange(a.dh_entrada, a.dh_saida) && tsrange(b.dh_entrada, b.dh_saida);

\echo '4) Atendimento antes do cadastro ou do nascimento do paciente (esperado: 0)'
SELECT count(*) AS inconsistentes
FROM atendimento a JOIN paciente p USING (paciente_id)
WHERE a.dh_atendimento < p.dt_cadastro OR a.dh_atendimento::date < p.dt_nascimento;

\echo '5) Atendimento após óbito do paciente (esperado: 0)'
WITH obito AS (
  SELECT paciente_id, min(dh_alta) AS dh_obito FROM atendimento WHERE sn_obito GROUP BY 1)
SELECT count(*) AS inconsistentes
FROM atendimento a JOIN obito o USING (paciente_id)
WHERE a.dh_atendimento > o.dh_obito;

\echo '6) Conta diferente da soma dos itens (esperado: 0)'
SELECT count(*) AS divergentes
FROM conta c
JOIN (SELECT conta_id, sum(vl_total) AS soma FROM conta_item GROUP BY 1) i USING (conta_id)
WHERE abs(c.vl_total - i.soma) > 0.05;

\echo '7) Indicadores de internação por ano'
SELECT extract(year FROM a.dh_atendimento)::int AS ano,
       count(*) AS internacoes,
       round(avg(extract(epoch FROM a.dh_alta - a.dh_atendimento) / 86400)::numeric, 1) AS tmp_dias,
       round(100.0 * avg(a.sn_obito::int), 2) AS taxa_obito_pct
FROM atendimento a
WHERE a.tipo_atendimento = 'I' AND a.dh_alta IS NOT NULL
GROUP BY 1 ORDER BY 1;

\echo '8) Taxa de ocupação por tipo de acomodação no último ano'
WITH periodo AS (SELECT max(dh_entrada) - interval '365 days' AS ini, max(dh_entrada) AS fim
                 FROM movimentacao_leito),
leitos AS (SELECT tipo_acomodacao_id, count(*) AS qtd FROM leito WHERE situacao = 'A' GROUP BY 1)
SELECT t.nome, l.qtd AS leitos,
       round((100 * sum(extract(epoch FROM least(coalesce(m.dh_saida, p.fim), p.fim) - greatest(m.dh_entrada, p.ini)))
             / (l.qtd * extract(epoch FROM p.fim - p.ini)))::numeric, 1) AS ocupacao_pct
FROM movimentacao_leito m
JOIN leito lt USING (leito_id)
JOIN leitos l USING (tipo_acomodacao_id)
JOIN tipo_acomodacao t USING (tipo_acomodacao_id)
CROSS JOIN periodo p
WHERE m.dh_entrada < p.fim AND coalesce(m.dh_saida, p.fim) > p.ini
GROUP BY t.nome, l.qtd, p.ini, p.fim ORDER BY 1;

\echo '9) Faturamento e glosa por convênio'
SELECT cv.nome, count(*) AS contas,
       round(sum(c.vl_total) / 1e6, 2) AS faturado_milhoes,
       round(100 * sum(c.vl_glosa) / nullif(sum(c.vl_total), 0), 2) AS glosa_pct
FROM conta c JOIN convenio cv USING (convenio_id)
GROUP BY cv.nome ORDER BY 3 DESC;
