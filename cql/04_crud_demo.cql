-- INSERT (RF01): novo usuario
INSERT INTO usuarios (usuario_id, nome) VALUES ('u_demo', 'Usuario Demo');
-- UPDATE: corrige o nome
UPDATE usuarios SET nome = 'Demo Atualizado' WHERE usuario_id = 'u_demo';
SELECT usuario_id, nome FROM usuarios WHERE usuario_id = 'u_demo';
-- INSERT de uma reproducao no historico
INSERT INTO reproducoes_por_usuario (usuario_id, ano_mes, tocada_em, musica_id, titulo, artista, segundos_ouvidos) VALUES ('u_demo','2026-12','2026-12-07 20:00:00','m001','Musica Demo','Djavan',200);
SELECT tocada_em, titulo, artista FROM reproducoes_por_usuario WHERE usuario_id='u_demo' AND ano_mes='2026-12';
-- DELETE da reproducao e do usuario
DELETE FROM reproducoes_por_usuario WHERE usuario_id='u_demo' AND ano_mes='2026-12' AND tocada_em='2026-12-07 20:00:00';
DELETE FROM usuarios WHERE usuario_id = 'u_demo';
SELECT tocada_em, titulo FROM reproducoes_por_usuario WHERE usuario_id='u_demo' AND ano_mes='2026-12';
SELECT usuario_id FROM usuarios WHERE usuario_id = 'u_demo';
