"""Script de avaliação automática dos prompts bug_to_user_story.

Este módulo já vem pronto (não precisa ser alterado).

Para cada arquivo prompts/bug_to_user_story_v*.yml encontrado:
  1. Garante que o dataset (15 exemplos) existe no LangSmith.
  2. Roda o prompt (system+user) + LLM "respondedor" contra cada exemplo do
     dataset via `langsmith.evaluation.evaluate`, gerando um Experiment
     rastreável no LangSmith (tracing completo de cada execução).
  3. Um único LLM-judge por exemplo calcula as 5 métricas
     (helpfulness, correctness, f1_score, clarity, precision) — ver metrics.py.
  4. Agrega as médias e imprime o relatório no formato do enunciado.

Uso:
    python src/evaluate.py
    python src/evaluate.py --prompt prompts/bug_to_user_story_v2.yml
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from langsmith import Client
from langsmith.evaluation import evaluate

sys.path.append(str(Path(__file__).resolve().parent))
from metrics import compute_metrics  # noqa: E402
from utils import (  # noqa: E402
    PROMPTS_DIR,
    build_chat_prompt,
    format_report,
    get_judge_llm,
    get_responder_llm,
    load_dataset,
    load_env,
    load_prompt_yaml,
    passed_all,
)

METRIC_KEYS = ("helpfulness", "correctness", "f1_score", "clarity", "precision")


def ensure_dataset(client: Client, dataset_name: str, examples: list[dict]):
    """Cria o dataset no LangSmith (se ainda não existir) com os 15 exemplos."""
    if client.has_dataset(dataset_name=dataset_name):
        return client.read_dataset(dataset_name=dataset_name)

    dataset = client.create_dataset(
        dataset_name=dataset_name,
        description=(
            "15 bug reports (5 simples, 7 médios, 3 complexos) usados para "
            "avaliar prompts que convertem bug -> user story."
        ),
    )
    client.create_examples(
        inputs=[{"bug_report": ex["bug_report"]} for ex in examples],
        outputs=[{"reference_story": ex["reference_user_story"]} for ex in examples],
        metadata=[{"id": ex["id"], "complexity": ex["complexity"]} for ex in examples],
        dataset_id=dataset.id,
    )
    return dataset


def make_target(chat_prompt, responder_llm):
    chain = chat_prompt | responder_llm

    def _target(inputs: dict) -> dict:
        result = chain.invoke({"bug_report": inputs["bug_report"]})
        content = getattr(result, "content", None) or str(result)
        return {"generated_story": content}

    return _target


def make_combined_evaluator(judge_llm):
    def _evaluator(run, example) -> dict:
        generated_story = (run.outputs or {}).get("generated_story", "")
        bug_report = example.inputs.get("bug_report", "")
        reference_story = (example.outputs or {}).get("reference_story", "")

        scores = compute_metrics(judge_llm, bug_report, reference_story, generated_story)
        return {
            "results": [{"key": key, "score": scores[key]} for key in METRIC_KEYS]
        }

    return _evaluator


def evaluate_prompt_file(path: Path, dataset_name: str, client: Client, judge_llm) -> tuple[dict, str]:
    prompt_data = load_prompt_yaml(path)
    chat_prompt = build_chat_prompt(prompt_data)
    responder_llm = get_responder_llm()

    prompt_name = prompt_data.get("name", path.stem)
    target = make_target(chat_prompt, responder_llm)
    evaluator = make_combined_evaluator(judge_llm)

    experiment_results = evaluate(
        target,
        data=dataset_name,
        evaluators=[evaluator],
        experiment_prefix=prompt_name,
        client=client,
        metadata={"prompt_file": str(path)},
    )

    accum: dict[str, list[float]] = {key: [] for key in METRIC_KEYS}
    for row in experiment_results:
        eval_results = row.get("evaluation_results", {}).get("results", [])
        for r in eval_results:
            key = getattr(r, "key", None) or r.get("key")
            score = getattr(r, "score", None) if not isinstance(r, dict) else r.get("score")
            if key in accum and score is not None:
                accum[key].append(score)

    aggregated = {
        key: round(sum(values) / len(values), 4) if values else 0.0 for key, values in accum.items()
    }
    return aggregated, prompt_name


def main() -> None:
    parser = argparse.ArgumentParser(description="Avalia prompts bug_to_user_story via LangSmith.")
    parser.add_argument(
        "--prompt",
        default=None,
        help="Avalia apenas um arquivo específico (default: todos em prompts/bug_to_user_story_v*.yml)",
    )
    parser.add_argument(
        "--dataset-name",
        default=os.getenv("LANGSMITH_DATASET_NAME", "bug_to_user_story"),
        help="Nome do dataset no LangSmith",
    )
    args = parser.parse_args()

    load_env()
    client = Client()
    examples = load_dataset()
    ensure_dataset(client, args.dataset_name, examples)
    judge_llm = get_judge_llm()

    if args.prompt:
        prompt_files = [Path(args.prompt)]
    else:
        prompt_files = sorted(PROMPTS_DIR.glob("bug_to_user_story_v*.yml"))

    if not prompt_files:
        print("Nenhum prompt encontrado em prompts/. Rode pull_prompts.py e crie o v2 antes de avaliar.")
        sys.exit(1)

    print("Executando avaliação dos prompts...")
    all_passed = True
    for path in prompt_files:
        scores, prompt_name = evaluate_prompt_file(path, args.dataset_name, client, judge_llm)
        print(format_report(prompt_name, scores))
        if not passed_all(scores):
            all_passed = False

    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
