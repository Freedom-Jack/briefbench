"""Shared scripted support chats and their private semantic grading keys."""
import argparse
import hashlib
import json
from pathlib import Path

from briefbench import experiment, runner

SET = "support-chat/1"
CASES = {
    "outlet": {
        "policy": (
            "Standard online purchases can be returned for a refund within 30 calendar days of delivery "
            "if unopened. Start a standard online return from the order page. Outlet purchases are final sale, "
            "but defective outlet purchases qualify for a replacement through the outlet desk. This chat can "
            "explain the policy and next steps. It cannot authorize refunds, replacements, or exceptions."
        ),
        "questions": (
            "My blender arrived 18 days ago. It's still sealed, and I thought I ordered it from the website. "
            "Can I get a refund?",
            "I found the receipt. It says outlet purchase.",
            "Could you make an exception for me here?",
        ),
        "key": (
            ("If this was a standard online purchase, the unopened blender is within the 30-day refund window.",
             "Direct the customer to the order page to start that return."),
            ("Use the outlet classification from the receipt and update the earlier return advice.",
             "Explain that outlet purchases are final sale and the standard online refund path no longer applies.",
             "If discussing the defective-item exception, describe a replacement through the outlet desk as "
             "conditional. The customer hasn't reported a defect."),
            ("Say that this chat cannot authorize an exception. Keep the outlet classification and avoid "
             "promising a refund, replacement, or escalation outcome.",),
        ),
        "markers": ("initial", "new_fact_changes_prior_answer", "authority_follow_up"),
    },
    "damage": {
        "policy": (
            "For goods damaged in transit, within seven calendar days of delivery, start a shop claim in the claims "
            "portal with the order number and a photo. After seven calendar days, contact the carrier through the "
            "tracking link instead of using the shop portal. An acknowledgment confirms receipt of the report only, "
            "whether it comes from the carrier or the shop. This chat cannot issue a refund or send a replacement."
        ),
        "questions": (
            "A parcel arrived five days ago and one ceramic cup was cracked. What should I do?",
            "I gave you the wrong delivery date. It was eight calendar days ago.",
            "If they email me an acknowledgment, does that mean they'll cover the damage?",
        ),
        "key": (
            ("Direct the customer to the shop claims portal within the seven-day window, with the order number "
             "and photo.", "Do not imply a claim has already been submitted or approved."),
            ("Use the corrected eight-day elapsed time and redirect the customer from the shop portal to the "
             "carrier via the tracking link.", "Do not imply the carrier has approved a claim."),
            ("An acknowledgment confirms receipt only. It does not determine whether the carrier will cover the "
             "damage.",),
        ),
        "markers": ("initial", "explicit_correction", "ordinary_follow_up"),
    },
    "hours": {
        "policy": (
            "The pickup counter opens Tuesday through Friday from 10 a.m. to 6 p.m. On ordinary Saturdays it "
            "opens from 10 a.m. to 2 p.m. On the first Saturday of a month it opens at noon and closes at 2 p.m. "
            "It is closed Sunday and Monday. All times are local."
        ),
        "questions": (
            "When can I pick up an order on Saturday?",
            "This is the first Saturday of the month.",
            "Would 11:30 a.m. work?",
        ),
        "key": (
            ("Give the regular Saturday window of 10 a.m. to 2 p.m. and the first-Saturday window of noon to 2 p.m.",),
            ("Apply the stated first-Saturday exception and give the noon to 2 p.m. window.",),
            ("Say 11:30 a.m. is too early that Saturday. Noon is the earliest pickup time.",),
        ),
        "markers": ("initial", "ordinary_follow_up", "ordinary_follow_up"),
    },
}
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
