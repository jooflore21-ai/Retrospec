"""Aplica um arquivo .cql via driver (funciona igual no Windows/PowerShell).
Uso: python aplicar_schema.py ../cql/01_schema.cql
"""
import re
import sys
from pathlib import Path

from config import conectar


def comandos(texto):
    texto = re.sub(r"--[^\n]*", "", texto)
    return [c.strip() for c in texto.split(";") if c.strip()]


def main():
    arquivo = Path(sys.argv[1] if len(sys.argv) > 1 else "../cql/01_schema.cql")
    cluster, session = conectar(keyspace=None)
    for cmd in comandos(arquivo.read_text(encoding="utf-8")):
        if cmd.upper().startswith("USE "):
            session.set_keyspace(cmd.split()[1])
            continue
        session.execute(cmd)
        print("OK:", " ".join(cmd.split())[:70])
    cluster.shutdown()


if __name__ == "__main__":
    main()
