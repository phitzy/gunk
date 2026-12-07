# gunk

Movie-style "hacker" text for your terminal.

`gunk` prints an endless stream of convincing-looking gibberish: fake source code,
intrusion logs, hex dumps and progress bars, like the screens in films and TV shows.
Use it for video backgrounds, props, screensavers or just for fun.

```
[08:48:51.548] [*]    Resolving firewall-08.example...
[08:48:52.244] [+]    Target acquired: firewall-08.example (203.0.113.44)
[08:48:52.704] [*]    Scanning 203.0.113.44 (5k ports)...
               PORT      STATE     SERVICE
               1337/tcp  open      elite
               3306/tcp  open      mysql
[08:48:52.739] [*]    Attempting polymorphic payload on port 3306...
[08:48:53.001] [-]    ACCESS DENIED (code 0x823F)
[08:48:53.794] [!]    Intrusion detection alerted. Trace at 31%
[08:48:54.034] [*]    Retrying with handshake replay...
[08:48:54.464] [+]    ACCESS GRANTED: mysql shell on port 3306
```

## It's harmless

- **Text only.** `gunk` prints strings. It never runs, compiles, connects to or touches anything.
- **Addresses point nowhere.** Every IP address comes from the ranges reserved for
  documentation (RFC 5737: `192.0.2.x`, `198.51.100.x`, `203.0.113.x`), and every
  hostname ends in `.example` or `.invalid` (RFC 2606). Even copied output leads nowhere real.
- **The code isn't real.** The generated code looks plausible but isn't meant to compile.

## Requirements

- Python 3.10 or newer
- No third-party packages

## Install

From the project folder:

```sh
pip install -e .
```

This adds a `gunk` command. To run it without installing, see the next section.

### Run without installing

PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m gunk
```

Bash or another POSIX shell:

```sh
PYTHONPATH=src python -m gunk
```

In the rest of this README, `gunk` and `python -m gunk` are interchangeable.

## Usage

```
gunk [-s STYLE] [-f LANG] [-n N] [-r CPS] [--seed N] [--no-ending] [-t THEME] [--no-color] [--no-highlight] [-h] [-V] [-l]
```

With no options, `gunk` mixes every style and runs until you press **Ctrl+C**.
Ctrl+C plays a short shutdown sequence, about a second long:

```
[!] Interrupt received: aborting session
[*] Closing 6 tunnels .............. [ OK ]
[*] Zeroing memory ................. [ OK ]
[*] Wiping session keys ............ [ OK ]
[-] CONNECTION TERMINATED
```

Press Ctrl+C again to skip it, or use `--no-ending` to quit at once.

### Options

**What to show**

| Option | Value | Default | Description |
|---|---|---|---|
| `-s`, `--style` | `code`, `logs`, `hex`, `progress`, `mix` | `mix` | Which kind of output to show (see [Styles](#styles)). |
| `-f`, `--flavor` | `c`, `python`, `asm` | random per file | Language for the `code` style. Also works with `mix`. Not allowed with other styles. |

**Playback**

| Option | Value | Default | Description |
|---|---|---|---|
| `-n`, `--lines` | whole number | `0` (forever) | Stop after this many lines. Animation steps don't count, so it never stops halfway through a progress bar. |
| `-r`, `--rate` | characters per second | `0` (instant) | Type the output out character by character, like someone typing. Try `300`–`1000`. |
| `--seed` | any whole number | random | Makes a run repeatable: the same seed and options always print the same text. |
| `--no-ending` | | | On Ctrl+C, quit at once instead of playing the CONNECTION TERMINATED sequence. |

**Appearance**

| Option | Value | Default | Description |
|---|---|---|---|
| `-t`, `--theme` | `green`, `amber`, `mono` | `green` | Text colour. `mono` uses your terminal's normal colour. |
| `--no-color` | | | Plain text with no colour codes. |
| `--no-highlight` | | | Keep the theme colour but don't pick out keywords (see [Highlighting](#highlighting)). |

Colour also turns off on its own when output goes to a file or another program,
or when the `NO_COLOR` environment variable is set. Highlighting turns off with it.

**Info**

| Option | Description |
|---|---|
| `-h`, `--help` | Show the help screen and exit. |
| `-V`, `--version` | Show the version and exit. |
| `-l`, `--list-styles` | List the styles and exit. |

### Highlighting

In a terminal, important words stand out from the theme colour:

| Looks like | Used for |
|---|---|
| red reverse video | **CONNECTION TERMINATED** |
| reverse video | **ACCESS GRANTED**, `MATCH`, "Key found", "Key recovered" |
| bold red | denials and failures: ACCESS DENIED, FIREWALL BLOCKED, CHECKSUM MISMATCH, `[-]`, ... |
| bold yellow | warnings: `[!]`, `[WARN]`, "Trace at 97%", "Intrusion detection alerted" |
| bold | success: `[+]`, `[ OK ]`, "done", "Foothold established" |
| bright white | the hidden strings in hex dumps, in both the hex and the text column |
| faint | comments in generated code |

Use `--no-highlight` to turn this off and keep just the theme colour.

### Styles

| Style | What it shows |
|---|---|
| `code` | Fake source code in C, Python or assembly. |
| `logs` | Timestamped intrusion logs that play out short "operations". |
| `hex` | Hex dumps of made-up memory and files, with secrets hidden in the noise. |
| `progress` | Animated progress bars, spinner checklists and key crackers. |
| `mix` | Short bursts of every style, switching at random (default). See [`mix`](#mix). |

### Examples

```sh
# Everything, forever (Ctrl+C to stop)
gunk

# C code typed out at 600 characters per second
gunk -s code -f c -r 600

# Amber intrusion logs
gunk -s logs -t amber

# The same 100 lines every time, for repeatable recordings
gunk -n 100 --seed 42

# Save a hex dump to a file
gunk -s hex -n 500 --no-color > dump.txt

# Only show the first screenful
gunk -s code | head -40
```

**Tips for filming:** use a full-screen terminal with a dark background, add `-r` so
the text is visibly typed, and use `--seed` so you can do another take of exactly
the same output. End the take with Ctrl+C for the CONNECTION TERMINATED sequence.

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Finished normally, or the program reading the output closed (e.g. `head`). |
| `2` | Bad option or value. The error message says which. |
| `130` | Stopped with Ctrl+C (with or without the ending). |

## What each style does

### `mix`

The default. Rather than one kind of output, `mix` switches between all four
styles in short bursts, which gives the busy "something big is happening" look:

1. Pick one of `code`, `logs`, `hex` or `progress` at random.
2. Show a burst of it, aiming for 4–15 lines.
3. Pick again (it can be the same style) and repeat.

Some things are never cut short:

- **Code** always finishes the function it's in before switching.
- **Progress animations** (bars, spinners, key crackers) always finish.

Log operations and hex dumps can still be cut partway through. Each style keeps
its place between bursts, so a log operation cut off after the port scan carries
on with the break-in the next time `logs` comes up.

`--flavor` fixes the language of the code bursts, and `--seed` repeats the whole
sequence, including which style comes when.

### `code`

Each "file" opens with a header, then has one or more functions:

- **C:** a file comment, `#include`s, `#define`s, sometimes a `typedef struct`, then
  functions with nested `for`/`while`/`if`/`else` blocks (up to 3 levels deep).
- **Python:** a shebang, docstring, imports, `TARGET`/`KEY` constants, then functions
  with loops, `with` blocks and `try`/`except`.
- **Assembly:** NASM-style labels and `mov`/`xor`/`lea`/`call`/`jnz` instructions with
  comments lined up on the right.

Comments come from a list of movie lines ("TODO: don't get caught",
"magic number, ask Kev"). Without `--flavor`, each file's language is random,
weighted towards C.

### `logs`

The logs play out one "operation" after another, separated by a blank line:

1. **Recon:** resolve the target, then route through a chain of proxies.
2. **Port scan:** a port/state/service table. There's always a way in.
3. **Break-in:** failed attempts (ACCESS DENIED, FIREWALL BLOCKED, ...), then
   **ACCESS GRANTED**.
4. **One to three extras:** cracking a hash, downloading files, background service
   noise from the target, or moving on to an internal machine.
5. **Disconnect:** wiping logs, sometimes a last-second "Trace at 97%!", then out.

Timestamps come from a simulated clock, not the real one, so `--seed` still repeats
exactly. Downloads move the clock forward by their length, and the trace percentage
only rises within an operation.

### `hex`

Each dump is either a "file" or a "memory region" of a made-up process:

```
[*] Reading vault_91.bin (224 bytes): PE executable
00000000  4d 5a 90 00 03 00 00 00  77 e3 25 80 29 74 b8 83  |MZ......w.%.)t..|
...
00000050  b0 ca 3e 45 59 45 53 20  4f 4e 4c 59 00 f0 16 fe  |..>EYES ONLY....|
000000e0
[+] 1 string found: "EYES ONLY"
```

- **Files** start with a real file signature (ELF, PE, PNG, ZIP, SQLite or gzip)
  and count offsets from 0.
- **Memory regions** (heap, stack, mmap, ...) use 64-bit addresses like `0x7f2f23775000`.
- The bytes are random, mixed with zero padding, filler patterns like `DEADBEEF`
  and readable strings such as "TOP SECRET", "launch_codes.dat" and fake hostnames.
- Two layouts, picked per dump: `xxd` and `hexdump -C`. Like the real `hexdump -C`,
  repeated rows fold into a single `*`.
- A summary after each dump lists the strings found, or reports high entropy:
  "encrypted?".

### `progress`

Animated scenes that redraw in place:

- **Progress bars:** `Decrypting vault index [########......] 54.5%` with a running
  size and ETA. Sometimes a bar fails ("CHECKSUM MISMATCH") and retries from where
  it broke, or hangs at 99% for a tense moment.
- **Checklists:** numbered steps, each with a spinning `|/-\` that turns into
  `[ OK ]`, `[WARN]` or `[SKIP]`.
- **Brute-force counters:** random keys flicker past with a running count until
  a `MATCH` and "Key recovered".

The animation plays at its own pace, even with the default instant `--rate`.
When output goes to a file or another program, the animation steps are left out
and only the finished lines are written:

```
[*] Brute-forcing 48-bit key for hash bf88465f03aded29ab14c256e7d85056
    MATCH  0xbb5dbc6a3711  [ 12,854,656,780,721 / 281,474,976,710,656]   4.57%
[+] Key recovered: 0xbb5dbc6a3711
Extracting satellite uplink    [||||||||||||||||||||||||||||||] 100.0%  10.7 TB done
Downloading backup tapes       [**************************    ]  89.6%  CONNECTION RESET
                               [!] retrying from 89.6%...
Downloading backup tapes       [******************************] 100.0%  537.2 GB done
```

## Project layout

```
pyproject.toml           package metadata; defines the `gunk` command
src/gunk/
  __main__.py            lets you run `python -m gunk`
  cli.py                 options, help screen and main loop
  render.py              colour themes, typing effect and animation frames
  highlight.py           keyword rules and highlight styles
  ending.py              the Ctrl+C shutdown sequence
  vocab.py               word lists and fake IPs, hostnames and hashes
  generators/
    __init__.py          REGISTRY: style name -> generator class
    base.py              Generator base class, Text/Frame line types, helpers
    code.py              code style
    logs.py              logs style
    hexdump.py           hex style
    progress.py          progress style
tests/
  test_smoke.py          tests
```

### Adding a style

1. Create a file in `src/gunk/generators/` with a subclass of `Generator`. Set `name`
   and `description`, and make `lines()` yield one line of text at a time, forever.
   For animation, yield `Frame(text, delay=...)` for each step and a plain string
   for the finished line. The renderer draws frames in place and leaves them out
   of files.
   To style part of a line, yield `Text(line, spans=[(start, end, "secret")])` or
   build one with `compose([(text, style_or_None), ...])`. Style names are in
   `STYLES` in `src/gunk/highlight.py`. Keyword rules in the same file apply to
   every style automatically.
2. Add the class to `REGISTRY` in `src/gunk/generators/__init__.py`.

The new style then works with `--style` and appears in `--help`, `--list-styles`
and `mix` automatically. Take all randomness from `self.rng` so `--seed` keeps working.

By default `mix` may switch away after any finished line. To keep pieces whole
(the code style keeps each function together), override `units()` to yield
lists of lines that belong together.

## Running the tests

The tests use [pytest](https://pytest.org):

```sh
pip install pytest
PYTHONPATH=src python -m pytest -q tests
```

In PowerShell, set `$env:PYTHONPATH = "src"` first. If you installed with
`pip install -e .`, you don't need `PYTHONPATH`.

## Status and next steps

**Done**

- Command line: help screen, grouped options, input checks, clean exit on Ctrl+C and pipes
- `code` style: C, Python and assembly
- `logs` style: timestamped operations
- `hex` style: file and memory dumps in two layouts
- `progress` style: animated bars, checklists and brute-force counters
- Highlighting: keywords, hidden strings in hex dumps, faint code comments
- CONNECTION TERMINATED ending on Ctrl+C
- `mix` mode plays code out in whole functions

**Ideas**

- Let `mix` keep other styles' pieces whole too: a full log operation or hex dump per burst
