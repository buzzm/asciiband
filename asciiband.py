#!/usr/bin/env python3
"""ASCII groove to General MIDI, using only Python's standard library."""

# ============================================================================
# ASCII GROOVE LANGUAGE -- QUICK REFERENCE
# ============================================================================
# Usage: python3 groove.py groove.txt [-o output.mid]
#        python3 groove.py groove.txt && midplay output.mid
# Blank lines and lines beginning with # are ignored (including entire tracks).
#
# SCORE SETTINGS (optional; defaults shown)
#   BPM: 110                  Quarter-note beats per minute
#   TIME: 4/4                 Time signature
#   GRID: 1/8                 Duration of each token (e.g. 1/16)
#   REPEAT: 1                 Number of passes through the entire score
# Each track must have the same number of bars and tokens per bar.
# Use | to separate bars; whitespace separates tokens. A beat ruler is optional.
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
# PERCUSSION -- MIDI channel 10 (wire channel 9) for ALL drum tracks
# Track     MIDI note (not program)       Default velocity
# KICK      36 Bass Drum 1                110
# SNARE     38 Acoustic Snare              92
# HH        42 Closed / 46 Open Hi-Hat     65
# RIDE      51 Ride Cymbal 1               85
# CRASH     49 Crash Cymbal 1              85
# TOM       45 Low Tom                     85
# Drum velocities are configurable via VELOCITY.<TRACK>.
# Drum note assignments are fixed in DRUMS below; NOTE.* is not implemented.
# Drum tokens: x = hit, X = accented hit (+20), o = open HH, . = rest.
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
# GUITAR SETTINGS (defaults shown)
#   STRUM.GUITAR: 6           Milliseconds between strings (0..100).
#                             0 = simultaneous; 3-6 = tight; 12 = relaxed.
#                             Delay is capped to fit within one grid step.
#   VOICING.GUITAR: STANDARD  Playable standard-tuning guitar shapes.
#                             Ignores absolute root octave in this mode.
#   VOICING.GUITAR: TRIAD     Octave-based chord intervals instead.
#   E> = downstroke (default), E< = upstroke, E>! = accented downstroke.
#   Each successive string loses 2 velocity units (minimum 1).
#   STANDARD supports major, minor, 7, m7, maj7, sus2, sus4, pow;
#   use TRIAD for dim and aug. STRUM still applies in TRIAD mode.
#
# MELODIC NOTATION
#   E1 = E in octave 1; G# or Bb = note in current octave.
#   Octave persists independently per track, across bars and repeats.
#   Initial octave: BASS = 1; GUITAR, PIANO, ORGAN = 4. Middle C = C4.
#   BASS plays single notes; GUITAR, PIANO and ORGAN play chords.
#   Bare E = E major chord on chord tracks; G#m = G# minor.
#   Suffixes: m, 7, m7, maj7, sus2, sus4, dim, aug, pow (power chord).
#   E5 means octave 5, NOT a power chord; use Epow for a power chord.
#   . = stop/rest; - = sustain previous note/chord (including across bars).
#   ! = accent (+15 velocity); all accents capped at 127.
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
# Default filename: output.mid. Actual sounds depend on the MIDI synthesizer.
# Velocity affects attack/timbre as well as loudness; no VOLUME.* directive.
# ============================================================================

import argparse, re, struct
from fractions import Fraction
from pathlib import Path

PPQ = 480
DRUMS = {'KICK':36,'SNARE':38,'HH':42,'RIDE':51,'CRASH':49,'TOM':45}
PROGRAMS = {'BASS': 33, 'GUITAR': 27, 'PIANO': 0, 'ORGAN': 16}
CHANNELS = {'BASS': 0, 'GUITAR': 1, 'PIANO': 2, 'ORGAN': 3}
VELOCITIES = {'BASS': 96, 'GUITAR': 70, 'PIANO': 75, 'ORGAN': 75, 'KICK': 110, 'SNARE': 92, 'HH': 65, 'RIDE': 85, 'CRASH': 85, 'TOM': 85}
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

def render(source):
    cfg={'BPM':'110','TIME':'4/4','GRID':'1/8','REPEAT':'1'}; rows={}
    programs = PROGRAMS.copy(); velocities = VELOCITIES.copy()
    strum=6.0; voicing="STANDARD"
    for line in source.splitlines():
        line=line.strip()
        if not line or line.startswith('#'): continue
        m=re.fullmatch(r'(BPM|TIME|GRID|REPEAT)\s*:\s*(\S+)',line,re.I)
        if m: cfg[m[1].upper()]=m[2]; continue
        m=re.fullmatch(r'(STRUM|VOICING)\.GUITAR\s*:\s*(\S+)',line,re.I)
        if m:
            if m[1].upper()=='STRUM':
                strum=float(m[2])
                if not 0<=strum<=100: raise ValueError('STRUM.GUITAR must be 0..100 ms')
            else:
                voicing=m[2].upper()
                if voicing not in ('STANDARD','TRIAD'): raise ValueError('VOICING.GUITAR must be STANDARD or TRIAD')
            continue
        m=re.fullmatch(r'(PROGRAM|VELOCITY)\.([A-Z]+)\s*:\s*(\S+)',line,re.I)
        if m:
            kind,name,value=m.groups(); kind=kind.upper(); name=name.upper()
            target=programs if kind=='PROGRAM' else velocities
            if name not in target: raise ValueError(f'{kind}.{name}: unsupported track')
            try: value=int(value)
            except ValueError: raise ValueError(f'{kind}.{name}: expected integer') from None
            low=0 if kind=='PROGRAM' else 1
            if not low<=value<=127: raise ValueError(f'{kind}.{name}: expected {low}..127')
            target[name]=value; continue
        if re.match(r'(PROGRAM|VELOCITY)\b',line,re.I): raise ValueError(f'Invalid directive: {line}')
        if '|' not in line: continue
        name,*bars=line.split('|'); name=name.strip().upper()
        if not name: continue
        if name not in DRUMS and name not in PROGRAMS: raise ValueError(f'Unknown track {name}')
        if name in rows: raise ValueError(f'Duplicate track {name}')
        if not bars[-1].strip(): bars.pop()
        rows[name]=[b.split() for b in bars]
    num,den=map(int,cfg['TIME'].split('/')); grid=Fraction(cfg['GRID']); bpm=float(cfg['BPM']); repeat=int(cfg['REPEAT'])
    if not rows or bpm<=0 or repeat<1 or num<1 or not 0<den<=128 or den&(den-1) or grid<=0: raise ValueError('Invalid settings or empty score')
    steps=Fraction(num,den)/grid; ticks=grid*4*PPQ
    if steps.denominator!=1 or ticks.denominator!=1: raise ValueError('Grid must divide bar and MIDI ticks exactly')
    steps,ticks=int(steps),int(ticks); bars=len(next(iter(rows.values())))
    for name,seq in rows.items():
        if len(seq)!=bars or any(len(b)!=steps for b in seq): raise ValueError(f'{name}: expected {bars} bars of {steps} tokens each')
    end=bars*steps*ticks*repeat
    tempo=round(60_000_000/bpm)
    conductor=[(0,0,meta(81,tempo.to_bytes(3,'big'))),(0,1,meta(88,bytes([num,den.bit_length()-1,24,8])))]
    tracks=[track(conductor,end)]
    for name,b in rows.items():
        events=[(0,-2,meta(3,name.encode()))]; drum=name in DRUMS
        ch=9 if drum else CHANNELS[name]
        if not drum: events.append((0,-1,bytes([0xc0|ch,programs[name]])))
        octave=1 if name=='BASS' else 4; active=[]
        def off(t):
            for p in active: events.append((t,0,bytes([0x80|ch,p,0])))
            active.clear()
        seq=[x for bar in b for x in bar]*repeat
        for i,token in enumerate(seq):
            t=i*ticks
            if drum:
                if token=='.': continue
                if token not in ('x','X','o') or (token=='o' and name!='HH'): raise ValueError(f'{name}: invalid hit {token}')
                p=46 if token=='o' else DRUMS[name]; v=velocities[name]
                if token=='X': v=min(127,v+20)
                events.extend([(t,1,bytes([0x99,p,v])),(min(end,t+ticks//2),0,bytes([0x89,p,0]))]); continue
            if token=='-': continue
            off(t)
            if token=='.': continue
            accent='!' in token[-2:]; up=False
            if name=='GUITAR':
                up='<' in token[-2:]; token=token.rstrip('!<>')
            else: token=token.rstrip('!')
            m=re.fullmatch(r'([A-G])([#b]?)(-?\d+)?(.*)',token)
            if not m: raise ValueError(f'{name}: invalid note {token}')
            letter,acc,octv,suffix=m.groups()
            if octv is not None: octave=int(octv)
            root=12*(octave+1)+PITCH[letter]+({'#':1,'b':-1,'':0}[acc])
            if name=='BASS':
                if suffix: raise ValueError(f'Invalid bass note {token}')
                intervals=(0,)
            else:
                if suffix not in CHORDS: raise ValueError(f'Unknown chord {suffix}; use e.g. E5, G#m, B, F#, Epow, Emaj7')
                intervals=CHORDS[suffix]
            pitches=guitar_voicing(root,suffix) if name=='GUITAR' and voicing=='STANDARD' else [root+x for x in intervals]
            if up: pitches.reverse()
            delay=round(strum*1000*PPQ/tempo) if name=='GUITAR' else 0
            delay=min(delay,(ticks-1)//max(1,len(pitches)-1))
            for j,p in enumerate(pitches):
                if not 0<=p<=127: raise ValueError(f'Pitch out of range: {token}')
                active.append(p); v=min(127,velocities[name]+(15 if accent else 0))
                if name=='GUITAR': v=max(1,v-2*j)
                events.append((t+j*delay,1,bytes([0x90|ch,p,v])))
        off(end); tracks.append(track(events,end))
    return b'MThd'+struct.pack('>IHHH',6,1,len(tracks),PPQ)+b''.join(tracks)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('score',type=Path); p.add_argument('-o','--output',type=Path,default=Path('output.mid')); a=p.parse_args()
    try: a.output.write_bytes(render(a.score.read_text())); print(a.output)
    except (ValueError,OverflowError) as e: p.error(str(e))
