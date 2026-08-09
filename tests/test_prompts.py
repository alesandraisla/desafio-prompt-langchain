"""Testes de validação estrutural do prompt otimizado (v2).

Rodar com:
    pytest tests/test_prompts.py -v
"""
import sys
from pathlib import Path

import pytest
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR / "src"))

PROMPT_V2_PATH = ROOT_DIR / "prompts" / "bug_to_user_story_v2.yml"


@pytest.fixture(scope="module")
def prompt_v2() -> dict:
    with open(PROMPT_V2_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="module")
def system_prompt(prompt_v2: dict) -> str:
    system_messages = [m["content"] for m in prompt_v2["messages"] if m["role"] == "system"]
    assert system_messages, "Prompt v2 não possui mensagem de role 'system'."
    return "\n".join(system_messages)


@pytest.fixture(scope="module")
def full_prompt_text(prompt_v2: dict) -> str:
    return "\n".join(m["content"] for m in prompt_v2["messages"])


def test_prompt_has_system_prompt(prompt_v2: dict) -> None:
    """Verifica se o campo do system prompt existe e não está vazio."""
    system_messages = [m["content"] for m in prompt_v2["messages"] if m["role"] == "system"]
    assert system_messages, "Prompt v2 deve ter ao menos uma mensagem 'system'."
    assert system_messages[0].strip() != "", "O system prompt não pode estar vazio."


def test_prompt_has_role_definition(system_prompt: str) -> None:
    """Verifica se o prompt define uma persona (ex: 'Você é um Product Owner')."""
    persona_markers = [
        "você é",
        "voce e",
        "persona",
        "product owner",
        "product manager",
        "especialista",
    ]
    lowered = system_prompt.lower()
    assert any(marker in lowered for marker in persona_markers), (
        "O system prompt deve definir explicitamente uma persona/papel para o modelo."
    )


def test_prompt_mentions_format(full_prompt_text: str) -> None:
    """Verifica se o prompt exige formato Markdown ou User Story padrão."""
    lowered = full_prompt_text.lower()
    format_markers = [
        "markdown",
        "user story",
        "como",  # "Como <persona> / Eu quero / Para que"
        "critérios de aceite",
        "criterios de aceite",
    ]
    assert any(marker in lowered for marker in format_markers), (
        "O prompt deve especificar explicitamente o formato de saída "
        "(Markdown e/ou estrutura padrão de User Story)."
    )


def test_prompt_has_few_shot_examples(full_prompt_text: str) -> None:
    """Verifica se o prompt contém exemplos de entrada/saída (técnica Few-shot)."""
    lowered = full_prompt_text.lower()
    has_example_marker = ("exemplo 1" in lowered) or ("exemplo" in lowered and "few-shot" in lowered.replace(" ", "") + lowered)
    has_input_output_pair = ("bug report" in lowered) and (
        "resposta esperada" in lowered or "resposta" in lowered
    )
    assert "exemplo" in lowered, "O prompt deve conter ao menos um exemplo rotulado (ex: 'Exemplo 1')."
    assert has_input_output_pair, (
        "O prompt deve conter pares claros de entrada/saída (ex: 'Bug report' + 'Resposta esperada')."
    )


def test_prompt_no_todos(full_prompt_text: str) -> None:
    """Garante que nenhum [TODO] foi esquecido no texto do prompt."""
    lowered = full_prompt_text.lower()
    for marker in ("[todo]", "todo:", "fixme", "xxx:"):
        assert marker not in lowered, f"Encontrado marcador pendente '{marker}' no prompt v2."


def test_minimum_techniques(prompt_v2: dict) -> None:
    """Verifica, via metadados do YAML, se pelo menos 2 técnicas foram listadas."""
    techniques = prompt_v2.get("metadata", {}).get("techniques", [])
    assert isinstance(techniques, list), "metadata.techniques deve ser uma lista."
    assert len(techniques) >= 2, (
        f"Esperado pelo menos 2 técnicas em metadata.techniques, encontrado {len(techniques)}: {techniques}"
    )
    assert "few-shot" in [t.lower() for t in techniques], (
        "Few-shot Learning é obrigatório e deve estar listado em metadata.techniques."
    )
