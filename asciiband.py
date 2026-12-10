#!/usr/bin/env python3
"""ASCII groove to General MIDI, using only Python's standard library."""

# ============================================================================
# ASCII GROOVE LANGUAGE -- QUICK REFERENCE
# ============================================================================
# Usage: python3 asciiband.py groove.txt [-o output.mid] [--play SECTIONS] [--embed]
#        python3 asciiband.py groove.txt && midplay output.mid
# Blank lines and lines beginning with # are ignored (including entire tracks).
# Any other line that is not a setting, keyword or track row is an error.
# Case: everything outside the bars (keywords, settings and their values,
# track and section names, PLAY lists, --play) is case-insensitive and read
# as UPPER case, so section markers in the MIDI file come out upper case:
# writing UPPER case everywhere is a good habit. What is inside the bars is
# case sensitive: notes and chords (E, Em, Edom7, not e or EM) and marks
# (x is a hit, X an accented hit).
#
# SCORE SETTINGS (optional; defaults shown)
#   BPM: 110                  Quarter-note beats per minute
#   TIME: 4/4                 Time signature
#   GRID: 1/8                 Duration of each token (e.g. 1/16)
#   REPEAT: 1                 Number of passes through the score (or section)
#   SWING: 50                 Swing, 25..75. Grid steps are taken in pairs and
#                             the second step of each pair starts this percent
#                             of the way through the pair. 50 = straight,
#                             60 = light swing, 66 = triplet feel, 75 = hard
#                             (dotted) swing; below 50 = reversed, pushed feel.
#                             Swing acts on the GRID unit (1/16 swings 16ths).
#                             Needs an even number of grid steps per bar.
#   FLAM: 20                  Milliseconds between a flam's grace note and its
#                             main hit (0..100), and between a drag's strokes.
#                             Capped so ornaments fit in half a grid step.
#   GHOST: 40                 Ghost and grace note velocity, as a percent
#                             (1..100) of the drum track's velocity.
# Each track must have the same number of bars and tokens per bar.
# Track settings are written track first: GUITAR.PROGRAM: 29.
# Use | to separate bars; whitespace separates tokens. A beat ruler is optional.
# A bar that is just % repeats the bar before it in that row:
#   HH     | x x x x x x x x | % | % | x x x x x x o . |
# A bar that is just . rests for the whole bar; a bar that is just - holds
# what is sounding through the whole bar (whatever its TIME and GRID):
#   HITOM  | . | . | . | . . . . . . x x |
#   ORGAN  | A3sus2 - - - - - - - | - | - | - - - - - - - . |
# % cannot be the first bar (there is no bar before it to repeat).
#
# SYSTEMS: LONG ROWS IN BLOCKS
# Like the systems of a printed score, a section (or a file without
# sections) can be written as blocks of rows, a few bars at a time, so rows
# stay short and every track stays lined up under the others:
#   SECTION VERSE
#   PIANO  | Dm7 - - - - - - - | G - - - - - - - |      block 1: bars 1-2
#   BASS   | D2 - . D A1 - C2 - | G1 - . G D2 - B1 - |
#   KICK   | x . . . x . . . | % |
#
#   PIANO  | Cmaj7 - - - - - - - | - |                block 2: bars 3-4
#   BASS   | C2 - . C G1 - B1 - | C2 - - - - - - . |
#   KICK   | % | x . . . x x x x |
#   END SECTION
# - A track named a second time starts a new block, and its bars append to
#   the bars before. Blank lines and comments between blocks are only for
#   looks; the order of rows in a block does not matter.
# - Every block lists the same tracks (write | . | for a track that sits a
#   block out; a missing row is an error, never silence). Within a block all
#   rows have the same number of bars, but one block can be wider than
#   another: block 1 can hold 2 bars and block 2 hold 4.
# - Bars run on across blocks as across any bar line: - holds a note from
#   the block before, % repeats the last bar of the block before.
# - In SECTION X EXTENDS Y, X's blocks are joined first, then each row
#   replaces Y's; X can be blocked differently from Y.
#
# SONG STRUCTURE (optional)
# A file of just settings and track rows is one segment, played REPEAT times.
# For a longer song, define named sections and PLAY them:
#   BPM: 110                             Top-level settings are the defaults.
#   SECTION VERSE                        A block of settings and track rows,
#   HH     | x x x x x x x x |           closed by END SECTION.
#   KICK   | x . . . x . . . |
#   END SECTION
#   SECTION CHORUS
#   BPM: +2                              Relative: 2 above the current default.
#   RIDE   | x x x x x x x x |
#   END SECTION
#   SECTION LOUD EXTENDS VERSE           VERSE with changes (see below).
#   BASS   | E1 - - - - - - - |
#   END SECTION
#   SECTION ROUND1 = VERSE * 2, CHORUS   A section made of other sections.
#   SECTION FULL = !VERSE, VERSE * 3     ! = crash on the first beat.
#   PLAY ROUND1                          Plays sections in order.
#   BPM: +1                              Raises the default for later PLAYs.
#   PLAY ROUND1, CHORUS
# - Sections may be defined in any order, before or after the PLAY lines.
#   Composite sections may contain composite sections (not themselves).
# - A section's settings apply only inside it. Each time a section plays it
#   starts from the top-level defaults as they stand at that PLAY line.
# - The top level runs top to bottom: a setting between two PLAY lines changes
#   the defaults for every later PLAY. There may be any number of PLAY lines.
# - Relative values (+n / -n) work for BPM, SWING, FLAM, GHOST,
#   <TRACK>.VELOCITY, <TRACK>.STRUM and <TRACK>.MUTE. Inside a section they are relative to
#   the defaults; at top level, to the current defaults. Results are held to
#   each setting's range (velocity 1..127, STRUM and FLAM 0..100, GHOST
#   and MUTE 1..100, SWING 25..75); BPM must stay above 0. TIME, GRID, REPEAT, PROGRAM
#   and VOICING are absolute only.
# - REPEAT: n inside a section repeats that section's rows. Top-level REPEAT is
#   only for files without sections; use PLAY NAME * n instead.
# - A track a section does not list rests during it. Within a section all
#   tracks need the same bars and tokens per bar; sections may differ.
# - All notes stop at the end of a section and octaves reset at its start, so
#   a section sounds the same wherever it plays. The one exception is a tie:
#   a melodic track that begins a section with - keeps holding what it was
#   sounding when the section just before ended (a chord hit on the last
#   eighth that rings into the next section: end VERSE with Fpow, begin
#   CHORUS with - or | - |). That section must follow one where the track
#   was still sounding (not a rest, a staccato note or x, or sitting the
#   section out); anywhere else, such as the first section or a plain
#   file, a leading - is an error. In an & group only the first section
#   of each part can be tied into, from the section before the group.
# - SECTION X EXTENDS Y ... END SECTION starts from block section Y: its
#   settings, then X's own; its track rows, with each row X lists replacing
#   Y's row for that track. Write a row of rests to drop a track. X's rows
#   must have Y's shape (bars and tokens per bar). X may have no rows (only
#   settings). Chains (Z EXTENDS X) work; one level is usually clearest.
#   Changing Y changes every section that extends it.
# - ! before an item in a section list (SECTION X = ... or PLAY ...) adds a
#   CRASH hit on the first beat of each repetition of that item: !BAR, BAR * 3
#   crashes once, !BAR * 4 crashes four times. On a composite section it
#   crashes at the start of the first section inside it. If the CRASH row
#   already has a hit on that beat, nothing is added. Uses the section's
#   CRASH velocity.
# - & plays sections at the same time, for polymeter and polytempo:
#     PLAY !GROOVE * 6 & RIFF * 8, END     (GROOVE in 4/4, RIFF in 3/8)
#   Each side of & is one item ([!]NAME [* n], NAME may be a composite) and
#   keeps its own TIME, GRID, SWING and BPM. The first item leads: the
#   tempo, time signature and section markers in the file are its own. The
#   others are placed in real time against it, so a different BPM gives a
#   true second tempo. The group lasts as long as its longest item; the next
#   item starts after it. A track may play in only one item of a group (this
#   includes the CRASH a ! adds), and a group cannot contain another group.
# - Track rows outside SECTION blocks are an error once sections exist, and a
#   file with sections needs a PLAY line (or --play).
# - --play "CHORUS" or --play "VERSE * 2, CHORUS" on the command line plays
#   that instead of the PLAY lines, with the defaults set before the first PLAY.
#
# MELODIC TRACKS -- GENERAL MIDI DEFAULTS
# Track     MIDI channel (1-based / wire)  Program (0-based)  Velocity  Octave  Voicing
# BASS                  1 / 0              33 Fingered bass      96       1    NOTE
# GUITAR                2 / 1              27 Clean electric     70       4    STANDARD
# PIANO                 3 / 2               0 Acoustic grand     75       4    CHORD
# ORGAN                 4 / 3              16 Drawbar (B3-style) 75       4    CHORD
# SAX                   (spare)            65 Alto sax           90       4    NOTE
# TRUMPET               (spare)            56 Trumpet            90       4    NOTE
# TROMBONE              (spare)            57 Trombone           88       3    NOTE
# FLUTE                 (spare)            73 Flute              80       5    NOTE
# BRASS                 (spare)            61 Brass section      90       4    CHORD
# STRINGS               (spare)            48 String ensemble 1  70       4    CHORD
# Override with <TRACK>.PROGRAM: 0..127 and <TRACK>.VELOCITY: 1..127.
# Program values here are zero-based; published GM lists often start at 1.
# The solo horns and FLUTE play single notes like BASS; BRASS and STRINGS
# play chords like ORGAN, so Epow or E4dom9' on BRASS is a section hit.
# Tracks other than BASS, GUITAR, PIANO and ORGAN (the horns, FLUTE, BRASS,
# STRINGS and every numbered track) take MIDI channels 5-9 then 11-16, in
# the order they first play: at most 11 of them in a song.
#
# MORE THAN ONE OF A KIND: add a number to the name (GUITAR2, PIANO2, BASS2,
# ORGAN3...; not 0, and GUITAR1 is a separate track from GUITAR). It plays
# like its kind (chord shapes, strum, starting octave, default program and
# velocity) but is its own track with its own settings: GUITAR2.PROGRAM,
# GUITAR2.VELOCITY, GUITAR2.STRUM, GUITAR2.VOICING. GUITAR.PROGRAM does not
# affect GUITAR2. A horn section is SAX, SAX2, TRUMPET, TROMBONE..., each
# playing its own line.
#
#  Guitar variations:
#  25	Acoustic steel-string
#  26	Electric jazz
#  27	Electric clean
#  28	Electric muted
#  29	Overdriven guitar (crunch)
#  30	Distortion guitar (heavy rock)
#  31	Guitar harmonics

# PERCUSSION -- MIDI channel 10 (wire channel 9) for ALL drum tracks
# Track     MIDI note (not program)       Default velocity
# KICK      36 Bass Drum 1                110
# SNARE     38 Acoustic Snare              92
# HH        42 Closed / 46 Open Hi-Hat     65
# RIDE      51 Ride Cymbal 1               85
# CRASH     49 Crash Cymbal 1              85
# HITOM     48 Hi-Mid Tom                  85
# MIDTOM    45 Low Tom                     85
# FLRTOM    41 Low Floor Tom               85
# Drum velocities are configurable via <TRACK>.VELOCITY.
# Drum note assignments are fixed in DRUMS below; NOTE.* is not implemented.
# Drum tokens (any drum track; o is HH only):
#   x = hit           X = accented hit (+20)      . = rest
#   g = ghost note (soft hit at GHOST percent of the track velocity)
#   f = flam: one soft grace note FLAM ms before the beat, main hit on it
#   F = accented flam (main hit +20; grace note stays soft)
#   d = drag: two soft grace notes before the beat, FLAM ms apart
#   D = accented drag     o = open hi-hat
# Grace notes fall before the grid position, so the main hit stays on the
# beat. A grace note that would fall before the start of the song is dropped.
#
# COMMON GM PROGRAMS (zero-based; any melodic track can use any program)
# Guitar: 24 Nylon, 25 Steel, 26 Jazz, 27 Clean, 28 Muted,
#         29 Overdriven, 30 Distortion, 31 Harmonics.
# Bass:   32 Acoustic, 33 Fingered, 34 Picked, 35 Fretless,
#         36 Slap 1, 37 Slap 2, 38 Synth 1, 39 Synth 2.
# Keys:    0 Grand, 1 Bright, 2 Electric Grand, 3 Honky-tonk,
#          4 Electric Piano 1 (Rhodes-style), 5 Electric Piano 2 (DX7-style),
#          6 Harpsichord, 7 Clavinet.
# Organ:  16 Drawbar (Hammond-style), 17 Percussive, 18 Rock,
#         19 Church, 20 Reed.
# Strings: 40 Violin, 42 Cello, 44 Tremolo, 45 Pizzicato, 46 Harp,
#          48/49 Ensemble, 50 Synth strings.
# Brass:  56 Trumpet, 57 Trombone, 58 Tuba, 59 Muted trumpet,
#         60 French horn, 61 Brass section, 62 Synth brass.
# Reeds:  64 Soprano sax, 65 Alto, 66 Tenor, 67 Baritone, 68 Oboe,
#         70 Bassoon, 71 Clarinet.
# Pipes:  72 Piccolo, 73 Flute, 74 Recorder, 75 Pan flute.
#
# GUITAR SETTINGS (defaults shown; also GUITAR2.STRUM etc.)
#   GUITAR.STRUM: 6           Milliseconds between strings (0..100).
#                             0 = simultaneous; 3-6 = tight; 12 = relaxed.
#                             Delay is capped to fit within one grid step.
#   GUITAR.VOICING: STANDARD  Playable standard-tuning guitar shapes.
#                             Ignores absolute root octave in this mode.
#   GUITAR.VOICING: TRIAD     Octave-based chord intervals instead.
#   GUITAR.VOICING: NOTE      Single notes (see VOICING below).
#   E> = downstroke (default), E< = upstroke, E>! = accented downstroke.
#   Each successive string loses 2 velocity units (minimum 1).
#   STANDARD supports major, minor, dom7, m7, maj7, sus2, sus4, pow;
#   use TRIAD for dim and aug. STRUM still applies in TRIAD mode.
#
# MELODIC NOTATION
#   E1 = E in octave 1; G# or Bb = note in current octave.
#   Octave persists independently per track, across bars and repeats;
#   it resets to the initial octave at the start of each section.
#   Initial octave: BASS = 1; TROMBONE = 3; FLUTE = 5; the others = 4
#   (numbered tracks too: BASS2 = 1). Middle C = C4.
#   BASS, SAX, TRUMPET, TROMBONE and FLUTE play single notes; GUITAR, PIANO,
#   ORGAN, BRASS and STRINGS play chords.
#   <TRACK>.VOICING switches this: NOTE = single notes (melodies; with a
#   numbered track, harmonies), CHORD = chords from the intervals below.
#   BASS, SAX, TRUMPET, TROMBONE, FLUTE: NOTE (default) or CHORD.
#   PIANO, ORGAN, BRASS, STRINGS: CHORD (default) or NOTE.
#   GUITAR: STANDARD (default), TRIAD or NOTE. In NOTE mode a chord suffix
#   (Em) or a strum direction (> <) is an error. Like other settings it can
#   change per section.
#   Bare E = E major chord on chord tracks; G#m = G# minor.
#   Suffixes: m, dom7 (seventh), m7, maj7, sus2, sus4, dim, aug, pow (power
#   chord). A digit after the letter is always an octave: E5 is E in octave
#   5, NOT a power chord (Epow); E7 is E in octave 7, NOT a seventh chord:
#   write Edom7, or E2dom7 with an octave.
#   More chords: maj6, m6, add9, madd9, m9, maj9, m11, m7b5 (half-
#   diminished), dim7, maj7#11, and the dominants, which start with a digit
#   and so are written after dom like dom7: dom9, dom11 (no third), dom13
#   (no eleventh), dom7b9, dom7#9, dom7sus4 (Edom9, A2dom7#9).
#   Chords are in root position, stacked from the root's octave.
#   Slash chord: a bass note under the chord. D/F# puts the nearest F# below
#   the chord's lowest note; with an octave it is exact (F4maj7/C2). It does
#   not change the track's octave. Chord tracks only, and not in guitar
#   STANDARD voicing (use TRIAD).
#   . = stop/rest; - = sustain previous note/chord (including across bars,
#   and, first in a section, across sections: see SONG STRUCTURE).
#   ! = accent (+15 velocity); all accents capped at 127.
#   ' = staccato: the note or chord sounds for half a grid step, then stops
#   (B1', G#m', E>!'). A - cannot follow a staccato note. Suffixes (! ' and,
#   on GUITAR, > <) may come in any order.
#   x = muted hit (BASS and GUITAR tracks only): a bass dead note or a guitar
#   scratch. Replays the track's last note or chord, fretting hand released:
#   very short (30 ms, at most half a grid step) and at MUTE percent of the
#   track velocity. Before any note in the section it plays the open strings
#   (E1 on bass; all six on guitar). x! = a harder hit: 60 ms (same cap) at
#   the track velocity +15, like an accented note. On guitar x> x< set the
#   strum direction, and the strum is squeezed into the first half of the
#   hit. A - cannot follow x.
#   <TRACK>.MUTE: 85          Velocity of x, as a percent (1..100) of the
#                             track's velocity (e.g. GUITAR.MUTE: 50). x!
#                             ignores it.
#   Piano and organ notes sound simultaneously; no guitar-style strumming.
#
# EXAMPLE (one bar)
#   BPM: 110
#   GUITAR.PROGRAM: 29
#   GUITAR.VELOCITY: 70
#   GUITAR.STRUM: 6
#          | 1  &  2  &  3  &  4  & |
#   HH     | x  x  x  x  x  x  x  x |
#   SNARE  | .  .  x  .  .  .  x  . |
#   KICK   | x  .  .  .  x  .  .  . |
#   BASS   | E1 -  .  .  E  .  .  G#|
#   GUITAR | E> .  E< .  E> E< . G#m|
#   PIANO  | E4 .  .  .  E  .  .  . |
#   #ORGAN | E3 -  -  -  -  -  -  - |
#
# OUTPUT: Standard MIDI File format 1, 480 ticks per quarter note.
# Default filename: output.mid. Actual sounds depend on the MIDI synthesizer.
# Each section, every time it plays, starts with a marker (meta event FF 06)
# holding its name, which DAWs show on their timeline and midi2ascii.py uses
# to cut and name sections. A file without sections has no markers.
# --embed stores the score itself (and any --play) in the file, as JSON in a
# sequencer-specific meta event (FF 7F, manufacturer ID 7D, tag asciiband);
# players ignore it, and midi2ascii.py gives the score back exactly. Anyone
# you send the file to can read the score, comments included.
# Velocity affects attack/timbre as well as loudness; no VOLUME.* directive.
# ============================================================================

import argparse, json, re, struct
from fractions import Fraction
from pathlib import Path

PPQ = 480
DRUMS = {'KICK':36,'SNARE':38,'HH':42,'RIDE':51,'CRASH':49,'HITOM':48,'MIDTOM':45,'FLRTOM':41}
PROGRAMS = {'BASS': 33, 'GUITAR': 27, 'PIANO': 0, 'ORGAN': 16,
            'SAX': 65, 'TRUMPET': 56, 'TROMBONE': 57, 'FLUTE': 73, 'BRASS': 61, 'STRINGS': 48}
# Fixed channels; every other melodic track (SAX, GUITAR2...) takes one from
# SPARE_CHANNELS when it first plays.
CHANNELS = {'BASS': 0, 'GUITAR': 1, 'PIANO': 2, 'ORGAN': 3}
OCTAVES = {'BASS': 1, 'GUITAR': 4, 'PIANO': 4, 'ORGAN': 4,
           'SAX': 4, 'TRUMPET': 4, 'TROMBONE': 3, 'FLUTE': 5, 'BRASS': 4, 'STRINGS': 4}
VELOCITIES = {'BASS': 96, 'GUITAR': 70, 'PIANO': 75, 'ORGAN': 75,
              'SAX': 90, 'TRUMPET': 90, 'TROMBONE': 88, 'FLUTE': 80, 'BRASS': 90, 'STRINGS': 70, 'KICK': 110, 'SNARE': 92, 'HH': 65, 'RIDE': 85, 'CRASH': 85, 'HITOM': 85, 'MIDTOM': 85, 'FLRTOM': 85}
# Channels for the tracks not in CHANNELS (SAX, GUITAR2, ...), taken in the
# order the tracks first play. Channel 9 (MIDI 10) is drums.
SPARE_CHANNELS = (4,5,6,7,8,10,11,12,13,14,15)
VOICINGS = {'BASS':('NOTE','CHORD'),'GUITAR':('STANDARD','TRIAD','NOTE'),
            'PIANO':('CHORD','NOTE'),'ORGAN':('CHORD','NOTE'),
            'SAX':('NOTE','CHORD'),'TRUMPET':('NOTE','CHORD'),'TROMBONE':('NOTE','CHORD'),
            'FLUTE':('NOTE','CHORD'),'BRASS':('CHORD','NOTE'),'STRINGS':('CHORD','NOTE')}
PITCH = dict(zip('C D E F G A B'.split(), [0,2,4,5,7,9,11]))
CHORDS = {'':(0,4,7),'m':(0,3,7),'7':(0,4,7,10),'m7':(0,3,7,10),'maj7':(0,4,7,11),'sus2':(0,2,7),'sus4':(0,5,7),'dim':(0,3,6),'aug':(0,4,8),'pow':(0,7),
          'maj6':(0,4,7,9),'m6':(0,3,7,9),'add9':(0,4,7,14),'madd9':(0,3,7,14),
          '9':(0,4,7,10,14),'m9':(0,3,7,10,14),'maj9':(0,4,7,11,14),
          '11':(0,7,10,14,17),'m11':(0,3,7,10,14,17),'13':(0,4,7,10,14,21),
          '7b9':(0,4,7,10,13),'7#9':(0,4,7,10,15),'7sus4':(0,5,7,10),
          'm7b5':(0,3,6,10),'dim7':(0,3,6,9),'maj7#11':(0,4,7,11,18)}

def written(suffix):
    """A CHORDS suffix as a score writes it. A digit after the root is an
    octave, so a suffix that starts with one is written after dom (dom7,
    dom9, dom7#9); the score reader strips the dom again."""
    return 'dom'+suffix if suffix[:1].isdigit() else suffix

# Standard tuning, low to high. -1 denotes a muted string.
SHAPES = {
    ('E',''):(0,2,2,1,0,0), ('E','m'):(0,2,2,0,0,0),
    ('A',''):(-1,0,2,2,2,0), ('A','m'):(-1,0,2,2,1,0),
    ('C',''):(-1,3,2,0,1,0), ('D',''):(-1,-1,0,2,3,2),
    ('D','m'):(-1,-1,0,2,3,1), ('G',''):(3,2,0,0,0,3),
    ('B',''):(-1,2,4,4,4,2),
}
TUNING = (40,45,50,55,59,64)
# --embed: a sequencer-specific meta event (FF 7F) holding the score. 7D is the
# MIDI manufacturer ID for non-commercial use; the tag says whose data it is.
EMBED = b'\x7dasciiband\x00'

MUTED_MS = 30  # length of a muted hit (x), capped at half a grid step

def guitar_voicing(root, suffix):
    pc=root%12
    names=('C','C#','D','D#','E','F','F#','G','G#','A','A#','B')
    shape=SHAPES.get((names[pc],suffix))
    if shape is None:
        # Movable E-shape barre chords, including common seventh chords.
        bases={'':(0,2,2,1,0,0),'m':(0,2,2,0,0,0),
               '7':(0,2,0,1,0,0),'m7':(0,2,0,0,0,0),
               'maj7':(0,-1,1,1,0,-1),'sus4':(0,2,2,2,0,0),
               'sus2':(-1,0,2,2,0,0),'pow':(0,2,2,-1,-1,-1)}
        if suffix not in bases:
            raise ValueError(f'No STANDARD guitar voicing for {written(suffix)}; use TRIAD')
        base=bases[suffix]; fret=(pc-(9 if suffix=='sus2' else 4))%12
        shape=tuple(f+fret if f>=0 else -1 for f in base)
    return [n+f for n,f in zip(TUNING,shape) if f>=0]

def melodic(name):
    """The base track a melodic track name plays as (GUITAR2 -> GUITAR), or
    None if it is not a melodic track."""
    m=re.fullmatch(r'([A-Z]+?)([1-9]\d*)?',name)
    return m[1] if m and m[1] in PROGRAMS else None

def setting(s,key,name):
    """A per-track setting (PROGRAM, VELOCITY, STRUM, VOICING, MUTE): the
    value set for this track, else the default for its kind."""
    if name in s[key]: return s[key][name]
    b=melodic(name)
    if key=='PROGRAM': return PROGRAMS[b]
    if key=='VELOCITY': return VELOCITIES[b or name]
    if key=='STRUM': return 6.0
    if key=='MUTE': return 85.0
    return VOICINGS[b][0]

def plural(n,word): return f'{n} {word}' + ('' if n==1 else 's')

def vlq(n):
    b=[n&127]; n >>= 7
    while n: b.insert(0,(n&127)|128); n >>= 7
    return bytes(b)

def meta(kind,data): return bytes([255,kind])+vlq(len(data))+data

def track(events,end):
    out=bytearray(); prev=0
    for tick,order,data in sorted(events,key=lambda e:(e[0],e[1])):
        out.extend(vlq(tick-prev)+data); prev=tick
    out.extend(vlq(end-prev)+b'\xff\x2f\x00')
    return b'MTrk'+struct.pack('>I',len(out))+out

def defaults():
    return {'BPM':110.0,'TIME':(4,4),'GRID':Fraction(1,8),'REPEAT':1,
            'PROGRAM':{},'VELOCITY':{},'STRUM':{},'VOICING':{},'MUTE':{},'SWING':50.0,'FLAM':20.0,'GHOST':40.0}

def copy_settings(s):
    return {**s,**{k:s[k].copy() for k in ('PROGRAM','VELOCITY','STRUM','VOICING','MUTE')}}

def parse_directive(line):
    """Return (key, track, raw value) for a settings line, else None."""
    m=re.fullmatch(r'(BPM|TIME|GRID|REPEAT|SWING|FLAM|GHOST)\s*:\s*(\S+)',line,re.I)
    if m: return m[1].upper(),None,m[2]
    m=re.fullmatch(r'(\w+)\.(PROGRAM|VELOCITY|STRUM|VOICING|MUTE)\s*:\s*(\S+)',line,re.I)
    if m:
        name,kind=m[1].upper(),m[2].upper(); b=melodic(name)
        ok=(name in DRUMS or b if kind=='VELOCITY' else b=='GUITAR' if kind=='STRUM'
            else b in ('BASS','GUITAR') if kind=='MUTE' else b)
        if not ok: raise ValueError(f'{name}.{kind}: unsupported track')
        return kind,name,m[3]
    m=re.match(r'(PROGRAM|VELOCITY|STRUM|VOICING|MUTE)\.(\w+)\s*:\s*(.*)',line,re.I)
    if m: raise ValueError(f'{line}: the track comes first, write {m[2].upper()}.{m[1].upper()}: {m[3]}')
    if re.match(r'(\w+\.)?(PROGRAM|VELOCITY|STRUM|VOICING|MUTE)\b',line,re.I): raise ValueError(f'Invalid directive: {line}')
    return None

def apply(s,d):
    """Apply one directive to settings s. A leading + or - makes it relative."""
    key,name,raw=d; rel=raw[0] in '+-'; label=f'{name}.{key}' if name else key
    if rel and key not in ('BPM','SWING','FLAM','GHOST','VELOCITY','STRUM','MUTE'):
        raise ValueError(f'{label}: relative values are only allowed for BPM, SWING, FLAM, GHOST, VELOCITY, STRUM and MUTE')
    def num(conv):
        try: return conv(raw)
        except (ValueError,ZeroDivisionError): raise ValueError(f'{label}: invalid value {raw}') from None
    if key=='BPM':
        v=num(float); v=s['BPM']+v if rel else v
        if v<=0: raise ValueError(f'BPM must be above 0 (got {v:g})')
        s['BPM']=v
    elif key=='TIME':
        m=re.fullmatch(r'(\d+)/(\d+)',raw); n,den=(int(m[1]),int(m[2])) if m else (0,0)
        if n<1 or not 0<den<=128 or den&(den-1): raise ValueError(f'TIME: invalid value {raw}')
        s['TIME']=(n,den)
    elif key=='GRID':
        g=num(Fraction)
        if g<=0: raise ValueError(f'GRID: invalid value {raw}')
        s['GRID']=g
    elif key in ('FLAM','GHOST'):
        low=0 if key=='FLAM' else 1; v=num(float)
        if rel: v=max(low,min(100,s[key]+v))
        elif not low<=v<=100: raise ValueError(f'{key} must be {low}..100')
        s[key]=float(v)
    elif key=='SWING':
        v=num(float)
        if rel: v=max(25.0,min(75.0,s['SWING']+v))
        elif not 25<=v<=75: raise ValueError('SWING must be 25..75')
        s['SWING']=v
    elif key=='REPEAT':
        r=num(int)
        if r<1: raise ValueError('REPEAT must be at least 1')
        s['REPEAT']=r
    elif key=='PROGRAM':
        v=num(int)
        if not 0<=v<=127: raise ValueError(f'{label}: expected 0..127')
        s['PROGRAM'][name]=v
    elif key=='VELOCITY':
        v=num(int)
        if rel: v=max(1,min(127,setting(s,'VELOCITY',name)+v))
        elif not 1<=v<=127: raise ValueError(f'{label}: expected 1..127')
        s['VELOCITY'][name]=v
    elif key=='MUTE':
        v=num(float)
        if rel: v=max(1.0,min(100.0,setting(s,'MUTE',name)+v))
        elif not 1<=v<=100: raise ValueError(f'{label} must be 1..100')
        s['MUTE'][name]=float(v)
    elif key=='STRUM':
        v=num(float)
        if rel: v=max(0.0,min(100.0,setting(s,'STRUM',name)+v))
        elif not 0<=v<=100: raise ValueError(f'{label} must be 0..100 ms')
        s['STRUM'][name]=v
    else:
        v=raw.upper(); allowed=VOICINGS[melodic(name)]
        if v not in allowed: raise ValueError(f'{label} must be '+', '.join(allowed[:-1])+' or '+allowed[-1])
        s['VOICING'][name]=v

def parse_items(text):
    """Parse '!VERSE * 2, CHORUS' into [('VERSE',2,True),('CHORUS',1,False)].
    The third field is the crash-on-1 decoration. Items joined by & play at
    the same time and become a list: 'A & B * 3' gives
    [[('A',1,False),('B',3,False)]]."""
    items=[]
    for part in text.split(','):
        group=[]
        for one in part.split('&'):
            m=re.fullmatch(r'\s*(!?)\s*(\w+)\s*(?:\*\s*(\d+))?\s*',one)
            if not m or (m[3] and int(m[3])<1): raise ValueError(f'Invalid section list: {text.strip()} (expected e.g. !VERSE * 2, CHORUS or A * 2 & B * 3)')
            group.append((m[2].upper(),int(m[3] or 1),bool(m[1])))
        items.append(group[0] if len(group)==1 else group)
    return items

def parse(source):
    """Split a score into section definitions, the top-level script, and
    any track rows found outside a section."""
    sections={}; script=[]; loose={}; current=None; blocks={}
    for number,line in enumerate(source.splitlines(),1):
        line=line.strip()
        if not line or line.startswith('#'): continue
        try: current=parse_line(line,sections,script,loose,current,blocks,number)
        except ValueError as e: raise ValueError(f'Line {number}: {e}') from None
    if current: raise ValueError(f'Section {current["name"]}: missing END SECTION')
    if None in blocks: end_block(blocks[None],'')
    for sec in list(sections.values()):
        if 'rows' in sec: inherit(sections,sec)
    return sections,script,loose

def inherit(sections,sec,stack=()):
    """Resolve SECTION X EXTENDS Y in place: X gets Y's settings then its own,
    and Y's rows with X's rows replacing them track by track (keeping Y's row
    order). Parents are resolved first, so chains work."""
    parent=sec.get('extends')
    if parent is None: return
    name=sec['name']
    if parent not in sections: raise ValueError(f'Section {name} extends unknown section {parent}')
    if parent==name: raise ValueError(f'Section {name} extends itself')
    if parent in stack: raise ValueError('EXTENDS loop: '+' -> '.join(stack[stack.index(parent):]+(name,parent)))
    base=sections[parent]
    if 'rows' not in base: raise ValueError(f'Section {name} cannot extend {parent}: it is a list of sections')
    inherit(sections,base,stack+(name,))
    # Bar widths, from any parent row whose bar is not a whole-bar . or -
    # (those fit any width); None where no row says.
    rows=list(base['rows'].values()); widths=[]
    for i in range(len(rows[0])):
        known=[len(r[i]) for r in rows if i<len(r) and not whole(r[i])]
        widths.append(known[0] if known else None)
    for track,bars in sec['rows'].items():
        if len(bars)!=len(widths) or any(w is not None and not whole(b) and len(b)!=w for b,w in zip(bars,widths)):
            shape=next((w for w in widths if w),None)
            raise ValueError(f'Section {name}: {track} must match {parent} ({plural(len(widths),"bar")}'+(f' of {shape} tokens)' if shape else ')'))
    sec['directives']=base['directives']+sec['directives']
    sec['rows']={**base['rows'],**sec['rows']}; sec['extends']=None

def whole(bar):
    """True for a bar written as one . or - : a rest or a hold for the whole
    bar, filled out to the bar's length in render()."""
    return bar in (['.'],['-'])

def end_block(b,where):
    """Check that the block that just ended lists every track of the first
    block (see add_row)."""
    if b['n']>1:
        missing=[name for name in b['first'] if name not in b['bars']]
        if missing: raise ValueError(f'{where}block {b["n"]} (line {b["line"]}) has no {missing[0]} row (every block lists the same tracks)')

def add_row(b,rows,name,bars,where,number):
    """Systems: a section can be written as blocks of rows, like the systems
    of a printed score. A track named again starts a new block, and each
    block's rows append to the rows before. Every block lists the same
    tracks, and within a block every row has the same number of bars."""
    if name in b['bars']:
        end_block(b,where)
        b.update(n=b['n']+1,line=number,bars={})
    if b['n']>1 and name not in b['first']:
        raise ValueError(f'{where}{name} is not in block 1 (line {b["first_line"]}); every block lists the same tracks')
    if b['bars']:
        other,count=next(iter(b['bars'].items()))
        if len(bars)!=count:
            raise ValueError(f'{where}'+(f'block {b["n"]}: ' if b['n']>1 else '')+f'{name} has {plural(len(bars),"bar")} but {other} has {count}')
    b['bars'][name]=len(bars)
    if b['n']==1: b['first'].append(name)
    rows.setdefault(name,[]).extend(bars)

def parse_line(line,sections,script,loose,current,blocks,number):
    """Parse one non-blank, non-comment line; return the open section."""
    if re.fullmatch(r'END\s+SECTION',line,re.I):
        if current is None: raise ValueError('END SECTION without SECTION')
        if not current['rows'] and not current['extends']: raise ValueError(f'Section {current["name"]} has no tracks')
        if current['name'] in blocks: end_block(blocks[current['name']],f'Section {current["name"]}: ')
        return None
    m=re.fullmatch(r'SECTION\s+(\w+)\s*(.*)',line,re.I)
    if m:
        name,rest=m[1].upper(),m[2]
        if current: raise ValueError(f'Section {current["name"]}: END SECTION missing before SECTION {name}')
        if name in sections: raise ValueError(f'Duplicate section {name}')
        m=re.fullmatch(r'EXTENDS\s+(\w+)',rest,re.I)
        if not rest or m:
            sections[name]={'name':name,'directives':[],'rows':{},'extends':m and m[1].upper()}; return sections[name]
        elif rest.startswith('='): sections[name]={'name':name,'items':parse_items(rest[1:])}
        else: raise ValueError(f'SECTION {name} {rest}: to combine sections write SECTION {name} = '+re.sub(r'\s+REPEAT\s+(\d+)',r' * \1',rest,flags=re.I))
        return current
    m=re.fullmatch(r'PLAY\s+(.+)',line,re.I)
    if m:
        if current: raise ValueError(f'Section {current["name"]}: PLAY is not allowed inside a section')
        script.append(('play',parse_items(m[1]))); return current
    d=parse_directive(line)
    if d:
        if current: current['directives'].append(d)
        else: script.append(('set',d))
        return current
    if '|' not in line: raise ValueError(f'Unrecognized line: {line}')
    name,*bars=line.split('|'); name=name.strip().upper()
    if not name: return current  # optional beat ruler
    if name not in DRUMS and not melodic(name): raise ValueError(f'Unknown track {name}')
    rows=current['rows'] if current else loose
    if not bars[-1].strip(): bars.pop()
    parsed=[]
    for b in bars:
        tokens=b.split()
        if tokens==['%']:
            before=parsed or rows.get(name)
            if not before: raise ValueError(f'{name}: % (repeat the bar before) cannot be the first bar')
            tokens=list(before[-1])
        elif '%' in tokens: raise ValueError(f'{name}: % repeats a whole bar, so it must be alone between two |')
        parsed.append(tokens)
    key=current['name'] if current else None
    b=blocks.setdefault(key,{'n':1,'line':number,'first_line':number,'first':[],'bars':{}})
    add_row(b,rows,name,parsed,f'Section {current["name"]}: ' if current else '',number)
    return current

def expand(sections,items,stack=(),inside=None):
    """Flatten a section list into (block section, crash) pairs, in play
    order. A ! item crashes on the first beat of each of its repetitions.
    Items joined by & become one entry: a list holding each item's own
    list of pairs (the first item leads). inside names the & group being
    expanded, since a group cannot contain another."""
    out=[]
    for item in items:
        if isinstance(item,list):
            if inside: raise ValueError(f'{inside} is joined by & and cannot contain sections joined by &')
            out.append([expand(sections,[x],stack,x[0]) for x in item]); continue
        name,n,crash=item
        if name not in sections: raise ValueError(f'Unknown section {name}')
        if name in stack: raise ValueError(f'Section {name} contains itself')
        sec=sections[name]
        part=expand(sections,sec['items'],stack+(name,),inside) if 'items' in sec else [(sec,False)]
        if crash: part=crashed(part)
        out+=part*n
    return out

def crashed(part):
    """part with its first instance marked to crash (for an & group, the
    first instance of the leading item)."""
    first=part[0]
    first=[crashed(first[0])]+first[1:] if isinstance(first,list) else (first[0],True)
    return [first]+part[1:]

def snapshot(part,g):
    """Give each (section, crash) pair in part its own copy of settings g."""
    return [[snapshot(x,g) for x in entry] if isinstance(entry,list) else (entry[0],copy_settings(g),entry[1]) for entry in part]

def at_us(segments,tick):
    """Microseconds from the first segment's start to tick, through
    segments [(start, end, tempo)] laid end to end; the last tempo goes on."""
    total=0
    for i,(a,b,tempo) in enumerate(segments):
        if tick<=b or i==len(segments)-1: return total+Fraction((tick-a)*tempo,PPQ)
        total+=Fraction((b-a)*tempo,PPQ)

def at_tick(segments,us):
    """The inverse of at_us: the tick us microseconds after the start."""
    total=0
    for i,(a,b,tempo) in enumerate(segments):
        span=Fraction((b-a)*tempo,PPQ)
        if us<=total+span or i==len(segments)-1: return a+(us-total)*PPQ/tempo
        total+=span

def render(source,play=None,embed=False):
    sections,script,loose=parse(source)
    if not sections:
        # A plain file is one unnamed section, played once.
        if any(kind=='play' for kind,_ in script): raise ValueError('PLAY needs SECTION definitions')
        if play: raise ValueError('--play needs SECTION definitions')
        if not loose: raise ValueError('Empty score')
        instances=[({'name':'','directives':[d for _,d in script],'rows':loose},defaults(),False)]
    else:
        if loose: raise ValueError(f'Track {next(iter(loose))} is outside any SECTION')
        g=defaults(); before=None; instances=[]
        for kind,x in script:
            if kind=='set':
                if x[0]=='REPEAT': raise ValueError('REPEAT at top level only works without sections; use PLAY NAME * n')
                apply(g,x)
            else:
                if before is None: before=copy_settings(g)
                instances+=snapshot(expand(sections,x),g)
        if play: instances=snapshot(expand(sections,parse_items(play)),before or g)
        if not instances: raise ValueError('Nothing to play: add a PLAY line (or use --play)')

    conductor=[]; tracks={}; sent={'tempo':None,'sig':None}
    if embed: conductor.append((0,-3,meta(0x7F,EMBED+json.dumps({'play':play,'score':source}).encode())))
    def lead_out(name): return tracks[name]['events']
    def emit(sec,s,crash,offset,out,lead):
        """Emit one section instance from tick offset. Track events go to
        out(name); a leading instance also writes the conductor (tempo, time
        signature, marker). Returns (end tick, tempo, track names)."""
        where=f'Section {sec["name"]}: ' if sec['name'] else ''
        for d in sec['directives']:
            try: apply(s,d)
            except ValueError as e: raise ValueError(where+str(e)) from None
        (num,den),grid,repeat=s['TIME'],s['GRID'],s['REPEAT']
        steps=Fraction(num,den)/grid; ticks=grid*4*PPQ
        if steps.denominator!=1 or ticks.denominator!=1: raise ValueError(where+'Grid must divide bar and MIDI ticks exactly')
        steps,ticks=int(steps),int(ticks)
        rows={name:[bar*steps if whole(bar) else bar for bar in b] for name,b in sec['rows'].items()}  # | . | and | - | fill the bar
        bars=len(next(iter(rows.values())))
        if crash and 'CRASH' not in rows: rows['CRASH']=[['.']*steps for _ in range(bars)]
        swung=round(2*ticks*s['SWING']/100)  # start of each pair's second step
        if swung!=ticks and steps%2: raise ValueError(f'{where}SWING needs an even number of grid steps per bar (this bar has {steps})')
        def at(i): return offset+(i//2)*2*ticks+(swung if i%2 else 0)
        for name,seq in rows.items():
            if len(seq)!=bars or any(len(b)!=steps for b in seq): raise ValueError(f'{where}{name}: expected {plural(bars,"bar")} of {steps} tokens each')
        end=offset+bars*steps*ticks*repeat
        tempo=round(60_000_000/s['BPM'])
        if lead:
            if tempo!=sent['tempo']: conductor.append((offset,0,meta(81,tempo.to_bytes(3,'big')))); sent['tempo']=tempo
            if (num,den)!=sent['sig']: conductor.append((offset,1,meta(88,bytes([num,den.bit_length()-1,24,8])))); sent['sig']=(num,den)
            if sec['name']: conductor.append((offset,2,meta(6,sec['name'].encode())))
        for name,b in rows.items():
            drum=name in DRUMS; kind=melodic(name); velocity=setting(s,'VELOCITY',name)
            if name not in tracks:
                if drum: ch=9
                elif name in CHANNELS: ch=CHANNELS[name]
                else:
                    used={tr['channel'] for tr in tracks.values()}
                    free=[c for c in SPARE_CHANNELS if c not in used]
                    if not free: raise ValueError(f'{where}{name}: no MIDI channel left (at most {len(SPARE_CHANNELS)} melodic tracks besides BASS, GUITAR, PIANO and ORGAN)')
                    ch=free[0]
                tracks[name]={'events':[(0,-2,meta(3,name.encode()))],'program':None,'channel':ch}
            tr=tracks[name]; events=out(name); ch=tr['channel']
            if not drum:
                program,voicing=setting(s,'PROGRAM',name),setting(s,'VOICING',name)
                strum=setting(s,'STRUM',name) if kind=='GUITAR' else 0
                if program!=tr['program']: events.append((offset,-1,bytes([0xc0|ch,program]))); tr['program']=program
            octave=OCTAVES.get(kind,4); active=[]; short=False
            last=[28] if kind=='BASS' else list(TUNING)  # what a muted hit (x) sounds
            def off(t):
                for p in active: events.append((t,0,bytes([0x80|ch,p,0])))
                active.clear()
            seq=[x for bar in b for x in bar]*repeat
            if crash and name=='CRASH' and seq[0]=='.': seq[0]='x'  # ! decoration
            hang=tr.pop('hang',None)  # notes left ringing at this track's last section end
            if not drum and seq[0]=='-':
                # A tie: hold what this track was sounding when the section
                # just before ended, by taking back its note-offs.
                if not sec['name']: raise ValueError(f'{name}: cannot begin with - (nothing is sounding)')
                if not hang or hang['end']!=offset: raise ValueError(f'{where}{name}: begins with -, but {name} was not sounding at the end of the section before')
                for e in hang['offs']: hang['events'].remove(e)
                active[:]=hang['pitches']; last=list(active)
            for i,token in enumerate(seq):
                t=at(i); step=at(i+1)-t
                if drum:
                    if token=='.': continue
                    if token not in 'xXgfFdDo' or len(token)!=1 or (token=='o' and name!='HH'): raise ValueError(f'{where}{name}: invalid hit {token}')
                    p=46 if token=='o' else DRUMS[name]; v=velocity
                    soft=max(1,round(v*s['GHOST']/100))
                    if token in 'XFD': v=min(127,v+20)
                    if token=='g': v=soft
                    graces=1 if token in 'fF' else 2 if token in 'dD' else 0
                    if graces:
                        # Fit the grace notes in half a step, measured against
                        # both this step and the previous one (swing varies them).
                        room=min(step,t-at(i-1) if i else step)//2
                        gap=min(round(s['FLAM']*1000*PPQ/tempo),room//graces)
                        for k in range(graces,0,-1) if gap else ():
                            if t-k*gap<0: continue  # nothing before the song starts
                            events.extend([(t-k*gap,1,bytes([0x99,p,soft])),(t-(k-1)*gap,0,bytes([0x89,p,0]))])
                    events.extend([(t,1,bytes([0x99,p,v])),(min(end,t+step//2),0,bytes([0x89,p,0]))]); continue
                if token=='-':
                    if short: raise ValueError(f'{where}{name}: - cannot follow a staccato note or x')
                    continue
                off(t); short=False
                if token=='.': continue
                token,marks=re.fullmatch(r"(.*?)([!<>']*)",token).groups()
                accent='!' in marks; up='<' in marks; short="'" in marks
                if ('<' in marks or '>' in marks) and (kind!='GUITAR' or voicing=='NOTE'): raise ValueError(f'{where}{name}: strum direction (< >) is only for GUITAR chords')
                if token=='x':
                    # Muted hit: the last note or chord, very short and soft.
                    if kind not in ('BASS','GUITAR'): raise ValueError(f'{where}{name}: x (muted hit) is only for BASS and GUITAR tracks')
                    if short: raise ValueError(f"{where}{name}: x is already short; drop the '")
                    # x is soft and short; x! is full strength (+15 below), twice as long.
                    short=True; pitches=list(last)
                    base=velocity if accent else max(1,round(velocity*setting(s,'MUTE',name)/100))
                    length=max(1,min(step//2,round(MUTED_MS*(2 if accent else 1)*1000*PPQ/tempo)))
                else:
                    m=re.fullmatch(r'([A-G])([#b]?)(-?\d+)?(.*)',token)
                    if not m: raise ValueError(f'{where}{name}: invalid note {token+marks}')
                    letter,acc,octv,suffix=m.groups()
                    suffix,slash,bass=suffix.partition('/')
                    if re.fullmatch(r'dom\d.*',suffix): suffix=suffix[3:]  # Bdom7, B1dom9: a digit after the root is an octave
                    if octv is not None: octave=int(octv)
                    root=12*(octave+1)+PITCH[letter]+({'#':1,'b':-1,'':0}[acc])
                    if voicing=='NOTE':
                        if suffix or slash: raise ValueError(f'{where}{name}: {token} is not a single note ({name}.VOICING is NOTE)')
                        intervals=(0,)
                    else:
                        if suffix not in CHORDS: raise ValueError(f'{where}Unknown chord {written(suffix)}; use e.g. E5, G#m, B, F#, Epow, Emaj7, Edom9, D/F#')
                        intervals=CHORDS[suffix]
                    pitches=guitar_voicing(root,suffix) if voicing=='STANDARD' else [root+x for x in intervals]
                    if slash:
                        # Slash chord: the bass note under the chord (D/F#, F4maj7/C2).
                        if voicing=='STANDARD': raise ValueError(f'{where}{name}: {token} is a slash chord; STANDARD guitar shapes have none (use {name}.VOICING: TRIAD)')
                        bm=re.fullmatch(r'([A-G])([#b]?)(-?\d+)?',bass)
                        if not bm: raise ValueError(f'{where}{name}: invalid bass note in {token} (expected e.g. D/F# or D4/F#2)')
                        bpc=PITCH[bm[1]]+({'#':1,'b':-1,'':0}[bm[2]])
                        if bm[3] is not None: under=12*(int(bm[3])+1)+bpc
                        else: under=min(pitches)-1-(min(pitches)-1-bpc)%12  # the nearest below the chord
                        pitches=[under]+pitches
                    last=list(pitches); base=velocity
                    length=step//2 if short else step  # staccato sounds for half a step
                if up: pitches.reverse()
                delay=round(strum*1000*PPQ/tempo)
                # Fit the strum in the note (a muted hit's in its first half).
                delay=min(delay,((length//2 if token=='x' else length)-1)//max(1,len(pitches)-1))
                for j,p in enumerate(pitches):
                    if not 0<=p<=127: raise ValueError(f'{where}Pitch out of range: {token}')
                    active.append(p); v=min(127,base+(15 if accent else 0))
                    if kind=='GUITAR': v=max(1,v-2*j)
                    events.append((t+j*delay,1,bytes([0x90|ch,p,v])))
                if short: off(t+length)
            ringing=list(active); n=len(events); off(end)
            if ringing: tr['hang']={'end':end,'pitches':ringing,'events':events,'offs':events[n:]}
        return end,tempo,list(rows)

    offset=0
    for entry in instances:
        if not isinstance(entry,list):
            offset=emit(*entry,offset,lead_out,True)[0]; continue
        # Sections joined by &: the first item leads (conductor, markers);
        # the others are placed in real time against its tempo map.
        segments=[]; owner={}; group_end=offset
        for k,part in enumerate(entry):
            t=offset; mine=[]; temp={}
            out=lead_out if k==0 else (lambda name,temp=temp: temp.setdefault(name,[]))
            for sec,s,crash in part:
                end,tempo,names=emit(sec,s,crash,t,out,k==0)
                mine.append((t,end,tempo)); t=end
                for name in names:
                    if owner.setdefault(name,(k,sec['name']))[0]!=k:
                        raise ValueError(f'{name} plays in both {owner[name][1]} and {sec["name"]}, which are joined by &')
            if k==0: segments=mine; group_end=t; continue
            def place(tick): return round(at_tick(segments,at_us(mine,tick)))
            for name,events in temp.items():
                tracks[name]['events'].extend((place(tick),order,data) for tick,order,data in events)
                tracks[name].pop('hang',None)  # its own timeline: no tie out of a following part
            group_end=max(group_end,place(t))
        offset=group_end
    out=[track(conductor,offset)]+[track(tr['events'],offset) for tr in tracks.values()]
    return b'MThd'+struct.pack('>IHHH',6,1,len(out),PPQ)+b''.join(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('score',type=Path); p.add_argument('-o','--output',type=Path,default=Path('output.mid'))
    p.add_argument('--play',metavar='SECTIONS',help='sections to play instead of the PLAY lines, e.g. "VERSE * 2, CHORUS"')
    p.add_argument('--embed',action='store_true',help='store the score in the MIDI file (midi2ascii.py gives it back)'); a=p.parse_args()
    try: a.output.write_bytes(render(a.score.read_text(),a.play,a.embed)); print(a.output)
    except (ValueError,OverflowError) as e: p.error(str(e))
