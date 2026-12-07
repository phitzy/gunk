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


def test_logs_tell_a_story():
    import itertools, random
    from gunk.generators.logs import LogGenerator
    for seed in range(100):
        lines = list(itertools.islice(LogGenerator(random.Random(seed)).lines(), 400))
        text = "\n".join(lines)
        assert "Resolving" in text and "ACCESS GRANTED" in text and "Disconnected" in text
        # every op's grant comes after its scan
        assert text.index("PORT      STATE") < text.index("ACCESS GRANTED")


def test_log_trace_only_rises_within_an_operation():
    import itertools, random, re
    from gunk.generators.logs import LogGenerator
    for seed in range(100):
        last = 0
        for line in itertools.islice(LogGenerator(random.Random(seed)).lines(), 500):
            if "] [*]    Resolving " in line:  # each operation starts here
                last = 0
            m = re.search(r"Trace at (\d+)%", line)
            if m:
                assert int(m.group(1)) > last
                last = int(m.group(1))


def test_hex_dumps_are_well_formed():
    import itertools, random, re
    from gunk.generators.hexdump import HexdumpGenerator
    xxd = re.compile(r"^[0-9a-f]{8,12}: ([0-9a-f]{4} ){7}[0-9a-f]{4}  .{16}$")
    hexc = re.compile(r"^[0-9a-f]{8,12}  ([0-9a-f]{2} ){7}[0-9a-f]{2}  ([0-9a-f]{2} ){7}[0-9a-f]{2}  \|.{16}\|$")
    other = re.compile(r"^(\[[*+-]\] .+|\*|[0-9a-f]{8,12}|)$")  # headers, summaries, folds, end offsets
    for seed in range(100):
        for line in itertools.islice(HexdumpGenerator(random.Random(seed)).lines(), 300):
            assert xxd.match(line) or hexc.match(line) or other.match(line), line


class _FakeTTY(io.StringIO):
    def isatty(self):
        return True


def test_renderer_draws_frames_in_place_on_a_terminal():
    from gunk.generators.base import Frame
    from gunk.render import Renderer
    out = _FakeTTY()
    r = Renderer(color=False, stream=out)
    r.line(Frame("loading 10%", delay=0))
    r.line(Frame("loading 9%", delay=0))
    r.line("done")
    r.line("next")
    assert out.getvalue() == "\rloading 10%\rloading 9% \rdone      \nnext\n"


def test_renderer_skips_frames_in_files():
    from gunk.generators.base import Frame
    from gunk.render import Renderer
    out = io.StringIO()
    r = Renderer(color=False, stream=out)
    r.line(Frame("loading", delay=0))
    r.line("done")
    assert out.getvalue() == "done\n"


def test_take_lines_ignores_frames_and_never_stops_mid_animation():
    from gunk.generators.base import Frame, take_lines
    stream = ["a", Frame("1"), Frame("2"), "b", Frame("3"), "c"]
    assert list(take_lines(stream, 2)) == ["a", Frame("1"), Frame("2"), "b"]


def test_progress_scenes_finish():
    import itertools, random
    from gunk.generators.base import Frame
    from gunk.generators.progress import ProgressGenerator
    for seed in range(100):
        lines = list(itertools.islice(ProgressGenerator(random.Random(seed)).lines(), 2000))
        plain = [l for l in lines if not isinstance(l, Frame)]
        assert any("100.0%" in l or "[+]" in l for l in plain)
        assert all(len(l) < 120 for l in lines)


def test_keyword_rules():
    from gunk.highlight import segments
    styled = {chunk: style for chunk, style in segments(
        "[01:02:03.004] [+]    ACCESS GRANTED: ssh shell. ACCESS DENIED. [!] Trace at 40%")}
    assert styled["ACCESS GRANTED"] == "hot"
    assert styled["ACCESS DENIED"] == "bad"
    assert styled["[+]"] == "good"
    assert styled["[!]"] == "warn" and styled["Trace at 40%"] == "warn"
    assert all(style != "hot" for _, style in segments("SIGNATURE MISMATCH"))


def test_generator_spans_beat_keyword_rules():
    from gunk.generators.base import Text
    from gunk.highlight import segments
    assert segments(Text("// ACCESS GRANTED", [(0, 17, "dim")])) == [("// ACCESS GRANTED", "dim")]


def test_renderer_highlight_on_and_off():
    from gunk.highlight import STYLES
    from gunk.render import RESET, Renderer
    on, off = _FakeTTY(), _FakeTTY()
    Renderer(stream=on).line("[+] ACCESS GRANTED")
    Renderer(stream=off, highlight=False).line("[+] ACCESS GRANTED")
    assert STYLES["hot"] in on.getvalue() and on.getvalue().endswith(RESET + "\n")
    assert STYLES["hot"] not in off.getvalue()


def test_no_color_means_no_escape_codes():
    out = _run("--lines", "300", "--seed", "8")  # _run passes --no-color
    assert "\033" not in out


def test_hex_secret_marks_cover_the_hidden_strings():
    import itertools, random
    from gunk.generators.hexdump import HexdumpGenerator
    marked = 0
    for seed in range(50):
        for line in itertools.islice(HexdumpGenerator(random.Random(seed)).lines(), 300):
            for s, e, style in getattr(line, "spans", ()):
                assert style == "secret"
                chunk = line[s:e]
                # hex digits, or the readable characters of the string itself
                assert chunk.isprintable(), chunk
                marked += 1
    assert marked > 100


def _interrupting(*lines):
    """A fake stream that yields some lines, then acts as if Ctrl+C was pressed."""
    def gen(*_args, **_kwargs):
        yield from lines
        raise KeyboardInterrupt
    return gen


def _run_interrupted(monkeypatch, *args):
    import gunk.cli
    monkeypatch.setattr(gunk.cli, "mixed", _interrupting("line one", "line two"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main([*args, "--no-color"])
    return code, buf.getvalue()


def test_ctrl_c_plays_the_ending(monkeypatch):
    code, out = _run_interrupted(monkeypatch)
    assert code == 130
    lines = out.splitlines()
    assert lines[:2] == ["line one", "line two"]
    assert "Interrupt received" in out
    assert lines[-1] == "[-] CONNECTION TERMINATED"


def test_no_ending_quits_at_once(monkeypatch):
    code, out = _run_interrupted(monkeypatch, "--no-ending")
    assert code == 130 and out == "line one\nline two\n"


def test_second_ctrl_c_skips_the_rest_of_the_ending(monkeypatch):
    import gunk.cli
    monkeypatch.setattr(gunk.cli, "ending", _interrupting("", "[!] Interrupt received"))
    code, out = _run_interrupted(monkeypatch)
    assert code == 130 and "CONNECTION TERMINATED" not in out


def test_close_resets_colour_and_finishes_a_cut_off_line():
    from gunk.render import RESET, Renderer
    out = _FakeTTY()
    r = Renderer(stream=out)
    r._mid_line = True  # as if Ctrl+C hit while a line was being typed
    r.close()
    assert out.getvalue() == RESET + "\n"


def test_mix_never_cuts_a_function_short():
    import itertools, random, re
    from gunk.cli import mixed
    start = re.compile(r"^\S.*\) \{$")  # a C function signature at column 0
    functions = 0
    for seed in range(30):
        inside = False
        for line in itertools.islice(mixed(random.Random(seed), flavor="c"), 3000):
            if inside:
                assert line.startswith("    ") or line == "}", f"seed {seed}: cut off by {line!r}"
                inside = line != "}"
            elif start.match(line):
                inside, functions = True, functions + 1
    assert functions > 100


def test_code_units_hold_whole_functions():
    import itertools, random
    from gunk.generators.code import CodeGenerator
    for seed in range(50):
        for unit in itertools.islice(CodeGenerator(random.Random(seed), flavor="c").units(), 30):
            text = "\n".join(unit)
            assert text.count("{") == text.count("}") and text.count("{") > 0
