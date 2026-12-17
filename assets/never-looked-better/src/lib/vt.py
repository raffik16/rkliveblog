"""Vocal tools: read audio, pitch tracking, word times."""
import json, subprocess
import numpy as np
SR = 44100

def read(path, sr=SR, ch=1):
    cmd = ['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', str(ch), '-ar', str(sr), '-']
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()
    return x if ch == 1 else x.reshape(-1, ch).T.copy()

def ff(x, filters, sr=SR):
    cmd = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-',
           '-af', filters, '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-']
    out = subprocess.run(cmd, input=np.asarray(x, np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()

def yin(x, sr=SR, hop=0.01, lo=70, hi=800, thr=0.15):
    """f0 per hop (Hz, nan when unvoiced), YIN difference function"""
    n = 2048; h = int(hop * sr); tmin, tmax = int(sr / hi), int(sr / lo)
    out = []
    for i in range(0, max(1, len(x) - n), h):
        fr = x[i:i + n]
        if np.sqrt(np.mean(fr ** 2)) < 0.008:
            out.append(np.nan); continue
        # difference function via FFT autocorrelation
        w = n // 2
        a = fr[:w + tmax] if len(fr) >= w + tmax else np.pad(fr, (0, w + tmax - len(fr)))
        d = np.array([np.sum((a[:w] - a[t:t + w]) ** 2) for t in range(tmin, tmax)])
        cum = np.cumsum(d) / (np.arange(1, len(d) + 1))
        dn = d / (cum + 1e-12)
        idx = np.where(dn < thr)[0]
        if not len(idx):
            out.append(np.nan); continue
        k = idx[0]
        while k + 1 < len(dn) and dn[k + 1] < dn[k]:
            k += 1
        if 0 < k < len(dn) - 1:  # parabolic refinement
            p = (dn[k - 1] - dn[k + 1]) / (2 * (dn[k - 1] - 2 * dn[k] + dn[k + 1]) + 1e-12)
        else:
            p = 0
        out.append(sr / (tmin + k + p))
    return np.array(out)

def midi(f):
    return 69 + 12 * np.log2(np.asarray(f) / 440.0)

def words(stt_path):
    d = json.load(open(stt_path))
    return [(w['text'], w['start'], w['end']) for w in d.get('words', []) if w.get('type') == 'word']

def lines_from_alignment(path):
    """TTS with-timestamps: split the input text into paragraphs with their start and end time"""
    d = json.load(open(path))
    al = d['alignment']
    chars, st, en = al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']
    text = ''.join(chars)
    out, i = [], 0
    for para in text.split('\n\n'):
        j = i + len(para)
        # skip leading tags and spaces for timing
        idx = [k for k in range(i, j) if chars[k].strip()]
        if idx:
            out.append((para, st[idx[0]], en[idx[-1]]))
        i = j + 2
    return out, (chars, st, en)

def db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)
