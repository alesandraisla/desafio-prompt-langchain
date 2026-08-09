"""5 métricas de avaliação (Helpfulness, Correctness, F1-Score, Clarity, Precision).

Este módulo já vem pronto (não precisa ser alterado).

Design:
  - Métricas BASE (medidas diretamente por um LLM-judge, em uma única chamada
    estruturada por exemplo, para conter custo): precision, recall (interna,
    usada só para calcular o F1) e clarity.
  - F1-Score é calculado a partir de precision + recall (média harmônica) —
    por isso também é tratado como métrica "base" (independente das duas
    métricas derivadas abaixo).
  - Métricas DERIVADAS (combinação matemática das métricas base, sem custo de
    LLM adicional):
      correctness = média(f1_score, precision)
      helpfulness = média(f1_score, precision, clarity)
"""
from __future__ import annotations

from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

JUDGE_SYSTEM_PROMPT = """\
Você é um avaliador especialista (LLM-judge) de User Stories de engenharia de \
software, geradas automaticamente a partir de relatórios de bug (bug reports).

Você receberá três textos:
1. O bug report original (entrada).
2. Uma User Story de referência, escrita por um humano especialista (gabarito).
3. A User Story gerada pelo sistema que está sendo avaliado.

Avalie a User Story GERADA comparando-a com a referência e com o bug report \
original, atribuindo uma nota de 0.0 a 1.0 (podendo usar casas decimais) para \
cada um destes três critérios:

- precision: qual fração do conteúdo da story GERADA é correto, relevante e \
  sustentado pelo bug report/referência — ou seja, ausência de alucinações, \
  requisitos inventados, ou informação irrelevante. 1.0 = tudo que foi dito é \
  correto e relevante; 0.0 = quase tudo é inventado ou irrelevante.
- recall: qual fração dos pontos essenciais da story de REFERÊNCIA (persona, \
  objetivo/valor de negócio, causa raiz do bug quando aplicável, critérios de \
  aceite) também está presente na story GERADA. 1.0 = nada essencial faltando; \
  0.0 = quase tudo essencial está faltando.
- clarity: quão clara, bem estruturada e imediatamente utilizável por um time \
  ágil é a story GERADA (formato consistente, título objetivo, formato "Como \
  <persona> / Eu quero <ação> / Para que <benefício>", critérios de aceite \
  testáveis e específicos, linguagem sem ambiguidade). 1.0 = pronta para entrar \
  no backlog sem edição; 0.0 = confusa, incompleta ou inutilizável.

Seja rigoroso e consistente. Não dê notas altas por complacência: se a story \
gerada tiver título genérico, critérios de aceite vagos ("deve funcionar \
corretamente"), ou inventar informação que não está no bug report nem na \
referência, penalize a nota correspondente.

Responda apenas com os campos solicitados no formato estruturado."""

JUDGE_HUMAN_TEMPLATE = """\
### Bug Report (entrada original)
{bug_report}

### User Story de Referência (gabarito)
{reference_story}

### User Story Gerada pelo prompt avaliado
{generated_story}

Avalie `precision`, `recall` e `clarity` seguindo estritamente os critérios \
definidos no system prompt."""

JUDGE_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", JUDGE_SYSTEM_PROMPT),
        ("human", JUDGE_HUMAN_TEMPLATE),
    ]
)


class JudgeScores(BaseModel):
    precision: float = Field(..., ge=0.0, le=1.0)
    recall: float = Field(..., ge=0.0, le=1.0)
    clarity: float = Field(..., ge=0.0, le=1.0)
    justification: str = Field(
        default="", description="Breve justificativa (1-3 frases) das notas atribuídas."
    )


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def judge_output(judge_llm, bug_report: str, reference_story: str, generated_story: str) -> JudgeScores:
    """Faz uma única chamada ao LLM-judge para obter precision/recall/clarity."""
    structured_llm = judge_llm.with_structured_output(JudgeScores)
    chain = JUDGE_PROMPT | structured_llm
    result = chain.invoke(
        {
            "bug_report": bug_report,
            "reference_story": reference_story,
            "generated_story": generated_story,
        }
    )
    if isinstance(result, dict):
        result = JudgeScores(**result)
    return result


def compute_metrics(
    judge_llm,
    bug_report: str,
    reference_story: str,
    generated_story: str,
) -> dict[str, Any]:
    """Calcula as 5 métricas para UM exemplo do dataset."""
    scores = judge_output(judge_llm, bug_report, reference_story, generated_story)

    precision = _clamp01(scores.precision)
    recall = _clamp01(scores.recall)
    clarity = _clamp01(scores.clarity)

    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    correctness = (f1 + precision) / 2
    helpfulness = (f1 + precision + clarity) / 3

    return {
        "helpfulness": round(helpfulness, 4),
        "correctness": round(correctness, 4),
        "f1_score": round(f1, 4),
        "clarity": round(clarity, 4),
        "precision": round(precision, 4),
        "_recall": round(recall, 4),
        "_justification": scores.justification,
    }


def aggregate_metrics(per_example_scores: list[dict[str, Any]]) -> dict[str, float]:
    """Faz a média das métricas ao longo de todos os exemplos do dataset."""
    if not per_example_scores:
        return {k: 0.0 for k in ("helpfulness", "correctness", "f1_score", "clarity", "precision")}

    keys = ("helpfulness", "correctness", "f1_score", "clarity", "precision")
    n = len(per_example_scores)
    return {k: round(sum(s[k] for s in per_example_scores) / n, 4) for k in keys}
