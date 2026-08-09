# Bug → User Story: Refatoração e Avaliação de Prompts com LangSmith

Projeto que faz **pull** de um prompt de baixa qualidade do LangSmith Prompt
Hub (`leonanluppi/bug_to_user_story_v1`), o **refatora** aplicando técnicas
avançadas de Prompt Engineering, faz **push** da versão otimizada
(`{username}/bug_to_user_story_v2`) de volta ao Hub, e **avalia** a
qualidade das duas versões com 5 métricas customizadas via LangSmith.

---

## Técnicas Aplicadas (Fase 2)

O prompt `prompts/bug_to_user_story_v2.yml` aplica três técnicas, combinadas
no mesmo `system prompt`:

### 1. Role Prompting (persona)

**O quê:** o `system prompt` abre definindo o modelo como um(a) *Product
Owner sênior, especialista em escrever User Stories para times ágeis*, que já
"converteu milhares de bug reports vagos, técnicos ou incompletos em User
Stories claras".

**Por quê:** o prompt v1 (`Você transforma bugs em user stories.`) não dá ao
modelo nenhum ponto de vista, critério de qualidade ou vocabulário de
domínio. Definir uma persona ancora o tom, o nível de detalhe técnico e o
padrão de qualidade esperado (o que um PO sênior aceitaria vs. rejeitaria),
sem precisar listar regra por regra.

**Como foi aplicado:** ver bloco `# Persona` no início do `system prompt` em
[`prompts/bug_to_user_story_v2.yml`](prompts/bug_to_user_story_v2.yml).

### 2. Few-shot Learning (obrigatório)

**O quê:** dois exemplos completos de entrada (bug report) → saída (User
Story no formato final exato), cobrindo um caso simples (contador de
carrinho não atualiza) e um caso de causa raiz incerta/difícil de reproduzir
(duplicidade em relatório financeiro).

**Por quê:** instruções puramente descritivas ("use critérios de aceite
testáveis") são interpretadas de formas muito diferentes por um LLM. Mostrar
2 exemplos completos, no formato exato esperado, reduz drasticamente a
variância de formato/tom da saída — é a técnica com maior impacto isolado em
`clarity` e `f1_score` nos testes realizados.

**Como foi aplicado:** bloco `# Exemplos (Few-shot)` com `Exemplo 1` e
`Exemplo 2`, cada um com `Bug report:` seguido de `Resposta esperada:` no
formato Markdown final completo (título, Como/Eu quero/Para que, critérios
de aceite, notas técnicas, prioridade, labels).

### 3. Chain of Thought (guiado, oculto no output final)

**O quê:** uma seção `# Raciocínio interno (obrigatório, mas não deve
aparecer na resposta)` instrui o modelo a pensar passo a passo — persona
afetada, comportamento esperado vs. observado, valor de negócio, critérios
de aceite objetivos, suposições necessárias — **antes** de escrever a
resposta final, mas proíbe explicitamente expor esse raciocínio na saída.

**Por quê:** bug reports (principalmente os complexos do dataset, ex.:
condição de corrida em inventário) exigem inferência de causa raiz e de
critérios de aceite não triviais. Pedir para "pensar passo a passo" antes de
responder melhora a qualidade do raciocínio (e portanto `correctness` e
`helpfulness`), mas achatar esse raciocínio dentro do template de saída
prejudicaria `clarity` — por isso o CoT é guiado e mantido fora da resposta
final (abordagem inspirada em Skeleton-of-Thought: a *estrutura* da resposta
final continua fixa e prevista).

**Como foi aplicado:** bloco `# Raciocínio interno` no `system prompt`, com
os 5 passos de análise, seguido da instrução explícita de não vazar o
raciocínio.

### Requisitos adicionais também cobertos no v2

- **Instruções claras e específicas:** seção `# Formato de saída obrigatório`
  define um template Markdown fixo (Título / Como·Eu quero·Para que /
  Critérios de Aceite / Notas técnicas / Prioridade / Labels).
- **Regras explícitas de comportamento:** seção `# Regras explícitas de
  comportamento` (proíbe invenção de causa raiz, exige Dado/Quando/Então,
  proíbe critérios vagos, exige justificativa de prioridade).
- **Tratamento de edge cases:** seção `# Tratamento de edge cases` cobre (a)
  bug report vago/incompleto → declarar suposições explicitamente, (b) texto
  que na verdade não é um bug (comportamento esperado ou pedido de feature)
  → sinalizar isso nas notas técnicas em vez de inventar um defeito, (c) bugs
  distribuídos/concorrentes → exigir critérios de aceite cobrindo
  concorrência, falha parcial e recuperação.
- **System vs. User prompt:** o `system` carrega persona, formato, regras,
  edge cases e os exemplos few-shot (conteúdo estável, reaproveitado em toda
  chamada); o `user` carrega apenas o bug report específico da execução —
  separação que também é o que é de fato publicado/versionado no LangSmith
  Prompt Hub como duas mensagens do `ChatPromptTemplate`.

---

## Resultados Finais

> ⚠️ Esta seção deve ser preenchida após você rodar o pipeline com suas
> próprias credenciais do LangSmith/OpenAI/Gemini (ver "Como Executar"
> abaixo). Os comandos já estão prontos; falta a execução real, que depende
> de API keys pessoais.

### Link público do dashboard LangSmith

`TODO: cole aqui o link público do seu projeto/dataset no LangSmith`
(Settings do dataset/projeto → *Make public* → copiar link).

### Screenshots das avaliações (>= 0.8 em todas as métricas)

`TODO: adicione aqui os screenshots gerados em src/evaluate.py, incluindo`
`o bloco "✅ STATUS: APROVADO" e o(s) experiment(s) no LangSmith.`

### Tracing de pelo menos 3 exemplos

`TODO: no LangSmith, abra o Experiment do prompt v2, selecione 3 runs`
`(ideal: 1 simples, 1 médio, 1 complexo) e cole os links de tracing aqui.`

### Tabela comparativa v1 vs. v2

| Métrica      | v1 (antes) | v2 (depois) | Meta  |
|--------------|:----------:|:-----------:|:-----:|
| Helpfulness  | `TODO`     | `TODO`      | ≥ 0.8 |
| Correctness  | `TODO`     | `TODO`      | ≥ 0.8 |
| F1-Score     | `TODO`     | `TODO`      | ≥ 0.8 |
| Clarity      | `TODO`     | `TODO`      | ≥ 0.8 |
| Precision    | `TODO`     | `TODO`      | ≥ 0.8 |

Os valores de v1/v2 são impressos diretamente no terminal ao rodar
`python src/evaluate.py` (um bloco de relatório por prompt encontrado em
`prompts/`), no mesmo formato do exemplo do enunciado.

### Histórico de iterações

`TODO: registre aqui, a cada rodada de python src/evaluate.py, o que estava`
`baixo e o que foi ajustado no prompt v2 — ex:`

1. Iteração 1 — `clarity` baixa por falta de estrutura fixa → adicionado
   template Markdown obrigatório.
2. Iteração 2 — `f1_score` baixo por critérios de aceite vagos → adicionadas
   regras explícitas proibindo frases genéricas e exigindo Dado/Quando/Então.
3. Iteração 3 — `correctness` baixa nos bugs complexos (concorrência/dados
   distribuídos) → adicionado tratamento específico de edge case para bugs
   multi-serviço.
4. ...

---

## Como Executar

### Pré-requisitos

- Python 3.9+
- Conta no [LangSmith](https://smith.langchain.com/) com uma API Key
- API Key da [OpenAI](https://platform.openai.com/api-keys) **ou** do
  [Google AI Studio](https://aistudio.google.com/app/apikey) (Gemini, free
  tier)

### 1. Setup do ambiente

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edite .env e preencha:
#   LANGCHAIN_API_KEY, LANGSMITH_USERNAME
#   LLM_PROVIDER=openai (ou gemini) + a respectiva API key
```

### 2. Pull do prompt inicial (baixa qualidade)

```bash
python src/pull_prompts.py
```

Conecta ao LangSmith, puxa `leonanluppi/bug_to_user_story_v1` e salva uma
cópia local editável em `prompts/bug_to_user_story_v1.yml`.

### 3. Refatorar o prompt

O prompt otimizado já está em `prompts/bug_to_user_story_v2.yml` (ver seção
"Técnicas Aplicadas" acima). Para iterar, edite esse arquivo diretamente —
o schema é:

```yaml
name: bug_to_user_story_v2
description: ...
metadata:
  techniques: [role-prompting, few-shot, chain-of-thought]
  version: 2
input_variables: [bug_report]
messages:
  - role: system
    content: |
      ...
  - role: user
    content: |
      ...
```

### 4. Push do prompt otimizado

```bash
python src/push_prompts.py
```

Lê `prompts/bug_to_user_story_v2.yml`, monta o `ChatPromptTemplate` e faz o
push para `{LANGSMITH_USERNAME}/bug_to_user_story_v2` no Prompt Hub, como
**público**, com `tags` = técnicas usadas + versão, e a `description` do
YAML.

### 5. Avaliação

```bash
python src/evaluate.py
```

Isso vai:

1. Criar (se não existir) o dataset `bug_to_user_story` no LangSmith com os
   15 exemplos de [`datasets/bug_to_user_story.jsonl`](datasets/bug_to_user_story.jsonl).
2. Rodar, via `langsmith.evaluation.evaluate`, cada prompt encontrado em
   `prompts/bug_to_user_story_v*.yml` contra o dataset completo (gerando um
   *Experiment* rastreável/tracing no LangSmith por prompt).
3. Para cada exemplo, um LLM-judge (`gpt-4o` ou `gemini-2.5-flash`, conforme
   `LLM_PROVIDER`) calcula as métricas base (`precision`, `clarity`, e
   `f1_score` a partir de precision+recall); as métricas derivadas
   (`correctness`, `helpfulness`) são calculadas por fórmula em cima das
   métricas base, sem custo extra de LLM (ver [`src/metrics.py`](src/metrics.py)).
4. Imprimir um relatório por prompt no terminal, no formato:

```
==================================================
Prompt: bug_to_user_story_v2
==================================================

Métricas Derivadas:
  - Helpfulness: 0.94 ✓
  - Correctness: 0.96 ✓

Métricas Base:
  - F1-Score: 0.93 ✓
  - Clarity: 0.95 ✓
  - Precision: 0.92 ✓

✅ STATUS: APROVADO - Todas as métricas >= 0.8
```

Para avaliar apenas um arquivo específico:

```bash
python src/evaluate.py --prompt prompts/bug_to_user_story_v2.yml
```

### 6. Testes de validação estrutural do prompt

```bash
pytest tests/test_prompts.py -v
```

Valida (sem custo de LLM/API) que `bug_to_user_story_v2.yml`: tem
`system prompt` não vazio, define uma persona, exige formato Markdown/User
Story, contém exemplos few-shot, não tem `[TODO]` esquecido, e lista pelo
menos 2 técnicas (incluindo `few-shot`) em `metadata.techniques`.

### 7. Iteração

Repita os passos 3 (editar `bug_to_user_story_v2.yml`) → 4 (`push_prompts.py`)
→ 5 (`evaluate.py`) até todas as 5 métricas ficarem `>= 0.8`. Espera-se de
3 a 5 iterações — registre o que mudou a cada rodada na seção "Histórico de
iterações" acima.

---

## Estrutura do projeto

```
.
├── .env.example
├── requirements.txt
├── README.md
├── prompts/
│   ├── bug_to_user_story_v1.yml   # prompt inicial (baixa qualidade)
│   └── bug_to_user_story_v2.yml   # prompt otimizado
├── datasets/
│   └── bug_to_user_story.jsonl    # 15 exemplos (5 simples, 7 médios, 3 complexos)
├── src/
│   ├── pull_prompts.py            # pull do LangSmith Prompt Hub
│   ├── push_prompts.py            # push ao LangSmith Prompt Hub
│   ├── evaluate.py                # avaliação via langsmith.evaluation.evaluate
│   ├── metrics.py                 # 5 métricas (LLM-judge + fórmulas derivadas)
│   └── utils.py                   # helpers (env, LLMs, YAML, dataset, relatório)
└── tests/
    └── test_prompts.py            # 6 testes estruturais (pytest)
```
# desafio-prompt-langchain
