# Roteiro da apresentacao (08/12/2026) - Equipe 9, Missao 2 (Cassandra)

Ordem sugerida para 5 integrantes (~2 min cada). Trocar os nomes pelos reais.

## Antes de comecar (1 pessoa, 10 min antes)
```powershell
cd trabalho_final_retrospectiva
docker compose up -d            # esperar "healthy" em docker ps
.\.venv\Scripts\Activate.ps1
cd py ; python smoke_test.py ; cd ..
streamlit run app/painel.py     # deixar aberto em http://localhost:8501
```
O painel abre na **Apresentacao** (paginas que rolam, na mesma ordem deste roteiro). O botao **Demonstracao** no topo troca para as abas ao vivo. Abrir tambem um terminal com `docker exec -it retrospectiva-cassandra cqlsh -k retrospectiva`.

## Divisao
| # | Quem | O que mostra | Tempo |
|---|---|---|---|
| 1 | Integrante 1 | Banco funcionando e modelagem | 2 min |
| 2 | Integrante 2 | Inserir, atualizar, excluir + simulador (RF06) | 2-3 min |
| 3 | Integrante 3 | Perguntas 1 e 2 da banca | 2 min |
| 4 | Integrante 4 | Perguntas 3 e 4 da banca | 2-3 min |
| 5 | Integrante 5 | Desempenho, comparacao com o relacional, limitacoes | 2 min |

## 1. Banco funcionando e modelagem
- `docker ps` (container `retrospectiva-cassandra`, healthy). No cqlsh: `DESCRIBE TABLES;` (6 tabelas).
- Painel, **Apresentacao** (paginas "O banco" e "Gravacao") ou aba **Arquitetura** em Demonstracao: "no Cassandra o modelo nasce da pergunta; uma tabela por pergunta e os dados se repetem de proposito".
- Dizer: 1 no, RF=1 (RNF01); 30 usuarios, 300 musicas, 6.300+ reproducoes (RNF04; o numero cresce com os testes e aparece na abertura da Apresentacao).

## 2. Inserir, atualizar, excluir (+ simulador)
- No cqlsh, colar `cql/04_crud_demo.cql` por partes: INSERT do usuario, UPDATE do nome, INSERT de uma reproducao, DELETE da reproducao e do usuario.
- Painel, **Demonstracao > Ao vivo**: ligar "Simular trafego" (RF06). Mostrar vazao (~10/s), latencia (~5 ms) e os contadores subindo (atualizacao).
- Ponto de atencao: ao excluir uma reproducao, o historico muda mas os contadores **nao** (dado derivado).

## 3. Perguntas 1 e 2
- **P1** (ultimas 20 do mes): painel (Apresentacao, pagina "Ultimas 20", ou Demonstracao > Retrospectiva) ou `python retrospectiva_cli.py <usuario> --ultimas 20`. Dizer: le uma particao so `(usuario_id, ano_mes)`. RF03 pede 30: `--ultimas 30` tambem funciona.
- **P2** (retrospectiva): botao "Gerar retrospectiva" (Demonstracao > Retrospectiva) ou a pagina "Retrospectiva" da Apresentacao: top 5 musicas, top 5 artistas e minutos totais. O ranking e feito no app porque o Cassandra nao ordena por counter.
- O usuario e a musica sao os que a **banca escolher**: sabem trocar no painel (seletor "Usuario em foco" no cabecalho) ou no CLI.

## 4. Perguntas 3 e 4
- **P3** (musica por dia na ultima semana): painel (pagina "Por dia" da Apresentacao ou Demonstracao > Musica por dia) ou `python por_dia_cli.py <musica_id>`.
- **P4** (quem ouviu o artista X): painel (Demonstracao > Pergunta 4), passo 1 mostra o erro `InvalidRequest ... ALLOW FILTERING`; passo 2 cria `usuarios_por_artista (PK artista, usuario_id)`; passo 3 consulta. Dizer: "a tabela nao existia porque a pergunta nao estava prevista; no Cassandra se cria uma tabela nova para cada pergunta nova".

## 5. Desempenho e fechamento
- Painel (pagina "Desempenho" da Apresentacao ou Demonstracao > Desempenho; botao "Executar benchmark") ou o README: gravacao ~5-9 ms, retrospectiva ~7-15 ms de media (RNF05; varia com a maquina e o volume de dados).
- Contar a historia: o relacional travou somando milhoes de reproducoes; aqui a escrita nao tem lock e os contadores evitam `SUM` sobre milhoes de linhas.
- Limitacoes (falar antes que perguntem): counters nao sao idempotentes (retry pode contar duas vezes); 1 no nao demonstra replicacao; dados sinteticos.

## Perguntas provaveis da banca
- **Por que dois batches no RF02?** Counter nao pode ficar no mesmo batch que INSERT comum; sao dois batches na mesma funcao da aplicacao.
- **Por que particionar por (usuario, mes)?** Limita o tamanho da particao e a consulta "ultimas do mes" le uma so.
- **Por que nao usa ALLOW FILTERING?** Faria varredura; o desempenho seria imprevisivel. Em vez disso criamos tabelas por pergunta.
- **O que acontece se o Docker cair?** O volume `cassandra_data` preserva os dados.

## Se algo falhar na hora
- Painel nao abre: `streamlit run app/painel.py` na raiz do projeto.
- Erro de conexao: `docker ps`; se o container esta "starting", esperar ~1 min.
- Plano B: usar os CLIs em `py/` e as capturas em `prints/`.

## Entrega
Scripts: `cql/` e `py/`. Capturas: `prints/` (painel_00 a 06 no visual atual; terminal_01 a 09). Repositorio: https://github.com/jooflore21-ai/Retrospec
