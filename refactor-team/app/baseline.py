"""Базова лінія: один агент робить усю роботу команди за один виклик."""

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm
from pydantic import BaseModel

from .agents import CODE, LANGUAGE
from .catalog import TECHNIQUES
from .schemas import Plan, RiskReport, SmellReport, TestPlan


class SoloResult(BaseModel):
    smells: SmellReport
    plan: Plan
    risks: RiskReport
    tests: TestPlan


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo",
        model=model,
        instruction=f"""
You are a whole software team in one person. For the Java class:
1) find 1-6 code smells with line numbers;
2) build an ordered plan of 1-8 behaviour preserving steps, one technique and
   one smell per step, cover every smell. Allowed technique names:
   {", ".join(TECHNIQUES)};
3) give a risk level for every step;
4) list 3-6 characterization tests to write before refactoring.
{CODE}
{LANGUAGE}
""",
        output_schema=SoloResult,
        output_key="solo",
    )
