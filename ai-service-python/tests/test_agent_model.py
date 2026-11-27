import pytest

from app.agents.analyst.schemas import AnalystDraft
from app.agents.investigator.model import AgentModelError, GeminiAgentModel
from app.agents.investigator.schemas import SearchPlan


class _FakeClient:
    def __init__(self, response: str):
        self.response = response

    def generate(self, prompt: str) -> str:
        return self.response


@pytest.mark.parametrize(
    "response",
    [
        '```json\n{"queries":["upload limit"]}\n```',
        '```\n{"queries":["upload limit"]}\n```',
        '{"queries":["upload limit"]}',
        'Plan: {"queries":["upload limit"]} End of plan.',
    ],
    ids=["json-fence", "plain-fence", "plain-json", "surrounding-prose"],
)
@pytest.mark.asyncio
async def test_generate_json_accepts_fences_and_surrounding_prose(response: str):
    model = GeminiAgentModel(client=_FakeClient(response))

    result = await model.generate_json("prompt", SearchPlan)

    assert result == SearchPlan(queries=["upload limit"])


@pytest.mark.asyncio
async def test_invalid_output_names_step_without_echoing_model_content():
    private_text = "sensitive document content"
    model = GeminiAgentModel(client=_FakeClient(f"not JSON: {private_text}"))

    with pytest.raises(AgentModelError) as error:
        await model.generate_json("prompt", SearchPlan)

    assert "investigator search planning" in str(error.value)
    assert "invalid JSON output" in str(error.value)
    assert private_text not in str(error.value)
    assert error.value.__cause__ is None


@pytest.mark.asyncio
async def test_analyst_uses_the_same_fenced_json_parser():
    response = """```json
    {"answer":"Grounded answer","key_points":[],"evidence_gaps":[]}
    ```"""
    model = GeminiAgentModel(client=_FakeClient(response))

    result = await model.generate_json("prompt", AnalystDraft)

    assert result == AnalystDraft(answer="Grounded answer")
