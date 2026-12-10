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
python3 asciiband.py examples/groove.txt                 # writes output.mid
python3 asciiband.py examples/groove.txt -o groove.mid   # pick the output file
python3 asciiband.py song.txt --play "CHORUS"            # play just some sections
python3 asciiband.py song.txt --embed                    # keep the score inside the MIDI file
```

`asciiband` scoring is optimized for creating repeating sections of music and then
assembling them e.g. `PLAY INTRO * 2, !GROOVE * 2, !GROOVE * 6 & RIFF * 8, !END`.
Basic drum, bass, and piano patterns can be created in moments in a plain
text editor, rapidly enhanced/extended using copy-and-paste,
and the "A / B / C" parts put together to form a complete song.

There are many additional features and capabilities; explore the `examples`
in particular `upper_structure.txt`

Not to be underestimated:  Lines starting with `#` are comments.  You can describe
things, add lyrics, and -- perhaps most usefully -- comment out an instrument line
while you copy and modify it, making it super easy to switch back and forth between
two ideas.

It is a single Python 3 file using only the standard library: nothing to
install.  The complete language reference is the comment block at the top of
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
GUITAR.PROGRAM: 29
GUITAR.STRUM: 8

# Clean lead guitar playing a melody, single notes
GUITAR2.PROGRAM: 27
GUITAR2.VOICING: NOTE
GUITAR2.VELOCITY: 80

# Rhodes piano; soft organ pad
PIANO.PROGRAM: 4
ORGAN.VELOCITY: 50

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
GUITAR.VELOCITY: +10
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
- **Case.**  Everything outside the bars is case-insensitive and is read as
  UPPER case: keywords (`SECTION`, `PLAY`), settings and their values
  (`bpm: 100`, `Guitar.Voicing: triad`), and track and section names
  (`section Verse` and `play verse` are both `VERSE`).  The section markers
  in the MIDI file come out in UPPER case too, so it is a good idea to just
  write UPPER case everywhere.  What's *inside* the bars is case sensitive:
  notes and chords (`E`, `Em`, `Edom7`; `e` and `EM` are errors) and marks
  (`x` is a hit, `X` an accented hit).


Settings
========

Settings are `NAME: value` lines.  Track settings name the track first:
`GUITAR.PROGRAM: 29`.
They can appear at the top of the file to establish defaults for the whole song,
inside a section to "locally override" values for that section only, and later
in the `PLAY` section of the score.

| Setting | Default | Meaning |
|---|---|---|
| `BPM` | 110 | Quarter-note beats per minute |
| `TIME` | 4/4 | Time signature: 4/4, 6/8, 7/4, etc. |
| `GRID` | 1/8 | How long each token is: 1/8, 1/16, 1/12 (triplets)... |
| `SWING` | 50 | 50 is straight; 58 a light shuffle, 66 a triplet feel, 75 hard swing |
| `REPEAT` | 1 | Play the rows n times (a section, or a file without sections) |
| `GHOST` | 40 | Drum ghost and grace note loudness, % of the track's velocity |
| `FLAM` | 20 | Milliseconds between a flam or drag's grace notes and the hit |
| `<TRACK>.PROGRAM` | | GM instrument, 0..127 (see below) |
| `<TRACK>.VELOCITY` | | How hard the track plays, 1..127 |
| `<GUITAR>.STRUM` | 6 | Milliseconds between strings; 0 = all at once, 12 = relaxed |
| `<TRACK>.VOICING` | | Chords or single notes (see below) |
| `<BASS or GUITAR>.MUTE` | 85 | Loudness of a muted hit `x`, % of the track's velocity |

`BPM`, `SWING`, `GHOST`, `FLAM`, `VELOCITY`, `STRUM` and `MUTE` also take
**relative** values: `BPM: +4` inside a section means 4 faster than the song's
default; outside of a section it raises the default for everything `PLAY` after it.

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
| `SAX` | Single notes | 65 Alto sax | 4 |
| `TRUMPET` | Single notes | 56 Trumpet | 4 |
| `TROMBONE` | Single notes | 57 Trombone | 3 |
| `FLUTE` | Single notes | 73 Flute | 5 |
| `BRASS` | Chords | 61 Brass section | 4 |
| `STRINGS` | Chords | 48 String ensemble | 4 |

`BRASS` and `STRINGS` are ensembles: a chord is the whole section, so `Epow'`
or `E4dom9!'` on `BRASS` is a horn-section hit.  A real horn section is
`SAX`, `SAX2`, `TRUMPET`, `TROMBONE`..., each with its own line.

MIDI has 16 channels and the drums use one.  `BASS`, `GUITAR`, `PIANO` and
`ORGAN` have their own; every other melodic track (the horns, `FLUTE`,
`BRASS`, `STRINGS`, `GUITAR2`...) takes one of the 11 left as it first
plays, so a song can have at most 11 of those.

## Notes and chords

- `E1` is E in octave 1; a bare `G#` or `Bb` uses the track's current octave,
  which carries forward until the next octave number.  Middle C is `C4`.
  The octave resets at the start of every section.
- On chord tracks, a bare `E` is E major.  Suffixes: `m`, `dom7` (seventh),
  `m7`, `maj7`, `sus2`, `sus4`, `dim`, `aug`, `pow` (power chord).  A digit
  after the letter is always an octave: `E5` is E in octave 5 and `E7` is E in
  octave 7, so a seventh chord is `Edom7` (`E2dom7` with an octave), and the
  power chord is `Epow`.
- More chords: `maj6`, `m6`, `add9`, `madd9`, `m9`, `maj9`, `m11`, `m7b5`,
  `dim7`, `maj7#11`, and the dominants, written after `dom` like `dom7`
  because they start with a digit: `dom9`, `dom11`, `dom13`, `dom7b9`,
  `dom7#9`, `dom7sus4` (`Edom9`, `A2dom7#9`).  Chords are in root position.
- Slash chords put a bass note under the chord: `D/F#` (the nearest F# below
  the chord), or `F4maj7/C2` with an exact octave.
- Guitar uses real standard-tuning shapes (open chords, else barre chords) and
  ignores the octave.  `GUITAR.VOICING: TRIAD` stacks chord tones from the
  written octave instead (needed for `dim` and `aug`).

## Repeating a bar

A bar that is just `%` repeats the bar before it in the same row:

```
HH     | x x x x x x x x | % | % | x x x x x x o . |
```

A bar that is just `.` rests for the whole bar, and a bar that is just `-`
holds whatever is sounding through the whole bar, however long the bar is:

```
HITOM  | . | . | . | . . . . . . x x |
ORGAN  | A3sus2 - - - - - - - | - | - | - - - - - - - . |
```

`%` can't be the first bar of a row, since there is no bar before it to repeat.

## Long rows: systems

With extended chords and a 1/16 grid, rows get wide fast.  Write the section
in blocks of a few bars instead, the way a printed score is laid out in
systems: name a track again and its bars carry on from where it left off.

```
SECTION VERSE
PIANO  | Dm7 - - - - - - - | G - - - - - - - |
BASS   | D2 - . D A1 - C2 - | G1 - . G D2 - B1 - |
KICK   | x . . . x . . . | % |

PIANO  | Cmaj7 - - - - - - - | - |
BASS   | C2 - . C G1 - B1 - | C2 - - - - - - . |
KICK   | % | x . . . x x x x |
END SECTION
```

That is a 4-bar section.  The rules:

- A track named a second time starts a new block.  The blank line between
  blocks is just for looks.
- Every block lists the same tracks.  A track that sits out a block still
  needs a row (`| . | . |`): leaving it out is an error, not silence.
- Within a block every row has the same number of bars; one block can be 2
  bars and the next 4.
- Notes run on across blocks like across any bar line: a `-` keeps the chord
  from the block before ringing, and `%` repeats the last bar before it.
- A section that `EXTENDS` another can be blocked differently; only the
  total bars have to match.

## Marks

| Mark | Meaning |
|---|---|
| `-` | Keep the previous note or chord sounding (also across bars, and first in a section, across sections: see *Ties across sections*) |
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

`<TRACK>.VOICING: NOTE` makes a chord track play single notes, so a guitar,
piano or organ can carry a melody.  `CHORD` goes back to chords (on bass,
`Epow` then plays a root-and-fifth double stop).

## More than one of a kind

Add a number to the name for another track of the same kind: `GUITAR2`,
`PIANO2`, `BASS2`...  It plays like its kind but has its own settings
(`GUITAR2.PROGRAM`, `GUITAR2.VELOCITY`, `GUITAR2.VOICING`...) and its own MIDI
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
| Strings | 40 Violin, 42 Cello, 44 Tremolo, 45 Pizzicato, 46 Harp, 48/49 Ensemble, 50 Synth |
| Brass | 56 Trumpet, 57 Trombone, 58 Tuba, 59 Muted trumpet, 60 French horn, 61 Section, 62 Synth |
| Reeds | 64 Soprano sax, 65 Alto, 66 Tenor, 67 Baritone, 68 Oboe, 70 Bassoon, 71 Clarinet |
| Pipes | 72 Piccolo, 73 Flute, 74 Recorder, 75 Pan flute |


Sections
========

Songs are made up of sections, so except for the most basic of uses, you will
use sections.

- `SECTION NAME` ... `END SECTION` holds settings and track rows.  A track
  the section doesn't list is silent during it.  Every section starts fresh
  (notes stop, octaves reset), so it sounds the same wherever it plays,
  except for a **tie** (below).
- **Ties across sections.**  Rock is full of chords that jump the beat: hit
  on the last eighth of one section and ringing into the next.  End the
  first section on the chord and start the next one with `-` on that track:
  the chord keeps sounding across the boundary.

  ```
  SECTION CHUG
  GUITAR | Gpow' Gpow' Gpow' Gpow' Gpow' Gpow' Gpow' Fpow |
  END SECTION

  SECTION RIFF
  GUITAR | - | Cpow - - - - - - - |
  END SECTION

  PLAY CHUG, RIFF
  ```

  The `-` holds whatever the track was sounding when the section before it
  ended.  If it wasn't sounding (the section before ended on a rest, a
  staccato note or `x`, or the track sat it out), or there is no section
  before, it's an error.  So a section that starts with `-` belongs after
  one that ends ringing.  The octave still resets at the section start.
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
- `&` plays sections at the same time, each in its own meter (and even its
  own tempo): `PLAY !GROOVE * 6 & RIFF * 8` puts a 3/8 riff over a 4/4 band
  (see `examples/three_over_four.txt`).  The first section leads: the MIDI
  file's tempo, time signature and markers are its.  The group lasts as long
  as its longest part.  A track can play in only one part of a group.
- `--play "CHORUS"` on the command line plays just those sections, handy for
  working on one part.

A file with no sections at all (like the first example) is just played
through, `REPEAT` times.

Every section leaves a marker with its name in the MIDI file, so a DAW shows
the song's form on its timeline.


Making audio (MP3)
==================

asciiband writes MIDI, which is notes, not sound.  To hear it anywhere (or
post it), render it through a synthesizer and a SoundFont, a bank of
instrument recordings.  Any General MIDI SoundFont works; GeneralUser GS and
FluidR3_GM are free and popular.  Each one sounds different, so check the
balance with the one you publish with.

`mkmp3.sh` does score to MIDI to MP3 in one step, with
[FluidSynth](https://www.fluidsynth.org) and [ffmpeg](https://ffmpeg.org)
(`brew install fluid-synth ffmpeg`, or `apt install fluidsynth ffmpeg`):

```
./mkmp3.sh examples/money.txt ~/sf/GeneralUser-GS.sf2   # writes examples/money.mid and examples/money.mp3
export SOUNDFONT=~/sf/GeneralUser-GS.sf2                # or name the SoundFont once
./mkmp3.sh examples/money.txt
./mkmp3.sh song.mid                                     # any MIDI file: just the MP3
./mkmp3.sh -o out examples/*.txt                        # several at once, into the folder out
```

If you would rather run the tools yourself, there are two traps:

- **A long silent tail.**  FluidSynth keeps rendering until every note has
  died away completely, and in some SoundFonts drums such as toms fade below
  hearing but go on "sounding" for many seconds.  A 5-second drum fill can
  come out as a 45-second file.  Trim silence from the end only (reverse,
  trim the start, reverse back), so rests elsewhere in the song stay:

  ```
  fluidsynth -ni -F song.wav -r 44100 GeneralUser-GS.sf2 song.mid </dev/null
  ffmpeg -i song.wav -af "areverse,silenceremove=start_periods=1:start_threshold=-60dB,areverse" \
         -codec:a libmp3lame -q:a 2 song.mp3
  ```

- **FluidSynth waiting at the end.**  `-n` (no MIDI input) and `-i` (no
  interactive shell) make it render and exit; the `</dev/null` makes sure it
  never sits waiting for keyboard input.

A sound can also behave differently from one synthesizer to the next.  For
example GM program 28, muted guitar, is a palm-muted "thunk" that dies at
once in GeneralUser GS whatever the note length, while Apple's built-in synth
lets it ring.  For a chord that should sustain, use 27 (clean) or 29
(overdriven).

Going the other way: midi2ascii
===============================

`midi2ascii.py` turns a Standard MIDI File into a score:

```
python3 midi2ascii.py song.mid -o song.txt
```

It is a transcription, not a copy of the file: it finds the grid, swing and
strum, names chords (a `#CHORDS` comment row in each section shows the harmony
beat by beat), follows the file's meter and tempo changes, and cuts the song
into sections, written once and played again when they repeat.  The header of
the score lists everything that did not carry over (pitch bend, drums
asciiband has no track for, and so on).  Sections are cut at the file's
markers when it has them (asciiband's own files do, so you get your section
names back), else into phrases of 4 bars (`--bars` to change).

A file made with `asciiband.py --embed` holds its score, and midi2ascii gives
that back exactly, after checking it still matches the notes
(`--transcribe` to transcribe it anyway).  Anyone you send such a file to can
read the score, comments and all.  The full reference is the comment block at
the top of `midi2ascii.py`.


Samples
=======

The `examples/` folder has some scores to try.  Each one is also rendered
in `examples/audio/` as MIDI and MP3 (see the note there), so you can hear
it before you read it:

- `groove.txt` ([listen](examples/audio/groove.mp3)): the basics: one groove, no sections.
- `ghost.txt` ([listen](examples/audio/ghost.mp3)): ghost notes on snare and kick, in 12/8.
- `night_moves.txt` ([listen](examples/audio/night_moves.mp3)): strummed acoustic guitar with muted "chk" hits.
- `money.txt` ([listen](examples/audio/money.mp3)): 7/4, swing, sections, `!` crashes and tom fills.
- `saints.txt` ([listen](examples/audio/saints.mp3)): a Dixieland band: swung trumpet melody, two-feel bass.
- `loaded_dice.txt` ([listen](examples/audio/loaded_dice.mp3)): a full rock arrangement with two guitars and horns.
- `drum_fill.txt` ([listen](examples/audio/drum_fill.mp3)): a rock beat, then a 1/16 fill with flams, drags and toms.
- `upper_structure.txt` ([listen](examples/audio/upper_structure.mp3)): fusion keyboard voicings: triads over seventh chords.
- `mu_major.txt` ([listen](examples/audio/mu_major.mp3)): extended and slash chords, horns, and systems (blocks).
- `perpetual_motion.txt` ([listen](examples/audio/perpetual_motion.mp3)): prog: pedal bass, unison and harmony lines, `EXTENDS`.
- `three_over_four.txt` ([listen](examples/audio/three_over_four.mp3)): a 3/8 riff over a 4/4 band, with `&`.
