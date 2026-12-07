-- Missao 2 - Retrospectiva (Apache Cassandra, 1 no)
-- Regra de ouro: cada tabela nasce de uma pergunta; os dados se repetem de proposito.

CREATE KEYSPACE IF NOT EXISTS retrospectiva
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE retrospectiva;

-- Cadastro (RF01)
CREATE TABLE IF NOT EXISTS usuarios (
  usuario_id text PRIMARY KEY,
  nome       text,
  email      text,
  cidade     text,
  criado_em  timestamp
);

CREATE TABLE IF NOT EXISTS musicas (
  musica_id   text PRIMARY KEY,
  titulo      text,
  artista     text,
  genero      text,
  duracao_seg int
);

-- Pergunta: quais as ultimas N musicas que o usuario ouviu no mes? (RF03)
CREATE TABLE IF NOT EXISTS reproducoes_por_usuario (
  usuario_id       text,
  ano_mes          text,
  tocada_em        timestamp,
  musica_id        text,
  titulo           text,
  artista          text,
  segundos_ouvidos int,
  PRIMARY KEY ((usuario_id, ano_mes), tocada_em)
) WITH CLUSTERING ORDER BY (tocada_em DESC);

-- Pergunta: top musicas do ano do usuario (RF04)
CREATE TABLE IF NOT EXISTS contagem_musicas_por_usuario (
  usuario_id text,
  ano        int,
  musica_id  text,
  vezes      counter,
  segundos   counter,
  PRIMARY KEY ((usuario_id, ano), musica_id)
);

-- Pergunta: top artistas e minutos totais do ano do usuario (RF04)
CREATE TABLE IF NOT EXISTS contagem_artistas_por_usuario (
  usuario_id text,
  ano        int,
  artista    text,
  vezes      counter,
  segundos   counter,
  PRIMARY KEY ((usuario_id, ano), artista)
);

-- Pergunta: quantas vezes a musica tocou em cada dia? (RF05)
CREATE TABLE IF NOT EXISTS reproducoes_por_musica_dia (
  musica_id text,
  dia       date,
  vezes     counter,
  PRIMARY KEY ((musica_id), dia)
);
