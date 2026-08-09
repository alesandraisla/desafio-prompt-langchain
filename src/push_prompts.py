"""Lê o prompt otimizado em prompts/bug_to_user_story_v2.yml e faz o push para
o LangSmith Prompt Hub como {LANGSMITH_USERNAME}/bug_to_user_story_v2, público
e com metadados (tags, descrição, técnicas utilizadas).

Uso:
    python src/push_prompts.py
    python src/push_prompts.py --input prompts/bug_to_user_story_v2.yml
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from langsmith import Client

sys.path.append(str(Path(__file__).resolve().parent))
from utils import (  # noqa: E402
    PROMPTS_DIR,
    build_chat_prompt,
    get_langsmith_username,
    load_env,
    load_prompt_yaml,
)


def push_prompt(input_path: Path, username: str) -> str:
    prompt_data = load_prompt_yaml(input_path)
    chat_prompt = build_chat_prompt(prompt_data)

    local_name = prompt_data.get("name") or input_path.stem
    repo_full_name = f"{username}/{local_name}"

    metadata = prompt_data.get("metadata", {})
    techniques = metadata.get("techniques", [])
    description = prompt_data.get("description", "")
    tags = list(techniques) + [f"v{metadata.get('version', 2)}"]

    client = Client()
    print(f"Publicando '{repo_full_name}' no LangSmith Prompt Hub (público)...")
    url = client.push_prompt(
        repo_full_name,
        object=chat_prompt,
        is_public=True,
        description=description,
        tags=tags,
    )
    print(f"Push concluído: {url}")
    return url


def main() -> None:
    parser = argparse.ArgumentParser(description="Push de prompts otimizados ao LangSmith Prompt Hub.")
    parser.add_argument(
        "--input",
        default=str(PROMPTS_DIR / "bug_to_user_story_v2.yml"),
        help="Caminho do YAML do prompt otimizado (default: prompts/bug_to_user_story_v2.yml)",
    )
    args = parser.parse_args()

    load_env()
    username = get_langsmith_username()
    push_prompt(Path(args.input), username)


if __name__ == "__main__":
    main()
