"""Original chiptune jingle for the Retrotendo boot (8-bit handheld console style).

Run:  python make_jingle.py   ->  ../sound/retrotendo_jingle.wav  (44.1 kHz, 16 bits, mono, 4.1 s)

Timed on the animation (10 frames/s):
  0.0 - 1.7 s   Pikachu runs: galloping bass, drums, catchy melody (C - F - G)
  1.7 - 2.7 s   he stops, RETROTENDO is written: one rising "beep" per letter (0.1 s each)
  2.7 - 4.1 s   final C major chord with a small cascade of arpeggios
Instruments made as on an 8-bit console: 2 square waves (duty cycles 12.5 % and 25 %),
a triangle wave for the bass, noise for the drums.
"""
import math
import wave
from pathlib import Path

import numpy as np

SR = 44100
T_STOP = 1.7                  # Pikachu stops and RETROTENDO starts being written (frame 17 x 0.1 s)
LENGTH = T_STOP + 2.4
HERE = Path(__file__).parent
OUT = HERE.parent / "sound" / "retrotendo_jingle.wav"
NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def freq(n):
    name, octave = n[:-1], int(n[-1])
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)


track = np.zeros(int(SR * LENGTH))


def envelope(n, attack=0.004, release=0.03, sustain=1.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / attack) * sustain
    end = np.clip((n / SR - t) / release, 0, 1)
    return e * end


def square(f, n, cycle=0.25):
    ph = (np.arange(n) * f / SR) % 1.0
    return np.where(ph < cycle, 1.0, -1.0)


def triangle(f, n):
    ph = (np.arange(n) * f / SR) % 1.0
    return 4 * np.abs(ph - 0.5) - 1


def add(t0, d, signal, vol):
    i = int(t0 * SR)
    n = len(signal)
    track[i:i + n] += signal[: max(0, len(track) - i)] * vol


def play(t0, d, n, inst="square", cycle=0.25, vol=0.2, decay=0.0, vibrato=0.0):
    N = int(d * SR)
    f = freq(n)
    if vibrato:
        f = f * (1 + vibrato * np.sin(2 * math.pi * 6 * np.arange(N) / SR))
        ph = np.cumsum(f / SR) % 1.0
        s = np.where(ph < cycle, 1.0, -1.0)
    else:
        s = square(f, N, cycle) if inst == "square" else triangle(f, N)
    e = envelope(N)
    if decay:
        e *= np.exp(-np.arange(N) / SR * decay)
    add(t0, d, s * e, vol)


rng = np.random.default_rng(8)
NOISE = rng.uniform(-1, 1, SR)


def drum(t0, kind="kick", vol=0.25):
    if kind == "kick":                     # kick drum: diving triangle
        N = int(0.12 * SR)
        f = 140 * np.exp(-np.arange(N) / SR * 30) + 40
        ph = np.cumsum(f / SR) % 1.0
        s = (4 * np.abs(ph - 0.5) - 1) * np.exp(-np.arange(N) / SR * 25)
    elif kind == "snare":
        N = int(0.10 * SR)
        s = NOISE[:N] * np.exp(-np.arange(N) / SR * 30)
    else:                                   # hi-hat: very short noise
        N = int(0.03 * SR)
        s = np.sign(NOISE[:N]) * np.exp(-np.arange(N) / SR * 120) * 0.6
    add(t0, 0, s, vol)


# ---------------------------------------------------------------- 1) the run (0 - 1.7 s), eighth notes of 0.14 s
EIGHTH = T_STOP / 12
bass = ["C3", "C3", "G2", "C3", "F2", "F2", "C3", "F2", "G2", "G2", "D3", "G2"]
for i, n in enumerate(bass):
    play(i * EIGHTH, EIGHTH * 0.9, n, inst="tri", vol=0.32)
melody = [("E5", 1), ("G5", 1), ("C6", 2), ("A5", 1), ("C6", 1), ("F5", 2), ("B5", 1), ("D6", 1), ("G5", 1), ("B5", 1)]
t = 0.0
for n, k in melody:
    play(t, EIGHTH * k * 0.92, n, cycle=0.25, vol=0.13, vibrato=0.004 if k == 2 else 0.0)
    t += EIGHTH * k
arpeggio = ["C5", "E5", "G5", "E5", "C5", "F5", "A5", "F5", "D5", "G5", "B5", "G5"]
for i, n in enumerate(arpeggio):
    play(i * EIGHTH + EIGHTH / 2, 0.07, n, cycle=0.125, vol=0.06)
for i in range(12):
    drum(i * EIGHTH, "kick" if i % 2 == 0 else "snare", vol=0.30 if i % 2 == 0 else 0.16)
    drum(i * EIGHTH + EIGHTH / 2, "hat", vol=0.08)

# ---------------------------------------------------------------- 2) RETROTENDO is written (1.7 - 2.7 s)
scale = ["C5", "D5", "E5", "F5", "G5", "A5", "B5", "C6", "D6", "E6"]
for i, n in enumerate(scale):
    t0 = T_STOP + i * 0.1
    play(t0, 0.07, n, cycle=0.125, vol=0.16)
    play(t0 + 0.05, 0.05, n, cycle=0.125, vol=0.05)          # small echo
play(T_STOP, 1.0, "G2", inst="tri", vol=0.22, decay=1.5)

# ---------------------------------------------------------------- 3) final chord (2.7 - 4.1 s)
for n, v in (("C5", 0.10), ("E5", 0.09), ("G5", 0.09)):
    play(T_STOP + 1.0, 1.35, n, cycle=0.25, vol=v, decay=1.6, vibrato=0.003)
play(T_STOP + 1.0, 1.35, "C6", cycle=0.125, vol=0.07, decay=1.4, vibrato=0.004)
play(T_STOP + 1.0, 1.35, "C3", inst="tri", vol=0.32, decay=1.2)
drum(T_STOP + 1.0, "kick", 0.32); drum(T_STOP + 1.0, "snare", 0.14)
for i, n in enumerate(["C6", "G5", "E5", "C5", "G4"]):
    play(T_STOP + 1.15 + i * 0.07, 0.06, n, cycle=0.125, vol=0.05)

# ---------------------------------------------------------------- normalise and write
track = np.tanh(track * 1.2)                          # slight saturation, like a small speaker
track *= 0.85 / np.max(np.abs(track))
tail = int(0.08 * SR)
track[-tail:] *= np.linspace(1, 0, tail)
with wave.open(str(OUT), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((track * 32767).astype("<i2").tobytes())
print("jingle ->", OUT, f"({LENGTH} s)")
