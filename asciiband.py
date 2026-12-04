#!/usr/bin/env python3
"""ASCII groove to General MIDI, using only Python's standard library."""

# ============================================================================
# ASCII GROOVE LANGUAGE -- QUICK REFERENCE
# ============================================================================
# Usage: python3 asciiband.py groove.txt [-o FILE.mid] [--play SECTIONS]
#        python3 asciiband.py groove.txt && midplay groove.mid
#        python3 asciiband.py groove.txt --mp3 --mp4   # also groove.mp3/.mp4
#        python3 asciiband.py groove.txt --abc         # also groove.abc + groove.html (sheet music)
# Blank lines and lines beginning with # are ignored (including entire tracks).
# Any other line that is not a setting, keyword or track row is an error.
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
# Use | to separate bars; whitespace separates tokens. A beat ruler is optional.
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
#   VELOCITY.<TRACK>, STRUM.<TRACK> and MUTE.<TRACK>. Inside a section they are relative to
#   the defaults; at top level, to the current defaults. Results are held to
#   each setting's range (velocity 1..127, STRUM and FLAM 0..100, GHOST
#   and MUTE 1..100, SWING 25..75); BPM must stay above 0. TIME, GRID, REPEAT, PROGRAM
#   and VOICING are absolute only.
# - REPEAT: n inside a section repeats that section's rows. Top-level REPEAT is
#   only for files without sections; use PLAY NAME * n instead.
# - A track a section does not list rests during it. Within a section all
#   tracks need the same bars and tokens per bar; sections may differ.
# - All notes stop at the end of a section and octaves reset at its start, so
#   a section sounds the same wherever it plays. A melodic track cannot begin
#   a section (or a plain file) with -.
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
# - Track rows outside SECTION blocks are an error once sections exist, and a
#   file with sections needs a PLAY line (or --play).
# - --play "CHORUS" or --play "VERSE * 2, CHORUS" on the command line plays
#   that instead of the PLAY lines, with the defaults set before the first PLAY.
#
# MELODIC TRACKS -- GENERAL MIDI DEFAULTS
# Track    MIDI channel (1-based / wire)   Program (0-based)   Velocity
# BASS                  1 / 0              33 Fingered bass       96
# GUITAR                2 / 1              27 Clean electric      70
# PIANO                 3 / 2               0 Acoustic grand      75
# ORGAN                 4 / 3              16 Drawbar (B3-style)  75
# Override with PROGRAM.<TRACK>: 0..127 and VELOCITY.<TRACK>: 1..127.
# Program values here are zero-based; published GM lists often start at 1.
#
# MORE THAN ONE OF A KIND: add a number to the name (GUITAR2, PIANO2, BASS2,
# ORGAN3...; not 0, and GUITAR1 is a separate track from GUITAR). It plays
# like its kind (chord shapes, strum, starting octave, default program and
# velocity) but is its own track with its own settings: PROGRAM.GUITAR2,
# VELOCITY.GUITAR2, STRUM.GUITAR2, VOICING.GUITAR2. PROGRAM.GUITAR does not
# affect GUITAR2. Numbered tracks get MIDI channels 5-9 then 11-16, in the
# order they first play: at most 11 of them.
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
# Drum velocities are configurable via VELOCITY.<TRACK>.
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
#
# GUITAR SETTINGS (defaults shown; also STRUM.GUITAR2 etc.)
#   STRUM.GUITAR: 6           Milliseconds between strings (0..100).
#                             0 = simultaneous; 3-6 = tight; 12 = relaxed.
#                             Delay is capped to fit within one grid step.
#   VOICING.GUITAR: STANDARD  Playable standard-tuning guitar shapes.
#                             Ignores absolute root octave in this mode.
#   VOICING.GUITAR: TRIAD     Octave-based chord intervals instead.
#   VOICING.GUITAR: NOTE      Single notes (see VOICING below).
#   E> = downstroke (default), E< = upstroke, E>! = accented downstroke.
#   Each successive string loses 2 velocity units (minimum 1).
#   STANDARD supports major, minor, 7, m7, maj7, sus2, sus4, pow;
#   use TRIAD for dim and aug. STRUM still applies in TRIAD mode.
#
# MELODIC NOTATION
#   E1 = E in octave 1; G# or Bb = note in current octave.
#   Octave persists independently per track, across bars and repeats;
#   it resets to the initial octave at the start of each section.
#   Initial octave: BASS = 1; GUITAR, PIANO, ORGAN = 4 (numbered tracks
#   too: BASS2 = 1). Middle C = C4.
#   BASS plays single notes; GUITAR, PIANO and ORGAN play chords.
#   VOICING.<TRACK> switches this: NOTE = single notes (melodies; with a
#   numbered track, harmonies), CHORD = chords from the intervals below.
#   BASS: NOTE (default) or CHORD. PIANO, ORGAN: CHORD (default) or NOTE.
#   GUITAR: STANDARD (default), TRIAD or NOTE. In NOTE mode a chord suffix
#   (Em) or a strum direction (> <) is an error. Like other settings it can
#   change per section.
#   Bare E = E major chord on chord tracks; G#m = G# minor.
#   Suffixes: m, 7, m7, maj7, sus2, sus4, dim, aug, pow (power chord).
#   E5 means octave 5, NOT a power chord; use Epow for a power chord.
#   . = stop/rest; - = sustain previous note/chord (including across bars).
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
#   MUTE.<TRACK>: 85          Velocity of x, as a percent (1..100) of the
#                             track's velocity (e.g. MUTE.GUITAR: 50). x!
#                             ignores it.
#   Piano and organ notes sound simultaneously; no guitar-style strumming.
#
# EXAMPLE (one bar)
#   BPM: 110
#   PROGRAM.GUITAR: 29
#   VELOCITY.GUITAR: 70
#   STRUM.GUITAR: 6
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
# Default filename: the score's path with .mid (groove.txt -> groove.mid).
# Actual sounds depend on the MIDI synthesizer.
# Velocity affects attack/timbre as well as loudness; no VOLUME.* directive.
# --mp3 / --mp4 also write audio next to the MIDI file (same name): the MIDI
# is played through FluidSynth with a General MIDI SoundFont and encoded with
# ffmpeg; the MP4 shows a scrolling waveform. Both programs must be installed
# (macOS: brew install fluidsynth ffmpeg). The SoundFont is --soundfont FILE,
# else $ASCIIBAND_SOUNDFONT, else the first of SOUNDFONTS below that exists
# (e.g. GeneralUser GS in ~/Library/Audio/Sounds/Banks).
#
# NOTATION OUTPUT (--abc): sheet music for the band, in ABC notation, written
# next to the MIDI file (groove.txt -> groove.abc), plus groove.html: open it
# in a browser (online: it loads the abcjs renderer from cdn.jsdelivr.net) to
# see every tune drawn, then print the page or one part's Print button. The
# .abc also works in a browser ABC editor (https://editor.drawthedots.com/ or
# https://michaeleskin.com/abctools/abctools.html).
# - X:1 is the full score at concert pitch; X:2 onward are the parts: one per
#   melodic track, then one Drums part.
# - Each section is written once, labelled with its name. A Form line at the
#   top lists the PLAY items in order (x2, crash, tempo changes), and a line
#   per composite section. --play changes the form like it changes the MIDI.
# - In a part, sections that are the same for that player are written once
#   with a shared label (BAR1A / BAR1B); sections it sits out read "tacet".
# - Chord tracks (CHORD, STANDARD, TRIAD) are chord symbols over rhythm
#   slashes (Epow -> E5). NOTE tracks are real notes. Bass and guitar are
#   written an octave above how they sound (as bass and guitar parts are).
#   Piano/organ notes are at pitch, clef by range.
# - Horns: a NOTE track whose PROGRAM is a horn gets a transposed part (B-flat
#   trumpet/clarinet/soprano and tenor sax, E-flat alto and baritone sax, F
#   horn; trombone and tuba in bass clef). See HORNS below.
# - Marks: ! accent, ' staccato, > < strum (down-bow / up-bow signs), x
#   (muted hit) with an x head, drum ghost notes in parentheses, flams and drags
#   as grace notes, o as an open hi-hat sign. SWING is the word "Swing"; the
#   rhythm stays straight. In-section REPEAT is repeat bars.
# - GRID must be 1/2^n or a triplet grid (1/6, 1/12, 1/24, written as
#   triplets); any other grid makes --abc an error (the MIDI is still made).
# ============================================================================

import argparse, os, re, shutil, struct, subprocess, tempfile
from fractions import Fraction
from pathlib import Path

PPQ = 480
DRUMS = {'KICK':36,'SNARE':38,'HH':42,'RIDE':51,'CRASH':49,'HITOM':48,'MIDTOM':45,'FLRTOM':41}
PROGRAMS = {'BASS': 33, 'GUITAR': 27, 'PIANO': 0, 'ORGAN': 16}
CHANNELS = {'BASS': 0, 'GUITAR': 1, 'PIANO': 2, 'ORGAN': 3}
VELOCITIES = {'BASS': 96, 'GUITAR': 70, 'PIANO': 75, 'ORGAN': 75, 'KICK': 110, 'SNARE': 92, 'HH': 65, 'RIDE': 85, 'CRASH': 85, 'HITOM': 85, 'MIDTOM': 85, 'FLRTOM': 85}
# Channels for numbered tracks (GUITAR2, PIANO3, ...), taken in the order the
# tracks first play. Channel 9 (MIDI 10) is drums.
SPARE_CHANNELS = (4,5,6,7,8,10,11,12,13,14,15)
VOICINGS = {'BASS':('NOTE','CHORD'),'GUITAR':('STANDARD','TRIAD','NOTE'),
            'PIANO':('CHORD','NOTE'),'ORGAN':('CHORD','NOTE')}
PITCH = dict(zip('C D E F G A B'.split(), [0,2,4,5,7,9,11]))
CHORDS = {'':(0,4,7),'m':(0,3,7),'7':(0,4,7,10),'m7':(0,3,7,10),'maj7':(0,4,7,11),'sus2':(0,2,7),'sus4':(0,5,7),'dim':(0,3,6),'aug':(0,4,8),'pow':(0,7)}

# Standard tuning, low to high. -1 denotes a muted string.
SHAPES = {
    ('E',''):(0,2,2,1,0,0), ('E','m'):(0,2,2,0,0,0),
    ('A',''):(-1,0,2,2,2,0), ('A','m'):(-1,0,2,2,1,0),
    ('C',''):(-1,3,2,0,1,0), ('D',''):(-1,-1,0,2,3,2),
    ('D','m'):(-1,-1,0,2,3,1), ('G',''):(3,2,0,0,0,3),
    ('B',''):(-1,2,4,4,4,2),
}
TUNING = (40,45,50,55,59,64)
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
            raise ValueError(f'No STANDARD guitar voicing for {suffix}; use TRIAD')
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
    m=re.fullmatch(r'(PROGRAM|VELOCITY|STRUM|VOICING|MUTE)\.(\w+)\s*:\s*(\S+)',line,re.I)
    if m:
        kind,name=m[1].upper(),m[2].upper(); b=melodic(name)
        ok=(name in DRUMS or b if kind=='VELOCITY' else b=='GUITAR' if kind=='STRUM'
            else b in ('BASS','GUITAR') if kind=='MUTE' else b)
        if not ok: raise ValueError(f'{kind}.{name}: unsupported track')
        return kind,name,m[3]
    if re.match(r'(PROGRAM|VELOCITY|STRUM|VOICING|MUTE)\b',line,re.I): raise ValueError(f'Invalid directive: {line}')
    return None

def apply(s,d):
    """Apply one directive to settings s. A leading + or - makes it relative."""
    key,name,raw=d; rel=raw[0] in '+-'; label=f'{key}.{name}' if name else key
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
    The third field is the crash-on-1 decoration."""
    items=[]
    for part in text.split(','):
        m=re.fullmatch(r'\s*(!?)\s*(\w+)\s*(?:\*\s*(\d+))?\s*',part)
        if not m or (m[3] and int(m[3])<1): raise ValueError(f'Invalid section list: {text.strip()} (expected e.g. !VERSE * 2, CHORUS)')
        items.append((m[2].upper(),int(m[3] or 1),bool(m[1])))
    return items

def parse(source):
    """Split a score into section definitions, the top-level script, and
    any track rows found outside a section."""
    sections={}; script=[]; loose={}; current=None
    for number,line in enumerate(source.splitlines(),1):
        line=line.strip()
        if not line or line.startswith('#'): continue
        try: current=parse_line(line,sections,script,loose,current)
        except ValueError as e: raise ValueError(f'Line {number}: {e}') from None
    if current: raise ValueError(f'Section {current["name"]}: missing END SECTION')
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
    shape=[len(bar) for bar in next(iter(base['rows'].values()))]
    for track,bars in sec['rows'].items():
        if [len(bar) for bar in bars]!=shape:
            raise ValueError(f'Section {name}: {track} must match {parent} ({plural(len(shape),"bar")} of {shape[0]} tokens)')
    sec['directives']=base['directives']+sec['directives']
    sec['rows']={**base['rows'],**sec['rows']}; sec['extends']=None

def parse_line(line,sections,script,loose,current):
    """Parse one non-blank, non-comment line; return the open section."""
    if re.fullmatch(r'END\s+SECTION',line,re.I):
        if current is None: raise ValueError('END SECTION without SECTION')
        if not current['rows'] and not current['extends']: raise ValueError(f'Section {current["name"]} has no tracks')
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
    if name in rows: raise ValueError(f'Duplicate track {name}' + (f' in section {current["name"]}' if current else ''))
    if not bars[-1].strip(): bars.pop()
    rows[name]=[b.split() for b in bars]
    return current

def expand(sections,items,stack=()):
    """Flatten a section list into (block section, crash) pairs, in play
    order. A ! item crashes on the first beat of each of its repetitions."""
    out=[]
    for name,n,crash in items:
        if name not in sections: raise ValueError(f'Unknown section {name}')
        if name in stack: raise ValueError(f'Section {name} contains itself')
        sec=sections[name]
        part=expand(sections,sec['items'],stack+(name,)) if 'items' in sec else [(sec,False)]
        if crash: part=[(part[0][0],True)]+part[1:]
        out+=part*n
    return out

def split_token(token):
    """Split a melodic token into its body and trailing marks: E>!' -> ('E', ">!'")."""
    return re.fullmatch(r"(.*?)([!<>']*)",token).groups()

def parse_note(body):
    """(letter, accidental, octave or None, chord suffix) for a note body, or None."""
    m=re.fullmatch(r'([A-G])([#b]?)(-?\d+)?(.*)',body)
    if not m: return None
    letter,acc,octv,suffix=m.groups()
    return letter,acc,None if octv is None else int(octv),suffix

def play_list(source,play=None):
    """Parse a score and list what plays: (sections, instances, plays).
    instances are (block section, settings, crash) in play order; plays are
    (items, settings) for each PLAY line (or the --play list), [] for a
    plain file."""
    sections,script,loose=parse(source); plays=[]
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
                instances+=[(sec,copy_settings(g),crash) for sec,crash in expand(sections,x)]
                plays.append((x,copy_settings(g)))
        if play:
            items=parse_items(play); plays=[(items,copy_settings(before or g))]
            instances=[(sec,copy_settings(before or g),crash) for sec,crash in expand(sections,items)]
        if not instances: raise ValueError('Nothing to play: add a PLAY line (or use --play)')
    return sections,instances,plays

def render(source,play=None):
    sections,instances,_=play_list(source,play)

    conductor=[]; tracks={}; offset=0; last_tempo=last_sig=None
    for sec,s,crash in instances:
        where=f'Section {sec["name"]}: ' if sec['name'] else ''
        for d in sec['directives']:
            try: apply(s,d)
            except ValueError as e: raise ValueError(where+str(e)) from None
        (num,den),grid,repeat=s['TIME'],s['GRID'],s['REPEAT']
        steps=Fraction(num,den)/grid; ticks=grid*4*PPQ
        if steps.denominator!=1 or ticks.denominator!=1: raise ValueError(where+'Grid must divide bar and MIDI ticks exactly')
        steps,ticks=int(steps),int(ticks); rows=dict(sec['rows']); bars=len(next(iter(rows.values())))
        if crash and 'CRASH' not in rows: rows['CRASH']=[['.']*steps for _ in range(bars)]
        swung=round(2*ticks*s['SWING']/100)  # start of each pair's second step
        if swung!=ticks and steps%2: raise ValueError(f'{where}SWING needs an even number of grid steps per bar (this bar has {steps})')
        def at(i): return offset+(i//2)*2*ticks+(swung if i%2 else 0)
        for name,seq in rows.items():
            if len(seq)!=bars or any(len(b)!=steps for b in seq): raise ValueError(f'{where}{name}: expected {plural(bars,"bar")} of {steps} tokens each')
        end=offset+bars*steps*ticks*repeat
        tempo=round(60_000_000/s['BPM'])
        if tempo!=last_tempo: conductor.append((offset,0,meta(81,tempo.to_bytes(3,'big')))); last_tempo=tempo
        if (num,den)!=last_sig: conductor.append((offset,1,meta(88,bytes([num,den.bit_length()-1,24,8])))); last_sig=(num,den)
        for name,b in rows.items():
            drum=name in DRUMS; kind=melodic(name); velocity=setting(s,'VELOCITY',name)
            if name not in tracks:
                if drum: ch=9
                elif name in CHANNELS: ch=CHANNELS[name]
                else:
                    used={tr['channel'] for tr in tracks.values()}
                    free=[c for c in SPARE_CHANNELS if c not in used]
                    if not free: raise ValueError(f'{where}{name}: no MIDI channel left (at most {len(SPARE_CHANNELS)} numbered tracks)')
                    ch=free[0]
                tracks[name]={'events':[(0,-2,meta(3,name.encode()))],'program':None,'channel':ch}
            tr=tracks[name]; events=tr['events']; ch=tr['channel']
            if not drum:
                program,voicing=setting(s,'PROGRAM',name),setting(s,'VOICING',name)
                strum=setting(s,'STRUM',name) if kind=='GUITAR' else 0
                if program!=tr['program']: events.append((offset,-1,bytes([0xc0|ch,program]))); tr['program']=program
            octave=1 if kind=='BASS' else 4; active=[]; short=False
            last=[28] if kind=='BASS' else list(TUNING)  # what a muted hit (x) sounds
            def off(t):
                for p in active: events.append((t,0,bytes([0x80|ch,p,0])))
                active.clear()
            seq=[x for bar in b for x in bar]*repeat
            if crash and name=='CRASH' and seq[0]=='.': seq[0]='x'  # ! decoration
            if not drum and seq[0]=='-': raise ValueError(f'{where}{name}: cannot begin with - (nothing is sounding)')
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
                token,marks=split_token(token)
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
                    m=parse_note(token)
                    if not m: raise ValueError(f'{where}{name}: invalid note {token+marks}')
                    letter,acc,octv,suffix=m
                    if octv is not None: octave=octv
                    root=12*(octave+1)+PITCH[letter]+({'#':1,'b':-1,'':0}[acc])
                    if voicing=='NOTE':
                        if suffix: raise ValueError(f'{where}{name}: {token} is not a single note (VOICING.{name} is NOTE)')
                        intervals=(0,)
                    else:
                        if suffix not in CHORDS: raise ValueError(f'{where}Unknown chord {suffix}; use e.g. E5, G#m, B, F#, Epow, Emaj7')
                        intervals=CHORDS[suffix]
                    pitches=guitar_voicing(root,suffix) if voicing=='STANDARD' else [root+x for x in intervals]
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
            off(end)
        offset=end
    out=[track(conductor,offset)]+[track(tr['events'],offset) for tr in tracks.values()]
    return b'MThd'+struct.pack('>IHHH',6,1,len(out),PPQ)+b''.join(out)

# Audio (--mp3, --mp4) is optional. The MIDI is played through FluidSynth
# with a General MIDI SoundFont, then encoded with ffmpeg.
SOUNDFONTS = ('~/Library/Audio/Sounds/Banks/GeneralUser-GS.sf2',
              '/opt/homebrew/share/soundfonts/default.sf2',
              '/usr/local/share/soundfonts/default.sf2',
              '/usr/share/sounds/sf2/FluidR3_GM.sf2',
              '/usr/share/soundfonts/default.sf2')
LOUDNESS = 'loudnorm=I=-16:TP=-1.5,aresample=44100'
WAVEFORM = 'aformat=channel_layouts=mono,showwaves=s=1280x320:mode=cline:draw=full:rate=30:colors=#4fc3f7'

def find_soundfont(given=None):
    """--soundfont, else $ASCIIBAND_SOUNDFONT, else the first SOUNDFONTS file found."""
    sf=given or os.environ.get('ASCIIBAND_SOUNDFONT')
    if sf:
        sf=Path(sf).expanduser()
        if not sf.is_file(): raise ValueError(f'SoundFont not found: {sf}')
        with open(sf,'rb') as f: head=f.read(12)
        if head[:4]!=b'RIFF' or head[8:]!=b'sfbk': raise ValueError(f'Not a SoundFont (.sf2): {sf}')
        return sf
    for c in SOUNDFONTS:
        if Path(c).expanduser().is_file(): return find_soundfont(c)
    raise ValueError('No SoundFont found: pass --soundfont FILE.sf2 or set ASCIIBAND_SOUNDFONT')

def run(cmd):
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode: raise ValueError(f'{cmd[0]} failed: '+(r.stderr or r.stdout).strip()[-500:])

def encode(midi,formats,soundfont=None):
    """Write midi's audio as each of formats ('mp3', 'mp4') next to it, with
    the same name. Returns the paths written."""
    for tool in ('fluidsynth','ffmpeg'):
        if not shutil.which(tool): raise ValueError(f'--mp3/--mp4 need {tool} (e.g. brew install {tool})')
    sf=find_soundfont(soundfont); done=[]
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'audio.wav'
        run(['fluidsynth','-ni','-q','-r','44100','-F',str(wav),str(sf),str(midi)])
        if not wav.is_file() or wav.stat().st_size<=44: raise ValueError(f'fluidsynth made no audio (SoundFont {sf})')
        for fmt in formats:
            dest=midi.with_suffix('.'+fmt)
            if dest==midi: raise ValueError(f'{fmt} output would overwrite {midi}')
            if fmt=='mp3': args=['-af',LOUDNESS,'-c:a','libmp3lame','-q:a','4']
            else: args=['-filter_complex',f'[0:a]{LOUDNESS},asplit[a][w];[w]{WAVEFORM},format=yuv420p[v]',
                        '-map','[v]','-map','[a]','-c:v','libx264','-preset','slow','-crf','32','-tune','animation',
                        '-c:a','aac','-b:a','160k','-movflags','+faststart']
            run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(wav),*args,str(dest)]); done.append(dest)
    return done

# --- ABC notation (--abc) ---------------------------------------------------
LETTERS='CDEFGAB'
ACC={'#':1,'b':-1,'':0}

def abc_pitch(letter,acc,octave,bar_acc):
    """One pitch in ABC (C4 = C, C5 = c). bar_acc holds the accidentals
    already written in this bar; a sign is written only when it changes."""
    sign=''
    if bar_acc.get((letter,octave),'')!=acc:
        sign={'#':'^','b':'_','':'='}[acc]; bar_acc[(letter,octave)]=acc
    if octave>=5: return sign+letter.lower()+"'"*(octave-5)
    return sign+letter+','*(4-octave)

def transpose(letter,acc,octave,steps,semis):
    """Move a spelled note up `steps` letters and `semis` semitones,
    respelling double sharps and flats (E# + M2 = G, not F##)."""
    target=12*(octave+1)+PITCH[letter]+ACC[acc]+semis
    i=LETTERS.index(letter)+steps
    while True:
        new,octv=LETTERS[i%7],octave+i//7
        diff=target-(12*(octv+1)+PITCH[new])
        if diff>1: i+=1
        elif diff<-1: i-=1
        else: return new,{1:'#',-1:'b',0:''}[diff],octv

def split_units(n):
    """Split a length into tied pieces that are each one plain or dotted note."""
    out=[]
    while n:
        k=max(v for j in range(n.bit_length()+1) for v in (1<<j,3<<j) if v<=n)
        out.append(k); n-=k
    return out

def abc_len(n): return '' if n==1 else str(n)

def geometry(s):
    """(straight unit, triplet?) for a section's GRID: 1/2^n is written
    straight; 1/(3*2^n) as triplets of a unit half as long again."""
    g=s['GRID']; d=g.denominator
    if g.numerator==1 and d&(d-1)==0: return g,False
    if g.numerator==1 and d%3==0 and (d//3)&(d//3-1)==0: return g*3/2,True
    raise ValueError(f'GRID {g} cannot be written as notation (use 1/2^n or a triplet grid such as 1/12)')

def chord_name(letter,acc,suffix):
    """A chord symbol as musicians write it (Epow -> E5)."""
    return letter+acc+('5' if suffix=='pow' else suffix)

def melodic_events(name,tokens,s,shift):
    """Read a melodic track's tokens into [start, length, head, decorations]
    events (head None = rest), merging - into the note before it."""
    kind=melodic(name); notes=setting(s,'VOICING',name)=='NOTE'
    octave=1 if kind=='BASS' else 4
    last=('E','',1) if kind=='BASS' else ('E','',2); symbol=None; events=[]
    for i,token in enumerate(tokens):
        if token=='-' and events:
            events[-1][1]+=1; continue
        if token in '.-': events.append([i,1,None,'']); continue
        body,marks=split_token(token); deco=''
        if body=='x':
            if kind not in ('BASS','GUITAR'): raise ValueError(f'{name}: x (muted hit) is only for BASS and GUITAR tracks')
            pitch=last
        else:
            m=parse_note(body)
            if not m: raise ValueError(f'{name}: invalid note {token}')
            letter,acc,octv,suffix=m
            if octv is not None: octave=octv
            pitch=last=(letter,acc,octave)
            if not notes and chord_name(letter,acc,suffix)!=symbol:
                symbol=chord_name(letter,acc,suffix); deco=f'"{symbol}"'
        deco+=('.' if "'" in marks else '')+('!>!' if '!' in marks else '')+\
              ('u' if '<' in marks else 'v' if '>' in marks else '')
        if body=='x': deco+='!style=x!'
        events.append([i,1,transpose(*pitch,*shift) if notes else ('B','',4),deco])
    return events

def write_pieces(pieces,per,bar_acc):
    """ABC for one run of (head, decorations, tokens, tied) pieces, each
    token `per` units long."""
    out=[]
    for head,deco,n,tied in pieces:
        lens=split_units(n*per)
        if head is None: out.append(' '.join('z'+abc_len(k) for k in lens)); continue
        p=abc_pitch(*head,bar_acc)
        note=lambda k,first: (p if first else p.lstrip('^_='))+abc_len(k)
        out.append(deco+'-'.join(note(k,j==0) for j,k in enumerate(lens))+('-' if tied else ''))
    return out

def voice_bars(name,bars,s,unit,shift=(0,0)):
    """One ABC string per bar for a melodic track in one section."""
    straight,trip=geometry(s); per=straight/unit
    if per.denominator!=1: raise ValueError(f'{name}: GRID {s["GRID"]} is finer than the notation unit')
    per=int(per); steps=len(bars[0])
    events=melodic_events(name,[t for bar in bars for t in bar],s,shift)
    size=3 if trip else steps  # tokens per group: a triplet, or the whole bar
    out=[]
    for b in range(len(bars)):
        bar_acc={}; words=[]
        for g0 in range(b*steps,(b+1)*steps,size):
            g1=g0+size; pieces=[]
            for start,n,head,deco in events:
                lo,hi=max(start,g0),min(start+n,g1)
                if lo>=hi: continue
                piece=[head,deco if lo==start else '',hi-lo,head is not None and hi<start+n]
                if pieces and head is None and pieces[-1][0] is None: pieces[-1][2]+=hi-lo
                else: pieces.append(piece)
            if trip and len(pieces)==1:
                words+=write_pieces([pieces[0][:2]+[2]+pieces[0][3:]],per,bar_acc)
            elif trip:
                w=write_pieces(pieces,per,bar_acc)
                words.append((f'(3:2:{len(w)}' if len(w)!=3 else '(3')+''.join(w))
            else: words+=write_pieces(pieces,per,bar_acc)
        out.append(' '.join(merge_rests(words)))
    return out

def merge_rests(words):
    """Join neighbouring plain rests (z2 z2 -> z4)."""
    out=[]
    for w in words:
        if out and re.fullmatch(r'z\d*',w) and re.fullmatch(r'z\d*',out[-1]):
            n=int(out[-1][1:] or 1)+int(w[1:] or 1)
            out[-1:]=['z'+abc_len(k) for k in split_units(n)]
        else: out.append(w)
    return out

# Drum staff positions (treble-clef letters on the percussion staff), the GM
# sound, and the note head; listed low to high so chords come out in order.
PERCMAP={'KICK':('F',36,''),'FLRTOM':('A',41,''),'SNARE':('c',38,''),'MIDTOM':('d',45,''),
         'HITOM':('e',48,''),'RIDE':('f',51,'x'),'HH':('g',42,'x'),'HHO':('^g',46,'x'),'CRASH':('a',49,'x')}
PERCMAP_LINES='\n'.join(f'%%percmap {n} {m}'+(f' {h}' if h else '') for n,m,h in PERCMAP.values())

def drum_bars(rows,s,unit):
    """One ABC string per bar for all drum tracks of a section, merged into
    one percussion voice. A hit lasts until the next hit or the end of its
    beat; beats are separated by spaces."""
    straight,trip=geometry(s); per=straight/unit
    if per.denominator!=1: raise ValueError(f'GRID {s["GRID"]} is finer than the notation unit')
    per=int(per); n,d=s['TIME']
    beat=Fraction(3,8) if d==8 and n%3==0 and n>3 else Fraction(1,4)
    tpb=beat/s['GRID']; tpb=3 if trip else int(tpb) if tpb.denominator==1 else 1
    order=list(PERCMAP)
    bars=len(next(iter(rows.values()))); steps=len(next(iter(rows.values()))[0]); out=[]
    for b in range(bars):
        hits=[sorted(((name,row[b][i]) for name,row in rows.items() if row[b][i]!='.'),
                     key=lambda h: order.index('HHO' if h[1]=='o' else h[0])) for i in range(steps)]
        words=[]
        for g0 in range(0,steps,tpb):
            g1=min(g0+tpb,steps); pieces=[]
            for i in range(g0,g1):
                if not hits[i]:
                    if pieces: pieces[-1][1]+=1  # the last hit (or rest) carries on
                    else: pieces.append(['z',1])
                    continue
                tokens=[t for _,t in hits[i]]
                notes=[PERCMAP['HHO' if t=='o' else name][0] for name,t in hits[i]]
                head=notes[0] if len(notes)==1 else '['+''.join(notes)+']'
                grace=next((PERCMAP[name][0]*(1 if t in 'fF' else 2) for name,t in hits[i] if t in 'fFdD'),'')
                deco=('{'+grace+'}' if grace else '')+('"<(" ">)"' if all(t=='g' for t in tokens) else '')+\
                     ('!>!' if any(t in 'XFD' for t in tokens) else '')+('!open!' if 'o' in tokens else '')
                pieces.append([deco+head,1])
            if trip and len(pieces)==1: pieces[0][1]=2
            text=[]
            for head,k in pieces:
                lens=split_units(k*per)
                text.append(head+abc_len(lens[0])+''.join('z'+abc_len(x) for x in lens[1:]))
            if trip and len(pieces)>1: words.append((f'(3:2:{len(pieces)}' if len(pieces)!=3 else '(3')+''.join(text))
            else: words.append(''.join(text))
        out.append(' '.join(merge_rests(words)))
    return out

def notation_sections(sections,instances):
    """Each block section once, in order of first play, with the settings of
    its first play: [{'name','rows','s','bars','repeat'}]."""
    out={}
    for sec,s,crash in instances:
        if id(sec) in out: continue
        s=copy_settings(s); where=f'Section {sec["name"]}: ' if sec['name'] else ''
        try:
            for d in sec['directives']: apply(s,d)
            geometry(s)
        except ValueError as e: raise ValueError(where+str(e)) from None
        out[id(sec)]={'name':sec['name'],'rows':sec['rows'],'s':s,'repeat':s['REPEAT'],
                      'bars':len(next(iter(sec['rows'].values())))}
    return list(out.values())

def resting(row): return row is None or all(t in '.-' for bar in row for t in bar)

def section_labels(nsecs,tracks):
    """Label each section for a part that plays `tracks` (None = the full
    score). Sections that look the same to the part share one label,
    'A / B'; a section where the part only rests gets None (tacet)."""
    if tracks is None: return {n['name']:n['name'] for n in nsecs}
    groups={}
    for n in nsecs:
        rows=tuple(None if resting(n['rows'].get(t)) else tuple(map(tuple,n['rows'][t])) for t in tracks)
        if all(r is None for r in rows): groups[n['name']]=None; continue
        s=n['s']
        key=(rows,s['TIME'],s['GRID'],s['BPM'],s['SWING'],s['REPEAT'],
             tuple(setting(s,'VOICING',t) for t in tracks if melodic(t)))
        groups[n['name']]=key
    names={}
    for name,key in groups.items(): names.setdefault(key,[]).append(name)
    return {name:None if key is None else ' / '.join(names[key]) for name,key in groups.items()}

def form_lines(sections,plays,labels,bars):
    """The form: the PLAY items in order, then one line per composite
    section used. Runs of one label collapse (A ×4); sections the part sits
    out read 'tacet N bars'."""
    if not plays: return []
    def length(name):
        sec=sections[name]
        return bars[name] if 'rows' in sec else sum(length(n)*k for n,k,_ in sec['items'])
    def silent(name):
        sec=sections[name]
        return labels[name] is None if 'rows' in sec else all(silent(n) for n,_,_ in sec['items'])
    used=[]
    def entries(items,note=''):
        out=[]
        for j,(name,k,crash) in enumerate(items):
            tag=note if j==0 else ''
            if silent(name): e=['tacet',length(name)*k,False,tag]
            else:
                if 'items' in sections[name] and name not in used: used.append(name)
                e=[labels.get(name) or name,k,crash,tag]
            prev=out[-1] if out else None
            if prev and prev[0]==e[0] and e[2]==prev[2] and not e[3] and not (e[0]=='tacet' and prev[3]): prev[1]+=e[1]
            else: out.append(e)
        return ', '.join((f'tacet {plural(k,"bar")}' if lab=='tacet' else lab+(f' ×{k}' if k>1 else ''))+
                         (' (crash)' if crash else '')+tag for lab,k,crash,tag in out)
    parts=[]; last=None
    for items,s in plays:
        note=''
        if last:
            if s['BPM']!=last['BPM']: note+=f' (♩={s["BPM"]:g})'
            if s['TIME']!=last['TIME']: note+=' ({}/{})'.format(*s['TIME'])
        parts.append(entries(items,note)); last=s
    lines=['Form: '+', '.join(parts)]
    for name in used: lines.append(f'{name} = '+entries(sections[name]['items']))
    return lines

# Horn parts are written for the player: GM program (zero-based) ->
# (instrument, key, letters up, semitones up, clef). The score stays at
# concert pitch.
HORNS={56:('Trumpet','B♭',1,2,'treble'),59:('Muted trumpet','B♭',1,2,'treble'),
       57:('Trombone','',0,0,'bass'),58:('Tuba','',0,0,'bass'),60:('French horn','F',4,7,'treble'),
       64:('Soprano sax','B♭',1,2,'treble'),65:('Alto sax','E♭',5,9,'treble'),
       66:('Tenor sax','B♭',8,14,'treble'),67:('Baritone sax','E♭',12,21,'treble'),
       71:('Clarinet','B♭',1,2,'treble')}

ABC_HEADER="""% {title}: sheet music made by asciiband.py.
% X:1 is the full score (concert pitch); X:2 onward are the parts, one per player.
%
% To print: open the .html file made with this one in a web browser, or open
% an ABC editor in a web browser, such as
%   https://editor.drawthedots.com/
%   https://michaeleskin.com/abctools/abctools.html
% paste this whole file in, pick the tune (score or part) and use the
% browser's Print (or Save as PDF). Lines starting with % are not printed.
%
% Reading the parts: each section is written once; the Form line at the top
% gives the order to play them in (x2 = twice; tacet = rest). Sections that
% are the same for one player share a label (A / B). Chord parts are chord
% symbols over rhythm slashes. Bass and guitar are written an octave above
% how they sound, as usual; horn parts are transposed for the instrument.
% Swing is marked as text, not written into the rhythm. Ghost notes are in
% parentheses; x heads are muted hits.
"""

def abc_voice(name,s,program,score):
    """(clef text, pitch shift) for a track's staff."""
    kind=melodic(name); voicing=setting(s,'VOICING',name)
    if voicing!='NOTE': return 'clef=treble style=rhythm',(0,0)
    if not score and program in HORNS:
        _,_,steps,semis,clef=HORNS[program]; return f'clef={clef}',(steps,semis)
    if kind=='BASS': return 'clef=bass',(7,12)
    if kind=='GUITAR': return 'clef=treble-8',(7,12)
    return None,(0,0)  # piano/organ: clef from range (abc())

def wrap(line,width=70):
    """Break a long form line after commas, indenting the continuations."""
    out=['']
    for word in re.split(r'(?<=,) ',line):
        if out[-1] and len(out[-1])+len(word)>width: out.append('    ')
        out[-1]+=('' if out[-1].strip()=='' else ' ')+word
    return out

def abc(source,play=None,title='Score'):
    """ABC notation for a score: the full score (X:1), then one part per
    melodic track and one drum part."""
    sections,instances,plays=play_list(source,play)
    nsecs=notation_sections(sections,instances)
    order=[]
    for sec,_,_ in instances:
        for name,row in sec['rows'].items():
            if name not in order and not resting(row): order.append(name)
    tunes=[t for t in order if t not in DRUMS]; drums=[t for t in order if t in DRUMS]
    unit=min(geometry(n['s'])[0] for n in nsecs)
    bars={n['name']:n['bars']*n['repeat'] for n in nsecs}
    first={}  # each track's settings where it first plays
    for n in nsecs:
        for t in n['rows']:
            if t not in first and not resting(n['rows'][t]): first[t]=n['s']
    def clef_for(name,score):
        s=first[name]; text,shift=abc_voice(name,s,setting(s,'PROGRAM',name),score)
        if text: return text,shift
        pitches=[12*(o+1)+PITCH[l]+ACC[a] for n in nsecs if not resting(n['rows'].get(name))
                 for _,_,(l,a,o),_ in [e for e in melodic_events(name,[x for b in n['rows'][name] for x in b],n['s'],(0,0)) if e[2]]]
        pitches.sort()
        return ('clef=bass' if pitches and pitches[len(pitches)//2]<60 else 'clef=treble'),(0,0)
    def bar_units(s): return int(Fraction(*s['TIME'])/unit)
    def style(n,name,score):
        """(slashes?, pitch shift) for a track's staff in section n: the
        section's own voicing decides, so a track may switch."""
        if name=='DRUMS': return False,(0,0),None
        text,shift=abc_voice(name,n['s'],setting(first[name],'PROGRAM',name),score)
        return bool(text and 'rhythm' in text),shift,text
    def music(n,name,score):
        """Bar strings for one staff (a track, or 'DRUMS') in section n, all
        REPEAT passes written out (the octave can carry into the next pass)."""
        s=n['s']; r=n['repeat']
        if name=='DRUMS':
            rows={t:n['rows'][t]*r for t in drums if t in n['rows'] and not resting(n['rows'][t])}
            if rows: return drum_bars(rows,s,unit)
        elif not resting(n['rows'].get(name)):
            try: return voice_bars(name,n['rows'][name]*r,s,unit,style(n,name,score)[1])
            except ValueError as e: raise ValueError(f'Section {n["name"]}: {e}' if n['name'] else str(e)) from None
        return ['z'+abc_len(bar_units(s))]*(n['bars']*r)
    def body(staves,sec_list,score):
        """staves: voice ids; sec_list: [(label, section)]."""
        lines=[]; prev=None; slashes={v:style(sec_list[0][1],v,score)[0] for v in staves}
        for k,(label,n) in enumerate(sec_list):
            s=n['s']; parts={v:music(n,v,score) for v in staves}; nb=n['bars']
            # Repeat bars only when every pass looks the same; else write it out.
            repeat=n['repeat'] if all(p[i*nb:(i+1)*nb]==p[:nb] for p in parts.values() for i in range(n['repeat'])) else 1
            if repeat>1: parts={v:p[:nb] for v,p in parts.items()}
            else: nb*=n['repeat']
            last=k==len(sec_list)-1
            for c in range(0,nb,4):
                for j,v in enumerate(staves):
                    bs=parts[v][c:c+4]; head=''; change=''
                    if c==0:
                        sl,_,text=style(n,v,score)
                        if sl!=slashes[v]:  # voicing changed: switch slashes/notes, and the clef with it
                            change=' '+text if sl else (f' {text}' if text else '')+' style=normal'; slashes[v]=sl
                        if j==0 and label: head+=f'[P:{label}]'
                        if prev and s['TIME']!=prev['TIME']: head+='[M:{}/{}]'.format(*s['TIME'])
                        if j==0 and prev and round(s['BPM'])!=round(prev['BPM']): head+=f'[Q:1/4={round(s["BPM"])}]'
                        if repeat>1: head+='|:'
                        note=''
                        if j==0 and s['SWING']>50 and (not prev or prev['SWING']!=s['SWING']): note+='"^Swing"'
                        if j==0 and prev and prev['SWING']>50 and s['SWING']<=50: note+='"^Straight"'
                        if j==0 and repeat>2: note+=f'"^×{repeat}"'
                        bs=[note+bs[0]]+bs[1:]
                    end=c+4>=nb
                    tail=(':|' if repeat>1 else '|]' if last else '|') if end else '|'
                    lines.append(f'[V:{v}{change}] '+head+' | '.join(bs)+' '+tail)
            prev=s
        return lines
    def header(T,form,s0,voices):
        out=[f'T:{title} — {T}']+[f'%%text {l}' for line in form for l in wrap(line)]
        out+=['M:{}/{}'.format(*s0['TIME']),f'L:{unit}',f'Q:1/4={round(s0["BPM"])}']
        if len(voices)>1: out.append('%%score '+' '.join(v for v,_ in voices))
        for v,clef in voices:
            out.append(f'V:{v} {clef} name="{staff_name(v)}"')
            if v=='DRUMS': out.append(PERCMAP_LINES)
        return out+['K:C']
    def staff_name(t):
        if t=='DRUMS': return 'Drums'
        s=first[t]; pr=setting(s,'PROGRAM',t)
        return HORNS[pr][0] if setting(s,'VOICING',t)=='NOTE' and pr in HORNS else t.title()
    def part_name(t):
        s=first[t]; pr=setting(s,'PROGRAM',t)
        if setting(s,'VOICING',t)=='NOTE' and pr in HORNS:
            inst,key=HORNS[pr][:2]; return f'{inst} in {key} ({t})' if key else f'{inst} ({t})'
        return t
    out=[ABC_HEADER.format(title=title)]
    # Full score
    staves=[(t,clef_for(t,True)) for t in tunes]+([('DRUMS',('clef=perc',(0,0)))] if drums else [])
    labels=section_labels(nsecs,None)
    out+=['X:1']+header('Score',form_lines(sections,plays,labels,bars),nsecs[0]['s'],[(v,c) for v,(c,_) in staves])
    out+=body([v for v,_ in staves],[(labels[n['name']],n) for n in nsecs],True)
    # Parts
    for x,t in enumerate(tunes+(['DRUMS'] if drums else []),2):
        tr=drums if t=='DRUMS' else [t]
        labels=section_labels(nsecs,tr); seen=set(); secs=[]
        for n in nsecs:
            lab=labels[n['name']]
            if lab is not None and lab not in seen: seen.add(lab); secs.append((lab,n))
        clef,shift=('clef=perc',(0,0)) if t=='DRUMS' else clef_for(t,False)
        out+=['',f'X:{x}']+header('Drums' if t=='DRUMS' else part_name(t),form_lines(sections,plays,labels,bars),
                                  secs[0][1]['s'],[(t,clef)])
        out+=body([t],secs,False)
    return '\n'.join(out)+'\n'

ABCJS='https://cdn.jsdelivr.net/npm/abcjs@6.7.3/dist/abcjs-basic-min.js'
ABCJS_SRI='sha384-7FwdlK0Td0gOOtFTcUymgFHmpCKEObB1/99Ddjh7jBsLNTJJWVUqZ90IDtMBQtdm'
HTML_PAGE="""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 0 auto; max-width: 800px; padding: 1rem; color: #111; }}
nav a {{ margin-right: 1.2em; }}
.tune {{ margin: 2rem 0; }}
.bar {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid #ccc; }}
@media print {{
  nav, .bar, h1 {{ display: none; }}
  .tune {{ margin: 0; break-before: page; }}
  .tune:first-of-type {{ break-before: auto; }}
  body.one .tune:not(.only) {{ display: none; }}
  body.one .tune.only {{ break-before: auto; }}
}}
</style></head><body>
<h1>{title}</h1>
<p>Sheet music made by asciiband.py: the full score, then one part per player.
Print the whole page, or use a part's Print button for that part only.</p>
<nav>{links}</nav>
{boxes}
<script src="{src}" integrity="{sri}" crossorigin="anonymous"></script>
<script>
const ABC = {abc};
if (window.ABCJS) {{
  const ids = [...document.querySelectorAll('.music')].map(e => e.id);
  ABCJS.renderAbc(ids, ABC, {{ add_classes: true }});
}} else {{
  document.querySelector('nav').insertAdjacentHTML('afterend',
    '<p><b>Could not load the music renderer (abcjs) from cdn.jsdelivr.net.</b> ' +
    'Open this page while online, or paste the .abc file into an ABC editor.</p>');
}}
function printOne(n) {{
  const t = document.getElementById('tune' + n);
  document.body.classList.add('one'); t.classList.add('only');
  addEventListener('afterprint', () => {{ document.body.classList.remove('one'); t.classList.remove('only'); }}, {{ once: true }});
  print();
}}
</script>
</body></html>
"""

def abc_html(text,title):
    """A web page that draws the ABC tunes in `text` with abcjs (from a CDN):
    a link per tune, and a Print button per tune for handing out parts."""
    from html import escape
    from json import dumps
    names=[re.search(r'^T:(.*)$',t,re.M).group(1) for t in re.split(r'^X:',text,flags=re.M)[1:]]
    links=' '.join(f'<a href="#tune{i}">{escape(n)}</a>' for i,n in enumerate(names,1))
    boxes='\n'.join(f'<section class="tune" id="tune{i}"><div class="bar"><a href="#">{escape(n)}</a>'
                    f'<button onclick="printOne({i})">Print</button></div><div class="music" id="music{i}"></div></section>'
                    for i,n in enumerate(names,1))
    return HTML_PAGE.format(title=escape(title),links=links,boxes=boxes,src=ABCJS,sri=ABCJS_SRI,
                            abc=dumps(text).replace('</','<\\/'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('score',type=Path); p.add_argument('-o','--output',type=Path,help="default: the score's path with a .mid extension")
    p.add_argument('--play',metavar='SECTIONS',help='sections to play instead of the PLAY lines, e.g. "VERSE * 2, CHORUS"')
    p.add_argument('--mp3',action='store_true',help='also write an MP3 next to the MIDI file (needs fluidsynth and ffmpeg)')
    p.add_argument('--mp4',action='store_true',help='also write an MP4 with a waveform video (needs fluidsynth and ffmpeg)')
    p.add_argument('--abc',action='store_true',help='also write ABC sheet music (full score and parts) and a web page that shows it, next to the MIDI file')
    p.add_argument('--soundfont',metavar='FILE',help='General MIDI .sf2 for --mp3/--mp4 (default: $ASCIIBAND_SOUNDFONT, then common locations)')
    a=p.parse_args()
    if a.output is None and a.score.suffix.lower()=='.mid': p.error('output would overwrite the input score; use -o')
    out=a.output or a.score.with_suffix('.mid')
    if (a.mp3 or a.mp4) and out.suffix.lower() in ('.mp3','.mp4'): p.error('-o names the MIDI file; --mp3/--mp4 write audio next to it')
    if a.abc and out.suffix.lower()=='.abc': p.error('-o names the MIDI file; --abc writes the .abc next to it')
    try:
        source=a.score.read_text(); out.write_bytes(render(source,a.play)); print(out)
        if a.abc:
            title=a.score.stem.replace('_',' ').title(); text=abc(source,a.play,title)
            for f,t in ((out.with_suffix('.abc'),text),(out.with_suffix('.html'),abc_html(text,title))): f.write_text(t); print(f)
        for f in encode(out,[f for f in ('mp3','mp4') if getattr(a,f)],a.soundfont) if a.mp3 or a.mp4 else (): print(f)
    except (ValueError,OverflowError) as e: p.error(str(e))
