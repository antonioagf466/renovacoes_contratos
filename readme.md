# 📑 Renovações de Contratos no DOE com IA — AGERGS

> Pipeline que lê as publicações do **Diário Oficial do Estado do RS (DOE)**, usa um
> **agente de IA no Copilot Studio** para identificar renovações e termos aditivos de
> contratos, consolida as respostas em **JSON** com Python e alimenta o
> **dashboard de Contratos no Power BI**. Roda **automaticamente todos os dias às 9h**.

> [!IMPORTANT]
> **Todos os dados utilizados neste projeto são públicos, e seu uso neste portfólio foi autorizado pela AGERGS.**
> Nenhuma informação sigilosa ou pessoal é exibida.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Power Automate](https://img.shields.io/badge/Power%20Automate-cloud%20%2B%20desktop-0066FF?logo=powerautomate&logoColor=white)
![Copilot Studio](https://img.shields.io/badge/Copilot%20Studio-agente%20de%20IA-7B3FE4)
![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?logo=powerbi&logoColor=black)
![Execução](https://img.shields.io/badge/execução-diária%209h-informational)
![Status](https://img.shields.io/badge/status-em%20produção-success)

---

## 📌 Sumário

- [Contexto e problema](#-contexto-e-problema)
- [Solução](#-solução)
- [Arquitetura do pipeline](#-arquitetura-do-pipeline)
- [Orquestração e agendamento](#-orquestração-e-agendamento)
- [Fluxo no Power Automate Desktop](#-fluxo-no-power-automate-desktop)
- [Agente de IA no Copilot Studio](#-agente-de-ia-no-copilot-studio)
- [Scripts Python](#-scripts-python)
- [Saída e integração com o Power BI](#-saída-e-integração-com-o-power-bi)
- [Desafios reais e como foram resolvidos](#-desafios-reais-e-como-foram-resolvidos)
- [Como executar](#-como-executar)
- [Estrutura do repositório](#-estrutura-do-repositório)
- [Melhorias futuras](#-melhorias-futuras)
- [Aprendizados](#-aprendizados)
- [Autor](#-autor)

---

## 🎯 Contexto e problema

O dashboard de Contratos da AGERGS usa os dados do **LicitaCon (TCE-RS)**. Só que as
**renovações e os termos aditivos** de cada contrato são publicados primeiro no
**Diário Oficial do Estado**, e acompanhar isso era um trabalho manual:

- 📰 O DOE publica dezenas de matérias por dia, e só uma pequena parte é renovação de contrato;
- 🔎 Cada publicação tinha que ser lida para saber se era uma **renovação de fato**, ou só um reajuste, uma nomeação de fiscal, uma rescisão ou uma cláusula que *permite* renovar;
- ✍️ Depois era preciso copiar o número do contrato, o nome do aditivo, o valor, a vigência e o link para o painel.

Não dava para resolver com busca por palavra-chave: "contrato", "vigência" e "aditivo"
aparecem em muitas publicações que **não** são renovações. O problema pedia
**interpretação de texto**.

---

## 💡 Solução

Um pipeline automatizado em quatro etapas, executado **uma vez por dia, às 9h**:

1. **Coleta:** um fluxo do Power Automate Desktop (`DTI - Extrator DOE RS`) salva as publicações do DOE em CSV;
2. **Preparação:** o fluxo `Renovacao_Contrato_DOE` pega o CSV mais recente e um script Python divide o conteúdo em **pedaços que cabem no limite de mensagem** do agente;
3. **Extração com IA:** cada pedaço é enviado a um **agente do Copilot Studio**, que responde com um **JSON** das renovações encontradas ou com `NÃO RELEVANTE`;
4. **Consolidação:** outro script Python junta todas as respostas em um **único JSON com data e hora no nome**, que o **Power BI** lê direto da pasta.

Resultado: as renovações publicadas no DOE aparecem no painel **no mesmo dia**, sem
ninguém precisar ler o Diário Oficial.

---

## 🧱 Arquitetura do pipeline

```mermaid
flowchart TD
    T[☁️ Fluxo de nuvem<br/>Recorrência diária às 9h] --> U{PAD unattended}
    U -- sucesso --> D
    U -- falha: VM em uso --> V[PAD attended<br/>fallback]
    V --> D

    A[🌐 Diário Oficial do RS] --> B[PAD: DTI - Extrator DOE RS]
    B --> C[📄 CSVs na pasta automacao_Doe]
    C --> D[PAD: Renovacao_Contrato_DOE<br/>pega o CSV mais recente]

    D --> E[csv_da_vez.txt<br/>1a linha = nome do CSV]
    E --> F[🐍 cortador_de_txt_doe.py<br/>pedaços de até 1.800 caracteres]
    F --> G[📂 txt_enviar]

    G --> H{Para cada pedaço}
    H --> I[🤖 Agente Copilot Studio<br/>processador de renovação de contrato]
    I --> J[📂 txts_resposta<br/>JSON ou NÃO RELEVANTE]

    J --> K[🐍 merge_respostas_doe.py]
    K --> L[💾 resultado_AAAA_MM_DD_HH_MM_SS.json]
    K --> M[🗂️ logs<br/>respostas já processadas]

    L --> N[📊 Power BI: Power Query<br/>1 linha por contrato, a mais recente]
    N --> O[Dashboard de Contratos]
```

---

## ⏰ Orquestração e agendamento

O fluxo do desktop não é agendado na própria máquina. Quem dispara é um **fluxo de nuvem
do Power Automate**, com três ações:

| # | Ação | Função |
|---|---|---|
| 1 | **Recurrence** | Dispara todos os dias às 9h |
| 2 | **Run a flow built with Power Automate for desktop** (modo *unattended*) | Executa o fluxo na VM sem precisar de sessão aberta |
| 3 | **Run a flow built with Power Automate for desktop** (modo *attended*) | Só roda **se a ação 2 falhar** (configurado em *Configure run after*) |

**Por que o fallback?** O modo *unattended* precisa que **ninguém esteja logado na VM**.
Se alguém estiver usando a máquina no horário do disparo, a execução *unattended* falha.
Nesse caso, a ação seguinte roda o mesmo fluxo em modo *attended*, aproveitando a sessão
aberta. Assim a coleta do dia **não é perdida** por causa de um uso pontual da VM.

```mermaid
flowchart LR
    R[Recurrence<br/>9h] --> UA[Run desktop flow<br/>unattended]
    UA -- falhou --> AT[Run desktop flow<br/>attended]
    UA -- sucesso --> FIM[✅ Fim]
    AT --> FIM
```

---

## 🔄 Fluxo no Power Automate Desktop

O fluxo `Renovacao_Contrato_DOE` orquestra o pipeline na VM. Os caminhos ficam em variáveis
no topo, então trocar de máquina significa mudar só essas linhas.

![Fluxo no PAD: variáveis, leitura do CSV e cortador](imagens/pad_fluxo_parte1.png)

| Etapa | Ações | O que faz |
|---|---|---|
| **Configuração** | 1 a 7 | Define o caminho do Python, a pasta de trabalho, os scripts e as pastas do pipeline |
| **Leitura do CSV** | 8 a 10 | Lista os CSVs em ordem decrescente de nome, pega o **mais recente** (`Files[0]`) e grava em `csv_da_vez.txt`, com o **nome do CSV na 1ª linha** |
| **Corte** | 11 | Roda o `cortador_de_txt_doe.py` pelo PowerShell |
| **Envio ao agente** | 12 a 20 | Para cada pedaço, envia o texto ao agente e grava a resposta em `resposta_ai_<data_hora>.txt` |
| **Consolidação** | 21 | Roda o `merge_respostas_doe.py` |

![Fluxo no PAD: loop de envio ao agente e merge](imagens/pad_fluxo_parte2.png)

Os scripts são chamados assim pelo PowerShell:

```powershell
$env:PYTHONIOENCODING = "utf-8"
Set-Location "%pastaDeTrabalho%"
& "%pathPython%" "%codigo1%"
```

> O `Set-Location` e o `PYTHONIOENCODING` não estão ali por acaso. Os dois resolveram
> problemas reais, explicados em [Desafios reais](#-desafios-reais-e-como-foram-resolvidos).

A chamada ao agente usa a ação **Execute Agent and wait** do conector do Copilot Studio,
que retorna a resposta no campo `lastResponse`.

---

## 🤖 Agente de IA no Copilot Studio

O agente **processador de renovação de contrato** recebe um pedaço do CSV e decide o que
é renovação efetiva.

![Agente no Copilot Studio](imagens/agente_copilot_studio.png)

### O que o prompt define

| Bloco | Conteúdo |
|---|---|
| **Entrada** | CSV separado por `\|`. 1ª linha = nome do arquivo, 2ª = cabeçalho, demais = dados |
| **Objetivo** | Encontrar renovação, prorrogação, extensão de prazo, nova vigência ou termo aditivo |
| **Descartar** | Contrato novo, licitação, homologação, reajuste ou apostilamento sem renovação, rescisão, nomeação de gestor ou fiscal, cláusula que só *permite* renovar |
| **Campos** | `id_contrato`, `nome`, `valor`, `vigencia`, `link` |
| **Fidelidade** | Preservar valores e vigências **exatamente como aparecem**, sem calcular nem deduzir. Usar `null` quando não houver |
| **Saída** | **Somente** o array JSON ou o texto `NÃO RELEVANTE`. Sem markdown, sem bloco de código, nunca `[]` |

<details>
<summary><b>Ver o prompt completo</b></summary>

```text
Você é um agente de extração de dados.

Entrada:
- CSV delimitado por "|".
- Primeira linha = nome do arquivo.
- Segunda linha = cabeçalho.
- Demais linhas = dados.

Antes de analisar:
- Se não existirem linhas de dados, responda exatamente:
NÃO RELEVANTE

Objetivo:
Encontrar publicações referentes à renovação, prorrogação, extensão de prazo, nova vigência ou termo aditivo de contratos.

Considerar termos como:
contrato, termo aditivo, aditivo, aditamento, renovação, renovar, renovado, prorrogação, prorrogar, prorrogado, vigência, extensão de prazo, continuidade contratual, extrato de aditivo, súmula de aditivo.

Ignorar HTML.

Descartar:
- contrato novo
- licitação
- adjudicação
- homologação
- ata de registro de preços sem renovação
- reajuste sem renovação
- apostilamento sem renovação
- rescisão
- cancelamento
- suspensão
- penalidade
- nomeação de gestor ou fiscal
- possibilidade futura de renovação
- cláusula permitindo renovação
- qualquer publicação sem renovação efetivamente realizada

Para cada renovação encontrada extrair:

"id_contrato"
Número ou identificador do contrato renovado. Priorizar número do contrato. Não confundir com processo, pregão, licitação, protocolo ou termo aditivo.

"nome"
Nome da renovação exatamente como aparece.
Exemplos:
Primeira vigência
Segunda vigência
Terceira vigência
Primeira renovação
Segundo termo aditivo
Terceiro termo aditivo
Não deduzir.
Se não informado usar null.

"valor"
Valor associado à renovação.
Preservar exatamente como aparece.
Não calcular.
Se não existir usar null.

"vigencia"
Período ou duração da renovação.
Exemplos:
01/01/2026 a 31/12/2026
12 meses
até 31/12/2026
por mais 12 meses
Preservar exatamente como aparece.
Não calcular.
Se não existir usar null.

"link"
Valor da coluna de link/URL/publicação.
Preservar exatamente como aparece.
Se não existir usar null.

Regras:
- Ler o registro inteiro.
- Se houver múltiplos contratos gerar um objeto para cada contrato.
- Não inventar dados.
- Não associar valores ou vigências quando houver dúvida.
- Usar null quando necessário.
- Não gerar objetos duplicados.
- Descartar registros sem id_contrato.
- Se nenhum registro válido existir responder apenas:
NÃO RELEVANTE

Saída:
Retornar exclusivamente JSON válido ou NÃO RELEVANTE.

Exemplo:
[
  {
    "id_contrato":"055/2024",
    "nome":"Terceira vigência",
    "valor":"R$ 120.000,00",
    "vigencia":"01/01/2026 a 31/12/2026",
    "link":"https://..."
  }
]

Nunca adicionar texto antes ou depois do JSON.
Nunca retornar [].
Se não houver resultado retornar NÃO RELEVANTE.

IMPORTANTE:
A resposta deve conter APENAS o array JSON ou o texto NÃO RELEVANTE.
NUNCA utilize markdown.
NUNCA utilize blocos de código.
NUNCA utilize \json.
NUNCA utilize \.
O primeiro caractere da resposta deve ser "[" quando houver resultado.
O último caractere da resposta deve ser "]" quando houver resultado.
```

</details>

### Decisões de design do prompt

- **Lista explícita do que descartar:** o maior risco não era deixar de achar renovações, era classificar como renovação o que **não** é. Por isso o prompt lista os falsos positivos mais comuns.
- **Preservar o texto original:** valores e vigências vêm como aparecem no DOE (ex.: `12 (doze) meses, a contar de 30 de novembro de 2026`). A IA **não calcula datas**, o que evita erros silenciosos.
- **Contrato de saída rígido:** como a resposta é lida por código, o formato tem que ser previsível. O primeiro caractere é `[` ou a resposta é exatamente `NÃO RELEVANTE`.
- **Defesa em profundidade:** mesmo com o prompt proibindo markdown, o script de merge **também** remove as cercas ```` ```json ````. Um lado não depende do outro estar perfeito.

---

## 🐍 Scripts Python

### `cortador_de_txt_doe.py`: preparação para a IA

Divide o `csv_da_vez.txt` em pedaços que cabem no limite de uma mensagem para o agente.

- **Limites:** se o arquivo inteiro tem até **1.900** caracteres, é copiado sem dividir. Senão, é cortado em partes de até **1.800** caracteres;
- **Corte inteligente:** procura a última **quebra de linha** antes do limite; se não houver, o último **espaço**; só em último caso corta no limite bruto. Assim nenhuma publicação é partida no meio de uma palavra;
- **Rastreabilidade:** cada parte recebe na 1ª linha o nome do CSV de origem com sufixo (`doe_xxx_parte3.csv`), então toda resposta da IA pode ser ligada ao arquivo que a gerou;
- **Pasta limpa a cada execução:** a pasta de saída é esvaziada antes, para não reenviar pedaços antigos ao agente;
- **Encoding:** tenta UTF-8 e, se falhar, lê como latin-1.

### `merge_respostas_doe.py`: consolidação

Lê todas as respostas do agente e gera um único JSON.

| Resposta do agente | O que acontece |
|---|---|
| Array JSON com registros | Registros entram no consolidado |
| Objeto JSON único | Entra como 1 registro |
| `NÃO RELEVANTE`, vazio ou `[]` | Ignorado |
| JSON inválido | Contado como erro, sem derrubar o processo |

- **Limpeza da resposta:** remove as cercas ```` ```json ```` que a IA às vezes devolve, mesmo instruída a não usar;
- **Saída com data e hora:** `resultado_AAAA_MM_DD_HH_MM_SS.json`, nunca sobrescreve uma execução anterior;
- **Segurança:** se o JSON não puder ser gravado, as respostas **não são movidas**, para não perder dados;
- **Auditoria:** todas as respostas, inclusive as com erro, vão para a pasta `logs`, com sufixo se o nome já existir.

### `config.py`: configuração por `.env`

Os dois scripts leem os caminhos de um `.env` na própria pasta, com `python-dotenv`.
Se faltar alguma variável, o script para logo no início com uma mensagem clara.

---

## 📊 Saída e integração com o Power BI

Exemplo real de um JSON gerado pelo pipeline, com dois aditivos publicados no DOE:

![JSON consolidado gerado pelo pipeline](imagens/json_resultado.png)

```json
[
  {
    "id_contrato": "03/2024",
    "nome": "Primeiro Termo Aditivo",
    "valor": null,
    "vigencia": "28/11/2026 a 27/11/2028",
    "link": "https://www.diariooficial.rs.gov.br/materia?id=1511979"
  },
  {
    "id_contrato": "06/2023",
    "nome": "Terceiro Termo Aditivo",
    "valor": "R$ 24.424,12",
    "vigencia": "12 (doze) meses, a contar de 30 de novembro de 2026",
    "link": "https://www.diariooficial.rs.gov.br/materia?id=1511909"
  }
]
```

Repare que o primeiro aditivo veio com `"valor": null`: a publicação não informava valor,
e o agente **não inventou** um.

### Power Query

O Power BI lê **todos os JSONs da pasta**, atuais e futuros, e mantém **uma linha por
contrato, sempre a mais recente**:

```powerquery
let
    Fonte = SharePoint.Files("https://<tenant>-my.sharepoint.com/personal/<conta>", [ApiVersion = 15]),

    #"Filtrar Pasta JSON" = Table.SelectRows(Fonte, each
        Text.Contains([Folder Path], "/renovacao_doe/pasta_dos_json/", Comparer.OrdinalIgnoreCase)
        and Text.Lower([Extension]) = ".json"),

    #"Ler JSON" = Table.AddColumn(#"Filtrar Pasta JSON", "Dados",
        each try Json.Document([Content]) otherwise null),
    #"Remover JSON Inválido" = Table.SelectRows(#"Ler JSON", each [Dados] <> null),

    #"Expandir Lista" = Table.ExpandListColumn(#"Remover JSON Inválido", "Dados"),
    #"Expandir Campos" = Table.ExpandRecordColumn(#"Expandir Lista", "Dados",
        {"id_contrato", "nome", "valor", "vigencia", "link"}),

    #"Ordenar Mais Recentes" = Table.Sort(#"Expandir Campos",
        {{"Date modified", Order.Descending}}),

    // Table.Buffer fixa a ordenação; sem ele, o Table.Distinct pode manter uma linha antiga
    #"Manter Mais Recente" = Table.Distinct(Table.Buffer(#"Ordenar Mais Recentes"), {"id_contrato"}),

    #"Somente Campos do JSON" = Table.SelectColumns(#"Manter Mais Recente",
        {"id_contrato", "nome", "valor", "vigencia", "link"})
in
    #"Somente Campos do JSON"
```

A tabela final se relaciona com a tabela de contratos do LicitaCon pelo número do contrato
(`NN/AAAA`), e o painel passa a mostrar a renovação mais recente e o link direto para a
publicação no DOE.

---

## 🧗 Desafios reais e como foram resolvidos

| # | Problema | Sintoma | Causa | Solução |
|---|---|---|---|---|
| 1 | Script rodava no terminal, mas não pelo PAD | Nada acontecia no fluxo | O PAD executa o PowerShell em outro diretório de trabalho | `Set-Location` na pasta do projeto e caminho completo do `python.exe` |
| 2 | Script morria no meio, depois de apagar só 1 arquivo | `saÝda` no log e o resto da pasta intacto | Os símbolos ✔/✖ não existem no encoding do console do PAD, e o erro acontecia dentro do `except` | Mensagens só em ASCII (`[OK]`, `[ERRO]`) e `PYTHONIOENCODING=utf-8` |
| 3 | Respostas apagadas sem deixar rastro | Impossível auditar o que a IA respondeu | O merge deletava os `.txt` | Os `.txt` passaram a ser **movidos** para `logs` |
| 4 | Pedaços de CSVs diferentes se sobrescreviam | Respostas faltando | O nome dos pedaços vinha sempre de `csv_da_vez.txt` | O nome passou a vir do CSV de origem, escrito na 1ª linha |
| 5 | Nenhum JSON chegava na pasta de saída | `JSONDecodeError` em todas as respostas | O agente devolvia o JSON dentro de ```` ```json ```` | Regra explícita no prompt **e** limpeza das cercas no Python |
| 6 | Power BI mostrava o aditivo antigo | Versão desatualizada no painel | `Table.Distinct` não respeita a ordenação anterior | `Table.Buffer` antes do `Table.Distinct` |
| 7 | Execução agendada podia falhar se alguém estivesse na VM | Dia sem coleta | O modo *unattended* exige que não haja sessão ativa | Fallback para o modo *attended* no fluxo de nuvem |
| 8 | Caminhos da máquina expostos no código | Não dava para publicar nem trocar de PC facilmente | Caminhos fixos nos scripts | Configuração em `.env`, fora do Git |

---

## 🚀 Como executar

### 1. Pré-requisitos

- Windows com **Power Automate Desktop**
- **Power Automate (nuvem)** com licença que permita executar fluxos de desktop (para o agendamento)
- **Python 3.10+**
- Acesso ao **Copilot Studio** para publicar o agente
- Os CSVs do DOE (no projeto original, gerados pelo fluxo `DTI - Extrator DOE RS`)

### 2. Instalação

```bash
git clone https://github.com/<seu-usuario>/<nome-do-repo>.git
cd <nome-do-repo>
pip install -r requirements.txt
```

### 3. Configuração (`.env`)

```bash
copy .env.example .env
```

| Variável | Usada por | Descrição |
|---|---|---|
| `ARQUIVO_CSV_EM_TXT` | cortador | Arquivo `csv_da_vez.txt` gerado pelo PAD |
| `PASTA_TXT_ENVIAR` | cortador | Pedaços que serão enviados ao agente |
| `PASTA_TXTS_RESPOSTA` | merge | Respostas do agente gravadas pelo PAD |
| `PASTA_JSON` | merge | JSONs consolidados lidos pelo Power BI |
| `PASTA_LOGS` | merge | Respostas já processadas |

> 💡 No Windows, use **aspas simples** nos caminhos (ou `/` no lugar de `\`).

### 4. Agente

Crie um agente no Copilot Studio, cole o [prompt completo](#-agente-de-ia-no-copilot-studio)
nas instruções e publique.

### 5. Fluxo do PAD

1. Ajuste as variáveis do topo do fluxo (`pathPython`, `pastaDeTrabalho`, `codigo1`, `Codigo2` e as pastas). Os caminhos das pastas devem ser os mesmos do `.env`;
2. Na ação **Execute Agent and wait**, selecione o seu agente;
3. Rode o fluxo manualmente uma vez para testar.

### 6. Agendamento (fluxo de nuvem)

1. Crie um fluxo de nuvem com o gatilho **Recurrence** (diário, 9h);
2. Adicione **Run a flow built with Power Automate for desktop** em modo *unattended*, apontando para o fluxo do PAD;
3. Adicione a mesma ação em modo *attended* e, em **Configure run after**, marque para rodar apenas quando a anterior **falhar** (*has failed*).

### 7. Testar só os scripts

```bash
python cortador_de_txt_doe.py
python merge_respostas_doe.py
```

---

## 📁 Estrutura do repositório

```text
.
├── cortador_de_txt_doe.py   # divide o CSV em pedaços para o agente
├── merge_respostas_doe.py   # junta as respostas em um único JSON
├── config.py                # lê os caminhos do .env
├── requirements.txt
├── .env.example             # modelo de configuração (versionado)
├── .env                     # configuração local (NÃO versionado)
├── .gitignore
├── imagens/
└── README.md
```

**Pastas usadas pelo pipeline:**

```text
csv_em_txt/        csv_da_vez.txt (gerado pelo PAD)
txt_enviar/        pedaços para o agente (limpa a cada execução)
txts_resposta/     respostas do agente (esvaziada pelo merge)
pasta_dos_json/    resultado_AAAA_MM_DD_HH_MM_SS.json (lida pelo Power BI)
logs/              respostas já processadas
```

---

## 🔭 Melhorias futuras

- [ ] Processar **todos os CSVs novos** em vez de só o mais recente, guardando quais já foram lidos
- [ ] Validar o JSON da IA contra um **schema** (campos obrigatórios e tipos)
- [ ] Gerar um **log de execução** em CSV com contagem de pedaços, respostas e erros
- [ ] Converter `valor` e `vigencia` para tipos numéricos e de data no Power Query, mantendo também o texto original
- [ ] Avisar no Teams quando um contrato monitorado tiver uma renovação publicada, ou quando as duas execuções (unattended e attended) falharem

---

## 🧠 Aprendizados

- **IA dentro de um pipeline precisa de contrato de saída:** quando quem lê a resposta é um programa, o formato importa tanto quanto o conteúdo.
- **Defesa em profundidade:** o prompt pede o formato certo, e o código também se protege se ele vier errado.
- **Dizer o que NÃO é:** listar os falsos positivos no prompt foi mais eficaz do que só descrever o que procurar.
- **Não deixar a IA calcular:** preservar o texto original evita que datas e valores errados entrem no painel sem ninguém perceber.
- **Ambiente de automação não é o terminal:** diretório de trabalho e encoding do console mudam tudo quando o script roda pelo PAD.
- **Planejar a falha:** um fallback simples (unattended → attended) garante a execução diária mesmo com a VM em uso.
- **Rastreabilidade ponta a ponta:** do CSV ao pedaço, à resposta, ao JSON e ao painel, cada etapa sabe de onde veio.

---

## 👤 Autor

**Antonio Augusto Geraldes Filho**
Estudante de Análise e Desenvolvimento de Sistemas (Senac-RS) · Estagiário de Dados/TI na AGERGS

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/<seu-perfil>)
[![GitHub](https://img.shields.io/badge/GitHub-181717?logo=github&logoColor=white)](https://github.com/<seu-usuario>)

---

> **Todos os dados utilizados neste projeto são públicos, e seu uso neste portfólio foi autorizado pela AGERGS.**
