#!/usr/bin/env python3
"""Check midi2ascii.py: transcribe a MIDI file, render the score with
asciiband.py, and compare what the two files play.

What is compared
  Notes, track by track, in absolute time: every note start of the original
  is looked for in the rendering at the same moment (milliseconds through
  each file's own tempo map, so a wrong tempo shows up as drift), within
  --tolerance ms. Melodic tracks in NOTE voicing are compared by exact pitch
  (the one note midi2ascii keeps from a chord: the lowest on BASS, else the
  highest). Chord tracks are compared by pitch class, because asciiband
  plays chords in root position, but the note found must also be within two
  octaves of the original (so a chord in the wrong octave is not a match). Drums are compared by GM note, after
  midi2ascii's mapping (40 Electric Snare is SNARE's 38, and so on); drum
  notes midi2ascii drops are not counted.
  The time-signature map and the tempo map, change by change; tempos may
  differ by --tempo-tolerance percent, since midi2ascii averages tempo
  wobble (any drift that causes shows up in the note times).

  Comparing grid steps alone is not enough: steps do not move when the meter
  or tempo is wrong.

What is not compared
  Note lengths and velocities, the notes midi2ascii adds to complete a chord,
  and the notes it reports as dropped (see the header of its score).

A file passes when every track finds at least --min-recall of its notes and
both maps agree. The exit status is 1 if any file fails.

Usage
  python3 verify.py examples/*.txt            render each score, then check it
  python3 verify.py song.mid                  check midi2ascii on any MIDI file
  python3 verify.py original.mid rendered.mid --pair
                                              compare two files you made
  python3 verify.py examples/*.txt -q         one line per file
  python3 verify.py song.mid --keep out/      keep the score and MIDI made
"""

import argparse, bisect, sys
sys.dont_write_bytecode=True   # importing the tools should not leave __pycache__ in the repo
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import asciiband, midi2ascii

# midi2ascii's drum mapping, as GM notes: the note each original drum note
# becomes in asciiband (42 and 46 stay apart: HH x and o).
REGISTER = 24   # semitones: a chord note found this far from the original's pitch still counts
DRUM_NOTE = {pitch: (46 if pitch==46 else asciiband.DRUMS[row]) for pitch,row in midi2ascii.DRUM_MAP.items()}

def note_starts(score,ms_orig,back_parts,ms_back,shift):
    """Per track: (name, compared by, original starts, rendered starts), each
    start a (ms, key, pitch) triple; key is a pitch, a pitch class or a GM
    drum note, and pitch is the note's own (for the register check)."""
    by_name={p['name']:p for p in back_parts}
    out=[]
    for t in score.tracks:
        back=by_name.get(t['name'],{'notes':[]})['notes']
        if t['voicing']=='NOTE':
            chords=defaultdict(list)
            for on,_,pitch,_ in t['notes']: chords[on].append(pitch)
            keep=min if t['kind']=='BASS' else max
            orig=[(ms_orig(on),keep(ps),keep(ps)) for on,ps in chords.items()]
            rend=[(ms_back(on)+shift,pitch,pitch) for on,_,pitch,_ in back]; how='pitch'
        else:
            orig=[(ms_orig(on),pitch%12,pitch) for on,_,pitch,_ in t['notes']]
            rend=[(ms_back(on)+shift,pitch%12,pitch) for on,_,pitch,_ in back]; how='class'
        out.append((t['name'],how,orig,rend))
    orig=[(ms_orig(n[0]),DRUM_NOTE[n[2]],DRUM_NOTE[n[2]]) for d in score.drums for n in d['notes']]
    rend=[(ms_back(n[0])+shift,n[2],n[2]) for p in back_parts if p['channel']==9 for n in p['notes']]
    out.append(('drums','note',orig,rend))
    def once(starts):
        """Two notes an octave apart are one pitch class: count each start
        once, at its lowest pitch (where asciiband puts the chord)."""
        low={}
        for t,k,p in starts:
            key=(round(t,3),k); low[key]=min(p,low.get(key,p))
        return sorted((t,k,p) for (t,k),p in low.items())
    return [(name,how,once(o),once(r)) for name,how,o,r in out]

def match(orig,rend,tolerance,span=REGISTER):
    """How many original starts have a rendered start with the same key
    within tolerance ms and within span semitones of its pitch (each rendered
    start used once), and the largest time error among them."""
    times=defaultdict(list)
    for t,k,p in rend: times[k].append((t,p))
    used=set(); hits=0; worst=0.0
    for t,k,p in orig:
        ts=times.get(k,[]); i=bisect.bisect_left(ts,(t-tolerance,-1))
        while i<len(ts) and ts[i][0]<=t+tolerance:
            if (k,i) not in used and abs(ts[i][1]-p)<=span:
                used.add((k,i)); hits+=1; worst=max(worst,abs(ts[i][0]-t)); break
            i+=1
    return hits,worst

def same(a,b,tolerance):
    """Two map values agree: equal, or for tempos (numbers) within tolerance
    percent of each other."""
    if isinstance(a,float) and isinstance(b,float): return abs(a-b)<=a*tolerance/100
    return a==b

def value_at(changes,t):
    """The value in force at time t in a list of (time, value) changes."""
    i=bisect.bisect_right([x for x,_ in changes],t+0.5)-1
    return changes[i][1] if i>=0 else None

def compare_map(name,orig,rend,start,end,tolerance=0):
    """Compare two (ms, value) change lists from start to end (the last note
    of the original; changes after it play nothing), tempos within tolerance
    percent. Returns (ok, report lines)."""
    times=sorted({t for t,_ in orig+rend if start<=t<end}|{start})
    bad=[(t,value_at(orig,t),value_at(rend,t)) for t in times if not same(value_at(orig,t),value_at(rend,t),tolerance)]
    count=len(midi2ascii.changes([(t,value_at(orig,t)) for t in times]))
    lines=[f'{name}: {"same" if not bad else "DIFFERENT"} ({plural(count,"value")})']
    for t,a,b in bad[:6]:
        lines.append(f'  at {t/1000:8.2f} s   original {a}   rendering {b}')
    if len(bad)>6: lines.append(f'  ... and {len(bad)-6} more')
    return not bad,lines

def plural(n,word): return asciiband.plural(n,word)

def check(orig_data,back_data,tolerance,min_recall,tempo_tolerance=1.0):
    """Compare an original MIDI file with asciiband's rendering of its
    transcription. Returns (passed, report lines, what failed)."""
    score=midi2ascii.Score(orig_data)
    oppq,otempo,ometer,_,_=midi2ascii.read_midi(orig_data)
    bppq,btempo,bmeter,bparts,_=midi2ascii.read_midi(back_data)
    if not bparts: return False,['the rendering has no notes'],['no notes']
    ms_orig=midi2ascii.clock(oppq,otempo); ms_back=midi2ascii.clock(bppq,btempo)
    # The rendering starts at the first bar midi2ascii kept: line the two
    # files up on that bar's downbeat.
    start=ms_orig(score.bar[0]['tick'])
    end=max(ms_orig(n[1]) for t in score.tracks+score.drums for n in t['notes'])
    shift=start
    ok=True; why=[]
    lines=[f"{'track':10} {'by':6} {'notes':>6} {'found':>6} {'recall':>7} {'worst ms':>9}"]
    for name,how,orig,rend in note_starts(score,ms_orig,bparts,ms_back,shift):
        hits,worst=match(orig,rend,tolerance)
        recall=hits/len(orig) if orig else 1.0
        good=recall>=min_recall; ok&=good
        if not good: why.append(f'{name} {recall:.1%}')
        lines.append(f"{name:10} {how:6} {len(orig):6} {hits:6} {recall:7.1%} {worst:9.1f}"
                     +('' if good else '   <- below --min-recall'))
    def meters(m,ms,sh): return midi2ascii.changes([(round(ms(t)+sh,1),v) for t,v in [(0,(4,4))]+m])
    def tempos(m,ms,sh): return midi2ascii.changes([(round(ms(t)+sh,1),round(60e6/us,1)) for t,us in [(0,500000)]+m])
    for name,a,b,tol in (('meter map',meters(ometer,ms_orig,0),meters(bmeter,ms_back,shift),0),
                         ('tempo map',tempos(otempo,ms_orig,0),tempos(btempo,ms_back,shift),tempo_tolerance)):
        good,more=compare_map(name,a,b,round(start,1),end,tol); ok&=good; lines+=more
        if not good: why.append(name)
    return ok,lines,why

def pipeline(path,bars,grid,keep):
    """(original MIDI, rendered MIDI) for one input: a .txt score is rendered
    first; the MIDI is transcribed (never from an --embed score), and the
    transcription rendered. With keep, the files made are written there."""
    if path.suffix.lower()=='.txt':
        orig=asciiband.render(path.read_text())
    else: orig=path.read_bytes()
    text=midi2ascii.Score(orig,bars,grid).render(path.stem+'.mid')
    back=asciiband.render(text)
    if keep:
        keep.mkdir(parents=True,exist_ok=True)
        if path.suffix.lower()=='.txt': (keep/f'{path.stem}.mid').write_bytes(orig)
        (keep/f'{path.stem}.t.txt').write_text(text)
        (keep/f'{path.stem}.t.mid').write_bytes(back)
    return orig,back

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__.split('\n\n')[0].replace('\n',' '),
        epilog=__doc__[__doc__.index('What is compared'):],formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('files',nargs='+',type=Path,help='scores (.txt) or MIDI files (.mid) to check')
    p.add_argument('--pair',action='store_true',help='the two files are an original MIDI file and a rendering of its transcription: compare them')
    p.add_argument('--tolerance',type=float,default=60,metavar='MS',
        help='how far (ms) a rendered note may be from the original (default 60: allows strums)')
    p.add_argument('--tempo-tolerance',type=float,default=1,metavar='PERCENT',
        help='how far a tempo may be from the original\'s (default 1: midi2ascii averages tempo wobble)')
    p.add_argument('--min-recall',type=float,default=99,metavar='PERCENT',
        help='least share of a track\'s notes that must be found (default 99)')
    p.add_argument('--bars',type=int,default=4,help='passed to midi2ascii (default 4)')
    p.add_argument('--grid',type=Fraction,help='passed to midi2ascii, e.g. 1/16')
    p.add_argument('--keep',type=Path,metavar='DIR',help='write the transcribed score and MIDI files here')
    p.add_argument('-q','--quiet',action='store_true',help='one line per file')
    a=p.parse_args(argv)
    if a.pair and len(a.files)!=2: p.error('--pair takes exactly two MIDI files')
    if a.bars<1: p.error('--bars must be at least 1')
    jobs=[(a.files[0],None)] if a.pair else [(f,None) for f in a.files]
    failed=0
    for path,_ in jobs:
        try:
            if a.pair: orig,back=a.files[0].read_bytes(),a.files[1].read_bytes()
            else: orig,back=pipeline(path,a.bars,a.grid,a.keep)
            ok,lines,why=check(orig,back,a.tolerance,a.min_recall/100,a.tempo_tolerance)
        except (ValueError,OSError,IndexError) as e:
            ok,lines,why=False,[f'error: {e}'],[f'error: {e}']
        failed+=not ok
        label=f'{a.files[0]} vs {a.files[1]}' if a.pair else str(path)
        if a.quiet: print(f'{"PASS" if ok else "FAIL"}  {label}'+('' if ok else f'  ({", ".join(why)})'))
        else: print(f'== {label}',*lines,'PASS' if ok else 'FAIL','',sep='\n')
    if len(jobs)>1: print(f'{len(jobs)-failed} of {len(jobs)} passed')
    return 1 if failed else 0

if __name__=='__main__':
    sys.exit(main())
