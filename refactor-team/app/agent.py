"""Мультиагентна система планування рефакторингу Java-класу."""

import os

from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import gate, intake, plan_check, publish, reject, smell_check

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def gemini() -> Gemini:
    # повтори з паузою, бо паралельні гілки швидко вибирають ліміт
    return Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=6, initial_delay=8),
    )


def build_workflow(model: BaseLlm | str) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")  # чекає обидві паралельні гілки
    return Workflow(
        name="refactor_team",
        max_concurrency=2,
        edges=[
            ("START", intake),
            (intake, {"ok": a["detector"], "reject": reject}),
            (a["detector"], smell_check),
            (smell_check, {"ok": a["planner"], "fix": a["detector"]}),
            (a["planner"], plan_check),
            (plan_check, {"ok": (a["risk"], a["tests"]), "fix": a["planner"]}),
            (a["risk"], reviews),
            (a["tests"], reviews),
            (reviews, a["lead"], gate),
            (gate, {"revise": a["planner"], "publish": publish}),
        ],
    )


root_agent = build_workflow(gemini())
app = App(root_agent=root_agent, name="app")
