"""Print the Red Eye lyric sheet and its ElevenLabs budget from vocals.json, and check the lyrics.

usage: python3 sheet.py [vocals.json] > LYRICS.md

Checks (from the pre-generation gate): no real artist or label names anywhere, no slurs ever, profanity only
on an album marked explicit (each such line keeps its clean version for radio edits), every
voice used is defined, every line has a take count. Credits are estimated per character per take, tags
included, since ElevenLabs bills the text it is sent: one for eleven_v3 and eleven_v4, half for eleven_v4_turbo.
"""
import json, re, sys

BLOCKED = ['dre', 'tupac', '2pac', 'pac', 'jay-z', 'jay z', 'hov', 'jigga', 'snoop', 'nate dogg', 'death row',
           'roc-a-fella', 'aftermath', 'makaveli', 'thug life', 'westside', 'brooklyn', 'compton', 'marcy']
PROFANITY = ['fuck', 'fucking', 'motherfucker', 'motherfuckers', 'shit', 'damn', 'hell', 'ass']
SLURS = ['nigga', 'nigger', 'bitch', 'bitches', 'hoe', 'hoes', 'whore', 'slut', 'faggot', 'fag', 'retard']
RATE = {'eleven_v4_turbo': 0.5}
PARTS = {'tag': 'Producer tag', 'hook': 'Hook', 'talkbox': 'Talkbox', 'build': 'Build', 'drop': 'Drop',
         'adlib': 'Ad-lib', 'bars': 'Bars', 'skit': 'Skit'}


def words(text):
    return re.findall(r"[a-z0-9'\-]+", re.sub(r'\[[^\]]*\]', ' ', text.lower()))


def main(path):
    d = json.load(open(path))
    problems, total, by_part, counts, by_round = [], 0, {}, {'explicit': 0}, {}
    out = [f"# {d['album']}: lyric sheet\n",
           "Everything ElevenLabs will voice, by track. Tags in [brackets] set the delivery; "
           "they are not sung. Credits: one per character per take.\n"]

    def line_md(ln, n=None):
        nonlocal total
        ln = {'part': 'tag', **ln}
        if ln['voice'] not in d['voices']:
            problems.append(f"{n}: unknown voice {ln['voice']}")
        rate = RATE.get(ln.get('model'), 1.0)
        cost = round((len(ln['text']) * ln['takes'] + len('[sings] ' + ln['text']) * ln.get('sing', 0)) * rate)
        total += cost
        by_round[ln.get('round', 1)] = by_round.get(ln.get('round', 1), 0) + cost
        by_part[ln['part']] = by_part.get(ln['part'], 0) + cost
        w = words(ln['text'])
        for b in BLOCKED:
            if re.search(r'(?<![a-z])' + re.escape(b) + r'(?![a-z])', ' '.join(w)):
                problems.append(f"{n}: names '{b}'")
        for e in SLURS:
            if e in w:
                problems.append(f"{n}: slur '{e}'")
        swears = [e for e in PROFANITY if e in w]
        if swears and not d.get('explicit'):
            problems.append(f"{n}: explicit {swears} on a clean album")
        if swears and not ln.get('clean'):
            problems.append(f"{n}: explicit line without a clean version")
        counts['explicit'] += bool(swears)
        takes = f"{ln['takes']} + {ln['sing']} sung" if ln.get('sing') else ln['takes']
        clean = f"<br>*clean: {ln['clean']}*" if ln.get('clean') else ''
        return f"| {PARTS[ln['part']]} | {ln['voice']} | {ln['text']}{clean} | {ln.get('use', '')} | {takes} | {cost} |"

    head = "| Part | Voice | Line | Where it goes | Takes | Credits |\n|---|---|---|---|---|---|"
    out += ["## Producer tags\n", head] + [line_md(t, 'tags') for t in d['tags']] + [""]
    out += ["## The ad-lib bank\n", "Short, hard and ours, shared by every track. Stacked crew A + crew B, doubled, "
            "with an octave-down copy underneath for weight.\n", head] + [line_md(t, 'bank') for t in d.get('bank', [])] + [""]
    for i, t in enumerate([t for t in d['tracks'] if not t.get('cut')], 1):
        out.append(f"## {i:02d} · {t['title']}\n")
        out.append(f"*{t['time']} · {t['place']}* · {t['style']} · {t['bpm']} BPM · {t['key']}\n")
        hooks = [l for l in t['lines'] if l['part'] == 'hook' and l['voice'] == 'her']
        for h in hooks:
            body = re.sub(r'\[[^\]]*\]\s*', '', h['text'])
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-Z\'"])', body) if s.strip()]
            out.append('> ' + '  \n> '.join(sentences) + '\n')
        out += [head] + [line_md(l, t['title']) for l in t['lines']] + [""]
    out.append("## Budget\n")
    out.append("| Part | Credits |\n|---|---|")
    for p, c in sorted(by_part.items(), key=lambda kv: -kv[1]):
        out.append(f"| {PARTS[p]} | {c:,} |")
    out.append(f"| **All takes** | **{total:,}** |\n")
    for r in sorted(by_round):
        if r > 1:
            out.append(f"Round {r} on its own: **{by_round[r]:,}** credits.\n")
    out.append(f"With a 25% allowance for retakes: about **{round(total * 1.25, -2):,.0f}** credits.\n")
    out.append("## Checks\n")
    out.append("- " + ("\n- ".join(problems) if problems else
                       f"No real artist or label names, no slurs, every voice defined. {counts['explicit']} explicit "
                       "lines, each with its clean version."))
    print('\n'.join(out))
    print(f"credits {total}, with retakes {round(total * 1.25)}; by round {by_round}; problems {len(problems)}", file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'vocals.json')
