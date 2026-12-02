#  Blank lines are ignored
#  Lines starting with # are comments

#  Songs are made up of sections.  Sections have names:
SECTION VERSE

# now defining section "VERSE".  Any and all time sig, tempo, velocites can be defined
# here:
BPM: 110

#  ... followed by the instrument lines.  We kept the drum pieces together
# for style; not mandatory
HH     | x x x x x x x x    | x x x x x x x . | . x x x x x x x | x x x x x x x x |
CRASH  | x . . . . . . .    | . . . . . . . x | . . . . . . . . | . . . . . . . . | 
SNARE  | . . x . . . x .    | . . x . . . x . | . . x . . . x . | . . x . . . x . |
KICK   | x . . . x . . .    | . x . . x . . . | . x . . x . . . | . x . . x x . . |

BASS   | E1 - . . E . . G#  | - . . . G# . . B      | - . . . B . . F# | - . . . F# . . . |

GUITAR | E5 . E . E E . G#m | - . G#m . G#m G#m . B | - . B . B B . F# | - . F# . F# F# . . |

#  Note how we can easily comment out an instrument!
#ORGAN | E4 - - - - - - G#m | - - - - - - - B | - - - - - - - F# | - - - - - - - . |

END SECTION


SECTION CHORUS

#  Bump the tempo slightly to create urgency:
BPM: 112

RIDE   | x x x x x x x x    | x x x x x x x x | x x x x x x x x | x x x x x x x x |

CRASH  | x . . . . . . .    | . . . . . . . . | x . . . . . . . | . . . . . . . . | 

SNARE  | . . x . . . x .    | . . x . . . x . | . . x . . . x . | . . x . . . x . |

KICK   | x . . . x . . .    | x . . . x . . . | x . . . x . . .    | x . . . x . . . |

BASS   | E1 E E E F# F# F# F# | G# G# G# G# B B B B | E E E E F# F# F# F# | G# G# G# G# B B B B |

END SECTION


#  Fancy: Section "ROUND1" is a composite of other sections!
SECTION ROUND1 VERSE REPEAT 2, CHORUS

#  Composites made up of other composites.  This one "expands" to
#  VERSE, VERSE, CHORUS, VERSE, VERSE, CHORUS,  CHORUS  (extra repeat CHORUS)
SECTION SONG ROUND1 REPEAT 2, CHORUS

#  Not sure about rules and verbs that say "OK, this is all the definition
#  you need; you can assembly the MIDI now..."
PLAY SONG


