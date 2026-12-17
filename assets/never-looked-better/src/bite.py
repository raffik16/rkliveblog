"""Bite Size, track 5: the song /drop plays live, with her "falling in love on the weekend" hook, mastered like the rest.

node bite/render.cjs $NLB_SONGS/bite-size.instrumental.wav    the instrumental, offline, from app/drop/engine
python3 -I bite.py                                             the vocal, the mix and the master
Writes $NLB_SONGS/05-bite-size.wav and .premaster.wav (peaking at -6 dBFS) for export.py.

The vocal is the one sent as bite-size-weekend-looked.mp3: two takes of the saved voice
(../vocals/her_05_bite_size*.mp3), cut by their speech-to-text word times, placed on the song's bars,
with a ping-pong echo and a room. The music ducks under it. Then lib/studio.py's master chain, as for
the other six songs.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import numpy as np  # noqa: E402
import studio  # noqa: E402

SR = 44100
BEAT = 60 / 140
BLOCK = 16 * BEAT
OFFSET = 0.05  # the render starts the song 50 ms into the file
VOCALS = os.path.join(HERE, '..', 'vocals') + os.sep
OUT = os.environ.get('NLB_SONGS', os.path.join(tempfile.gettempdir(), 'never-looked-better-songs')) + os.sep
MASTER = dict(lufs=-7.8, tp=-1.0, glue=(-14, 2.0, 30, 200), clip_db=2.5, mono_hz=110,
              target=dict(upmid=-2.5, air=-6.0))   # bright on purpose, like the drum & bass


def ff_read(path, ch=1):
    cmd = ['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-']
    y = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()
    return y if ch == 1 else y.reshape(-1, ch).T.copy()


def ff_process(x, filters):
    cmd = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-',
           '-af', filters, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-']
    out = subprocess.run(cmd, input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


def fade(y, fade_in=0.004, fade_out=0.04):
    y = y.copy()
    i, o = min(int(fade_in * SR), len(y) // 4), min(int(fade_out * SR), len(y) // 3)
    y[:i] *= np.linspace(0, 1, i)
    y[-o:] *= np.linspace(1, 0, o)
    return y


def peak(x, to=0.9):
    return x / (np.abs(x).max() + 1e-9) * to


def vocal_bus(length):
    take = ff_read(VOCALS + 'her_05_bite_size.mp3')
    # The voice: warm low end trimmed, presence and air lifted, levelled, a little warmth from drive
    chain = ('highpass=f=110,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2.5,'
             'equalizer=f=11000:t=q:w=0.8:g=3,acompressor=threshold=0.1:ratio=4:attack=2:release=90:makeup=2.5')
    voice = np.tanh(1.4 * ff_process(take, chain)) / np.tanh(1.4)
    looked = np.tanh(1.4 * ff_process(ff_read(VOCALS + 'her_05_bite_size_looked.mp3'), chain)) / np.tanh(1.4)

    def clip(a, b, src=voice, **kw):
        """A piece of a take, by its time in the take (speech-to-text word times)"""
        return peak(fade(src[int(a * SR):int(b * SR)], **kw))

    weekend = clip(0.04, 2.55, fade_out=0.25)        # "Falling in love on the weekend."
    weekend_2 = clip(9.34, 11.95, fade_out=0.25)     # the line's second take
    # "Love never looked better", from the second take; its "b" spikes, so the peaks are evened out first
    better = peak(ff_process(clip(3.22, 4.90, src=looked, fade_out=0.08),
                             'alimiter=limit=0.7:attack=1:release=40:level=false:latency=1'))
    with_you = clip(5.62, 6.45, fade_out=0.12)       # "with you,"
    with_only = clip(5.62, 5.97, fade_out=0.05)      # "with-" (cut before "you")
    with_you_end = clip(7.46, 8.45, fade_out=0.2)    # "with you."
    you = fade(voice[int(6.0 * SR):int(6.3 * SR)], fade_out=0.08)  # "you", sung at about Ab3 (MIDI 55.7)
    love_onset = voice[int(3.10 * SR):int(3.10 * SR) + int(0.14 * SR)]  # "Lo-", about F3 (MIDI 53.4)

    # "you" tuned into F minor and up an octave or more, formants moving with it: a vocal chop
    you_ab4 = peak(ff_process(you, 'rubberband=pitch=%.5f' % 2 ** ((68 - 55.7) / 12)))
    you_c5 = peak(ff_process(you, 'rubberband=pitch=%.5f' % 2 ** ((72 - 55.7) / 12)))

    dry = np.zeros((2, length))
    echo_send = np.zeros(length)
    verb_send = np.zeros(length)

    def at(block, beat):
        return block * BLOCK + beat * BEAT

    def place(t, sound, gain, echo=0.0, verb=0.0, pan=0.0, lead=0.0):
        """Put a sound at song time t; `lead` is how far into it the first word starts, so the word lands on the beat"""
        i = int((t - lead + OFFSET) * SR)
        n = min(len(sound), length - i)
        left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        dry[0, i:i + n] += sound[:n] * gain * left * np.sqrt(2)
        dry[1, i:i + n] += sound[:n] * gain * right * np.sqrt(2)
        echo_send[i:i + n] += sound[:n] * gain * echo
        verb_send[i:i + n] += sound[:n] * gain * verb

    scale = [0, 2, 3, 5, 7, 8, 10, 12, 14, 15, 17, 19]   # F minor from F3, in semitones

    def stutter(block, gain):
        """L-l-l-love: four 16ths then eight 32nds, up the scale, into the line"""
        hits = [(6 + k / 4, 1 / 4) for k in range(4)] + [(7 + k / 8, 1 / 8) for k in range(8)]
        for k, (beat, beats) in enumerate(hits):
            rate = 2 ** ((scale[k] - 0.4) / 12)  # "Lo" sits 40 cents above F3
            chop = np.interp(np.arange(0, len(love_onset) - 1, rate), np.arange(len(love_onset)), love_onset)
            chop = fade(chop[:int(beats * BEAT * SR * 0.85)], fade_out=0.008)
            place(at(block, beat), peak(chop), gain * (0.5 + 0.5 * k / (len(hits) - 1)), echo=0.08,
                  pan=(-0.3 if k % 2 else 0.3) * (1 - k / len(hits)))

    # Intro: the line, close and clear, the reverb and echo opening it up
    place(at(1, 0), weekend, 1.1, echo=0.3, verb=0.4, lead=0.08)
    # Build 1: stutter, then the hook, "you" landing just before the two beats of air
    stutter(3, 0.95)
    place(at(3, 8), better, 1.09, echo=0.12, verb=0.25, lead=0.10)
    place(at(3, 12.5), with_you, 1.1, echo=0.55, verb=0.3, lead=0.08)
    # Drop 1: just the tuned chop answering the bass, once every eight bars
    place(at(5, 14.5), you_ab4, 1.24, echo=0.5, verb=0.15)
    place(at(7, 14.5), you_c5, 1.24, echo=0.5, verb=0.15)
    # Break: the whole couplet, exposed, more room around it
    place(at(8, 4), weekend_2, 1.0, echo=0.3, verb=0.55, lead=0.08)
    place(at(9, 8), better, 0.98, echo=0.15, verb=0.5, lead=0.10)
    place(at(9, 12), with_you_end, 1.0, echo=0.45, verb=0.55, lead=0.08)
    # Build 2: the same, but cut off on "with-": the drop finishes the line
    stutter(11, 0.95)
    place(at(11, 8), better, 1.09, echo=0.12, verb=0.25, lead=0.10)
    place(at(11, 12.5), with_only, 1.05, verb=0.35, lead=0.08)
    # Drop 2: the chop again
    place(at(13, 14.5), you_ab4, 1.24, echo=0.5, verb=0.15)
    place(at(14, 14.5), you_c5, 1.24, echo=0.5, verb=0.15)
    # The end: the last word, in the room
    place(at(16, 0) + 0.3, with_you_end, 0.7, echo=0.35, verb=0.75, lead=0.08)

    # Ping-pong echo, dotted eighths, each repeat darker
    echo = np.zeros((2, length))
    delay = int(0.75 * BEAT * SR)
    repeat = echo_send.copy()
    for k in range(1, 7):
        repeat = np.concatenate([np.zeros(delay), repeat[:-delay]]) * 0.48
        repeat = ff_process(repeat, 'lowpass=f=%d,highpass=f=350' % (6000 - 600 * k))
        echo[k % 2] += repeat

    # A long, soft room: about 2.8 s
    rng = np.random.default_rng(11)
    ir_len = int(3.2 * SR)
    decay = np.exp(-np.arange(ir_len) / SR * 6.9 / 2.8)
    ir = [rng.standard_normal(ir_len) * decay for _ in range(2)]
    pre = int(0.03 * SR)
    size = 1 << int(np.ceil(np.log2(length + ir_len + pre)))
    spec = np.fft.rfft(verb_send, size)
    verb = np.stack([np.fft.irfft(spec * np.fft.rfft(np.concatenate([np.zeros(pre), h]), size), size)[:length] for h in ir])
    verb *= 0.6 / (np.abs(verb).max() + 1e-9) * np.abs(verb_send).max()
    verb = np.stack([ff_process(c, 'highpass=f=250,lowpass=f=7500') for c in verb])
    return dry + echo + verb


def duck_and_sum(inst, vox):
    """The music ducks under the voice (as in the /drop mix), then they are summed, in float, with no limiter"""
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, x in (('inst', inst), ('vox', vox)):
            p = os.path.join(d, name + '.wav')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                            '-c:a', 'pcm_f32le', p], input=x.T.astype(np.float32).tobytes(), check=True)
            paths.append(p)
        graph = ('[1:a]asplit=2[vox][key];'
                 '[0:a][key]sidechaincompress=threshold=0.1:ratio=2:attack=4:release=220:knee=4[ducked];'
                 '[ducked][vox]amix=inputs=2:normalize=0[out]')
        out = os.path.join(d, 'mix.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', paths[0], '-i', paths[1], '-filter_complex', graph,
                        '-map', '[out]', '-c:a', 'pcm_f32le', out], check=True)
        return ff_read(out, 2)[:, :inst.shape[1]]


def write(path, y):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le',
                    path], input=np.asarray(y, np.float32).T.copy().tobytes(), check=True)


if __name__ == '__main__':
    inst = ff_read(OUT + 'bite-size.instrumental.wav', 2)
    vox = vocal_bus(inst.shape[1])
    premix = duck_and_sum(inst, vox)
    report = {}
    master = studio.master_chain(premix, **MASTER, report=report)
    write(OUT + '05-bite-size.wav', master)
    write(OUT + '05-bite-size.premaster.wav', premix * (10 ** (-6 / 20) / np.abs(premix).max()))
    print('05-bite-size', ' '.join(f'{k}={v:.1f}' if isinstance(v, float) else f'{k}={v}' for k, v in report.items()))
