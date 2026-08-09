"""Faz o pull do prompt inicial (baixa qualidade) do LangSmith Prompt Hub e
salva uma cópia local, editável, em prompts/bug_to_user_story_v1.yml.

Uso:
    python src/pull_prompts.py
    python src/pull_prompts.py --repo leonanluppi/bug_to_user_story_v1
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from langchain import hub

sys.path.append(str(Path(__file__).resolve().parent))
from utils import PROMPTS_DIR, chat_prompt_to_yaml_data, load_env, save_prompt_yaml  # noqa: E402

DEFAULT_SOURCE_REPO = "leonanluppi/bug_to_user_story_v1"


def pull_prompt(repo_name: str):
    """Conecta ao LangSmith (via LANGCHAIN_API_KEY) e faz o pull do prompt."""
    print(f"Conectando ao LangSmith Prompt Hub e puxando '{repo_name}'...")
    prompt = hub.pull(repo_name)
    print("Pull concluído.")
    return prompt


def save_local_copy(prompt, repo_name: str, output_path: Path) -> None:
    """Converte o prompt do hub para o schema YAML do projeto e salva localmente."""
    local_name = repo_name.split("/")[-1]
    data = chat_prompt_to_yaml_data(
        prompt,
        name=local_name,
        description=(
            "Prompt inicial (baixa qualidade) puxado do LangSmith Prompt Hub. "
            "Serve como ponto de partida para a refatoração (v2)."
        ),
        metadata={"source_repo": repo_name, "techniques": [], "version": 1},
    )
    save_prompt_yaml(data, output_path)
    print(f"Prompt salvo em: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pull de prompts do LangSmith Prompt Hub.")
    parser.add_argument(
        "--repo",
        default=DEFAULT_SOURCE_REPO,
        help=f"Repositório do prompt no Prompt Hub (default: {DEFAULT_SOURCE_REPO})",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Caminho de saída do YAML (default: prompts/<nome>.yml)",
    )
    args = parser.parse_args()

    load_env()

    prompt = pull_prompt(args.repo)

    output_path = Path(args.output) if args.output else PROMPTS_DIR / f"{args.repo.split('/')[-1]}.yml"
    save_local_copy(prompt, args.repo, output_path)


if __name__ == "__main__":
    main()
