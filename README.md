asciiband
=========

Textual multi-instrument music "chart" to GM MIDI generator.

Introduction
============

Tabs are tabs, regular music notation is (obviously) full featured but tedious.
I wanted a way to quickly work up multi-instrument music notation to share
ideas with folks.  asciiband is the result.

Here is a simple example (note the bars and whitespace do not have to line up):
```
HH     | x x x x x x x x | x x x x x x x x | x x x x x x x x | x x x x x x x x |
SNARE  | . . x . . . x . | . . x . . . x . | . . x . . . x . | . . x . . . x . |
KICK   | x . . . x . . . | . x . . x . . . | . x . . x . . . | . x . . x x . . |
BASS   | E1 - . . E . . G# | - . . . G# . . B | - . . . B . . F# | - . . . F# . . . |
GUITAR | E5 . E . E E . G#m | - . G#m . G#m G#m . B | - . B . B B . F# | - . F# . F# F# . . |
```

Of note, each "mission critical" drum piece gets a line just like the
melodic instruments.

`asciiband.py` turns a score into a General MIDI file that can be played on any
MIDI renderer: GarageBand, midplay, etc. etc.

```
python3 asciiband.py examples/groove.txt                 # writes examples/groove.mid
python3 asciiband.py examples/groove.txt -o take1.mid    # pick the output file
python3 asciiband.py song.txt --play "CHORUS"            # play just some sections
python3 asciiband.py examples/groove.txt --mp3 --mp4     # also groove.mp3 and groove.mp4
python3 asciiband.py examples/groove.txt --abc           # also groove.abc + groove.html: sheet music
```

Here is `examples/groove.txt`, rendered with `--mp4` ([`groove.mp4`](examples/groove.mp4)):

https://github.com/user-attachments/assets/463b0ddb-0f13-40dd-85ec-b216485b826a

It is a single Python 3 file using only the standard library: nothing to
install.  `--mp3` and `--mp4` are optional extras that call two outside
programs, [FluidSynth](https://www.fluidsynth.org/) (to play the MIDI) and
[ffmpeg](https://ffmpeg.org/) (to encode it), plus a General MIDI SoundFont
such as [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS):

```
brew install fluidsynth ffmpeg
mkdir -p ~/Library/Audio/Sounds/Banks
curl -L -o ~/Library/Audio/Sounds/Banks/GeneralUser-GS.sf2 \
  https://github.com/mrbumpy409/GeneralUser-GS/raw/main/GeneralUser-GS.sf2
```

Point to a different SoundFont with `--soundfont FILE.sf2` or the
`ASCIIBAND_SOUNDFONT` environment variable.  The MP4 shows a scrolling
waveform.  The complete language reference is the comment block at the top of
`asciiband.py`; this README is the guided tour.


A tour in one file
==================

This score uses most of the language.  Each piece is explained in the
sections below.

```
# A tour of asciiband: a groove in E
BPM: 104
SWING: 58

# Overdriven rhythm guitar, strummed a little loose
PROGRAM.GUITAR: 29
STRUM.GUITAR: 8

# Clean lead guitar playing a melody, single notes
PROGRAM.GUITAR2: 27
VOICING.GUITAR2: NOTE
VELOCITY.GUITAR2: 80

# Rhodes piano; soft organ pad
PROGRAM.PIANO: 4
VELOCITY.ORGAN: 50

SECTION VERSE
       | 1  &  2  &  3  &  4  &  | 1  &  2  &  3  &  4  &     |
HH     | x  x  x  o  x  x  x  x  | x  x  x  o  x  x  x  x     |
SNARE  | .  g  x  .  .  g  x  .  | .  g  x  .  .  g  x  f     |
KICK   | x  .  .  x  x  .  .  .  | x  .  .  x  x  .  x  .     |
BASS   | E1 -  x  E  G  -  A  x  | E  -  x  E  B1 -  D2 x!    |
GUITAR | E> -  x< E> x  E< A> A< | E> -  x< E> x  E< Dpow> -  |
END SECTION

SECTION VERSE2 EXTENDS VERSE
PIANO  | .  .  Em' .  .  .  Em' . | .  .  Em' .  .  .  D'  .   |
ORGAN  | E3 -  -  -  -  -  -  -  | -  -  -  -  D  -  -  -     |
END SECTION

SECTION FILL
GRID: 1/16
SWING: 50
SNARE  | x x x x  x x x x  . . . .  . . . . |
HITOM  | . . . .  . . . .  x x . .  . . . . |
MIDTOM | . . . .  . . . .  . . x x  . . . . |
FLRTOM | . . . .  . . . .  . . . .  x x x X |
KICK   | x . . .  . . . .  x . . .  x . . . |
BASS   | B1 - - -  - - - -  - - - -  - - - . |
END SECTION

SECTION CHORUS
BPM: +4
VELOCITY.GUITAR: +10
RIDE    | x  x  x  x  x  x  x  x  | x  x  x  x  x  x  x  x      |
SNARE   | .  .  X  .  .  .  X  .  | .  .  X  .  .  .  X  .      |
KICK    | x  .  x  .  x  .  x  .  | x  .  x  .  x  .  x  .      |
BASS    | A1 -  -  A  C#2 - D  -  | E  -  -  E  B1 -  -  .      |
GUITAR  | A> -  A< A> D> -  D< D> | E> -  E< E> Bpow> - Bpow<' . |
GUITAR2 | C#5 - -  E  -  -  F# -  | G# -  -  -  F#  - E  -      |
END SECTION

SECTION A = VERSE, VERSE2

PLAY A * 2, FILL, !CHORUS * 2
BPM: +2
PLAY !A, CHORUS
```


Reading a score
===============

- A **track row** is a track name, then bars separated by `|`, with
  whitespace between tokens (the "marks").  Spacing is free; line things up
  however reads best.
- Every token is one **grid step** long (`GRID`, an eighth note by default).
  In a section, every row needs the same number of bars and tokens per bar.
- A row with no name, like `| 1 & 2 & ... |`, is a **beat ruler**: ignored,
  just there to help the eye.
- Lines starting with `#` are **comments**.  Commenting out a row is how you
  mute a track.  Comments must be on their own line.
- Anything else that isn't a setting, keyword or track row is an error, with
  its line number.  Nothing is silently ignored.


Settings
========

Settings are `NAME: value` lines.  At the top of the file they are the
defaults for the whole song; inside a section they apply to that section only.

| Setting | Default | Meaning |
|---|---|---|
| `BPM` | 110 | Quarter-note beats per minute |
| `TIME` | 4/4 | Time signature: 4/4, 6/8, 7/4, etc. |
| `GRID` | 1/8 | How long each token is: 1/8, 1/16, 1/12 (triplets)... |
| `SWING` | 50 | 50 is straight; 58 a light shuffle, 66 a triplet feel, 75 hard swing |
| `REPEAT` | 1 | Play the rows n times (a section, or a file without sections) |
| `GHOST` | 40 | Drum ghost and grace note loudness, % of the track's velocity |
| `FLAM` | 20 | Milliseconds between a flam or drag's grace notes and the hit |
| `PROGRAM.<TRACK>` | | GM instrument, 0..127 (see below) |
| `VELOCITY.<TRACK>` | | How hard the track plays, 1..127 |
| `STRUM.<GUITAR>` | 6 | Milliseconds between strings; 0 = all at once, 12 = relaxed |
| `VOICING.<TRACK>` | | Chords or single notes (see below) |
| `MUTE.<BASS or GUITAR>` | 85 | Loudness of a muted hit `x`, % of the track's velocity |

`BPM`, `SWING`, `GHOST`, `FLAM`, `VELOCITY`, `STRUM` and `MUTE` also take
**relative** values: `BPM: +4` inside a section means 4 faster than the song's
default; at the top level it raises the default for everything played after it.

**Triplets** are just a grid: `GRID: 1/12` gives three tokens per quarter note
(12 per 4/4 bar), `GRID: 1/6` gives quarter-note triplets.  Set `SWING: 50` in
that section, or the triplets get swung.


Drums
=====

All drums share MIDI channel 10; each drum is its own row.

| Track | Sound | Velocity |
|---|---|---|
| `KICK` | Bass drum | 110 |
| `SNARE` | Snare | 92 |
| `HH` | Closed hi-hat (`o` = open) | 65 |
| `RIDE` | Ride cymbal | 85 |
| `CRASH` | Crash cymbal | 85 |
| `HITOM` | High rack tom | 85 |
| `MIDTOM` | Low rack tom | 85 |
| `FLRTOM` | Floor tom | 85 |

| Mark | Meaning |
|---|---|
| `x` | Hit |
| `X` | Accented hit |
| `.` | Rest |
| `g` | Ghost note (soft, at `GHOST`%) |
| `f` / `F` | Flam: a soft grace note just before the hit (`F` accented) |
| `d` / `D` | Drag: two soft grace notes before the hit (`D` accented) |
| `o` | Open hi-hat (`HH` only) |

Grace notes land just *before* the beat, so the main hit stays on the grid.


Melodic tracks
==============

| Track | Plays | Default sound | Starting octave |
|---|---|---|---|
| `BASS` | Single notes | 33 Fingered bass | 1 |
| `GUITAR` | Guitar chord shapes, strummed | 27 Clean electric | 4 |
| `PIANO` | Chords | 0 Acoustic grand | 4 |
| `ORGAN` | Chords | 16 Drawbar (Hammond) | 4 |

## Notes and chords

- `E1` is E in octave 1; a bare `G#` or `Bb` uses the track's current octave,
  which carries forward until the next octave number.  Middle C is `C4`.
  The octave resets at the start of every section.
- On chord tracks, a bare `E` is E major.  Suffixes: `m`, `7`, `m7`, `maj7`,
  `sus2`, `sus4`, `dim`, `aug`, `pow` (power chord).  A digit after the
  letter is always an octave: `E5` is E in octave 5, `Epow` is the power chord.
- Guitar uses real standard-tuning shapes (open chords, else barre chords) and
  ignores the octave.  `VOICING.GUITAR: TRIAD` stacks chord tones from the
  written octave instead (needed for `dim` and `aug`).

## Marks

| Mark | Meaning |
|---|---|
| `-` | Keep the previous note or chord sounding (also across bars) |
| `.` | Stop / rest |
| `E!` | Accent: 15 louder |
| `E'` | Staccato: sounds for half a step, then stops |
| `E>` / `E<` | Guitar downstroke (the default) / upstroke |
| `x` | Muted hit, `BASS` and `GUITAR` only: see below |

Marks combine in any order: `Bpow<'`, `G#m!'`, `E>!`.

**Muted hits.**  `x` is a bass dead note or a guitar "chk" scratch: the last
note or chord, with the fretting hand released.  It is very short (30 ms) and
plays at `MUTE`% of the track's velocity.  `x!` is a harder hit (60 ms, full
velocity plus the accent).  On guitar, `x>` and `x<` strum it.

## Single notes on chord tracks

`VOICING.<TRACK>: NOTE` makes a chord track play single notes, so a guitar,
piano or organ can carry a melody.  `CHORD` goes back to chords (on bass,
`Epow` then plays a root-and-fifth double stop).

## More than one of a kind

Add a number to the name for another track of the same kind: `GUITAR2`,
`PIANO2`, `BASS2`...  It plays like its kind but has its own settings
(`PROGRAM.GUITAR2`, `VELOCITY.GUITAR2`, `VOICING.GUITAR2`...) and its own MIDI
channel.  Two guitars in `NOTE` voicing make a harmony; in the tour above,
`GUITAR2` plays a clean lead over the crunchy rhythm `GUITAR`.

## Handy GM programs

Program numbers are zero-based; printed GM lists often start at 1.

| | |
|---|---|
| Guitar | 24 Nylon, 25 Steel acoustic, 26 Jazz, 27 Clean, 28 Muted, 29 Overdriven, 30 Distortion |
| Bass | 32 Acoustic, 33 Fingered, 34 Picked, 35 Fretless, 36/37 Slap, 38/39 Synth |
| Keys | 0 Grand, 2 Electric grand, 4 Rhodes-style, 5 DX7-style, 6 Harpsichord, 7 Clavinet |
| Organ | 16 Drawbar (Hammond), 17 Percussive, 18 Rock, 19 Church |


Sections
========

Songs are made up of sections, so except for the most basic of uses, you will
use sections.

- `SECTION NAME` ... `END SECTION` holds settings and track rows.  A track
  the section doesn't list is silent during it.  Every section starts fresh
  (notes stop, octaves reset), so it sounds the same wherever it plays.
- `SECTION NAME EXTENDS OTHER` starts from `OTHER` and changes it: its own
  settings come after `OTHER`'s, and each row it lists replaces `OTHER`'s row
  for that track (or adds the track).  Above, `VERSE2` is `VERSE` plus piano
  and organ.  Rows must have the same shape as `OTHER`'s.
- `SECTION NAME = VERSE * 2, CHORUS` is a section made of other sections.
- `PLAY ...` plays sections in order.  There can be several `PLAY` lines, with
  settings between them that apply to everything after.
- `!` in front of a name adds a crash cymbal on its first beat: `!CHORUS * 2`
  crashes at the start of both choruses.
- Each section can have its own `TIME` and `GRID`: odd-meter bars, a
  1/16 drum fill (`FILL` above), a triplet passage.
- `--play "CHORUS"` on the command line plays just those sections, handy for
  working on one part.

A file with no sections at all (like the first example) is just played
through, `REPEAT` times.


Sheet music for the band
========================

Add `--abc` to turn a score into printable sheet music: a full score plus one
part per player, ready to hand out.

1. Render it:

   ```bash
   python3 asciiband.py examples/money.txt --abc
   ```

   Next to the MIDI file this writes two more files:
   - `examples/money.abc`: the music in [ABC notation](https://abcnotation.com/),
     a plain-text music format.
   - `examples/money.html`: a web page that draws that music.

2. Open `examples/money.html` in a web browser (double-click it, or
   `open examples/money.html` on a Mac). The page loads the
   [abcjs](https://www.abcjs.net/) renderer from a CDN, so you need to be
   online; nothing needs to be installed. Links at the top jump to the score
   and to each part.

3. Print. The browser's Print (or Save as PDF) prints everything, each part
   starting on a new page. A part's **Print** button prints just that part,
   for handing one player their sheet.

The `.html` file has the music built in, so you can email it to the band on its
own. Prefer an editor? Paste the `.abc` file into an online ABC editor such as
[editor.drawthedots.com](https://editor.drawthedots.com/) or
[ABC Tools](https://michaeleskin.com/abctools/abctools.html), pick a tune and
print from there; there you can also tweak the notation by hand.

The sheet music is the full score first, then one part per player, written
as a band chart: each section once, with a Form line giving the order to play
them in. Chord parts are chord symbols over rhythm slashes, bass and melodies
are real notes, drums share one staff. In a part, sections that are the same
for that player are merged (`BAR1A / BAR1B / BAR1C`), and horn parts are
transposed for the instrument (the trumpet in `saints.txt` gets a B-flat
part). The details are in the comment at the top of `asciiband.py`.


Samples
=======

The `examples/` folder has some scores to try, each with its rendered MIDI and
sheet music (to see the sheet music drawn, open the matching `.html` file from
a local copy; GitHub shows `.html` and `.abc` files as text):

- [`groove.txt`](examples/groove.txt): a simple groove, no sections.
  ([MIDI](examples/groove.mid), [sheet music](examples/groove.abc))
- [`money.txt`](examples/money.txt): a 7/4 song with sections, swing, piano
  stabs and tom fills. ([MIDI](examples/money.mid), [sheet music](examples/money.abc))
- [`ghost.txt`](examples/ghost.txt): drum ghost notes.
  ([MIDI](examples/ghost.mid), [sheet music](examples/ghost.abc))
- [`night_moves.txt`](examples/night_moves.txt): strummed guitar with muted
  hits, a second guitar and an organ pad.
  ([MIDI](examples/night_moves.mid), [sheet music](examples/night_moves.abc))
- [`loaded_dice.txt`](examples/loaded_dice.txt): an original early-70s-style
  rock tune with two guitars, honky-tonk piano and horns.
  ([MIDI](examples/loaded_dice.mid), [sheet music](examples/loaded_dice.abc))
- [`saints.txt`](examples/saints.txt): "When the Saints Go Marching In" for
  a small Dixieland band, trumpet melody and swung drums.
  ([MIDI](examples/saints.mid), [sheet music](examples/saints.abc))
