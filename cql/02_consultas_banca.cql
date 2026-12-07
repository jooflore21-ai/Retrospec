-- Consultas da banca. Troque os valores pelos escolhidos pela banca.
USE retrospectiva;

-- Pergunta 1: ultimas 20 musicas do usuario neste mes (dezembro/2026)
SELECT tocada_em, titulo, artista, segundos_ouvidos
FROM reproducoes_por_usuario
WHERE usuario_id = 'u001' AND ano_mes = '2026-12'
LIMIT 20;

-- Pergunta 2: retrospectiva do usuario (o ranking e feito na aplicacao,
-- porque o Cassandra nao ordena por counter; as particoes sao pequenas)
SELECT musica_id, vezes, segundos FROM contagem_musicas_por_usuario
WHERE usuario_id = 'u001' AND ano = 2026;

SELECT artista, vezes, segundos FROM contagem_artistas_por_usuario
WHERE usuario_id = 'u001' AND ano = 2026;
-- minutos totais = soma(segundos dos artistas) / 60  -> py/retrospectiva_cli.py

-- Pergunta 3: quantas vezes a musica tocou por dia na ultima semana
SELECT dia, vezes FROM reproducoes_por_musica_dia
WHERE musica_id = 'm001' AND dia >= '2026-11-30' AND dia <= '2026-12-07';
