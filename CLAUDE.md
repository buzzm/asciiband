# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`asciiband.py` is a single-file, standard-library-only Python 3 tool that converts an ASCII "groove" score (drum grid + bass/guitar/piano/organ tracks) into a format-1 Standard MIDI File. There are no dependencies, no build step, no linter config, and no test suite. Keep it stdlib-only.

## Commands

```bash
python3 asciiband.py examples/groove.txt              # writes output.mid, prints the path
python3 asciiband.py examples/money.txt -o money.mid   # custom output path
python3 asciiband.py song.txt --play "CHORUS"          # play these sections instead of the PLAY lines
python3 midi2ascii.py examples/night_fever.mid -o nf.txt   # MIDI -> score (transcription, not a round trip)
python3 verify.py examples/*.txt -q                  # check midi2ascii: transcribe, re-render, compare
```

There are no tests. To check a change, run all the sample scores (`examples/*.txt`) and confirm they still render without error (for refactors, confirm the MIDI bytes are unchanged); for behavioral changes, inspect the MIDI output (e.g. with a MIDI player or by parsing the bytes). Errors are raised as `ValueError` inside `render()` and turned into argparse errors (exit code 2) in `__main__`.

## The language spec lives in the source

The big comment block at the top of `asciiband.py` is the user-facing reference for the score language (directives, track names, token syntax, GM defaults). **When behavior changes, update that comment to match** — it is the only documentation.

`midi2ascii.py` goes the other way: it imports `CHORDS` and `plural` from `asciiband.py`, and its own top-of-file comment is its reference (update it when its behavior changes). To check it, run `verify.py` (its docstring says what it compares): it transcribes, re-renders with `asciiband.py`, and compares note starts in absolute time (ms through each file's tempo map) plus the meter and tempo maps, since comparing grid steps alone is blind to wrong meters and tempos. Run it on `examples/*.txt` and on any real `.mid` at hand; it exits 1 on a failure.

## Architecture

The pipeline is `parse()` → `render()`:

1. **`parse(source)`** splits the file into `sections` (block sections, which hold directives and track rows, and composite sections, which hold `[(name, count)]` items), the top-level `script` (`('set', directive)` / `('play', items)` in file order), and `loose` track rows found outside any section. Keyword lines (`END SECTION`, `SECTION`, `PLAY`) are checked first, then directives via `parse_directive()` (`BPM|TIME|GRID|REPEAT`, `PROGRAM`/`VELOCITY`/`STRUM`/`VOICING.<TRACK>`, each checked against the kinds it applies to). Any other line containing `|` is a track row: text before the first `|` is the track name, and an empty name (the optional beat ruler) is skipped. Any other line is an error: nothing fails silently. Each line goes through `parse_line()`, and `parse()` prefixes its errors with the line number. Lines starting with `#` are comments, which is how whole tracks are muted.
2. **Build the play list** in `render()`: a list of `(block section, settings)` instances. A file with no sections becomes one unnamed section whose directives are all the top-level ones (this keeps old scores byte-identical). Otherwise the script runs top to bottom: `set` applies to the global settings `g`, and `play` expands items via `expand()` (recursive, with cycle detection), snapshotting `g` for each instance. `--play` replaces the list, using the settings as they stood at the first `PLAY`.
3. **Emit.** For each instance, apply the section's directives to its settings snapshot (`apply()`, where a leading `+`/`-` is relative), validate geometry (`steps = TIME / GRID` and `ticks = GRID * 4 * PPQ` must be integers, and all rows need the same bars and tokens), then emit events at the running tick `offset`. The conductor gets a tempo or time-signature event only when it changes. Each track name gets one MTrk across the whole song, created on first appearance. A program change is emitted when a section's program differs from the last one sent. Events are `(tick, order, bytes)` tuples sorted by `(tick, order)`. Order values: `-3` the `--embed` score (FF 7F, conductor), `-2` track name, `-1` program change, `0` note-off (conductor: tempo), `1` note-on (conductor: time signature), `2` the section's marker (FF 06, conductor; every block-section instance, none for a file without sections). Note-offs sort before note-ons at the same tick, so re-striking a note works.

Module-level tables control the instruments:
- `DRUMS`: track name → GM note. All drums use channel 10 (wire 9). Drum note-off is at half a grid step.
- `PROGRAMS` / `CHANNELS` / `VELOCITIES` / `VOICINGS`: melodic track defaults (`VOICINGS` lists each kind's allowed voicings, default first). To add a melodic kind, add it to all four. A name in `DRUMS`, or a `PROGRAMS` name optionally followed by a number (`GUITAR2`), is a valid track; `melodic(name)` returns the kind. Numbered tracks take channels from `SPARE_CHANNELS` when first created in `render()`.
- Per-track settings (`PROGRAM`, `VELOCITY`, `STRUM`, `VOICING`) are dicts holding only the values set in the score; read them with `setting(s, key, name)`, which falls back to the kind's default. `PROGRAM.GUITAR` never affects `GUITAR2`.
- `VOICING` decides single notes vs chords: `NOTE` (BASS default), `CHORD` (PIANO/ORGAN default), `STANDARD`/`TRIAD` (GUITAR). Strum delay and per-string velocity drop apply to every GUITAR-kind track.
- `CHORDS`: suffix → semitone intervals (used in `CHORD` voicing, and by guitar in `TRIAD` mode). Keys that start with a digit (`7`, `9`, `7#9`...) are written in scores with a `dom` prefix; `written(suffix)` gives the score spelling, and `midi2ascii.py` uses it. Adding a chord changes `midi2ascii.py`'s chord naming (it searches all of `CHORDS`), so check its output and `verify.py` too.
- `SHAPES` + `guitar_voicing()`: guitar `STANDARD` voicing. It tries open-chord shapes first, then falls back to movable E-shape (A-shape for `sus2`) barre chords. `dim`, `aug`, the extended chords and slash chords have no shape and raise an error (use `TRIAD`). This mode ignores the token's octave.

Things that are easy to get wrong:
- **Settings are per instance:** a section never changes the globals; `copy_settings()` gives each instance its own copy (including the nested per-track dicts). Relative values are validated when applied, so a bad directive in a section that is never played goes unreported.
- **Melodic state per track:** `octave` resets at each section instance and persists across bars and `REPEAT` passes within it (initial octave: BASS-kind tracks 1, others 4). All notes stop at the section's end. `active` holds the sounding pitches. `-` sustains; `.` or a new note sends note-off for everything in `active`. `last` holds the pitches of the last note or chord (open strings at the start of a section): a muted hit `x` replays it for `MUTED_MS`, capped at half a step, at `MUTE`% of the track velocity; `x!` lasts twice as long at the track velocity +15. Any strum is fitted into the first half.
- **REPEAT** (within a section) is done by repeating the flattened token sequence, so octave state carries into the next pass.
- **Token suffix parsing:** trailing marks `!` (accent), `'` (staccato) and, on GUITAR-kind tracks not in `NOTE` voicing, `>`/`<` (strum direction) are split off with one regex, in any order. A staccato note's note-offs are sent at half a step (`off(t+length)`), and the strum delay is capped to that shorter length. The note regex is `([A-G])([#b]?)(-?\d+)?(.*)`, so a digit after the root is always an octave (`E5` = E in octave 5; a power chord is `Epow`). The rest is split at `/` into the chord suffix (a leading `dom` before a digit is stripped) and an optional slash bass note, which is added below the chord (nearest below unless it has an octave) and does not change the track's octave.
- **`%` bars** are expanded in `parse_line()` into a copy of the previous bar's tokens, so everything after parsing (including `EXTENDS` shape checks) sees ordinary bars.
- **Swing:** step times come from `at(i)`, not `i*ticks`: steps are paired, and an odd step starts `SWING`% of the way through its pair. Anything sized to "one step" (drum note-off at half a step, the strum cap) uses that step's actual swung length. At `SWING: 50` this is exactly `i*ticks`, so straight output is unchanged.
- **`EXTENDS`:** resolved once at the end of `parse()` by `inherit()`, which rewrites the child in place: `directives = parent + child`, `rows = {**parent, **child}` (a replaced row keeps the parent's position, so track order and output bytes match a hand-copied section). Parents resolve first, so chains work. Everything after `parse()` sees ordinary block sections. Verified by converting SOLO2/SOLO3 in `examples/money.txt` to `EXTENDS SOLO1`: the output was byte-identical.
- **`!` crash decoration:** `parse_items()` returns `(name, count, crash)` and `expand()` returns `(section, crash)` pairs, marking the first block of each repetition of a `!` item. In emit, a crash instance gets a copy of `rows` (with an all-rest CRASH row added if the section has none), and the flattened CRASH `seq[0]` is set to `x` if it is `.`. The section's own rows are never mutated.
- **Drum ornaments** (`g`, `f`/`F`, `d`/`D`): grace notes are emitted *before* the step's tick, so they can land in the previous section's time. The gap is `FLAM` ms converted to ticks, capped so all grace notes fit in half of both this step and the previous one (swing makes them differ). Each grace note's note-off is at the next stroke's tick (order 0 sorts before the note-on at 1), so the same drum note is never on twice. Grace notes before tick 0 are dropped. Ghost and grace velocity is `GHOST`% of the track velocity.
- **Guitar strum:** a per-string delay in ticks, computed from `STRUM.GUITAR` ms and the tempo, capped so the full strum fits within the step. Velocity drops 2 per string.
