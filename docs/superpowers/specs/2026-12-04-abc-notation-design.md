# ABC notation output for asciiband — design

## Intent

The user wants to hand their scores to the band as sheet music. `asciiband.py`
gets an `--abc` option that writes an ABC notation file next to the MIDI. The
file opens a comment that explains how to turn it into printable sheet music
in a web browser. The band reads from the printed or PDF pages; nobody is
expected to install anything.

## Goals

- `python3 asciiband.py song.txt --abc` writes `song.mid` (as today) and
  `song.abc`, and prints both paths, the way `--mp3`/`--mp4` already work.
- One `.abc` file with **a full score plus one part per player** (the user
  chose "both"):
  - `X:1` is the full score: every track on its own staff, in one system.
  - `X:2` onward are the parts: one tune per melodic track (BASS, GUITAR,
    GUITAR2, PIANO, PIANO2, ORGAN, ...) in score order, then one DRUMS part
    with all the drum tracks on a single percussion staff.
- **Each block section is written once, as a band chart.** It gets a part
  label (`P:` / rehearsal mark) with the section name. At the top of each tune
  there is a **form line** that gives the play order, e.g.
  `Form: INTRO, VERSE ×2, CHORUS, SOLO …`. The bars are not written out in
  full play order.
- Readable for a working band: chord symbols for chord parts, real notes for
  bass and melodies, and normal drum-chart conventions.
- A `%` comment block at the top of the file explains how to render and print
  it in a browser. ABC renderers do not show `%` lines.
- Uses only the standard library, as now. It writes text only and runs no
  outside programs.

## Non-goals

- No HTML or PDF output. No bundled renderer, so the browser does the
  rendering.
- No swing, strum timing, velocity, flam timing or other performance detail on
  the page, beyond the text markings described below.
- No round trip from ABC back to a score.
- No changes to the score language.

## Anti-goals (failure even if it "works")

- The MIDI output changes. The refactor must keep the MIDI bytes identical
  for every `examples/*.txt`, with and without `--play`.
- Parts that a musician can't read easily: a bass part with four ledger lines
  below the staff, chord parts as stacks of six-note guitar voicings, or a song
  written out bar by bar for 200 bars.
- ABC that abcjs (the common browser renderer) rejects or draws badly for any
  of the example scores.

## Constraints

- Single file, stdlib only, and the code style of the existing `asciiband.py`:
  terse, with `ValueError` for user errors.
- The big comment at the top of `asciiband.py` is the only user documentation.
  Document `--abc` and the ABC conventions there, and update CLAUDE.md
  (Commands and Architecture) and README.
- The committed `examples/*.mid` are rendered output. Commit `examples/*.abc`
  the same way, and re-render them when a score or the writer changes.
- The browser renderer to target is **abcjs**. Context7 docs confirm it
  supports several tunes in one file, `%%score`, `V:` voices with clefs,
  `clef=perc`, `%%percmap` (a notehead shape for each drum), `style=rhythm`
  (rhythm slashes) on `V:`, chord symbols, and decorations. Where abcjs and
  abcm2ps differ, abcjs wins.

## Approaches considered

1. **A separate ABC writer sharing small helpers (chosen).** Move the
   play-list building out of `render()` into a function that both outputs
   call. Move the token splitting (note, accidental, octave, chord suffix,
   marks) into a helper. A new writer goes through each block section's rows
   once and writes ABC. MIDI-only logic (strum, swing timing, velocities,
   grace timing, staccato note-offs, muted-hit lengths) is not touched.
   Downside: a little of the octave and voicing handling is written twice.
2. **One shared interpreter feeding both outputs.** Rewrite the main loop in
   `render()` so it emits neutral note events, with MIDI and ABC writers on
   top. There is no duplication, but it rewrites the most delicate code for a
   feature that needs only part of what it computes. Rejected: too much risk to
   the MIDI bytes for too little gain.
3. (Mentioned earlier, not chosen: importing the MIDI into MuseScore. The
   output is messy because MIDI carries performance timing, not chart
   structure.)

## Decided by the user

- Format: ABC (picked over LilyPond and MusicXML).
- Purpose: a handout for the band, rendered in a browser.
- A command-line option on `asciiband.py`, with a comment in the output saying
  how to render it in a browser.
- Layout: a full score and separate parts, both.
- Build approach 1.
- Horn parts are transposed for the instrument, chosen by the track's GM
  program (see "Transposing instruments").
- Each part merges sections that are identical for that player, and keeps
  every name in the label (see "Per-part merging").

## Design

### Command line

- `--abc`: also write the ABC file at the MIDI output path with the suffix
  `.abc`. It works together with `--mp3`/`--mp4`. The new path is printed after
  the `.mid` path. As with audio, `-o something.abc` is an error ("-o names the
  MIDI file").
- `--play` applies to the ABC too: the form line is the `--play` list.

### Refactor (must be byte-identical for MIDI)

- `instances(source, play)`: returns `parse()`'s sections plus the instance
  list `[(block section, settings snapshot, crash)]`. This is the code at the
  top of `render()` today, moved without changes. `render()` calls it.
- Token splitting helper: the `(.*?)([!<>']*)` marks split and the
  `([A-G])([#b]?)(-?\d+)?(.*)` note regex, returning the parts. `render()` uses
  it, and its error messages stay exactly the same.
- The ABC writer also needs the play items as written, not only the flattened
  instances, so it can print the form line (`VERSE ×2`, nested composites).
  Return those from the same function, or from a second small function.

### What gets written

**Each distinct block section is written once,** in the order of its first
play. For each one:
- A section label at its first bar (`P:NAME` inline, or a rehearsal-mark style
  that abcjs renders).
- Meter, unit length and tempo come from the settings of its **first play**
  with the section's own directives applied: inline `[M:…]`, `[L:…]` (= GRID),
  `[Q:1/4=BPM]`. Write them only when they differ from the previous section
  written.
- `SWING` > 50 gives a text marking such as `"Swing"` at the section start.
  The notes stay on the grid. (The exact wording, e.g. "Swing 8ths" or "Swing
  16ths" from GRID, is the builder's call.)
- In-section `REPEAT: n` gives repeat bars `|: … :|` with `×n` text when
  n > 2. For n = 2, plain repeat bars.
- Sections that are composites (`SECTION X = …`) are not written as music.
  They appear in the form.

**Form line.** It goes at the top of every tune as a text line (`%%text` or
the `R:`/`N:` header, whichever abcjs shows; builder's call). It lists the top
PLAY items as written, with `×n` for counts, and below it each composite used,
expanded one level, e.g.
`VERSE = FOURBAR ×2` · `FOURBAR = BAR1A, BAR1B, BAR1A, BAR1C`.
`!` crash items are shown with a mark (e.g. `VERSE (crash)`; builder's call on
the glyph). When a later PLAY runs under different top-level settings (e.g. the
top-level `BPM: +10` before `PLAY PRESOLO` in `money.txt`), the form line
notes the new tempo or meter at that item (`PRESOLO (♩=120)`). A tempo set
inside a section (e.g. `BPM: -40` in `saints.txt` ENDING) shows up in that
section's music instead.

**Durations.** One token is one `L:` unit. A note followed by `-` tokens
becomes a single longer note. When it crosses a bar line it is split with a
tie (`-`). Durations that ABC can't write as one note (e.g. 5 units) are split
into tied notes (builder picks the split, preferably beat-aligned). `.` gives
rests, merged the same way. A whole bar of rest in a part is one full-bar rest
(`Z` or `z` of the bar length).

**Melodic tracks: notes.** BASS-kind tracks in NOTE voicing, and any track in
NOTE voicing, get real pitches. They use the same octave rules as MIDI:
octave persists within the section and resets at the section start (BASS 1,
others 4). Pitch mapping: C4 = ABC `C`, C5 = `c`, C3 = `C,`. **Transposition
convention (my call, check it):** bass parts are written an octave above
sounding pitch in bass clef (standard bass-guitar notation), so `E1` shows as
the usual low E. Guitar NOTE parts are written an octave above sounding in
treble clef with an "8" under it (the guitar convention). Piano and organ NOTE
parts are written at pitch, with the clef chosen by range. Accidentals:
spelled as written in the score (`G#` → `^G`, `Bb` → `_B`). Each note carries
an explicit accidental, or the builder tracks bar accidentals. Use key
`K:C` (no key signature; the score has no key).

**Transposing instruments.** A part is written for the instrument its
track's `PROGRAM` names, not its track kind. The full score stays at concert
pitch (with only the bass and guitar octave shift above). Table (GM program,
zero-based → clef, written interval above concert):

| Program | Instrument | Part written |
|---|---|---|
| 56, 59 | Trumpet, muted trumpet | B♭: major 2nd up, treble |
| 57 | Trombone | concert, bass clef |
| 58 | Tuba | concert, bass clef |
| 60 | French horn | F: perfect 5th up, treble |
| 64 | Soprano sax | B♭: major 2nd up, treble |
| 65 | Alto sax | E♭: major 6th up, treble |
| 66 | Tenor sax | B♭: major 9th up, treble |
| 67 | Baritone sax | E♭: octave + major 6th up, treble |
| 71 | Clarinet | B♭: major 2nd up, treble |

Any other program uses the rules for its kind. The part title says the
instrument and key, e.g. "Trumpet in B♭ (PIANO2)". The program is the one in
effect at the track's first play. If a track changes program later, the part
still uses the first one (builder's call, noted in the header comment).
Transposed parts keep `K:C` with explicit accidentals (no key signature,
since the score has no key). The builder picks the enharmonic spelling,
preferring the one closest to the written score. This table applies only to
tracks in NOTE voicing; a chord-voiced track keeps chord symbols at concert
pitch. (**My call:** transposing chord symbols for horns is unusual, and horns
rarely read chord-slash parts.)

**Triplet grids.** (**My call**, settles a review question.) When GRID is
1/6, 1/12 or 1/24 (in general a grid of the form 1/(3·2ⁿ)), use the straight
unit twice as long (`L:1/8` for GRID 1/12) and group the tokens in triplets
`(3…`. Held notes merge within a triplet. A note held across a triplet
boundary is split with a tie. Any other grid that isn't 1/2ⁿ (e.g. 1/5,
3/16) makes `--abc` raise a `ValueError` naming the section and grid. The
MIDI output for such scores is unaffected, but no `.abc` is written. This
applies to `money.txt` PRESOLO (GRID 1/12).

**Chord tracks: chord symbols over rhythm slashes.** Tracks in CHORD,
STANDARD or TRIAD voicing (the GUITAR/PIANO/ORGAN default) get a rhythm-slash
voice (`style=rhythm`). A chord symbol (`"Bm7"`) goes on the note where the
chord changes. Repeated identical chords show no new symbol. The rhythm is
the score's rhythm: each hit is a slash of its length, `-` lengthens it, `.`
is a rest. The chord name comes from the token: root + accidental + suffix,
with `pow` shown as `5` (`E5` on the page means a power chord, as musicians
expect), and no octave digit.

**Marks** (melodic):
- `!` → accent `!>!`
- `'` → staccato `.`
- `<` → upstroke, `>` → downstroke. Use the ABC bowing marks (`u` up-bow,
  `v` down-bow), the usual strum marks in guitar charts. Only show a stroke
  mark the score writes explicitly, since a bare token is a default
  downstroke.
- `x` (muted hit) → an x notehead on the previous pitch for note parts, or an
  x-headed slash for chord parts. Builder's call on the abcjs mechanism
  (`!style=x!` or a percmap-like approach). `x!` also gets an accent.

**Drums: one percussion staff.** All drum tracks are merged into one voice
(`clef=perc`, `%%percmap` for noteheads), using the standard drum-chart
layout: kick in the bottom space, snare in the third space, toms on their
usual lines and spaces, hi-hat, ride and crash above the staff with x
noteheads (crash with a circled x or a ledger-line x). Simultaneous hits form
a chord. Kick and the rest can be split into two voices (stems down for feet,
stems up for hands) if abcjs draws that cleanly. That is the builder's call:
two voices are nicer to read, one voice is acceptable.
- `X` → accent. `g` → ghost note in parentheses, or failing that a smaller or
  bracketed notehead; builder's call on what abcjs supports.
- `f`/`F` → one grace note `{…}` before the hit. `d`/`D` → two grace notes.
- `o` → open hi-hat: an `o` above the note (`!open!`). Closed `x` gets no
  mark.
- A `!` crash decoration adds a crash hit to the **first section written**
  only when the section is written from a crash instance. Since sections are
  written once, the crash usually appears only in the form line ("crash on
  1"). Builder's call; don't duplicate a section to show it.

**Full score (`X:1`).** `%%score` lists every voice that appears in any played
section, in the order of first appearance (the same order as the MIDI tracks),
with drums last on the percussion staff. A track a section doesn't list gets
full-bar rests for that section. Use `%%staves`/`%%score` grouping so the
whole band is one system.

**Per-part merging.** In each part, two block sections are merged when they
are identical for that player: the same token rows for the part's track(s)
(all drum rows for the drum part), and the same meter, grid, tempo, swing,
REPEAT and voicing. The merged section is written once and labelled with
every name, in order of first play: `BAR1A / BAR1B / BAR1C`. Shortening this
to `BAR1A/B/C` when names share a prefix is the builder's call. The part's
form line uses the merged labels, and runs of the same label collapse into
`×n` (`BAR1A, BAR1B, BAR1A, BAR1C` → `BAR1A/B/C ×4` in the drum part).
Sections where the track only rests are not written. In the form line they
show as `tacet`, and consecutive tacet entries collapse with a bar count
(`tacet 8 bars`). The full score (`X:1`) is never merged: there every section
is written once under its own name.

**Parts (`X:2`…).** Each tune has `T:` = the song title plus the part name.
The song title is the score file's stem, title-cased. Part names are the track
names (`BASS`, `PIANO2`), plus the GM instrument name when `PROGRAM.<TRACK>`
differs from the kind's default. This matters for `saints.txt`, where PIANO2
is a trumpet. A part shows only the sections in which that track plays (see
Per-part merging).

**Header comment.** Before `X:1`, `%` lines say:
- what the file is and which score it came from;
- how to view and print it: paste the file into a browser ABC editor based on
  abcjs, pick a tune (score or part), and print or save it as PDF. Give one or
  two URLs, checked to be live when building (e.g. the abcjs editor at
  abcjs.net, or Michael Eskin's ABC Tools);
- that `X:1` is the full score and that `X:2` onward are the parts.

### Documentation

- `asciiband.py` header comment: a short "NOTATION OUTPUT (--abc)" section.
  It covers what is written, the conventions (chords as slashes plus symbols,
  bass and guitar written an octave up, horn parts transposed by program,
  swing as text, triplet grids, sections written once with a form line and
  merged per part) and how to render.
- CLAUDE.md: add a command example and an Architecture note for the ABC writer
  and the shared `instances()` and token helpers.
- README: a short "Sheet music for the band" part of the guided tour.

## Verification

- For every `examples/*.txt`: the MIDI bytes before and after the refactor are
  identical, with and without `--play` (try `--play` on at least `money.txt`
  and `saints.txt`).
- Every example writes `.abc` without error.
- Render each `.abc` in abcjs (a scratch HTML page loading abcjs from a CDN,
  driven with Playwright, or the browser tools) and check that `renderAbc`
  returns no warnings, and that every tune has the expected number of bars.
- Check the transposition: in `saints.txt` the trumpet part (PIANO2) is
  written a major 2nd above the score's concert pitches, and in
  `loaded_dice.txt` the tenor sax (ORGAN) a major 9th above. Check merging: the
  `money.txt` drum part shows BAR1A/B/C once, with the form line collapsed.
  Check that PRESOLO renders as triplets.
- Eyeball `groove`, `money` (7/4, many small sections, nested composites),
  `saints` (swing, tempo change, trumpet part), `night_moves` (GRID 1/16
  section) and `loaded_dice` (NOTE-voiced ORGAN/GUITAR2, `!` items) in the
  browser, score and at least the bass, guitar and drum parts.

## Left to the builder

The exact ABC idioms where several work (form-line header field, crash glyph,
ghost-note rendering, x noteheads for muted hits, one vs two drum voices,
splitting awkward durations), as long as abcjs renders them cleanly. Also:
helper names and code layout inside `asciiband.py`, and the exact percmap
positions (follow common drum-notation practice).
