#!/usr/bin/env python3
"""Standard MIDI File to an asciiband score, using only Python's standard library."""

# ============================================================================
# MIDI2ASCII -- QUICK REFERENCE
# ============================================================================
# Usage: python3 midi2ascii.py song.mid [-o song.txt] [--bars 4] [--grid 1/16]
#        python3 midi2ascii.py song.mid -o song.txt && python3 asciiband.py song.txt
# With no -o the score goes to stdout.
#
# This is a transcription, not a round trip: the score sounds like the song,
# but the MIDI asciiband renders from it is not the original file.
#
# EMBEDDED SCORES: a file made with asciiband.py --embed holds its score.
# midi2ascii renders it and, if its notes match the file's, writes it out
# exactly (saying so on stderr, with the --play it was rendered with, if
# any). If they differ (the file was edited) or it cannot be read, it says
# why and transcribes. --transcribe always transcribes.
#
# WHAT IT DOES
# - Bars follow the file's time signatures (4/4 until the first one; a
#   change inside a bar moves to the next bar line, counted). Bars before the
#   first note (or marker) are dropped.
# - Tempo: each bar's tempo is its real length in time, so changes inside a
#   bar are averaged into it. Then tempo wobble is smoothed: bars share their
#   average tempo while that moves no bar line more than 10 ms (DRIFT). A
#   sequencer alternating 181 and 182 BPM becomes 181.52; a real change, even
#   120 to 122, stays. Smoothed bars are counted in the header.
# - Strokes: notes on one track that start within 40 ms of each other (a
#   strum; on drums, one drum's flam or drag) are moved to the start of their
#   loudest note, which is taken to be on the beat. On GUITAR chord tracks the
#   median gap between strings becomes <TRACK>.STRUM, and a stroke struck
#   high string first is marked < (upstroke).
# - GRID: for each run of bars with one meter and tempo, the coarsest of
#   1/4, 1/8, 1/12, 1/16, 1/24, 1/32, 1/48 that divides the bar and puts at
#   least 95% of stroke starts within a tenth of a step of a grid line (or
#   --grid). A straight 1/8 or 1/16 that fails is tried swung: SWING is the
#   median position of the off-beat notes (51..75). If none fits (a played,
#   unquantized part), the coarsest grid that keeps 95% of starts within
#   30 ms (PLAYED). The setting used for the most bars is the song's
#   default, and a run it fits just as well uses it.
#   Then bar by bar: if the starts a bar's grid misses sit exactly (within
#   2% of a step) on a finer straight grid (all of them, or at least 2 and
#   half), the bar takes the grid that holds both (a triplet fill). Starts
#   only near a grid line (a played note pushing the beat) are snapped and
#   counted. Note starts and ends snap to the (swung) grid.
# - Markers (meta FF 06; asciiband writes one per section) cut the song into
#   sections named after them (upper case, other characters as _), moved to
#   the nearest bar line. Sections are also cut where the meter, tempo or
#   swing changes, and into phrases of --bars bars: NAME, NAME_B, NAME_C...
#   Another version of a name is NAME_2. Bars before the first marker are
#   S1, S2...
# - Without markers: sections S1, S2, ... of up to --bars bars (default 4),
#   cut wherever the meter, tempo or swing changes (the header lists the
#   changes). Either way, sections are not cut where only a straight grid
#   changes: phrases stay whole, and a section
#   takes the coarsest grid that holds every bar's (1/16 with a triplet-16th
#   fill is 1/48), so a fill makes its whole phrase finer.
#   Within each run, each phase (a pickup of 0 to bars-1 bars) is tried, and
#   the one where the most track rows repeat an earlier section's row wins,
#   so sections line up with the song's phrases. The song's most used BPM,
#   TIME, GRID and SWING are the top-level settings; a section writes the
#   ones where it differs (an EXTENDS section: where it differs from its
#   parent, which must have its meter, grid and length).
#   Identical sections are written once and played again (S2 * 2), and a
#   CRASH hit on a section's first step is written as !NAME in the PLAY line
#   (asciiband's crash decoration), so it does not make a new section. A section
#   that shares at least half its rows with an earlier one is written as
#   SECTION Sn EXTENDS Sm with only the rows that differ, and a comment lists
#   the rows it keeps. Each SECTION is followed by the bars it covers.
# - Melodic tracks are named by GM program: 0-15 PIANO, 16-23 ORGAN, 24-31
#   GUITAR, 32-39 BASS, 40-51 STRINGS (solo strings, ensembles, harp,
#   timpani), 56 and 59 TRUMPET, 57 and 58 TROMBONE (with tuba), 60-63 BRASS
#   (French horn, brass sections), 64-67 SAX, 72-79 FLUTE. Other programs
#   (choirs, double reeds, leads, pads) become a PIANO track if they mostly
#   play one note at a time, else ORGAN. The real program is always set with
#   <TRACK>.PROGRAM. More of a kind are numbered (SAX2...). Every track but
#   BASS, GUITAR, PIANO and ORGAN needs one of asciiband's 11 spare channels;
#   notes on tracks past that are dropped and counted.
# - Voicing: a track that plays one note at a time at least 80% of the time
#   gets <TRACK>.VOICING: NOTE (the lowest note of any chord on BASS, else the
#   highest). Other tracks play chords (TRIAD on guitar, so octaves hold).
#   Each chord token names the notes sounding on that track at that step
#   (new notes plus ones still held) as the best root and CHORDS suffix, with
#   the root placed at or below the lowest note; a chord whose name starts
#   with a digit is written after dom: dom7, dom9, dom7#9 (asciiband reads B7
#   as B in octave 7). A lone note on a chord track
#   takes the #CHORDS chord (below) if the note belongs to it, else a power
#   chord.
# - Spelling: sharps or flats by the major key whose scale holds the most
#   note time (named in the header). C major spells C# Eb F# Ab Bb.
# - Durations: a note held into later steps writes -, a note shorter than
#   half a step gets ' (staccato), and silence is a rest. A note held across
#   a section boundary starts the next section with - (a tie), which
#   asciiband holds over from the section before.
# - Velocity: <TRACK>.VELOCITY is the track's median. A note 12 or more above
#   it gets ! (drums: X at 14 or more above); a drum hit at 60% of it or less
#   is a ghost note, g.
# - Drums (channel 10): 35/36 KICK, 37/38/40 SNARE, 42 HH (x), 46 HH (o),
#   49/52/55/57 CRASH, 51/53/59 RIDE, 48/50 HITOM, 45/47 MIDTOM, 41/43 FLRTOM.
#   Other drum notes (pedal hi-hat, percussion) are dropped and counted.
# - #CHORDS, a comment row in each section, is the harmony beat by beat: the
#   chord tracks plus the bass, each pitch class weighted by how much of the
#   beat it sounds, so a passing note counts for less than a held one; the
#   bass note heard longest in the beat is preferred as the root. - means the
#   same chord as the beat before (the name repeats at each bar line).
#
# WHAT IS LOST (counted in the header of the score, never silently)
# Drum notes with no asciiband track, pitch bend, controllers (mod wheel,
# volume, pan), program changes after the first, meter and tempo changes
# inside a bar (moved to the bar line), notes off the grid (snapped), extra
# notes on NOTE tracks, and the exact chord voicing (asciiband
# chords are root position, so chords that are not an exact CHORDS match are
# counted as approximated). STRUM is one value per track for the song.
# ============================================================================

import argparse, bisect, json, re, statistics, struct, sys
sys.dont_write_bytecode=True   # importing asciiband should not leave __pycache__ in the repo
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from asciiband import CHANNELS, CHORDS, EMBED, OCTAVES, SPARE_CHANNELS, VOICINGS, plural, render as render_score, written

DRUM_MAP = {35:'KICK',36:'KICK',37:'SNARE',38:'SNARE',40:'SNARE',42:'HH',46:'HH',
            49:'CRASH',52:'CRASH',55:'CRASH',57:'CRASH',51:'RIDE',53:'RIDE',59:'RIDE',
            48:'HITOM',50:'HITOM',45:'MIDTOM',47:'MIDTOM',41:'FLRTOM',43:'FLRTOM'}
GM_DRUMS = {35:'Acoustic Bass Drum',36:'Bass Drum 1',37:'Side Stick',38:'Acoustic Snare',
    39:'Hand Clap',40:'Electric Snare',41:'Low Floor Tom',42:'Closed Hi-Hat',43:'High Floor Tom',
    44:'Pedal Hi-Hat',45:'Low Tom',46:'Open Hi-Hat',47:'Low-Mid Tom',48:'Hi-Mid Tom',
    49:'Crash Cymbal 1',50:'High Tom',51:'Ride Cymbal 1',52:'Chinese Cymbal',53:'Ride Bell',
    54:'Tambourine',55:'Splash Cymbal',56:'Cowbell',57:'Crash Cymbal 2',58:'Vibraslap',
    59:'Ride Cymbal 2',60:'Hi Bongo',61:'Low Bongo',62:'Mute Hi Conga',63:'Open Hi Conga',
    64:'Low Conga',65:'High Timbale',66:'Low Timbale',67:'High Agogo',68:'Low Agogo',
    69:'Cabasa',70:'Maracas',71:'Short Whistle',72:'Long Whistle',73:'Short Guiro',
    74:'Long Guiro',75:'Claves',76:'Hi Wood Block',77:'Low Wood Block',78:'Mute Cuica',
    79:'Open Cuica',80:'Mute Triangle',81:'Open Triangle'}
DRIFT = 10     # ms a bar line may move when tempo wobble is smoothed
PLAYED = 30    # ms: a played part's grid keeps 95% of its notes this close
DRUM_ORDER = ('CRASH','RIDE','HH','HITOM','MIDTOM','FLRTOM','SNARE','KICK')
KIND_ORDER = ('FLUTE','SAX','TRUMPET','TROMBONE','BRASS','STRINGS','ORGAN','PIANO','GUITAR','BASS')
GRIDS = (Fraction(1,4),Fraction(1,8),Fraction(1,12),Fraction(1,16),Fraction(1,24),Fraction(1,32),Fraction(1,48))
CONTROLLERS = {1:'mod wheel',7:'volume',10:'pan',11:'expression',64:'sustain pedal',
               91:'reverb',93:'chorus',121:'reset controllers',123:'all notes off'}

# ---------------------------------------------------------------- reading MIDI

def read_midi(data):
    """Decode a Standard MIDI File. Returns ppq, the tempo and time-signature
    maps, one dict per (track, channel) with its name, programs, notes
    (start, end, pitch, velocity) and counts of what is not notes, and the
    extras: markers [(tick, text)] and the payload of an asciiband --embed
    event (or None)."""
    if data[:4]!=b'MThd': raise ValueError('not a Standard MIDI File (no MThd header)')
    hlen=struct.unpack('>I',data[4:8])[0]
    fmt,ntracks,ppq=struct.unpack('>HHH',data[8:14])
    if ppq&0x8000: raise ValueError('SMPTE time division is not supported')
    tempos,meters,parts=[],[],{}
    extras={'markers':[],'embed':None}
    pos=8+hlen
    for t in range(ntracks):
        if data[pos:pos+4]!=b'MTrk': raise ValueError(f'track {t}: missing MTrk chunk')
        end=pos+8+struct.unpack('>I',data[pos+4:pos+8])[0]; pos+=8
        tick=0; status=None; name=''; held=defaultdict(list); mine={}
        def part(ch):
            if ch not in mine:
                mine[ch]=parts[(t,ch)]={'track':t,'channel':ch,'name':'','programs':[],
                    'notes':[],'other':Counter()}
            return mine[ch]
        def vlq():
            nonlocal pos
            n=0
            while True:
                b=data[pos]; pos+=1; n=(n<<7)|(b&127)
                if b<128: return n
        while pos<end:
            tick+=vlq(); b=data[pos]
            if b==0xFF:
                kind=data[pos+1]; pos+=2; n=vlq(); body=data[pos:pos+n]; pos+=n
                if kind==3 and not name: name=body.decode('latin-1').strip()
                elif kind==0x51: tempos.append((tick,int.from_bytes(body,'big')))
                elif kind==0x58: meters.append((tick,(body[0],2**body[1])))
                elif kind==6: extras['markers'].append((tick,body.decode('latin-1').strip()))
                elif kind==0x7F and body.startswith(EMBED): extras['embed']=body[len(EMBED):]
                elif kind==0x2F: break
                continue
            if b in (0xF0,0xF7):
                pos+=1; pos+=vlq(); continue
            if b&0x80: status=b; pos+=1
            elif status is None: raise ValueError(f'track {t}: running status with no status byte')
            typ,ch=status&0xF0,status&15
            size=1 if typ in (0xC0,0xD0) else 2
            a=data[pos:pos+size]; pos+=size; p=part(ch)
            if typ==0x90 and a[1]>0: held[(ch,a[0])].append((tick,a[1]))
            elif typ in (0x80,0x90):
                if held[(ch,a[0])]:
                    on,vel=held[(ch,a[0])].pop(0); p['notes'].append((on,tick,a[0],vel))
            elif typ==0xC0: p['programs'].append(a[0])
            elif typ==0xB0: p['other'][CONTROLLERS.get(a[0],f'controller {a[0]}')]+=1
            elif typ==0xE0: p['other']['pitch bend']+=1
            else: p['other']['aftertouch']+=1
        for (ch,pitch),ons in held.items():
            for on,vel in ons: part(ch)['notes'].append((on,tick,pitch,vel))
        for p in mine.values(): p['name']=name; p['notes'].sort()
        pos=end
    return ppq,sorted(tempos),sorted(meters),[p for p in parts.values() if p['notes']],extras

def clock(ppq,tempos):
    """A function: tick -> milliseconds, through the tempo map."""
    pts=[(0,0.0,500000)]
    for tick,us in sorted(tempos):
        t0,ms0,us0=pts[-1]
        if tick==t0: pts[-1]=(t0,ms0,us)
        else: pts.append((tick,ms0+(tick-t0)/ppq*us0/1000,us))
    ticks=[p[0] for p in pts]
    def ms(tick):
        t0,ms0,us=pts[bisect.bisect_right(ticks,tick)-1]
        return ms0+(tick-t0)/ppq*us/1000
    return ms

def sounding(data):
    """What a MIDI file plays: (channel, start ms, end ms, pitch, velocity)
    for every note, sorted, times rounded to 0.1 ms."""
    ppq,tempos,_,parts,_=read_midi(data); ms=clock(ppq,tempos)
    return sorted((p['channel'],round(ms(on),1),round(ms(off),1),pitch,vel)
                  for p in parts for on,off,pitch,vel in p['notes'])

def embedded(data):
    """The score stored by asciiband --embed, as (score, play), if it still
    matches the notes; else (None, why). (None, None) if there is none."""
    blob=read_midi(data)[4]['embed']
    if blob is None: return None,None
    try:
        e=json.loads(blob.decode('utf-8')); score,play=e['score'],e['play']
        if sounding(render_score(score,play))==sounding(data): return score,play
        return None,'its notes differ from the file (edited since it was rendered?)'
    except (ValueError,KeyError,TypeError) as err: return None,f'it cannot be read or rendered ({err})'

# ---------------------------------------------------------------- analysis

def changes(seq):
    """(tick, value) pairs, sorted, keeping only those that change the value
    (a later event at the same tick wins)."""
    last={}
    for t,v in sorted(seq,key=lambda e:e[0]): last[t]=v
    out=[]
    for t,v in last.items():
        if not out or out[-1][1]!=v: out.append((t,v))
    return out

def grid_points(step,swing):
    """Tick offsets of the grid lines in one pair of steps (asciiband swing:
    the odd step starts swing percent of the way through the pair)."""
    return (0,2*step*swing/100,2*step)

EXACT = 0.02   # a start this close to a grid line (share of a step) is on it
LOOSE = 0.1    # this close counts as meant for it (a played, unquantized note)

def fit(starts,step,swing,tol=LOOSE):
    """How many note starts lie within tol of a step of a grid line."""
    pts=grid_points(step,swing)
    return sum(1 for s in starts if min(abs(s%(2*step)-p) for p in pts)<=step*tol)

def pick_grid(starts,ppq,meter,forced=None,need=0.95,tol=LOOSE,swing=True,played=None):
    """(grid, swing): the coarsest grid, straight or else (if swing) swung,
    that puts `need` of the note starts within tol of a step of a grid line,
    and divides the bar (an even number of steps, to swing). If none does
    (a played, unquantized part): the coarsest straight grid that puts
    `need` of the starts within `played` ticks of a grid line (PLAYED ms),
    else the finest; or None when need is 1."""
    bar=Fraction(*meter)
    for g in ([forced] if forced else GRIDS):
        steps=bar/g
        if steps.denominator!=1: continue
        step=ppq*4*g
        if fit(starts,step,50,tol)>=need*len(starts): return g,50
        if not swing or forced or g.numerator!=1 or g.denominator%4 or steps%2: continue
        # Swing: where the off-beat notes fall in their pair, as a percent.
        late=[s%(2*step)/(2*step)*100 for s in starts]
        late=[x for x in late if 50<x<=80]
        if not late: continue
        sw=max(51,min(75,round(statistics.median(late))))
        if fit(starts,step,sw,tol)>=need*len(starts): return g,sw
    if forced:
        if (bar/forced).denominator==1: return forced,50
        raise ValueError(f'--grid {forced} does not divide a {meter[0]}/{meter[1]} bar')
    if need==1: return None
    for g in GRIDS:
        if (bar/g).denominator==1 and played and fit(starts,ppq*4*g,50,played/(ppq*4*g))>=need*len(starts): return g,50
    return GRIDS[-1],50

def suffix(k):
    """B, C, ... Z, then 27, 28, ...: the name of the (k+1)th phrase."""
    return chr(65+k) if k<26 else str(k+1)

def common_grid(grids,meter):
    """The coarsest straight grid that holds every one of grids (1/16 and
    1/12 make 1/48) and divides the bar; else the finest of them."""
    n,d=meter
    for g in GRIDS:
        if all(g.denominator%x.denominator==0 for x in grids) and (Fraction(n,d)/g).denominator==1: return g
    return min(grids)

def strokes(notes,gap):
    """Group notes whose starts follow each other within gap(tick) ticks (a
    strum, or a flam and its main hit). Yields lists of notes in time order."""
    group=[]
    for n in sorted(notes):
        if group and n[0]-group[-1][0]>gap(group[-1][0]): yield group; group=[]
        group.append(n)
    if group: yield group

def chord_name(pitches,root_hint=None,weights=None):
    """Best (root pitch class, CHORDS suffix, exact) for a set of pitches, or
    None if no chord in CHORDS shares two notes with it. Extra notes and
    missing notes both cost; a root on the bass (or the lowest note) wins
    ties. weights (pitch class -> 0..1, how much of the time it sounds) lets
    a passing note count for less than a held one."""
    w=weights or {p%12:1.0 for p in pitches}
    pcs=set(w)
    low=root_hint if root_hint is not None else min(pitches)%12
    best=None
    for r in sorted(pcs):
        for suf,iv in CHORDS.items():
            tones={(r+i)%12 for i in iv}
            if len(pcs&tones)<2: continue
            hit=sum(w.get(t,0) for t in tones); miss=len(tones)-hit
            extra=sum(v for pc,v in w.items() if pc not in tones)
            score=2*hit-1.5*miss-1.2*extra+(0.6 if r==low else 0)-0.1*len(iv)
            if best is None or score>best[0]: best=(score,r,suf,tones<=pcs and pcs<=tones)
    return best and best[1:]

MAJOR = (0,2,4,5,7,9,11)
SHARPS = ('C','C#','D','D#','E','F','F#','G','G#','A','A#','B')
FLATS = ('C','Db','D','Eb','E','F','Gb','G','Ab','A','Bb','B')

def guess_key(weights):
    """The major key (tonic pitch class) whose scale holds the most of the
    note weight. Only used to spell notes with sharps or flats."""
    return max(range(12),key=lambda k:(sum(weights[(k+i)%12] for i in MAJOR),-k))

def kind_for(program,mono):
    if program<16: return 'PIANO'
    if program<24: return 'ORGAN'
    if program<32: return 'GUITAR'
    if program<40: return 'BASS'
    if program<52: return 'STRINGS'           # solo strings, ensembles, harp, timpani
    if program in (56,59): return 'TRUMPET'   # trumpet, muted trumpet
    if program in (57,58): return 'TROMBONE'  # trombone, tuba
    if 60<=program<64: return 'BRASS'         # French horn, brass section, synth brass
    if 64<=program<68: return 'SAX'
    if 72<=program<80: return 'FLUTE'         # piccolo, flute, recorder, pipes
    return 'PIANO' if mono else 'ORGAN'

GM_FAMILIES = ('Piano','Chromatic Percussion','Organ','Guitar','Bass','Strings','Ensemble',
    'Brass','Reed','Pipe','Synth Lead','Synth Pad','Synth Effects','Ethnic','Percussive',
    'Sound Effects')

# ---------------------------------------------------------------- transcription

class Score:
    def __init__(self,data,bars=4,grid=None):
        self.ppq,tempos,meters,parts,extras=read_midi(data)
        self.markers=sorted(extras['markers'])
        self.lost=self.base_lost=Counter()
        if not any(p['notes'] for p in parts): raise ValueError('the file has no notes')
        self.tempos=changes([(0,500000)]+tempos)
        self.clock=clock(self.ppq,self.tempos)
        self.join_strokes(parts)
        self.build_bars(meters,max(n[1] for p in parts for n in p['notes']),
                        min([n[0] for p in parts for n in p['notes']]+[t for t,_ in self.markers]))
        self.pick_grids(parts,grid)
        self.bars=bars
        self.build_tracks(parts)
        hist=Counter()
        for t in self.tracks:
            for on,off,pitch,vel in t['notes']: hist[pitch%12]+=off-on
        self.key=guess_key(hist)
        self.names=SHARPS if self.key in (7,2,9,4,11,6) else FLATS if self.key in (5,10,3,8,1) else \
            ('C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B')

    # -- time: tempo map, bars, grid

    def tempo_at(self,tick):
        """Microseconds per quarter note in force at tick."""
        return self.tempos[bisect.bisect_right([t for t,_ in self.tempos],tick)-1][1]

    def ms(self,ticks,at=0): return ticks/self.ppq*self.tempo_at(at)/1000

    def build_bars(self,meters,end,first):
        """The bar map: bars follow the time-signature events (a change inside
        a bar takes effect at the next bar line, and is counted). Each bar's
        tempo is its real length in time, so tempo changes inside a bar are
        averaged into it. Then tempo wobble is smoothed: bars with one meter
        share their average tempo for as long as that keeps every bar line
        within DRIFT ms of where the tempo map puts it. Bars before the one
        holding the first note are dropped."""
        meters=changes([(0,(4,4))]+sorted(meters))
        bars=[]; tick=Fraction(0); i=0; meter=meters[0][1]
        while tick<end or not bars:
            while i+1<len(meters) and meters[i+1][0]<=tick:
                i+=1; meter=meters[i][1]
                if meters[i][0]<tick: self.base_lost['time signature changes moved to a bar line']+=1
            length=Fraction(self.ppq*4*meter[0],meter[1])
            ms=self.clock(tick+length)-self.clock(tick)
            bars.append({'tick':tick,'len':length,'meter':meter,'ms':ms,'tempo':ms*1000*self.ppq/length})
            tick+=length
        k=max(j for j,b in enumerate(bars) if b['tick']<=first)
        self.first_bar=k; self.bar=bars[k:]
        self.bar_ticks=[b['tick'] for b in self.bar]
        self.smooth_tempo()
        # Segments: runs of bars with one meter and tempo.
        self.segs=[]
        for j,b in enumerate(self.bar):
            if self.segs and (b['meter'],b['tempo'])==(self.segs[-1]['meter'],self.segs[-1]['tempo']):
                self.segs[-1]['bars'].append(j)
            else: self.segs.append({'meter':b['meter'],'tempo':b['tempo'],'bars':[j]})
            b['seg']=len(self.segs)-1

    def smooth_tempo(self):
        """Give runs of bars one tempo, their average, while no bar line moves
        more than DRIFT ms (a sequencer alternating 181 and 182 BPM to make
        181.5 becomes one run; a real change, such as 120 to 122, does not)."""
        i=0; bars=self.bar
        while i<len(bars):
            j=i+1
            while j<len(bars) and bars[j]['meter']==bars[i]['meter'] and self.drift(i,j+1)<=DRIFT: j+=1
            us=sum(b['ms'] for b in bars[i:j])*1000*self.ppq/sum(b['len'] for b in bars[i:j])
            us=60_000_000/round(60_000_000/us,2)   # the BPM the score will say
            changed=sum(1 for b in bars[i:j] if abs(b['tempo']-us)>us/2000)
            if changed: self.base_lost[f'bars set to their run\'s average tempo (within {DRIFT} ms)']+=changed
            for b in bars[i:j]: b['tempo']=us
            i=j

    def drift(self,i,j):
        """How far (ms) the bar lines of bars[i:j] move if they all take the
        average tempo of those bars."""
        bars=self.bar[i:j]; total=sum(b['ms'] for b in bars); ticks=sum(b['len'] for b in bars)
        real=at=worst=0
        for b in bars:
            real+=b['ms']; at+=total*b['len']/ticks; worst=max(worst,abs(real-at))
        return worst

    def pick_grids(self,parts,forced):
        """GRID and SWING for each segment, and the song's defaults: the
        setting used for the most bars. A segment the default fits (95% of
        its note starts, as in pick_grid) uses the default. Then bar by bar:
        a bar with note starts off its grid gets the coarsest grid that
        catches them all, if any. Segments are then rebuilt as runs of bars
        with one meter, tempo, grid and swing."""
        starts=sorted({n[0] for p in parts for n in p['notes']})
        for s in self.segs:
            a=self.bar[s['bars'][0]]['tick']; last=self.bar[s['bars'][-1]]; z=last['tick']+last['len']
            s['starts']=[x-a for x in starts if a<=x<z]
            s['grid'],s['swing']=(pick_grid(s['starts'],self.ppq,s['meter'],forced,played=PLAYED*1000*self.ppq/s['tempo'])
                                  if s['starts'] else (None,50))
        votes=Counter()
        for s in self.segs:
            if s['grid']: votes[(s['grid'],s['swing'])]+=len(s['bars'])
        self.grid,self.swing=votes.most_common(1)[0][0]
        self.meter=Counter(s['meter'] for s in self.segs for _ in s['bars']).most_common(1)[0][0]
        self.tempo=Counter(s['tempo'] for s in self.segs for _ in s['bars']).most_common(1)[0][0]
        for s in self.segs:
            g=self.grid; step=self.ppq*4*g; n,d=s['meter']
            fits=(Fraction(n,d)/g).denominator==1 and (self.swing==50 or Fraction(n,d)/g%2==0)
            if not s['grid'] or (fits and fit(s['starts'],step,self.swing)>=0.95*len(s['starts'])):
                if not fits: raise ValueError(f'GRID {g} does not divide a {n}/{d} bar')
                s['grid'],s['swing']=self.grid,self.swing
        # Bar by bar: a bar keeps its run's grid, unless the starts that grid
        # misses sit exactly on a finer straight grid (all of them, or at
        # least 2 and half: a triplet fill in a played part): then it takes
        # the grid that holds both (a swung run: the finer grid). Starts only
        # near a grid line (a played part, pushing the beat) are snapped.
        for s in self.segs:
            run=(s['grid'],s['swing']); step=Fraction(self.ppq*4)*run[0]; pts=grid_points(step,run[1])
            for j in s['bars']:
                b=self.bar[j]
                b['starts']=[x-b['tick'] for x in starts if b['tick']<=x<b['tick']+b['len']]
                own=run
                missed=[x for x in b['starts'] if min(abs(x%(2*step)-p) for p in pts)>step*LOOSE]
                if missed and not forced:
                    finer=pick_grid(missed,self.ppq,b['meter'],need=1,tol=EXACT,swing=False)
                    if not finer and len(missed)>=4:
                        finer=pick_grid(missed,self.ppq,b['meter'],need=0.5,tol=EXACT,swing=False)
                        if finer and fit(missed,Fraction(self.ppq*4)*finer[0],50,EXACT)<len(missed)/2: finer=None
                    if finer: own=(common_grid([run[0],finer[0]],b['meter']) if run[1]==50 else finer[0],50)
                b['own']=own
        # Runs: bars with one meter and tempo, and either all straight (their
        # grids can merge: 1/16 and 1/24 make 1/48) or one swung grid.
        self.segs=[]
        for j,b in enumerate(self.bar):
            key=(b['meter'],b['tempo'],b['own'] if b['own'][1]!=50 else 'straight')
            if self.segs and key==self.segs[-1]['key']: self.segs[-1]['bars'].append(j)
            else: self.segs.append({'key':key,'meter':b['meter'],'tempo':b['tempo'],'bars':[j]})
            b['seg']=len(self.segs)-1
        self.layout([(j,j+1) for j in range(len(self.bar))])

    def layout(self,sections):
        """Give every bar the grid of its section (a list of bar ranges): the
        coarsest grid that holds every grid its bars need (and divides the
        bar), or for a swung run its one swung grid. Sets each bar's grid,
        swing, step (ticks), steps (per bar) and first step, and counts the
        note starts the grid misses. Returns the sections as step ranges."""
        self.layout_missed=Counter()
        for x,y in sections:
            bars=self.bar[x:y]; owns={b['own'] for b in bars}
            if all(sw==50 for _,sw in owns): grid=(common_grid([g for g,_ in owns],bars[0]['meter']),50)
            else: grid=next(iter(owns))
            for b in bars:
                n,d=b['meter']
                b['grid'],b['swing']=grid
                b['step']=Fraction(self.ppq*4)*grid[0]
                b['steps']=int(Fraction(n,d)/grid[0])
                missed=len(b['starts'])-fit(b['starts'],b['step'],b['swing'])
                if missed: self.layout_missed[grid[0]]+=missed
        step0=0
        for b in self.bar:
            b['step0']=step0; step0+=b['steps']
        self.total=step0
        self.step0=[b['step0'] for b in self.bar]
        return [(self.bar[x]['step0'],self.bar[y-1]['step0']+self.bar[y-1]['steps']) for x,y in sections]

    def q(self,tick):
        """The grid step (counted from the first bar used) nearest to tick,
        on the swung grid of the bar it falls in."""
        j=bisect.bisect_right(self.bar_ticks,tick)-1
        if j<0: return -1
        b=self.bar[j]
        pair,r=divmod(Fraction(tick)-b['tick'],2*b['step'])
        pts=grid_points(b['step'],b['swing'])
        return b['step0']+2*int(pair)+min(range(3),key=lambda k:abs(r-pts[k]))

    def step_len(self,tick):
        j=max(0,bisect.bisect_right(self.bar_ticks,tick)-1)
        return self.bar[j]['step']

    def bar_of(self,step): return bisect.bisect_right(self.step0,step)-1

    def join_strokes(self,parts):
        """Move every note of a stroke (notes on one track starting within
        40 ms of each other: a strum; on drums, one drum's flam or drag) to
        the start of its loudest note, which is on the beat. Measures each
        track's strum: the median ms between strings, and the up strokes
        (strings struck high to low)."""
        for p in parts:
            p['strum']=[]; p['up']=set()
            keys=sorted({n[2] for n in p['notes']}) if p['channel']==9 else [None]
            moved=[]
            for k in keys:
                for g in strokes([n for n in p['notes'] if k is None or n[2]==k],lambda t:40/self.ms(1,t)):
                    at=max(g,key=lambda n:(n[3],-n[0]))[0]
                    if len(g)>=3 and len({n[0] for n in g})>1:
                        p['strum']+=[self.ms(b[0]-a[0],a[0]) for a,b in zip(g,g[1:])]
                        if g[0][2]>g[-1][2]: p['up'].add(at)
                    moved+=[(at,max(off,at+1),pitch,vel) for on,off,pitch,vel in g]
            p['notes']=sorted(moved)

    def note_name(self,pc): return self.names[pc]
    def chord_label(self,c): return f'{self.names[c[0]]}{c[1]}' if c else '.'

    def build_tracks(self,parts):
        self.tracks=[]   # dicts: name, kind, voicing, program, velocity, notes
        drums=defaultdict(list); counts=Counter()
        self.mapping=[]
        for p in parts:
            for what,n in p['other'].items(): self.lost[f'{what} events']+=n
            label=p['name'] or f'channel {p["channel"]+1}'
            if p['channel']==9:
                dropped=Counter()
                for on,off,pitch,vel in p['notes']:
                    row=DRUM_MAP.get(pitch)
                    if row: drums[row].append((on,off,pitch,vel))
                    else: dropped[pitch]+=1
                for pitch,c in sorted(dropped.items()):
                    self.lost[f'drum note {pitch} ({GM_DRUMS.get(pitch,"?")}) hits']+=c
                self.mapping.append((label,'drums',sorted({DRUM_MAP[n[2]] for n in p['notes'] if n[2] in DRUM_MAP},key=DRUM_ORDER.index)))
                continue
            progs=list(dict.fromkeys(p['programs']))
            program=progs[0] if progs else 0
            if len(progs)>1: self.lost['program changes (first program used)']+=len(progs)-1
            onsets=Counter(self.q(n[0]) for n in p['notes'])
            mono=sum(1 for c in onsets.values() if c==1)>=0.8*len(onsets)
            kind=kind_for(program,mono)
            counts[kind]+=1
            name=kind if counts[kind]==1 else f'{kind}{counts[kind]}'
            if name not in CHANNELS and sum(t['name'] not in CHANNELS for t in self.tracks)>=len(SPARE_CHANNELS):
                self.lost[f'notes on {label} (no channel left)']+=len(p['notes']); counts[kind]-=1; continue
            voicing='NOTE' if mono else ('TRIAD' if kind=='GUITAR' else 'CHORD')
            vel=round(statistics.median(n[3] for n in p['notes']))
            self.tracks.append({'name':name,'kind':kind,'voicing':voicing,'program':program,
                'velocity':vel,'notes':p['notes'],'label':label,'up':p['up'],
                'strum':round(statistics.median(p['strum'])) if p['strum'] else 0})
            self.mapping.append((label,name,(program,GM_FAMILIES[program//8],voicing)))
        self.tracks.sort(key=lambda t:(KIND_ORDER.index(t['kind']),t['name']))
        self.drums=[]
        for row in DRUM_ORDER:
            if row in drums:
                notes=sorted(drums[row])
                self.drums.append({'name':row,'notes':notes,
                    'velocity':round(statistics.median(n[3] for n in notes))})

    # -- per-step frames

    def frames(self,notes):
        """For each step: (notes starting there, notes sounding there), as
        (pitch, velocity, staccato) tuples."""
        start=[[] for _ in range(self.total)]; sound=[set() for _ in range(self.total)]
        for on,off,pitch,vel in notes:
            a=max(self.q(on),0); b=max(self.q(off),a+1)
            stacc=(off-on)<self.step_len(on)/2
            if stacc: b=a+1
            if a>=self.total: continue
            start[a].append((pitch,vel,stacc))
            for i in range(a,min(b,self.total)): sound[i].add(pitch)
        return start,sound

    def transcribe(self):
        self.rows={}
        frames={t['name']:self.frames(t['notes']) for t in self.tracks}
        # Harmony, beat by beat: the chord tracks plus the bass, each pitch
        # class weighted by the share of the beat it sounds for.
        chord_tracks=[t for t in self.tracks if t['voicing']!='NOTE' or t['kind']=='BASS']
        bass=[t for t in self.tracks if t['kind']=='BASS']
        self.harmony=[]; chords=[]
        for b0,beat,downbeat in self.beats():
            w=Counter(); ps=set(); bass_low=Counter()
            for i in range(b0,min(b0+beat,self.total)):
                now=set().union(*(frames[t['name']][1][i] for t in chord_tracks)) if chord_tracks else set()
                ps|=now
                for pc in {p%12 for p in now}: w[pc]+=1/beat
                bp=set().union(*(frames[t['name']][1][i] for t in bass)) if bass else set()
                if bp: bass_low[min(bp)%12]+=1
            hint=bass_low.most_common(1)[0][0] if bass_low else None
            c=chord_name(ps,hint,dict(w)) if len(w)>=2 else None
            self.harmony+=[c]*beat
            label=self.chord_label(c)
            same=not downbeat and label!='.' and label==self.chord_label(self.harmony[b0-1])
            chords+=['-' if same else label]+['-' if c else '.']*(beat-1)
        for t in self.tracks: self.rows[t['name']]=self.melodic_row(t,*frames[t['name']])
        for d in self.drums: self.rows[d['name']]=self.drum_row(d)
        self.rows['#CHORDS']=chords[:self.total]

    def beats(self):
        """(first step, steps, is a downbeat) for every beat of every bar.
        A bar whose steps do not split evenly into its beats is one beat."""
        for b in self.bar:
            st=b['steps']; n=b['meter'][0]
            per=st//n if st%n==0 else st
            for k in range(0,st,per): yield b['step0']+k,per,k==0

    def melodic_row(self,t,start,sound):
        out=[]; octave=None; prev=None   # prev: last token was a sounding note or chord
        up={self.q(tick) for tick in t['up']} if t['kind']=='GUITAR' and t['voicing']!='NOTE' else set()
        init=OCTAVES[t['kind']]
        for i in range(self.total):
            new=start[i]
            if i in self.starts:
                # A note still sounding from the section before is tied (-).
                octave=init
                if new or not sound[i]: prev=None
            if not new and sound[i] and prev is None and i in self.starts:
                new=[(p,t['velocity'],False) for p in sound[i]]
                self.lost['notes held into a new section (struck again)']+=1
            if new:
                vel=max(v for _,v,_ in new)
                stacc=all(s for _,_,s in new)
                marks=('!' if vel>=t['velocity']+12 else '')+("'" if stacc else '')+('<' if i in up else '')
                if t['voicing']=='NOTE':
                    ps=[p for p,_,_ in new]
                    if len(ps)>1: self.lost[f'chord notes dropped on NOTE track {t["name"]}']+=len(ps)-1
                    pitch=min(ps) if t['kind']=='BASS' else max(ps)
                    oc=pitch//12-1
                    tok=self.note_name(pitch%12)+(str(oc) if oc!=octave else '')+marks
                    octave=oc
                else:
                    ps=sound[i]|{p for p,_,_ in new}
                    c=chord_name(ps) if len({p%12 for p in ps})>=2 else None
                    if c is None:
                        h=self.harmony[i]; pc=min(ps)%12
                        if h and pc in {(h[0]+k)%12 for k in CHORDS[h[1]]}: c=h
                        else: c=(pc,'pow',False)
                        self.lost[f'lone notes on chord track {t["name"]} (voiced as a chord)']+=1
                    elif not c[2]: self.lost[f'chords approximated on {t["name"]}']+=1
                    low=min(ps); rp=low-((low-c[0])%12); oc=rp//12-1
                    # asciiband reads B7 as B in octave 7: a seventh chord is dom7.
                    tok=self.note_name(c[0])+(str(oc) if oc!=octave else '')+written(c[1])+marks
                    octave=oc
                out.append(tok); prev=None if stacc else tok
            elif sound[i] and prev is not None: out.append('-')
            else:
                out.append('.'); prev=None
        return out

    def drum_row(self,d):
        out=['.']*self.total; v=d['velocity']
        for on,off,pitch,vel in d['notes']:
            i=self.q(on)
            if not 0<=i<self.total: continue
            if pitch==46: tok='o'
            elif vel>=v+14: tok='X'
            elif vel<=0.6*v: tok='g'
            else: tok='x'
            if out[i]!='.':
                self.lost[f'{d["name"]} hits merged onto one step']+=1
                if out[i]=='o' or tok not in ('o','X'): continue
            out[i]=tok
        return out

    # -- sections

    def split(self,phases):
        """Sections as bar ranges (first bar, end bar). Each run (bars with one
        meter, tempo and swing) is cut on its own: a pickup of phases[i] bars,
        then --bars bars each; its last section may be shorter."""
        ranges=[]
        for s,phase in zip(self.segs,phases):
            bars=s['bars']
            cuts=[0]+list(range(phase or self.bars,len(bars),self.bars))
            ranges+=[(bars[x],bars[y-1]+1) for x,y in zip(cuts,cuts[1:]+[len(bars)])]
        return ranges

    def settings(self,step):
        """(BPM, TIME, GRID, SWING) of the bar holding step."""
        b=self.bar[self.bar_of(step)]
        return (round(60_000_000/b['tempo'],2),b['meter'],b['grid'],b['swing'])

    def sections(self,bar_ranges):
        """Transcribe with these section boundaries, a list of (first bar,
        end bar, marker name or None); group identical sections. Returns
        (distinct sections in order, their marker names, the play list of
        (index, crash), the number of rows that repeat a row of an earlier
        section, the sections as step ranges). A section is (settings, body),
        and a body is a dict of track name -> tokens for the tracks that play
        in it. A CRASH hit on the first step is taken off and played as !NAME,
        the way asciiband adds it; sections with different marker names are
        kept apart even when they are the same."""
        ranges=self.layout([(x,y) for x,y,_ in bar_ranges])
        self.starts={a for a,_ in ranges}
        self.lost=Counter(self.base_lost)
        self.transcribe()
        order=[t['name'] for t in self.drums]+[t['name'] for t in self.tracks]
        secs=[]; labels=[]; play=[]; seen=set(); repeats=0
        for (a,b),(_,_,name) in zip(ranges,bar_ranges):
            body={k:tuple(self.rows[k][a:b]) for k in order if any(x!='.' for x in self.rows[k][a:b])}
            crash='CRASH' in body and body['CRASH'][0]=='x'
            if crash:
                row=('.',)+body['CRASH'][1:]
                if any(x!='.' for x in row): body['CRASH']=row
                else: del body['CRASH']
            if not body: body={order[0]:('.',)*(b-a)}
            for k,row in body.items():
                repeats+=(k,row) in seen; seen.add((k,row))
            sec=(self.settings(a),body)
            i=next((i for i,s in enumerate(secs) if s==sec and labels[i]==name),None)
            if i is None: secs.append(sec); labels.append(name); i=len(secs)-1
            play.append((i,crash))
        return secs,labels,play,repeats,ranges

    def marker_ranges(self):
        """Sections cut at the file's markers (moved to the nearest bar line),
        where the meter, tempo or swing changes, and into phrases of --bars
        bars. Each marker's stretch is named after it: NAME, NAME_B, NAME_C...
        Bars before the first marker get no name."""
        names={}
        for tick,text in self.markers:
            j=min(range(len(self.bar)),key=lambda j:abs(self.bar[j]['tick']-tick))
            if self.bar[j]['tick']!=tick and tick>=self.bar[0]['tick']: self.base_lost['markers moved to a bar line']+=1
            if j in names: self.base_lost['markers on a bar that has one (the last is used)']+=1
            names[j]=re.sub(r'\W+','_',text.upper()).strip('_') or None
        marks=sorted({0}|set(names)); runs={s['bars'][0] for s in self.segs}
        out=[]
        for x,y in zip(marks,marks[1:]+[len(self.bar)]):
            cuts=[]; at=x
            for c in sorted({x}|{r for r in runs if x<r<y}|{y}):
                if c>at: cuts+=list(range(at,c,self.bars)); at=c
            for k,(a,b) in enumerate(zip(cuts,cuts[1:]+[y])):
                name=names.get(x)
                out.append((a,b,name and (name if k==0 else f'{name}_{suffix(k)}')))
        return out

    def parents(self,secs):
        """For each section, the index of an earlier one it EXTENDS, or None:
        the same meter, grid and length, and at least half of the tracks
        either plays share a row (a track neither plays does not count).
        Parents are never children, which keeps it to one level."""
        out=[]
        for i,(set_i,body) in enumerate(secs):
            n=len(next(iter(body.values()))); best=None
            for j in range(i):
                set_j,p=secs[j]
                if out[j] is not None or len(next(iter(p.values())))!=n or set_j[1:3]!=set_i[1:3]: continue
                tracks=set(body)|set(p); same=sum(1 for k in tracks if body.get(k)==p.get(k))
                if same*2>=len(tracks) and same>=2 and (best is None or same>best[0]): best=(same,j)
            out.append(best and best[1])
        return out

    # -- output

    def render(self,source_name):
        # Each segment's phase in turn (pickup of 0..bars-1 bars): keep the
        # one where the most track rows repeat an earlier section's row.
        if self.markers: plan=self.marker_ranges()
        else:
            phases=[0]*len(self.segs)
            for i,s in enumerate(self.segs):
                best=None
                for p in range(min(self.bars,len(s['bars']))):
                    phases[i]=p
                    repeats=self.sections([(x,y,None) for x,y in self.split(phases)])[3]
                    key=(-repeats,p)
                    if best is None or key<best: best=key
                phases[i]=best[1]
            plan=[(x,y,None) for x,y in self.split(phases)]
        secs,labels,play,repeats,ranges=self.sections(plan)
        parent=self.parents(secs)
        # Names: a marker's name (NAME_2, NAME_3 for other versions of it),
        # else S1, S2, ... skipping names the markers use.
        names=[]; taken=set(filter(None,labels)); k=0
        for label in labels:
            if label:
                name=label; c=1
                while name in names: c+=1; name=f'{label}_{c}'
            else:
                k+=1
                while f'S{k}' in taken: k+=1
                name=f'S{k}'
            names.append(name)
        where=defaultdict(list); first_at={}
        for (a,b),(i,_) in zip(ranges,play):
            x=self.first_bar+self.bar_of(a)+1; y=self.first_bar+self.bar_of(b-1)+1
            where[i].append(f'{x}-{y}' if y>x else f'{x}')
            first_at.setdefault(i,a)
        common=Counter((b['grid'],b['swing']) for b in self.bar).most_common(1)[0][0]
        default=(round(60_000_000/self.tempo,2),self.meter)+common
        nbars=len(self.bar)
        L=[f'# {source_name} -> asciiband (by midi2ascii.py)',
           f'# {plural(nbars,"bar")} from bar {self.first_bar+1} of the file, in sections '
           +(f'cut at its {plural(len(self.markers),"marker")}' if self.markers else
             f'of up to {plural(self.bars,"bar")}')+' and where the meter, tempo or swing changes;',
           f'# {len(ranges)} sections, {len(secs)} distinct, {sum(p is not None for p in parent)}'
           f' of them EXTENDS another.',
           f'# Key (a guess from the notes, used for spelling): {self.names[self.key]} major'
           f' / {self.names[(self.key+9)%12]} minor']
        if len(self.segs)>1:
            L.append('# Meter, tempo, grid and swing:')
            for s in self.segs:
                x=self.first_bar+s['bars'][0]+1; n,d=s['meter']
                grids=Counter(self.bar[j]['grid'] for j in s['bars'])
                sw=self.bar[s['bars'][0]]['swing']
                L.append(f'#   bar {x:<4} {n}/{d} at {60_000_000/s["tempo"]:g} BPM,'
                         f' {plural(len(s["bars"]),"bar")}, grid {" and ".join(str(g) for g in grids)}'
                         +(f' swing {sw}' if sw!=50 else ''))
        L+=['#','# Tracks:']
        for label,name,info in self.mapping:
            if name=='drums': L.append(f'#   {label!r:24} -> {" ".join(info)}')
            else: L.append(f'#   {label!r:24} -> {name:8} program {info[0]} ({info[1]}), voicing {info[2]}')
        for g,c in self.layout_missed.items(): self.lost[f'note starts off the {g} grid (snapped)']+=c
        if self.lost:
            L.append('#'); L.append('# Not carried over:')
            for what,c in sorted(self.lost.items()): L.append(f'#   {c:6}  {what}')
        L+=['']+self.directives(default,None)+['']
        for t in self.tracks:
            L.append(f'{t["name"]}.PROGRAM: {t["program"]}')
            L.append(f'{t["name"]}.VELOCITY: {t["velocity"]}')
            if t['voicing']!=VOICINGS[t['kind']][0]:
                L.append(f'{t["name"]}.VOICING: {t["voicing"]}')
            if t['kind']=='GUITAR' and t['voicing']!='NOTE': L.append(f'{t["name"]}.STRUM: {min(t["strum"],100)}')
        for dr in self.drums: L.append(f'{dr["name"]}.VELOCITY: {dr["velocity"]}')
        L.append('')
        for i,(sets,body) in enumerate(secs):
            a=first_at[i]; b=a+len(next(iter(body.values())))
            p=parent[i]; rows=list(body.items())
            if p is None:
                L.append(f'SECTION {names[i]}')
                L+=self.directives(sets,default)
            else:
                L.append(f'SECTION {names[i]} EXTENDS {names[p]}')
                pset,pb=secs[p]; n=b-a
                L+=self.directives(sets,pset)
                rows=[(k,body.get(k,('.',)*n)) for k in list(pb)+[k for k in body if k not in pb]
                      if body.get(k)!=pb.get(k)]
                kept=[k for k in pb if body.get(k)==pb[k]]
                L.append(f'# same as {names[p]}: {" ".join(kept)}')
            L.append(f'# bars {", ".join(where[i])}')
            L+=self.grid_lines(rows,self.rows['#CHORDS'][a:b],sets)
            L.append('END SECTION'); L.append('')
        items=[]
        for x in play:
            if items and items[-1][0]==x: items[-1][1]+=1
            else: items.append([x,1])
        L.append('PLAY '+', '.join(('!' if crash else '')+names[i]+(f' * {c}' if c>1 else '') for (i,crash),c in items))
        return '\n'.join(L)+'\n'

    @staticmethod
    def directives(sets,base):
        """BPM, TIME, GRID and SWING lines for the settings in sets that
        differ from base (all of them when base is None, except SWING 50)."""
        (bpm,(n,d),g,sw)=sets
        lines=[]
        if base is None or bpm!=base[0]: lines.append(f'BPM: {bpm:g}')
        if base is None or (n,d)!=base[1]: lines.append(f'TIME: {n}/{d}')
        if base is None or g!=base[2]: lines.append(f'GRID: {g}')
        if (base is None and sw!=50) or (base is not None and sw!=base[3]): lines.append(f'SWING: {sw}')
        return lines

    def grid_lines(self,rows,chords,sets):
        n=sets[1][0]; st=int(Fraction(*sets[1])/sets[2]); total=len(chords); nb=total//st
        all_rows=rows+[('#CHORDS',chords)]
        width=[max(1,max(len(r[1][i]) for r in all_rows)) for i in range(total)]
        def line(label,toks):
            bars=[' '.join(toks[b*st+j].ljust(width[b*st+j]) for j in range(st)) for b in range(nb)]
            return f'{label:8}| '+' | '.join(bars)+' |'
        per_beat=st//n if st%n==0 else 0
        ruler=[str(i%st//per_beat+1) if per_beat and i%st%per_beat==0 else '' for i in range(total)]
        return [line('',ruler)]+[line(k,v) for k,v in rows]+[line('#CHORDS',list(chords))]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('midi',type=Path); p.add_argument('-o','--output',type=Path)
    p.add_argument('--bars',type=int,default=4,help='bars per section (default 4)')
    p.add_argument('--grid',type=Fraction,help='force the grid, e.g. 1/16')
    p.add_argument('--transcribe',action='store_true',help='transcribe even if the file holds an asciiband --embed score')
    a=p.parse_args()
    try:
        if a.bars<1: raise ValueError('--bars must be at least 1')
        data=a.midi.read_bytes(); score,info=(None,None) if a.transcribe else embedded(data)   # info: the --play, or why not
        if score is not None:
            text=score
            print(f'{a.midi}: the score asciiband embedded, exactly (--transcribe to transcribe instead)'
                  +(f'; it was rendered with --play "{info}"' if info else ''),file=sys.stderr)
        else:
            if info: print(f'{a.midi}: ignoring the embedded score: {info}',file=sys.stderr)
            text=Score(data,a.bars,a.grid).render(a.midi.name)
    except (IndexError,struct.error): p.error(f'{a.midi}: truncated or damaged MIDI file')
    except ValueError as e: p.error(str(e))
    if a.output: a.output.write_text(text); print(a.output)
    else: sys.stdout.write(text)
