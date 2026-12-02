# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`asciiband.py` is a single-file, standard-library-only Python 3 tool that converts an ASCII "groove" score (drum grid + bass/guitar/piano/organ tracks) into a format-1 Standard MIDI File. There are no dependencies, no build step, no linter config, and no test suite. Keep it stdlib-only.

## Commands

```bash
python3 asciiband.py groove.txt                 # writes output.mid, prints the path
python3 asciiband.py g2.txt -o g2.mid           # custom output path
```

Note: the usage lines in the header comment say `groove.py`; the actual script is `asciiband.py`.

There are no tests. To check a change, run both sample scores (`groove.txt`, `g2.txt`) and confirm they still render without error; for behavioral changes, inspect the MIDI output (e.g. with a MIDI player or by parsing the bytes). Errors are raised as `ValueError` inside `render()` and turned into argparse errors (exit code 2) in `__main__`.

## The language spec lives in the source

The big comment block at the top of `asciiband.py` is the user-facing reference for the score language (directives, track names, token syntax, GM defaults). **When behavior changes, update that comment to match** — it is the only documentation.

## Architecture

Everything happens in `render(source) -> bytes`, in three phases:

1. **Parse lines.** Directives are matched by regex in order: `BPM|TIME|GRID|REPEAT`, then `STRUM.GUITAR`/`VOICING.GUITAR`, then `PROGRAM.<TRACK>`/`VELOCITY.<TRACK>`. Any line containing `|` is a track row: text before the first `|` is the track name; an empty name (the optional beat ruler) is skipped. Lines starting with `#` are comments, which is how whole tracks are muted.
2. **Validate geometry.** `steps = TIME / GRID` tokens per bar and `ticks = GRID * 4 * PPQ` per token must both be integers; every track must have the same bar count and tokens per bar.
3. **Emit tracks.** Track 0 is a conductor (tempo + time signature). Each score row becomes its own MTrk. Events are `(tick, order, bytes)` tuples sorted by `(tick, order)`. Order values: `-2` track name, `-1` program change, `0` note-off, `1` note-on. Note-offs sort before note-ons at the same tick, so re-striking a note works.

Module-level tables control the instruments:
- `DRUMS`: track name → GM note. All drums use channel 10 (wire 9). Drum note-off is at half a grid step.
- `PROGRAMS` / `CHANNELS` / `VELOCITIES`: melodic track defaults. To add a melodic track, add it to all three. A name in `PROGRAMS` or `DRUMS` is what makes it a valid track.
- `CHORDS`: suffix → semitone intervals (used by piano/organ, and by guitar in `TRIAD` mode).
- `SHAPES` + `guitar_voicing()`: guitar `STANDARD` voicing. It tries open-chord shapes first, then falls back to movable E-shape (A-shape for `sus2`) barre chords. `dim`/`aug` have no shape and raise an error. This mode ignores the token's octave.

Things that are easy to get wrong:
- **Melodic state per track:** `octave` persists across bars and repeats (initial octave: BASS=1, others=4). `active` holds the sounding pitches. `-` sustains; `.` or a new note sends note-off for everything in `active`.
- **REPEAT** is done by repeating the flattened token sequence, so octave state carries into the next pass.
- **Token suffix parsing:** accents (`!`) and guitar strum direction (`>`/`<`) are found by looking in the last two characters, then stripped with `rstrip`. The note regex is `([A-G])([#b]?)(-?\d+)?(.*)`, so a digit after the root is always an octave (`E5` = E in octave 5; a power chord is `Epow`).
- **Guitar strum:** a per-string delay in ticks, computed from `STRUM.GUITAR` ms and the tempo, capped so the full strum fits within one grid step. Velocity drops 2 per string.
