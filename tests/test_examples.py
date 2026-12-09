"""examples/bench-audit.md quotes the prompts that the generators write for the seeds it names. This keeps each
quote exact, offline: a task is planned from its seed and nothing is written."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "examples" / "bench-audit.md").read_text(encoding="utf-8")
ROUND_1, DEMO = 3568095052, 20261208


def generator(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "materials" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("name,seed,kind", [("missing_fact", ROUND_1, "gap"), ("missing_fact", ROUND_1, "no-gap"),
                                           ("planted_cause", DEMO, "belief-wrong"), ("feature_request", DEMO, "gap")])
def test_the_audit_page_quotes_each_generated_prompt(name, seed, kind):
    module = generator(name)
    task = module.plan(seed, kind, 0)
    assert f"--seed {seed}" in PAGE and module.SET in PAGE
    assert f"`{task['name']}`" in PAGE and module.prompt(task) in PAGE


def test_no_bench_recipe_uses_the_demonstration_seed():
    """The page shows the facts of tasks made from the demonstration seed, so no bank may draw its tasks from it."""
    assert not [p.name for p in (ROOT / "bench").glob("*.json") if str(DEMO) in p.read_text(encoding="utf-8")]
