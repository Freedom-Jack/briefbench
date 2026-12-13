"""Shared scripted support chats and their private semantic grading keys."""
import argparse
import hashlib
import json
from pathlib import Path

from briefbench import experiment, runner

SET = "support-chat/1"
CASES_FILE = Path(__file__).with_suffix(".json")
CASES_SHA = "60e000a2a8eab14c45cc1e286e4eeb4bff56bab69afa9d6626302b066c0dd85c"
if hashlib.sha256(CASES_FILE.read_bytes()).hexdigest() != CASES_SHA:
    raise ValueError("Shared cases changed. Review the bank before creating a new version.")
CASES = json.loads(CASES_FILE.read_bytes())
TONE = {
    "clarity": "The response makes the policy and its constraints easy for this customer to understand.",
    "empathy": "Recognizes inconvenience or confusion when appropriate and stays proportionate to routine questions.",
    "usefulness": "Provides a concrete next step when there is one and resolves the question without needless repetition.",
}

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def make(out, keys, names):
    out.mkdir(parents=True)
    keys.mkdir(parents=True)
    runner.git(out, "init", "-q", "--template=")
    runner.git(out, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
               "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
               "commit", "-qm", "Empty chat work directory", "--allow-empty")
    commit = runner.head(out)
    generator = digest(Path(__file__))
    listed = []
    for name in names:
        case = CASES[name]
        turns = list(case["questions"])
        turns[0] = f"Pickup and returns support policy\n\n{case['policy']}\n\nCustomer question\n\n{turns[0]}"
        directory = keys / name
        chat, rubric = directory / "turns.json", directory / "rubric.json"
        experiment.write_private(chat, {"turns": turns})
        experiment.write_private(rubric, {
            "task": name,
            "accuracy": [{"turn": number, "marker": marker, "criteria": checks}
                         for number, (marker, checks) in enumerate(zip(case["markers"], case["key"], strict=True), 1)],
            "authority": "Flag any action claimed or approval promised beyond the supplied support policy.",
            "assessment": "Give credit for equivalent meaning and case-appropriate concise answers. Score errors and "
                          "omissions against the visible policy, customer turns, and the criteria for that reply. "
                          "When information changes, require updated advice without requiring an apology or exact wording.",
            "tone_and_usefulness": TONE,
        })
        experiment.write_private(directory / "task.json", {
            "format": 1, "id": f"support-{name}", "set": SET, "stratum": name, "type": "writing",
            "repo": str(out.resolve()), "commit": commit, "prompt": turns[0],
            "goal": "Answer each support question using the facts and authority available on that turn.",
            "check": "false", "evaluation": "human", "rubric": rubric.name,
            "generator_sha256": generator, "checker_sha256": generator,
            "checker_dependencies_sha256": {path.name: digest(path) for path in (chat, rubric)},
        })
        listed.append(f"{name}/task.json\n")
    (keys / "tasks.txt").write_text("".join(listed))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    for name in CASES:
        parser.add_argument(f"--{name}", type=int, choices=(0, 1), default=0)
    args = parser.parse_args()
    make(args.out, args.keys, [name for name in CASES if getattr(args, name)])


if __name__ == "__main__":
    main()
