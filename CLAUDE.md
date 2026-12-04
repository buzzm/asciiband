# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`asciiband.py` is a single-file, standard-library-only Python 3 tool that converts an ASCII "groove" score (drum grid + bass/guitar/piano/organ tracks) into a format-1 Standard MIDI File. There are no dependencies, no build step, no linter config, and no test suite. Keep it stdlib-only.

## Commands

```bash
python3 asciiband.py examples/groove.txt              # writes examples/groove.mid, prints the path
python3 asciiband.py examples/money.txt -o take1.mid   # custom output path
python3 asciiband.py song.txt --play "CHORUS"          # play these sections instead of the PLAY lines
python3 asciiband.py examples/groove.txt --mp3 --mp4  # also audio (needs fluidsynth, ffmpeg, a GM SoundFont)
python3 asciiband.py examples/groove.txt --abc        # also groove.abc + groove.html: sheet music (score + parts)
```

There are no tests. To check a change, run all the sample scores (`examples/*.txt`) and confirm they still render without error (for refactors, confirm the MIDI bytes are unchanged); for behavioral changes, inspect the MIDI output (e.g. with a MIDI player or by parsing the bytes). Errors are raised as `ValueError` inside `render()` (and `encode()`) and turned into argparse errors (exit code 2) in `__main__`.

**Audio is the one exception to stdlib-only output:** `--mp3`/`--mp4` call `encode()`, which shells out (via `subprocess`) to `fluidsynth` (MIDI → WAV with a SoundFont from `find_soundfont()`) and `ffmpeg` (loudness-normalized MP3; MP4 with a `showwaves` waveform). Nothing outside the stdlib is imported, and plain MIDI output needs no outside programs. The committed `examples/*.mid`, `examples/*.abc`, `examples/*.html` and `examples/groove.mp4` (GeneralUser GS) are rendered output; re-render them when a score or the renderer changes (`for f in examples/*.txt; do python3 asciiband.py $f --abc; done`, plus `python3 asciiband.py examples/groove.txt --mp4`).

## The language spec lives in the source

The big comment block at the top of `asciiband.py` is the user-facing reference for the score language (directives, track names, token syntax, GM defaults). **When behavior changes, update that comment to match** — it is the only documentation.

## Architecture

The pipeline is `parse()` → `render()`:

1. **`parse(source)`** splits the file into `sections` (block sections, which hold directives and track rows, and composite sections, which hold `[(name, count)]` items), the top-level `script` (`('set', directive)` / `('play', items)` in file order), and `loose` track rows found outside any section. Keyword lines (`END SECTION`, `SECTION`, `PLAY`) are checked first, then directives via `parse_directive()` (`BPM|TIME|GRID|REPEAT`, `PROGRAM`/`VELOCITY`/`STRUM`/`VOICING.<TRACK>`, each checked against the kinds it applies to). Any other line containing `|` is a track row: text before the first `|` is the track name, and an empty name (the optional beat ruler) is skipped. Any other line is an error: nothing fails silently. Each line goes through `parse_line()`, and `parse()` prefixes its errors with the line number. Lines starting with `#` are comments, which is how whole tracks are muted.
2. **Build the play list** in `render()`: a list of `(block section, settings)` instances. A file with no sections becomes one unnamed section whose directives are all the top-level ones (this keeps old scores byte-identical). Otherwise the script runs top to bottom: `set` applies to the global settings `g`, and `play` expands items via `expand()` (recursive, with cycle detection), snapshotting `g` for each instance. `--play` replaces the list, using the settings as they stood at the first `PLAY`.
3. **Emit.** For each instance, apply the section's directives to its settings snapshot (`apply()`, where a leading `+`/`-` is relative), validate geometry (`steps = TIME / GRID` and `ticks = GRID * 4 * PPQ` must be integers, and all rows need the same bars and tokens), then emit events at the running tick `offset`. The conductor gets a tempo or time-signature event only when it changes. Each track name gets one MTrk across the whole song, created on first appearance. A program change is emitted when a section's program differs from the last one sent. Events are `(tick, order, bytes)` tuples sorted by `(tick, order)`. Order values: `-2` track name, `-1` program change, `0` note-off, `1` note-on. Note-offs sort before note-ons at the same tick, so re-striking a note works.

Module-level tables control the instruments:
- `DRUMS`: track name → GM note. All drums use channel 10 (wire 9). Drum note-off is at half a grid step.
- `PROGRAMS` / `CHANNELS` / `VELOCITIES` / `VOICINGS`: melodic track defaults (`VOICINGS` lists each kind's allowed voicings, default first). To add a melodic kind, add it to all four. A name in `DRUMS`, or a `PROGRAMS` name optionally followed by a number (`GUITAR2`), is a valid track; `melodic(name)` returns the kind. Numbered tracks take channels from `SPARE_CHANNELS` when first created in `render()`.
- Per-track settings (`PROGRAM`, `VELOCITY`, `STRUM`, `VOICING`) are dicts holding only the values set in the score; read them with `setting(s, key, name)`, which falls back to the kind's default. `PROGRAM.GUITAR` never affects `GUITAR2`.
- `VOICING` decides single notes vs chords: `NOTE` (BASS default), `CHORD` (PIANO/ORGAN default), `STANDARD`/`TRIAD` (GUITAR). Strum delay and per-string velocity drop apply to every GUITAR-kind track.
- `CHORDS`: suffix → semitone intervals (used in `CHORD` voicing, and by guitar in `TRIAD` mode).
- `SHAPES` + `guitar_voicing()`: guitar `STANDARD` voicing. It tries open-chord shapes first, then falls back to movable E-shape (A-shape for `sus2`) barre chords. `dim`/`aug` have no shape and raise an error. This mode ignores the token's octave.

Things that are easy to get wrong:
- **Settings are per instance:** a section never changes the globals; `copy_settings()` gives each instance its own copy (including the nested per-track dicts). Relative values are validated when applied, so a bad directive in a section that is never played goes unreported.
- **Melodic state per track:** `octave` resets at each section instance and persists across bars and `REPEAT` passes within it (initial octave: BASS-kind tracks 1, others 4). All notes stop at the section's end. `active` holds the sounding pitches. `-` sustains; `.` or a new note sends note-off for everything in `active`. `last` holds the pitches of the last note or chord (open strings at the start of a section): a muted hit `x` replays it for `MUTED_MS`, capped at half a step, at `MUTE`% of the track velocity; `x!` lasts twice as long at the track velocity +15. Any strum is fitted into the first half.
- **REPEAT** (within a section) is done by repeating the flattened token sequence, so octave state carries into the next pass.
- **Token suffix parsing:** trailing marks `!` (accent), `'` (staccato) and, on GUITAR-kind tracks not in `NOTE` voicing, `>`/`<` (strum direction) are split off with one regex, in any order. A staccato note's note-offs are sent at half a step (`off(t+length)`), and the strum delay is capped to that shorter length. The note regex is `([A-G])([#b]?)(-?\d+)?(.*)`, so a digit after the root is always an octave (`E5` = E in octave 5; a power chord is `Epow`).
- **Swing:** step times come from `at(i)`, not `i*ticks`: steps are paired, and an odd step starts `SWING`% of the way through its pair. Anything sized to "one step" (drum note-off at half a step, the strum cap) uses that step's actual swung length. At `SWING: 50` this is exactly `i*ticks`, so straight output is unchanged.
- **`EXTENDS`:** resolved once at the end of `parse()` by `inherit()`, which rewrites the child in place: `directives = parent + child`, `rows = {**parent, **child}` (a replaced row keeps the parent's position, so track order and output bytes match a hand-copied section). Parents resolve first, so chains work. Everything after `parse()` sees ordinary block sections. Verified by converting SOLO2/SOLO3 in `examples/money.txt` to `EXTENDS SOLO1`: the output was byte-identical.
- **`!` crash decoration:** `parse_items()` returns `(name, count, crash)` and `expand()` returns `(section, crash)` pairs, marking the first block of each repetition of a `!` item. In emit, a crash instance gets a copy of `rows` (with an all-rest CRASH row added if the section has none), and the flattened CRASH `seq[0]` is set to `x` if it is `.`. The section's own rows are never mutated.
- **Drum ornaments** (`g`, `f`/`F`, `d`/`D`): grace notes are emitted *before* the step's tick, so they can land in the previous section's time. The gap is `FLAM` ms converted to ticks, capped so all grace notes fit in half of both this step and the previous one (swing makes them differ). Each grace note's note-off is at the next stroke's tick (order 0 sorts before the note-on at 1), so the same drum note is never on twice. Grace notes before tick 0 are dropped. Ghost and grace velocity is `GHOST`% of the track velocity.
- **Guitar strum:** a per-string delay in ticks, computed from `STRUM.GUITAR` ms and the tempo, capped so the full strum fits within the step. Velocity drops 2 per string.

### Sheet music (`--abc`)

The ABC writer (the `# --- ABC notation` block, entry point `abc()`) shares only `play_list()` (play order: sections, instances, and the PLAY items with their settings snapshots), `split_token()` and `parse_note()` with `render()`; MIDI-only logic (strum, swing timing, velocity, grace timing) is not touched. Design and plan: `docs/superpowers/specs/2026-12-04-abc-notation-design.md`, `docs/superpowers/plans/2026-12-04-abc-notation.md`.
- `notation_sections()` lists each block section once (settings from its first play); `section_labels()` merges sections that look the same to one part (`A / B`, `None` = tacet); `form_lines()` writes the Form text from the PLAY items. `voice_bars()` (melodic: notes, or chord symbols over `style=rhythm` slashes) and `drum_bars()` (one percussion voice, `PERCMAP`) return one ABC string per bar.
- The target renderer is abcjs. It applies an inline `[L:]` to every voice, so each tune uses **one fixed `L:`** (the smallest straight unit of any section) and writes each grid step as a multiple of it; never emit `[L:]`. Avoid `Z` multi-bar rests (mis-measured after a meter change).
- Triplet grids (1/6, 1/12, 1/24) are written as `(3` groups of a unit half as long again; any GRID that is not 1/2^n or 1/(3*2^n) is a `ValueError` from `geometry()`.
- `K:C` everywhere, with accidentals tracked per bar by `abc_pitch()` (a natural `=` when needed). Bass and guitar NOTE parts are written an octave up (`shift=(7,12)`); `HORNS` (by GM program) transposes horn parts only, never the score.
- `abc_html()` wraps the ABC text in `<name>.html`: abcjs 6.7.3 from jsDelivr (pinned, with an SRI hash; update `ABCJS`/`ABCJS_SRI` together), one box per tune with a Print button that prints that part only. The ABC is embedded as a JS string (`</` escaped) so the page works from `file://`.
- To check output, parse it with abcjs (e.g. `abcjs.parseOnly()` in Node: no warnings, every bar the right length in every voice) and look at it rendered.
