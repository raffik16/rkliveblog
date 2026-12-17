"""Red Eye, round four: Queso's world tour (she names the cheese, the crowd answers with where it's from),
Camembert and Gorgonzola for the roll call, "Around the world!", and the clean lines for the TikTok edit
(the Époisses line without "hell", the sign-off as "Say cheese, everybody!"). Sent once; a file that already
exists is skipped. Same rules as round three (burn_round3.py): eleven_v4_turbo, one take, one tag a line.

usage: python3 -I burn_round4.py <vocals dir> [--dry]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burn_round3 import main  # noqa: E402

FILES = {('her', 'eleven_v4_turbo'): 'her_x13_round4', ('crew_a', 'eleven_v4_turbo'): 'crew_a_x4',
         ('crew_b', 'eleven_v4_turbo'): 'crew_b_x3'}

if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv, 4, FILES)
