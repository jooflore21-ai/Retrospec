# Retrospectiva (Missao 2) - Apache Cassandra

Banco de Dados II - UNOCHAPECO - Equipe 9. App de streaming de musica: cada reproducao e gravada sem atraso
e a retrospectiva do ano sai na hora.

## Como rodar (Windows + Docker Desktop)

```powershell
cd trabalho_final_retrospectiva
docker compose up -d                      # sobe o Cassandra (aguarde ~1-2 min: docker ps mostra "healthy")
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd py
python aplicar_schema.py ../cql/01_schema.cql
python gerar_dados.py                     # 30 usuarios, 300 musicas, ~4000 reproducoes em 2026
python smoke_test.py                      # confere ponta a ponta
python benchmark.py                       # tempos medios (RNF05) -> ../resultados_benchmark.md
cd ..
streamlit run app/painel.py               # painel da apresentacao (rodar na raiz do projeto)
```

Comandos da demo: `python simulador.py` (RF06), `python retrospectiva_cli.py u001`,
`python por_dia_cli.py m001`, `python pergunta4.py "Djavan"`.
`docker exec -it retrospectiva-cassandra cqlsh` abre o cqlsh; `cql/02_consultas_banca.cql` tem as consultas.

## Modelagem: uma tabela por pergunta

| Tabela | Particao | Agrupamento | Responde |
|---|---|---|---|
| usuarios | usuario_id | - | dados do usuario |
| musicas | musica_id | - | titulo, artista, genero, duracao |
| reproducoes_por_usuario | (usuario_id, ano_mes) | tocada_em DESC | ultimas N do mes (RF03) |
| contagem_musicas_por_usuario | (usuario_id, ano) | musica_id | top musicas (RF04) |
| contagem_artistas_por_usuario | (usuario_id, ano) | artista | top artistas e minutos (RF04) |
| reproducoes_por_musica_dia | musica_id | dia | tocadas por dia (RF05) |

Decisoes:
- **Particao por (usuario, mes)** no historico: limita o tamanho da particao e a consulta "ultimas 30 do mes" le uma particao so.
- **Counters** (`vezes`, `segundos`) em tabelas proprias: o Cassandra nao mistura counter com colunas comuns.
- **Top 5 no app**: o Cassandra nao ordena por counter; as particoes (usuario, ano) tem poucas centenas de linhas, entao ordenar em Python custa pouco.
- **Minutos totais** = soma dos `segundos` dos artistas / 60.
- **RF02**: batch comum para o historico + `BatchType.COUNTER` para os 3 contadores, ambos na mesma funcao (`Repositorio.registrar_reproducao`). Counter nao entra em batch com INSERT comum, e counters nao sao idempotentes (um retry pode contar duas vezes) - limitacao conhecida.
- **RNF**: 1 no (SimpleStrategy, RF=1); nenhum `ALLOW FILTERING`; todas as consultas usam prepared statements.

## Resultados de desempenho (RNF05)
Rodar `python benchmark.py` e colar a tabela de `resultados_benchmark.md` aqui:

Medido em 7/12/2026: Cassandra 5.0 em Docker (1 no, RF=1), 500 amostras por operacao, Windows 11.

| Operacao | Amostras | Media (ms) | Mediana (ms) | P95 (ms) | Max (ms) |
|---|---|---|---|---|---|
| Gravacao de reproducao (RF02) | 500 | 5.16 | 4.94 | 6.80 | 8.30 |
| Consulta de retrospectiva (RF04) | 500 | 7.21 | 6.20 | 14.08 | 29.33 |

No modo "Ao vivo" do painel a gravacao sustentou ~9,8 reproducoes/s com latencia media de ~5 ms.

## Painel (app/painel.py)
O cabecalho fixo tem dois modos: **Apresentacao** e **Demonstracao**.

- **Apresentacao** (tela inicial): paginas que rolam, na ordem do roteiro (abertura, banco, gravacao, ultimas 20, retrospectiva, musica por dia, Pergunta 4, desempenho, fechamento). Responde as perguntas da banca com dados ao vivo do Cassandra. Um indice lateral aparece ao passar o mouse na borda direita.
- **Demonstracao**: abas **Ao vivo** (simulador embutido; vazao, latencia, feed e retrospectiva em foco), **Retrospectiva** (minutos + top 5), **Musica por dia**, **Pergunta 4** (erro -> tabela nova -> consulta), **Desempenho** (benchmark com tabela e histograma) e **Arquitetura** (diagramas pergunta -> tabela).

Tema em `app/tema.py` (preto, laranja e osso; fontes Big Shoulders Display e Archivo em `app/fontes/`, sem depender de internet). Logo em `app/logo_retrospectiva.svg`.

## Roteiro da apresentacao
1. `docker ps` + `DESCRIBE TABLES` no cqlsh: banco funcionando, 6 tabelas e a ideia "uma tabela por pergunta".
2. Painel/CLI: inserir (RF01/RF02 pelo simulador), atualizar (contadores sobem a cada reproducao) e excluir (`DELETE` de uma reproducao no cqlsh - o historico muda, os contadores nao: dado derivado).
3. Perguntas da banca, nesta ordem: P1 ultimas 20 -> P2 retrospectiva -> P3 por dia na ultima semana -> P4 (`pergunta4.py`: mostra o erro e a nova tabela).
4. Fechar com os numeros do benchmark e a comparacao com o relacional que travou (escrita sem lock, contadores sem SUM em milhoes de linhas).

## Capturas de tela (entregavel)
Salvar em `prints/`: schema aplicado, seed, as 4 perguntas da banca, benchmark e painel (apresentacao e cada aba da demonstracao, em desktop; o painel tambem funciona no celular).
