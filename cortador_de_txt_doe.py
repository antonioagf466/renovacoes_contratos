# -*- coding: utf-8 -*-
"""
cortador_de_txt_doe.py

Divide o CSV do Diario Oficial (convertido em .txt pelo Power Automate Desktop)
em partes de ate TAMANHO_CORTE caracteres, para que cada mensagem enviada ao
agente do Copilot Studio fique dentro do limite de caracteres.

Formato esperado do arquivo de entrada:
    1a linha  -> nome do CSV de origem (ex.: doe_2026_08_25.csv)
    restante  -> conteudo do CSV

Cada parte gerada recebe na 1a linha o nome de origem com sufixo _parteN,
para manter a rastreabilidade ate o CSV original.
"""
import os
import sys

from config import ARQUIVO_CSV_EM_TXT, PASTA_TXT_ENVIAR

THRESHOLD = 1900      # limite maximo de caracteres por arquivo (com a linha do topo)
TAMANHO_CORTE = 1800  # tamanho alvo de cada parte (um pouco abaixo do threshold)


def limpar_pasta_saida(pasta):
    """Deleta todos os arquivos da pasta de saida."""
    if not os.path.exists(pasta):
        return
    arquivos = [f for f in os.listdir(pasta) if os.path.isfile(os.path.join(pasta, f))]
    if not arquivos:
        print("[LIMPEZA] Pasta de saida ja esta vazia.")
        return
    print(f"[LIMPEZA] Deletando {len(arquivos)} arquivo(s) da pasta de saida...")
    for nome in arquivos:
        caminho = os.path.join(pasta, nome)
        try:
            os.remove(caminho)
            print(f"  [OK] Deletado: {nome}")
        except Exception as e:
            print(f"  [ERRO] Erro ao deletar {nome}: {e}")
    print("[LIMPEZA] Concluida.\n")


def encontrar_ponto_de_corte(texto, limite):
    """Melhor ponto de corte sem quebrar palavras:
    1) ultima quebra de linha  2) ultimo espaco  3) limite bruto."""
    if len(texto) <= limite:
        return len(texto)
    pos_quebra = texto.rfind("\n", 0, limite)
    if pos_quebra != -1:
        return pos_quebra + 1
    pos_espaco = texto.rfind(" ", 0, limite)
    if pos_espaco != -1:
        return pos_espaco + 1
    return limite


def dividir_e_salvar(caminho_arquivo, pasta_destino, tamanho_corte):
    try:
        with open(caminho_arquivo, "r", encoding="utf-8") as f:
            conteudo = f.read()
    except UnicodeDecodeError:
        with open(caminho_arquivo, "r", encoding="latin-1") as f:
            conteudo = f.read()
        print("[AVISO] Arquivo lido como latin-1 (nao era UTF-8)")

    primeira_quebra = conteudo.find("\n")
    if primeira_quebra == -1:
        print("[AVISO] Arquivo contem apenas uma linha (nome de origem). Nada a dividir.")
        return

    nome_origem = conteudo[:primeira_quebra].strip()
    corpo = conteudo[primeira_quebra + 1:]
    nome_base_origem, ext_origem = os.path.splitext(nome_origem)
    extensao_txt = ".txt"

    print(f"Arquivo de origem indicado na 1a linha: '{nome_origem}'")
    print(f"Tamanho total do corpo: {len(corpo)} caracteres")

    # Cabe em uma mensagem so: copia sem dividir
    if len(conteudo) <= THRESHOLD:
        nome_saida_unico = f"{nome_base_origem}{extensao_txt}"
        caminho_saida = os.path.join(pasta_destino, nome_saida_unico)
        with open(caminho_saida, "w", encoding="utf-8") as f:
            f.write(conteudo)
        print(f"[COPIADO] '{nome_saida_unico}' - {len(conteudo)} chars (dentro do limite, sem divisao)")
        return

    partes = []
    restante = corpo
    while restante:
        ponto = encontrar_ponto_de_corte(restante, tamanho_corte)
        partes.append(restante[:ponto])
        restante = restante[ponto:]

    for idx, parte in enumerate(partes, start=1):
        novo_nome_origem = f"{nome_base_origem}_parte{idx}{ext_origem}"
        nome_parte_txt = f"{nome_base_origem}_parte{idx}{extensao_txt}"
        caminho_saida = os.path.join(pasta_destino, nome_parte_txt)

        with open(caminho_saida, "w", encoding="utf-8") as f:
            f.write(novo_nome_origem + "\n")
            f.write(parte)

        print(f"[CRIADO] '{nome_parte_txt}' - 1a linha: '{novo_nome_origem}' - {len(parte)} chars de corpo")

    print(f"-> Dividido em {len(partes)} partes.")


def main():
    if not os.path.isfile(ARQUIVO_CSV_EM_TXT):
        print(f"ERRO: Arquivo nao encontrado: {ARQUIVO_CSV_EM_TXT}")
        return

    os.makedirs(PASTA_TXT_ENVIAR, exist_ok=True)

    print(f"Processando: {ARQUIVO_CSV_EM_TXT}")
    print(f"Saida em: {PASTA_TXT_ENVIAR}")
    print("=" * 50)

    # Limpa a pasta de saida SEMPRE, antes de gerar os novos arquivos
    limpar_pasta_saida(PASTA_TXT_ENVIAR)

    dividir_e_salvar(ARQUIVO_CSV_EM_TXT, PASTA_TXT_ENVIAR, TAMANHO_CORTE)

    print("=" * 50)
    print("CONCLUIDO!")


if __name__ == "__main__":
    main()
    sys.exit(0)
