"""Funções auxiliares compartilhadas por pull_prompts, push_prompts e evaluate.

Este módulo já vem pronto (não precisa ser alterado).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate

ROOT_DIR = Path(__file__).resolve().parent.parent
PROMPTS_DIR = ROOT_DIR / "prompts"
DATASETS_DIR = ROOT_DIR / "datasets"

_ROLE_MAP = {"system": "system", "user": "human", "human": "human", "assistant": "ai", "ai": "ai"}


def load_env() -> None:
    """Carrega variáveis do arquivo .env na raiz do projeto."""
    load_dotenv(ROOT_DIR / ".env")


def get_langsmith_username() -> str:
    username = os.getenv("LANGSMITH_USERNAME")
    if not username:
        raise EnvironmentError(
            "LANGSMITH_USERNAME não configurado no .env. "
            "Defina seu username do LangSmith Prompt Hub."
        )
    return username


def get_provider() -> str:
    return os.getenv("LLM_PROVIDER", "openai").strip().lower()


def _build_llm(model: str, temperature: float):
    provider = get_provider()
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model, temperature=temperature)
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(model=model, temperature=temperature)
    raise ValueError(f"LLM_PROVIDER inválido: {provider!r} (use 'openai' ou 'gemini')")


def get_responder_llm(temperature: float = 0.2):
    """LLM usado para GERAR a user story a partir do bug report (gpt-4o-mini / gemini-2.5-flash)."""
    provider = get_provider()
    model = os.getenv(
        "RESPONDER_MODEL_OPENAI" if provider == "openai" else "RESPONDER_MODEL_GEMINI",
        "gpt-4o-mini" if provider == "openai" else "gemini-2.5-flash",
    )
    return _build_llm(model, temperature)


def get_judge_llm(temperature: float = 0.0):
    """LLM usado para AVALIAR a qualidade da user story gerada (gpt-4o / gemini-2.5-flash)."""
    provider = get_provider()
    model = os.getenv(
        "JUDGE_MODEL_OPENAI" if provider == "openai" else "JUDGE_MODEL_GEMINI",
        "gpt-4o" if provider == "openai" else "gemini-2.5-flash",
    )
    return _build_llm(model, temperature)


def load_prompt_yaml(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_prompt_yaml(data: dict[str, Any], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, sort_keys=False, width=100)


def build_chat_prompt(prompt_data: dict[str, Any]) -> ChatPromptTemplate:
    """Converte o dict carregado do YAML em um ChatPromptTemplate do LangChain."""
    messages = [
        (_ROLE_MAP[m["role"]], m["content"]) for m in prompt_data["messages"]
    ]
    return ChatPromptTemplate.from_messages(messages)


def chat_prompt_to_yaml_data(
    prompt: ChatPromptTemplate,
    name: str,
    description: str = "",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Converte um ChatPromptTemplate (ex: vindo do hub.pull) para o dict salvo em YAML."""
    role_reverse = {"system": "system", "human": "user", "ai": "assistant"}
    messages = []
    for msg in prompt.messages:
        msg_type = getattr(msg, "role", None) or msg.__class__.__name__.replace("MessagePromptTemplate", "").lower()
        prompt_obj = getattr(msg, "prompt", None)
        content = prompt_obj.template if prompt_obj is not None else str(msg)
        role = role_reverse.get(msg_type, msg_type)
        messages.append({"role": role, "content": content})
    return {
        "name": name,
        "description": description,
        "metadata": metadata or {},
        "input_variables": prompt.input_variables,
        "messages": messages,
    }


def load_dataset(path: str | Path = DATASETS_DIR / "bug_to_user_story.jsonl") -> list[dict[str, Any]]:
    path = Path(path)
    examples = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                examples.append(json.loads(line))
    return examples


THRESHOLD = 0.8

BASE_METRICS = ["f1_score", "clarity", "precision"]
DERIVED_METRICS = ["helpfulness", "correctness"]
ALL_METRICS = DERIVED_METRICS + BASE_METRICS


def passed_all(scores: dict[str, float], threshold: float = THRESHOLD) -> bool:
    return all(scores.get(m, 0.0) >= threshold for m in ALL_METRICS)


def format_report(prompt_name: str, scores: dict[str, float], threshold: float = THRESHOLD) -> str:
    def line(label: str, key: str) -> str:
        value = scores.get(key, 0.0)
        mark = "✓" if value >= threshold else "✗"
        return f"  - {label}: {value:.2f} {mark}"

    lines = [
        "=" * 50,
        f"Prompt: {prompt_name}",
        "=" * 50,
        "",
        "Métricas Derivadas:",
        line("Helpfulness", "helpfulness"),
        line("Correctness", "correctness"),
        "",
        "Métricas Base:",
        line("F1-Score", "f1_score"),
        line("Clarity", "clarity"),
        line("Precision", "precision"),
        "",
    ]
    ok = passed_all(scores, threshold)
    if ok:
        lines.append("✅ STATUS: APROVADO - Todas as métricas >= 0.8")
    else:
        failed = [m for m in ALL_METRICS if scores.get(m, 0.0) < threshold]
        lines.append("❌ STATUS: REPROVADO")
        lines.append(f"⚠️  Métricas abaixo de 0.8: {', '.join(failed)}")
    lines.append("")
    return "\n".join(lines)
