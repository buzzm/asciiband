#  Global start: 110
BPM: 110

SECTION VERSE
# No BPM here
...
END SECTION

SECTION CHORUS
# +2 off global
...
# at end of section, +2 is reverted.
END SECTION

SECTION ROUND1 VERSE * 2, CHORUS

PLAY ROUND1
#  Bump GLOBAL BPM by 1
BPM: +1  
PLAY ROUND1
# Get ready for final chorus:
BPM: +1  
VELOCITY.KICK: +2
PLAY CHORUS

