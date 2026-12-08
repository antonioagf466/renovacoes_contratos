# -*- coding: utf-8 -*-
"""
Configuracao compartilhada pelos scripts do pipeline.
Le os caminhos do arquivo .env que fica na mesma pasta dos scripts.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

PASTA_PROJETO = Path(__file__).resolve().parent
load_dotenv(PASTA_PROJETO / ".env")


def caminho_env(nome):
    """Retorna a variavel do .env como Path. Encerra com mensagem clara se faltar."""
    valor = os.getenv(nome)
    if not valor:
        raise SystemExit(
            f"ERRO: variavel '{nome}' nao definida.\n"
            f"Copie o .env.example para .env (na pasta {PASTA_PROJETO}) e preencha."
        )
    return Path(valor)


# --- Etapa 1: cortador (antes do agente) ---
ARQUIVO_CSV_EM_TXT = caminho_env("ARQUIVO_CSV_EM_TXT")
PASTA_TXT_ENVIAR = caminho_env("PASTA_TXT_ENVIAR")

# --- Etapa 2: merge (depois do agente) ---
PASTA_TXTS_RESPOSTA = caminho_env("PASTA_TXTS_RESPOSTA")
PASTA_JSON = caminho_env("PASTA_JSON")
PASTA_LOGS = caminho_env("PASTA_LOGS")
