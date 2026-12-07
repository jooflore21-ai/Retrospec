"""Conexao com o Cassandra (1 no, via Docker em localhost:9042)."""
import os
import sys
import time

from cassandra.cluster import Cluster

HOST = os.getenv("CASSANDRA_HOST", "127.0.0.1")
PORT = int(os.getenv("CASSANDRA_PORT", "9042"))
KEYSPACE = "retrospectiva"
ANO = 2026


def _opcoes_cluster():
    opts = {}
    # Python 3.12+ removeu o asyncore; usa o reactor asyncio do driver.
    if sys.version_info >= (3, 12):
        try:
            from cassandra.io.asyncioreactor import AsyncioConnection
            opts["connection_class"] = AsyncioConnection
        except Exception:
            pass
    return opts


def conectar(keyspace=KEYSPACE, tentativas=20, espera=3):
    """Retorna (cluster, session). Tenta varias vezes: o Cassandra demora a subir."""
    ultimo_erro = None
    for _ in range(tentativas):
        try:
            cluster = Cluster([HOST], port=PORT, **_opcoes_cluster())
            session = cluster.connect(keyspace) if keyspace else cluster.connect()
            return cluster, session
        except Exception as e:  # noqa: BLE001
            ultimo_erro = e
            time.sleep(espera)
    raise RuntimeError(f"Nao consegui conectar em {HOST}:{PORT}: {ultimo_erro}")
