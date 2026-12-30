"""Оркестрація графа на підмінній моделі."""

import asyncio

from app.agent import build_workflow
from app.nodes import MAX_DRAFTS, plan_issues, smell_issues
from run_cli import run_once
from tests.scripted import ScriptedLlm

CODE = "class A {\n  int f(int x) {\n    return x * 7;\n  }\n}"
SMELLS = {"smells": [{"id": "S1", "name": "Magic Number", "line": 3, "reason": "7"}]}
PLAN = {
    "steps": [
        {
            "order": 1,
            "technique": "Replace Magic Literal",
            "smell_id": "S1",
            "action": "константа",
        }
    ]
}
RISKS = {"risks": [{"step": 1, "level": "low", "description": "немає"}]}
TESTS = {"tests": ["f(1) = 7"]}
APPROVE = {"decision": "APPROVE", "comments": []}
REVISE = {"decision": "REVISE", "comments": ["ще"]}

DETECTOR, PLANNER = "code smell detector", "refactoring planner"
RISK, TESTER, LEAD = "risk assessor", "test advisor", "tech lead"


def run(code=CODE, **replies):
    script = {
        DETECTOR: replies.get("detector", [SMELLS]),
        PLANNER: replies.get("planner", [PLAN]),
        RISK: [RISKS],
        TESTER: [TESTS],
        LEAD: replies.get("lead", [APPROVE]),
    }
    model = ScriptedLlm(model="scripted", script=script)
    model.calls.clear()
    return asyncio.run(run_once(build_workflow(model), code)), model.calls


def test_approved_on_first_round():
    result, calls = run()
    assert result["state"]["stop_reason"] == "approved"
    assert "## Ризики" in result["state"]["report"]
    assert sorted(calls) == sorted([DETECTOR, PLANNER, RISK, TESTER, LEAD])


def test_revise_loop_then_approve():
    result, calls = run(lead=[REVISE, APPROVE])
    assert result["state"]["drafts"] == 2
    assert calls.count(PLANNER) == 2


def test_loop_is_bounded():
    result, calls = run(lead=[REVISE])
    assert result["state"]["stop_reason"] == "max_drafts"
    assert calls.count(LEAD) == MAX_DRAFTS


def test_unknown_technique_goes_back_without_reviewers():
    bad = {"steps": [{**PLAN["steps"][0], "technique": "Magic Rewrite"}]}
    result, calls = run(planner=[bad, PLAN])
    assert calls[:3] == [DETECTOR, PLANNER, PLANNER]
    assert result["state"]["stop_reason"] == "approved"


def test_bad_line_goes_back_to_detector():
    bad = {"smells": [{**SMELLS["smells"][0], "line": 99}]}
    _, calls = run(detector=[bad, SMELLS])
    assert calls[:2] == [DETECTOR, DETECTOR]


def test_bad_input_is_rejected_without_llm():
    result, calls = run(code="зроби рефакторинг")
    assert calls == []
    assert any("Запит відхилено" in r["text"] for r in result["trace"])


def test_plan_must_cover_every_smell():
    two = {"smells": [*SMELLS["smells"], {"id": "S2", "line": 1}]}
    assert "Запах S2 не має кроку." in plan_issues(PLAN, two)


def test_empty_smell_report_is_an_issue():
    assert smell_issues({"smells": []}, 5)
