import io

from briefbench import __version__, cli


def test_version_and_missing_command(capsys):
    assert cli.run(["--version"]) == 0 and capsys.readouterr().out.strip() == f"briefbench {__version__}"
    assert cli.run([], stderr=io.StringIO()) == 2


def test_abbreviated_flags_rejected():
    assert cli.run(["init", "x", "--work", "codex"], stderr=io.StringIO()) == 2


def test_keys_mistyped_into_flags_are_not_echoed(monkeypatch, capsys):
    key = "sk-proj-FLAG-0123456789abcdef"
    monkeypatch.setenv("OPENAI_API_KEY", key)
    for argv in (["--api-key=" + key], ["init", "x", "--worker", key]):
        assert cli.run(argv, stderr=io.StringIO()) == 2
    shown = capsys.readouterr()
    assert key not in shown.out + shown.err and "[redacted]" in shown.err


def test_a_reader_that_has_gone_does_not_change_the_outcome():
    class Gone(io.StringIO):         # `2>&1 | head -0`: the pipe is already closed
        def write(self, text):
            raise BrokenPipeError(32, "Broken pipe")

    assert cli.run(["score-nothing"], stderr=Gone()) == 2
    assert cli.run(["clean"], stderr=Gone()) == 0


def test_command_options_keep_live_choices_and_convert_values(monkeypatch):
    assert list(cli.ARGUMENTS["commands"]) == list(cli.COMMANDS)
    monkeypatch.setitem(cli.AGENTS, "test-agent", object())
    parser = cli.build_parser()
    args = parser.parse_args(["init", "demo", "-y", "--worker", "test-agent", "--judge", "none",
                              "--cap", "15%", "--alpha", "0.25", "--tasks", "tasks.txt"])
    assert args.yes and args.cap == 15 and args.alpha == 0.25 and args.tasks.name == "tasks.txt"
    assert args.worker == "test-agent" and args.judge == "none"
    assert args.timeout == 30 and args.rule == cli.experiment.RULE
    assert parser.parse_args(["maintenance", "--intake"]).intake


def test_argument_defaults_do_not_leak_across_parsers():
    import argparse

    def parse():
        parser = argparse.ArgumentParser()
        cli.arguments(parser, "interactive")
        return parser.parse_args(["--case", "first", "--case", "second"])

    initial = parse()
    assert initial.case == ["first", "second"]
    initial.reviewed_miss.append("first")
    assert parse().reviewed_miss == []
