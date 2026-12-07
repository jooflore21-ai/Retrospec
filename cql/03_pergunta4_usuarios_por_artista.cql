USE retrospectiva;

-- Pergunta 4, passo 1: tentar listar usuarios que ouviram um artista.
-- O Cassandra recusa (InvalidRequest: ... might involve data filtering ... ALLOW FILTERING),
-- pois 'artista' nao e chave de particao em nenhuma tabela de historico.
SELECT usuario_id FROM reproducoes_por_usuario WHERE artista = 'Djavan';

-- Passo 2: a tabela que precisa existir para essa pergunta
CREATE TABLE IF NOT EXISTS usuarios_por_artista (
  artista    text,
  usuario_id text,
  PRIMARY KEY ((artista), usuario_id)
);

-- Passo 3 (depois do preenchimento por py/pergunta4.py): agora a consulta funciona
SELECT usuario_id FROM usuarios_por_artista WHERE artista = 'Djavan';
