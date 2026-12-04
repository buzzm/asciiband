# ABC Notation Output Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `python3 asciiband.py song.txt --abc` also writes `song.abc`: a full score plus one part per player, in ABC notation, with a comment saying how to print it from a browser.

**Architecture:** Move the play-list building out of `render()` into `play_list()`, and the token splitting into `split_token()`/`parse_note()`, so the MIDI output and the new ABC writer share them. The MIDI bytes must not change. A new `abc()` function in `asciiband.py` writes each block section once (per-part merging for parts), with a form line built from the PLAY items. MIDI-only logic is not touched.

**Tech Stack:** Python 3 standard library only (one file, `asciiband.py`). Checks use `unittest` plus a Node/abcjs checker. Both live in the scratchpad, outside the repo, because the project has no test suite (see CLAUDE.md).

**Spec:** `docs/superpowers/specs/2026-12-04-abc-notation-design.md`

## Global Constraints

- Stdlib only. Everything goes into the single file `asciiband.py`, in its existing terse style. User errors are `ValueError`.
- The MIDI output stays byte-identical for every `examples/*.txt`, and for the two `--play` variants saved in the baseline (below).
- The target renderer is **abcjs**. Every generated tune must give no `parseOnly` warnings and have correct bar lengths in every voice (`check_abc.js`).
- **Use one `L:` per tune, and never use inline `[L:]`.** abcjs applies an inline `[L:]` to all voices (checked with abcjs 6). Meter and tempo changes go inline (`[M:7/4]`, `[Q:1/4=120]`) in **every** voice of the score.
- Don't use `Z` multi-measure rests in multi-voice tunes, because abcjs mis-measures them after a meter change. Write `z<n>` instead.
- No key signatures: `K:C`, with accidentals written per bar (a natural `=` where needed).
- Rendered examples are committed: re-render `examples/*.mid` and add `examples/*.abc`.
- Document the feature in the header comment of `asciiband.py` (the only user doc), CLAUDE.md and README.

## Test setup (used by every task)

- Scratchpad: `S=/private/tmp/claude-501/s/662974421741/scratchpad`.
- `$S/baseline/*.mid` holds the MIDI renders from before any change. It was made from commit `53c3c8a` with:
  - `python3 asciiband.py examples/<name>.txt -o $S/baseline/<name>.mid` for every example;
  - `money-play.mid`, made with `--play "BAR1, CHORUS"`;
  - `saints-play.mid`, made with `--play "CHORUS * 2, ENDING"`.
- `$S/abcjs-check/check_abc.js` already exists, with abcjs 6 installed next to it. Run it as `node $S/abcjs-check/check_abc.js file.abc ...`. For each tune it prints parse warnings and every bar whose length is wrong. It exits 1 on any problem.
- Unit tests go in `$S/abc_tests/test_abc.py` (`unittest`). The file starts with `sys.path.insert(0, '/Users/drucev/projects/asciiband'); import asciiband as ab`. Run it with `python3 -m unittest discover -s $S/abc_tests -v`.
- Byte check script `$S/midi_same.sh`. Task 1 writes it: it re-renders every baseline case and `cmp`s it, then prints `MIDI identical` or the differing names and exits 1.

## Review Focus

1. **A note held over a bar line, and accidentals inside a bar:** `G# - | - .` must tie over the bar. `G# G` in one bar must write `^G =G`. A new bar resets the accidentals. The test is in Task 2/3.
2. **Sections with different GRID or TIME in one song:** `night_moves` (1/8 and 1/16) and `money` (7/4, 4/4, 6/4, 1/12) must keep every score voice in step bar for bar. The check is `check_abc.js` on all examples, in Task 6.
3. **A track that plays in only some sections:** score voices get bar-length rests, and the part's form line says `tacet N bars`. The test is in Task 5.
4. **A plain file with no sections, and a top-level `REPEAT`** (`groove.txt`, `REPEAT: 2`): repeat bars and no form line. The test is in Task 6.
5. **A muted `x` before any note in a section** (bass open E, guitar open strings) and the `pow` chord symbol shown as `5`. The test is in Task 3.

---

### Task 1: Shared play list and token helpers (refactor, MIDI byte-identical)

**Files:**
- Modify: `asciiband.py` (`render()` at about lines 470–490 and its token split at about 559–572)
- Create: `$S/midi_same.sh`, `$S/abc_tests/test_abc.py`

**Interfaces:**
- Produces:
  - `play_list(source: str, play: str|None=None) -> tuple[dict, list[tuple[dict, dict, bool]], list[tuple[list[tuple[str,int,bool]], dict]]]`, returning `(sections, instances, plays)`.
    - `instances` is exactly what `render()` builds today.
    - `plays` holds one `(items, settings snapshot)` per PLAY line, in order. With `--play` it is `[(parse_items(play), before-settings)]`. For a plain file it is `[]`.
    - It raises the same `ValueError`s as today.
  - `split_token(token: str) -> tuple[str, str]`, returning `(body, marks)`, using the regex `(.*?)([!<>']*)`.
  - `parse_note(body: str) -> tuple[str, str, int|None, str] | None`, returning `(letter, acc, octave, suffix)` from `([A-G])([#b]?)(-?\d+)?(.*)`, or `None` if the body doesn't match.

- [ ] **Step 1:** Write `$S/midi_same.sh`. It re-runs the seven baseline commands into `$S/after/` and `cmp`s each file against `$S/baseline/`. Run it now. Expected: `MIDI identical`, which shows the script works.
- [ ] **Step 2: Write the failing tests** `test_split_token` and `test_parse_note`:
  ```python
  self.assertEqual(ab.split_token("E>!'"), ('E', ">!'"))
  self.assertEqual(ab.split_token('x!'), ('x', '!'))
  self.assertEqual(ab.parse_note('G#m'), ('G', '#', None, 'm'))
  self.assertEqual(ab.parse_note('E5'), ('E', '', 5, ''))
  self.assertEqual(ab.parse_note('Bb-1pow'), ('B', 'b', -1, 'pow'))
  self.assertIsNone(ab.parse_note('H2'))
  ```
  and `test_play_list`:
  ```python
  src = open('/Users/drucev/projects/asciiband/examples/money.txt').read()
  secs, inst, plays = ab.play_list(src)
  self.assertEqual(len(plays), 9)
  self.assertEqual([p[1]['BPM'] for p in plays[3:6]], [110.0, 120.0, 122.0])  # top-level BPM: +10, +2
  self.assertEqual(ab.play_list(src, 'CHORUS')[2][0][0], [('CHORUS', 1, False)])
  ```
- [ ] **Step 3:** Run the tests. Expected: FAIL with `AttributeError: module 'asciiband' has no attribute 'split_token'`.
- [ ] **Step 4:** Implement the three functions by moving the existing code out of `render()`. `render()` starts with `sections, instances, _ = play_list(source, play)` and calls `split_token`/`parse_note` where it inlines the regexes today. The error text stays the same.
- [ ] **Step 5:** Run the tests and `bash $S/midi_same.sh`. Expected: tests PASS, and the script prints `MIDI identical`.
- [ ] **Step 6:** Commit: `git add asciiband.py && git commit -m "Factor play_list() and token helpers out of render()"`.

### Task 2: Pitch spelling, transposition, durations and grid geometry

**Files:**
- Modify: `asciiband.py`: add a `# --- ABC notation ---` block after `encode()`, before `__main__`.
- Test: `$S/abc_tests/test_abc.py`

**Interfaces:**
- Produces:
  - `abc_pitch(letter: str, acc: str, octave: int, bar_acc: dict) -> str`.
    - ABC octaves: C4 = `C`, C5 = `c`, C6 = `c'`, C3 = `C,`.
    - `acc` is one of `'' '#' 'b'`.
    - `bar_acc` maps `(letter, octave)` to the last accidental written in this bar. The caller resets it to `{}` at each bar line.
    - Write `^`/`_`/`=` only when `acc` differs from `bar_acc.get((letter, octave), '')`, then update `bar_acc`.
  - `transpose(letter: str, acc: str, octave: int, steps: int, semis: int) -> tuple[str, str, int]`. This is diatonic transposition: move the letter by `steps`, then choose an accidental so that the pitch rises by `semis`. If that needs a double sharp or double flat, respell it enharmonically to a single accidental or a natural.
  - `split_units(n: int) -> list[int]`. This splits a length (in `L:` units) into tied pieces, each of the form `1·2^k` or `3·2^k`, greedy and largest first.
  - `abc_len(n: int) -> str`, giving `''` for 1, else `str(n)`.
  - `geometry(s: dict) -> tuple[Fraction, bool]`, returning `(straight unit, triplet)` for the section settings `s`.
    - GRID `1/2^n` gives `(GRID, False)`.
    - GRID `1/(3·2^n)` gives `(GRID*3/2, True)`.
    - Any other grid raises `ValueError(f'GRID {grid} cannot be written as notation (use 1/2^n or a triplet grid such as 1/12)')`. The caller adds the section prefix.

- [ ] **Step 1: Write the failing tests** `test_abc_pitch`, `test_transpose`, `test_split_units` and `test_geometry`:
  ```python
  b = {}
  self.assertEqual([ab.abc_pitch(*n, b) for n in [('G','#',4),('G','',4),('G','#',4)]], ['^G','=G','^G'])
  self.assertEqual(ab.abc_pitch('E','',1,{}), 'E,,,')
  self.assertEqual(ab.abc_pitch('C','',6,{}), "c'")
  self.assertEqual(ab.transpose('C','',4,1,2), ('D','',4))      # B♭ trumpet
  self.assertEqual(ab.transpose('E','b',4,1,2), ('F','',4))
  self.assertEqual(ab.transpose('B','',3,8,14), ('C','#',5))    # tenor sax, M9
  self.assertEqual(ab.transpose('F','#',4,5,9), ('D','#',5))    # alto sax, M6
  self.assertEqual(ab.split_units(5), [4,1]); self.assertEqual(ab.split_units(7), [6,1]); self.assertEqual(ab.split_units(6), [6])
  self.assertEqual(ab.geometry({'GRID':Fraction(1,12)}), (Fraction(1,8), True))
  self.assertEqual(ab.geometry({'GRID':Fraction(1,16)}), (Fraction(1,16), False))
  with self.assertRaisesRegex(ValueError, 'GRID 1/5'): ab.geometry({'GRID':Fraction(1,5)})
  ```
- [ ] **Step 2:** Run the tests. Expected: FAIL (`no attribute 'abc_pitch'`).
- [ ] **Step 3:** Implement the five functions with the signatures above.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit: `git commit -am "ABC helpers: pitch spelling, transposition, durations, grid geometry"`.

### Task 3: Melodic voice writer (notes and chord slashes)

**Files:**
- Modify: `asciiband.py` (ABC block)
- Test: `$S/abc_tests/test_abc.py`

**Interfaces:**
- Consumes: `split_token`, `parse_note`, `setting`, `melodic`, `abc_pitch`, `transpose`, `split_units`, `geometry` (Tasks 1–2).
- Produces: `voice_bars(name: str, bars: list[list[str]], s: dict, unit: Fraction, shift: tuple[int,int]=(0,0)) -> list[str]`.
  - It returns one ABC string per bar, with no bar lines. `s` is the section's settings with its directives applied.
  - `unit` is the tune's `L:`. One token lasts `straight unit / unit` L-units, which must be a whole number.
  - `shift = (steps, semis)` is applied to every written pitch. Pass `(7, 12)` for the bass/guitar octave, or an instrument transposition.
  - The octave state follows the MIDI rules: it starts at 1 for BASS-kind tracks and 4 otherwise, and a written octave sets it.
  - `REPEAT` is not expanded here. The caller writes repeat bars.

Rules, from the spec:
- **NOTE voicing gives pitches.** A note plus the `-` tokens after it becomes one note of the summed length, split with `split_units` and joined with `-` ties, including over bar lines. `.` gives a rest, and consecutive rests merge within a bar.
- **CHORD, STANDARD and TRIAD voicings give rhythm slashes.** Each note is written at `B` (pitch is ignored under `style=rhythm`). A `"Sym"` chord symbol goes on the first slash of each chord change. Repeated identical chords show no new symbol. The symbol is the root, then `♯`/`♭` for `#`/`b`, then the suffix, with `pow` shown as `5`. Use ASCII `#` and `b` in symbols if abcjs mis-renders `♯`/`♭`; check by eye in Task 6.
- **Marks:** `!` gives `!>!`, `'` gives `.`, `<` gives `u` and `>` gives `v`. A token's `> <` mark only shows when written.
- **Muted `x`:** NOTE voicing writes the last pitch (bass `E1` before any note) with `!style=x!`. Chord voicing writes an `!style=x!` slash. `x!` adds `!>!`.
- **Triplet grids:** tokens group in threes per beat-third. Each group is written `(3` plus its members. Holds merge inside a group, and a hold across groups is tied. A group that is one held note, or a full rest, is written as a plain straight note or rest of the group's length, with no `(3`.

- [ ] **Step 1: Write the failing tests** (here `S1` is `ab.defaults()`, with `VOICING` set as noted, and `u = Fraction(1,8)`):
  ```python
  self.assertEqual(ab.voice_bars('BASS', [['G#1','-','.','.','G','.','A','-'],['-','.','.','.','.','.','.','.']], S1, u, (7,12)),
                   ['^G,,2 z2 =G,, z A,,2-', 'A,, z7'])   # G after G# in the same bar needs =
  self.assertEqual(ab.voice_bars('BASS', [['x','E1','x!','.','.','.','.','.']], S1, u, (7,12)),
                   ['!style=x!E,, E,, !>!!style=x!E,, z5'])
  self.assertEqual(ab.voice_bars('GUITAR', [['Epow>','-','E<','.','Bm7','-','-','-']], S1, u),
                   ['"E5"vB2 "E"uB z "Bm7"B4'])   # E differs from Epow, so it gets a symbol
  s12 = {**S1, 'GRID': Fraction(1,12)}
  self.assertEqual(ab.voice_bars('BASS', [['B1','-','-','B1','.','D2']+['.']*6], s12, u, (7,12)), ['B,,2 (3B,,zD, z4'])
  ```
  Also add `test_accidental_natural`: `['G#','G','G#','.',...]` in one bar gives `^G =G ^G`, and the next bar's `G#` is written `^G` again.
- [ ] **Step 2:** Run the tests. Expected: FAIL (`no attribute 'voice_bars'`).
- [ ] **Step 3:** Implement `voice_bars`. Raise `ValueError` for the same bad tokens the MIDI writer rejects, reusing the same messages where possible. Notation runs only after `render()` has already accepted the score, so this is a safety net.
- [ ] **Step 4:** Run the tests. Expected: PASS. Then write each expected string into a one-voice tune with `M:4/4` and `L:1/8` and run `check_abc.js` on it. Expected: exit 0.
- [ ] **Step 5:** Commit: `git commit -am "ABC: melodic voice writer"`.

### Task 4: Drum voice writer

**Files:** Modify `asciiband.py` (ABC block). Test in `$S/abc_tests/test_abc.py`.

**Interfaces:**
- Produces:
  - `PERCMAP`: a dict from drum token target to `(abc note, MIDI note, head)`. Use these exact values (common drum-chart layout, treble positions):
    - `KICK`: `('F',36,'')`
    - `SNARE`: `('c',38,'')`
    - `HH`: `('g',42,'x')`, and open hi-hat `HHO`: `('^g',46,'x')`
    - `RIDE`: `('f',51,'x')`
    - `CRASH`: `('a',49,'x')`
    - `HITOM`: `('e',48,'')`
    - `MIDTOM`: `('d',45,'')`
    - `FLRTOM`: `('A',41,'')`
  - `PERCMAP_LINES: str`: the `%%percmap` lines, one per entry, e.g. `%%percmap g 42 x`.
  - `drum_bars(rows: dict[str, list[list[str]]], s: dict, unit: Fraction) -> list[str]`. All drum rows merge into one voice (stems up), and hits on the same step form a chord `[Fc]`.

Rules:
- A hit lasts until the next hit in the merged voice, but never past the next beat. Fill the rest of the beat with a rest, and never tie drums. The beat is a quarter, or a dotted quarter when TIME is `n/8` with `n % 3 == 0`.
- `X` gives `!>!`. `o` writes `^g` with `!open!`. `f`/`F` gives one grace note before the chord: `{c}`, using the flammed drum's own note. `d`/`D` gives two: `{cc}`.
- `g` (ghost) has no parenthesized notehead in abcjs (`!(.!` is rejected). Write it as the plain note with a `"_(g)"`-style annotation, or with `!style=...!` if one renders cleanly. It must pass `check_abc.js`, and the choice goes in the `--abc` doc comment.
- When several decorations land on one chord, put them before the chord.
- Triplet grids are grouped as in Task 3.

- [ ] **Step 1: Write the failing test** `test_drum_bars`:
  ```python
  rows = {'HH':[['x','x','x','x','o','x','x','x']], 'SNARE':[['.','.','X','.','.','.','f','.']], 'KICK':[['x','.','.','.','x','.','.','.']]}
  self.assertEqual(ab.drum_bars(rows, ab.defaults(), Fraction(1,8)),
                   ['[Fg]g !>![cg]g !open![F^g]g {c}[cg]g'])
  ```
- [ ] **Step 2:** Run the test. Expected: FAIL.
- [ ] **Step 3:** Implement `drum_bars`.
- [ ] **Step 4:** Run the test. Expected: PASS. Then wrap the result in `V:D clef=perc` plus `PERCMAP_LINES` and run `check_abc.js` on it. Expected: exit 0.
- [ ] **Step 5:** Commit: `git commit -am "ABC: drum voice writer"`.

### Task 5: Sections, per-part merging and form lines

**Files:** Modify `asciiband.py` (ABC block). Test in `$S/abc_tests/test_abc.py`.

**Interfaces:**
- Consumes: `play_list`, `expand`, `apply`, `copy_settings`, `geometry`.
- Produces:
  - `notation_sections(sections, instances) -> list[dict]`. It returns the distinct block sections in first-play order. Each is `{'name', 'rows', 's', 'bars', 'repeat'}`, where:
    - `s` is the settings of the first instance with the section's directives applied;
    - `bars` is the bar count of one pass;
    - `repeat` is `s['REPEAT']`.
    - It validates geometry, and errors are prefixed `Section NAME: `.
  - `section_labels(nsecs, tracks: list[str]) -> dict[str, str|None]`. It gives each section its label for a part that plays `tracks` (one melodic track, or all `DRUMS` names for the drum part).
    - `None` means the part only rests in that section (tacet).
    - Sections whose `tracks` rows, `TIME`, `GRID`, `BPM`, `SWING`, `REPEAT` and voicings are equal share the label `"A / B / C"`, listing the names in first-play order.
    - A missing row counts as all rests.
    - For the full score, `tracks=None`, and each section is labelled with its own name.
  - `form_lines(sections, plays, labels: dict, bars: dict[str,int]) -> list[str]`. It returns the form text lines.
    - Line 1 starts `Form: ` and lists every PLAY item as written: `NAME`, then ` ×n` when n > 1, then ` (crash)` for a `!` item, joined by `, `. For a block section the part's label is used instead of NAME.
    - A PLAY line whose settings snapshot differs from the previous one in BPM or TIME adds ` (♩=BPM)` or ` (M/N)` to its first item.
    - Then one line per composite used, `NAME = ...`, expanded one level the same way.
    - In each line, runs of the same label collapse into `LABEL ×k`.
    - Tacet entries become `tacet N bars`, with consecutive tacets summed. A composite whose items are all tacet is shown as `tacet N bars` where it is used, and gets no line of its own.
    - For a plain file (`plays == []`) it returns `[]`.

- [ ] **Step 1: Write the failing tests.** `test_labels_money_drums`:
  ```python
  src = open(EX+'money.txt').read(); secs, inst, plays = ab.play_list(src)
  ns = ab.notation_sections(secs, inst)
  lab = ab.section_labels(ns, list(ab.DRUMS))
  self.assertEqual(lab['BAR1A'], 'BAR1A / BAR1B / BAR1C'); self.assertIsNone(lab['INTRO1'])
  ```
  `test_form_lines` (a small inline score):
  ```python
  src = '''SECTION A\nBASS | E1 . . . . . . . |\nEND SECTION
  SECTION B\nBASS | . . . . . . . . |\nKICK | x . . . . . . . |\nEND SECTION
  SECTION AB = A * 2, B
  PLAY !AB, B * 3\nBPM: 90\nPLAY A'''
  secs, inst, plays = ab.play_list(src); ns = ab.notation_sections(secs, inst)
  bars = {n['name']: n['bars']*n['repeat'] for n in ns}
  self.assertEqual(ab.form_lines(secs, plays, ab.section_labels(ns, ['BASS']), bars),
      ['Form: AB (crash), tacet 3 bars, A (♩=90)', 'AB = A ×2, tacet 1 bar'])
  ```
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement the three functions.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit: `git commit -am "ABC: section list, per-part merging, form lines"`.

### Task 6: Assemble the ABC file, add the `--abc` CLI, docs and examples

**Files:** Modify `asciiband.py` (ABC block, header comment, `__main__`), `CLAUDE.md` and `README.md`. Add `examples/*.abc` and re-render `examples/*.mid`.

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `HORNS`: a dict from GM program to `(instrument, key or '', steps, semis, clef)`, using these exact values:
    - `56`: `('Trumpet','B♭',1,2,'treble')`
    - `59`: `('Muted trumpet','B♭',1,2,'treble')`
    - `57`: `('Trombone','',0,0,'bass')`
    - `58`: `('Tuba','',0,0,'bass')`
    - `60`: `('French horn','F',4,7,'treble')`
    - `64`: `('Soprano sax','B♭',1,2,'treble')`
    - `65`: `('Alto sax','E♭',5,9,'treble')`
    - `66`: `('Tenor sax','B♭',8,14,'treble')`
    - `67`: `('Baritone sax','E♭',12,21,'treble')`
    - `71`: `('Clarinet','B♭',1,2,'treble')`
  - `abc(source: str, play: str|None=None, title: str='Score') -> str`.

The file layout, in order:
1. **The `%` header comment.**
   - What the file is, and the source score name.
   - How to print it: "Open an abcjs-based ABC editor in a browser, paste this whole file, pick a tune, and use the browser's Print (Save as PDF)." Give two URLs. Before writing them, check that both load and render a pasted multi-tune file. Candidates: `https://editor.drawthedots.com/` and `https://michaeleskin.com/abctools/abctools.html`.
   - `X:1` is the full score; `X:2` onward are the parts.
   - The conventions: swing is shown as text; bass and guitar are written an octave up; horn parts are transposed; the ghost-note style chosen in Task 4.
2. **`X:1`**, with:
   - `T:<title> — Score`;
   - the form lines as `%%text` lines;
   - `M:`, `Q:1/4=BPM` and `L:<unit>` (the smallest straight unit over all sections);
   - `%%score` with one staff per track in MIDI track order and drums last;
   - `V:` lines with clefs and `style=rhythm`, as below, and the `%%percmap` lines in the drum voice;
   - `K:C`.
   - Then, per section, a line block with `[V:X]` for each voice. Each voice's first bar in the section carries:
     - `[P:NAME]` (top voice only), plus `"^Swing"` when SWING > 50 (top voice only);
     - inline `[M:]`/`[Q:]` when they change, in every voice;
     - `|:` … `:|` when REPEAT ≥ 2, with `"^×n"` when n > 2.
   - A voice with no row in a section gets `z<bar length>` for each bar. Use at most 4 bars per ABC line; a longer section continues on new line blocks.
3. **`X:2`…**: one tune per melodic track in MIDI track order, then `DRUMS` if there are any drum tracks.
   - Each has `T:<title> — <part name>` and its own form lines.
   - It holds only its non-tacet merged sections, each labelled `[P:<label>]`.
   - Part names: the track name, or `"<Instrument> in <key> (<TRACK>)"` when the track's first-play `PROGRAM` is in `HORNS` and its voicing is NOTE.
4. **Clefs and shifts** (score and parts alike):
   - BASS kind: `clef=bass` with shift `(7,12)`.
   - GUITAR in NOTE voicing: `clef=treble-8` with `(7,12)`.
   - Chord voicings: `clef=treble style=rhythm`.
   - PIANO/ORGAN in NOTE voicing: `clef=bass` if the median written MIDI pitch is below 60, else `treble`.
   - HORNS tracks: the table's clef and shift, applied in **parts only**. The score stays at concert pitch.
5. **A plain file** (no sections) is one unnamed section with no `[P:]` and no form lines. A top-level `REPEAT` gives repeat bars.

`__main__`:
- Add `p.add_argument('--abc', action='store_true', help='also write ABC sheet music (score + parts) next to the MIDI file')`.
- Treat an `-o` ending in `.abc` like the audio case: `p.error('-o names the MIDI file; --abc writes the .abc next to it')`.
- After writing the MIDI, write `out.with_suffix('.abc').write_text(abc(source, a.play, a.score.stem.replace('_',' ').title()))` and print the path.

- [ ] **Step 1: Write the failing test** `test_abc_examples`. For every `examples/*.txt`, `ab.abc(src, None, 'T')` returns a string where:
  - the number of `X:` lines is 1 + the number of melodic tracks + (1 if there are any drums);
  - `groove` contains `|:` and no `%%text Form:`;
  - the `saints` trumpet part's `T:` line is `T:T — Trumpet in B♭ (PIANO2)`;
  - the `money` drum part contains `[P:BAR1A / BAR1B / BAR1C]` exactly once.
- [ ] **Step 2:** Run the test. Expected: FAIL.
- [ ] **Step 3:** Implement `HORNS`, `abc()` and the CLI change.
- [ ] **Step 4:** Run all the unit tests. Expected: PASS.
- [ ] **Step 5:** Render the examples:
  ```bash
  for f in examples/*.txt; do python3 asciiband.py $f --abc; done
  node $S/abcjs-check/check_abc.js examples/*.abc
  ```
  Expected: exit 0, no `WARN` or `BAR` lines.
- [ ] **Step 6:** Run `bash $S/midi_same.sh`. Expected: `MIDI identical`. The committed `examples/*.mid` must also be unchanged: `git status examples/*.mid` shows nothing.
- [ ] **Step 7: Check the error paths.**
  - `python3 asciiband.py examples/groove.txt -o x.abc --abc` gives exit 2 and the `-o names the MIDI file` message.
  - A scratch score with `GRID: 1/5` and `--abc` gives exit 2 and `GRID 1/5 cannot be written as notation`. Its MIDI is still written: the ABC is generated after the MIDI file.
- [ ] **Step 8: Eyeball in a browser.** Open a scratch HTML page in `$S` that loads abcjs from a CDN and renders each `examples/*.abc`, with every tune shown. Use Playwright or Chrome tools and take screenshots. Check:
  - `groove`: the score and the bass, guitar and drums parts;
  - `money`: 7/4, the PRESOLO triplets, the merged drum labels, and `(♩=120)` / `(♩=122)` / `(♩=114)` on the later PLAY items;
  - `saints`: the swing text, ENDING showing `♩=136` from its own `BPM: -40`, and the trumpet part a whole step up;
  - `night_moves`: the 1/16 section lines up across voices;
  - `loaded_dice`: the tenor sax part (ORGAN) a 9th up.
  Fix what reads badly, such as crowded lines or chord-symbol glyphs, and re-run Steps 4–6.
- [ ] **Step 9: Write the docs.**
  - Add a `NOTATION OUTPUT (--abc)` section to the header comment of `asciiband.py`. It covers what is written, the conventions (slashes plus symbols, the octave-up bass and guitar, the horn table, swing as text, triplet grids, sections written once, the form line, per-part merging, ghost-note style) and how to print. Also add `--abc` to the Usage line.
  - CLAUDE.md: add a Commands example, and an Architecture paragraph on `play_list()`, the ABC block, the fixed `L:` rule, `check_abc.js` style verification, and that `examples/*.abc` are committed rendered output.
  - README: add a short "Sheet music for the band" section.
- [ ] **Step 10:** Commit:
  ```bash
  git add asciiband.py CLAUDE.md README.md examples/*.abc docs/superpowers
  git commit -m "Add --abc: ABC sheet music (full score + parts) for the band"
  ```
