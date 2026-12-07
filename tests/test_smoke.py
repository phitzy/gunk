import io
import contextlib

from gunk.cli import main
from gunk.generators import REGISTRY


def _run(*args: str) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert main([*args, "--no-color"]) == 0
    return buf.getvalue()


def test_each_style_produces_requested_lines():
    for style in [*REGISTRY, "mix"]:
        assert len(_run("--style", style, "--lines", "20", "--seed", "1").splitlines()) == 20


def test_seed_is_reproducible():
    assert _run("--lines", "50", "--seed", "42") == _run("--lines", "50", "--seed", "42")


def test_code_flavors():
    markers = {"c": "#include", "python": "import ", "asm": "section .text"}
    for flavor, marker in markers.items():
        out = _run("--style", "code", "--flavor", flavor, "--lines", "200", "--seed", "5")
        assert marker in out, flavor


def test_code_generator_never_crashes_over_many_seeds():
    import itertools, random
    from gunk.generators.code import CodeGenerator
    for seed in range(200):
        lines = list(itertools.islice(CodeGenerator(random.Random(seed)).lines(), 300))
        assert all(isinstance(line, str) for line in lines)


def _run_err(*args: str) -> tuple[int, str]:
    import pytest
    err = io.StringIO()
    with contextlib.redirect_stderr(err), pytest.raises(SystemExit) as exc:
        main(list(args))
    return exc.value.code, err.getvalue()


def test_help_lists_every_style_and_group():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            main(["--help"])
        except SystemExit as exc:
            assert exc.code == 0
    text = out.getvalue()
    for word in [*REGISTRY, "mix", "examples:", "playback:", "appearance:"]:
        assert word in text


def test_rejects_bad_input():
    assert _run_err("--lines", "-1")[0] == 2
    assert _run_err("--rate", "fast")[0] == 2
    code, msg = _run_err("--style", "hex", "--flavor", "c")
    assert code == 2 and "--flavor" in msg


def test_list_styles():
    out = _run("--list-styles")
    assert all(name in out for name in REGISTRY)
