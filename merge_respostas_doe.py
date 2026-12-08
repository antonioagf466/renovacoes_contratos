# -*- coding: utf-8 -*-
# ============================================================================
# merge_respostas_doe.py
# Le as respostas do agente do Copilot Studio (arquivos .txt), que contem
# um JSON ou "NAO RELEVANTE", junta tudo em um unico .json para o Power BI
# e move os .txt para a pasta de logs depois do processamento.
# ============================================================================
import re
import sys
import json
import shutil
from datetime import datetime

from config import PASTA_TXTS_RESPOSTA, PASTA_JSON, PASTA_LOGS

# Cercas de bloco de codigo Markdown (```json ... ```) que o agente as vezes devolve
_RE_CERCA = re.compile(r"^\s*```[a-zA-Z]*\s*|\s*```\s*$")


def limpar_resposta(texto):
    """Remove espacos e as cercas ```json / ``` em volta da resposta do agente."""
    return _RE_CERCA.sub("", texto.strip()).strip()


def main():
    print("=" * 60)
    print("  MERGE DE RESPOSTAS - DIARIO OFICIAL (RENOVACOES)")
    print("=" * 60)
    print()

    # 1. Verificar se a pasta de entrada existe
    if not PASTA_TXTS_RESPOSTA.exists():
        print(f"A pasta de entrada nao existe: {PASTA_TXTS_RESPOSTA}")
        print("  Verifique PASTA_TXTS_RESPOSTA no .env e tente novamente.")
        return

    # 2. Criar as pastas de saida e logs caso ainda nao existam
    PASTA_JSON.mkdir(parents=True, exist_ok=True)
    PASTA_LOGS.mkdir(parents=True, exist_ok=True)
    print(f"Pasta de entrada : {PASTA_TXTS_RESPOSTA}")
    print(f"Pasta de saida   : {PASTA_JSON}")
    print(f"Pasta de logs    : {PASTA_LOGS}")
    print()

    # 3. Listar todos os arquivos .txt na pasta de entrada
    arquivos_txt = sorted(PASTA_TXTS_RESPOSTA.glob("*.txt"))
    if not arquivos_txt:
        print("Nenhum arquivo .txt encontrado na pasta de entrada. Nada a processar.")
        return

    print(f"{len(arquivos_txt)} arquivo(s) .txt encontrado(s).")
    print()

    # 4. Processar cada arquivo .txt
    registros_consolidados = []
    arquivos_processados = []     # .txt com JSON valido
    arquivos_nao_relevantes = []  # .txt vazios, "NAO RELEVANTE" ou []
    arquivos_com_erro = []        # .txt que falharam no parse

    for arquivo in arquivos_txt:
        print(f"Processando: {arquivo.name} ... ", end="")
        try:
            conteudo = limpar_resposta(arquivo.read_text(encoding="utf-8-sig"))

            # Caso 1: arquivo vazio
            if not conteudo:
                print("vazio -> sera movido para logs.")
                arquivos_nao_relevantes.append(arquivo)
                continue

            # Caso 2: resposta "NAO RELEVANTE"
            if conteudo.upper() in ("NÃO RELEVANTE", "NAO RELEVANTE"):
                print("NAO RELEVANTE -> sera movido para logs.")
                arquivos_nao_relevantes.append(arquivo)
                continue

            # Caso 3: tentar parsear como JSON
            dados = json.loads(conteudo)

            if isinstance(dados, list):
                if len(dados) == 0:
                    print("JSON vazio [] -> sera movido para logs.")
                    arquivos_nao_relevantes.append(arquivo)
                    continue
                registros_consolidados.extend(dados)
                print(f"OK -> {len(dados)} registro(s) extraido(s).")
                arquivos_processados.append(arquivo)

            elif isinstance(dados, dict):
                registros_consolidados.append(dados)
                print("OK -> 1 registro extraido (objeto unico).")
                arquivos_processados.append(arquivo)

            else:
                print(f"formato inesperado ({type(dados).__name__}) -> ignorando.")
                arquivos_com_erro.append(arquivo)

        except json.JSONDecodeError as e:
            print(f"ERRO no parse JSON -> {e}")
            arquivos_com_erro.append(arquivo)
        except Exception as e:
            print(f"ERRO inesperado -> {e}")
            arquivos_com_erro.append(arquivo)

    print()

    # 5. Gravar o JSON consolidado (se houver registros)
    if registros_consolidados:
        agora = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        caminho_saida = PASTA_JSON / f"resultado_{agora}.json"
        try:
            with open(caminho_saida, "w", encoding="utf-8") as f:
                json.dump(registros_consolidados, f, ensure_ascii=False, indent=2)
            print("JSON consolidado salvo com sucesso!")
            print(f"  Arquivo : {caminho_saida}")
            print(f"  Total   : {len(registros_consolidados)} registro(s).")
            print()
        except Exception as e:
            print(f"Erro ao gravar o JSON consolidado: {e}")
            print("  Os arquivos .txt NAO serao movidos para evitar perda de dados.")
            return
    else:
        print("[INFO] Nenhum registro relevante encontrado. Nenhum JSON foi gerado.")
        print()

    # 6. Mover TODOS os .txt para a pasta de logs
    todos_arquivos = arquivos_processados + arquivos_nao_relevantes + arquivos_com_erro
    if todos_arquivos:
        print(f"Movendo {len(todos_arquivos)} arquivo(s) .txt para a pasta de logs...")
        for arquivo in todos_arquivos:
            try:
                destino = PASTA_LOGS / arquivo.name
                if destino.exists():
                    sufixo = datetime.now().strftime("%Y%m%d%H%M%S%f")
                    destino = PASTA_LOGS / f"{arquivo.stem}_{sufixo}{arquivo.suffix}"
                shutil.move(str(arquivo), str(destino))
                print(f"  [OK] Movido: {arquivo.name} -> {destino.name}")
            except Exception as e:
                print(f"  [ERRO] Erro ao mover {arquivo.name}: {e}")
        print()

    # 7. Resumo final
    print("=" * 60)
    print("  RESUMO")
    print("=" * 60)
    print(f"Arquivos lidos          : {len(arquivos_txt)}")
    print(f"Com dados validos       : {len(arquivos_processados)}")
    print(f"Nao relevantes/vazios   : {len(arquivos_nao_relevantes)}")
    print(f"Com erro                : {len(arquivos_com_erro)}")
    print(f"Registros consolidados  : {len(registros_consolidados)}")
    print(f"Movidos para logs       : {PASTA_LOGS}")
    print("=" * 60)


if __name__ == "__main__":
    main()
    sys.exit(0)
