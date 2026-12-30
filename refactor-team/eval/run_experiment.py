"""Команда проти одного агента: uv run python -m eval.run_experiment [повтори]

Кожен запуск одразу пишеться в eval/runs.jsonl. Звіти для сліпої оцінки
складаються в eval/blind/, а відповідність номерів системам у eval/key.json.
"""

import asyncio
import json
import random
import sys
from pathlib import Path

from app.agent import MODEL, build_workflow, gemini
from app.baseline import build_solo_agent
from app.nodes import number_lines, plan_issues, render_report, smell_issues
from run_cli import run_once, solo_state

HERE = Path(__file__).parent
SAMPLES = HERE.parent / "samples"
RUNS = HERE / "runs.jsonl"
PAUSE = 20


def metrics(state: dict, code: str) -> dict:
    """Ознаки результату, які рахує код."""
    smells = state.get("smells") or {}
    plan = state.get("plan") or {}
    lines = len(code.strip().splitlines())
    return {
        "smells": len(smells.get("smells", [])),
        "steps": len(plan.get("steps", [])),
        "tests": len((state.get("tests") or {}).get("tests", [])),
        "smell_issues": len(smell_issues(smells, lines)),
        "plan_issues": len(plan_issues(plan, smells)),
        "drafts": state.get("drafts", 1),
        "stop_reason": state.get("stop_reason"),
    }


async def experiment(repeats: int) -> None:
    ready = set()
    if RUNS.exists():
        for line in RUNS.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            ready.add((r["system"], r["id"], r["repeat"]))
    for repeat in range(1, repeats + 1):
        for file in sorted(SAMPLES.glob("*.java")):
            code = file.read_text(encoding="utf-8")
            for system in ("team", "solo"):
                if (system, file.stem, repeat) in ready:
                    continue
                print(f"=== {system} {file.stem} #{repeat}", flush=True)
                if system == "team":
                    result = await run_once(build_workflow(gemini()), code)
                    state = result["state"]
                else:
                    start = {"code": number_lines(code.strip())}
                    result = await run_once(build_solo_agent(gemini()), code, start)
                    state = solo_state(result["state"])
                row = {
                    "system": system,
                    "id": file.stem,
                    "repeat": repeat,
                    "model": MODEL,
                    **metrics(state, code),
                    "llm_calls": sum(result["llm_calls"].values()),
                    "tokens": sum(result["tokens"].values()),
                    "seconds": result["seconds"],
                    "report": render_report(state),
                    "trace": result["trace"],
                }
                with RUNS.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(row, ensure_ascii=False) + "\n")
                await asyncio.sleep(PAUSE)


def make_blind() -> None:
    """Перші повтори обох систем у випадковому порядку, без ознак системи."""
    rows = [json.loads(x) for x in RUNS.read_text(encoding="utf-8").splitlines()]
    rows = [r for r in rows if r["repeat"] == 1]
    random.Random(12).shuffle(rows)
    blind = HERE / "blind"
    blind.mkdir(exist_ok=True)
    key, sheet = {}, ["report,sample,score_0_2,comment"]
    for number, row in enumerate(rows, 1):
        name = f"{number:02d}"
        text = row["report"].split("\n## Рішення")[0]
        (blind / f"{name}.md").write_text(
            f"Клас: {row['id']}\n\n{text}\n", encoding="utf-8"
        )
        key[name] = {"system": row["system"], "id": row["id"]}
        sheet.append(f"{name},{row['id']},,")
    (HERE / "key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    (HERE / "scores.csv").write_text("\n".join(sheet) + "\n", encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(experiment(int(sys.argv[1]) if len(sys.argv) > 1 else 3))
    make_blind()
