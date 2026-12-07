"""The voice-over: one WAV per spoken line of the score, made with the Kokoro-82M text-to-speech model.

usage: python3 voice.py [voice-name]     (default af_heart; model in ./models from ./get-voice-model.sh; output in output/vo)
Slower than film I (speed 0.82): the lines are invitations, not explanations, and want room around them.
"""
import os, sys
import soundfile as sf
from kokoro_onnx import Kokoro
import score as S

HERE = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1] if len(sys.argv) > 1 else "af_heart"
tts = Kokoro(os.path.join(HERE, "models/kokoro-v1.0.onnx"), os.path.join(HERE, "models/voices-v1.0.bin"))
out = os.path.join(HERE, "output", "vo")
os.makedirs(out, exist_ok=True)
for i, (t0, t1, _, say, _) in enumerate(S.CAPTIONS):
    audio, sr = tts.create(say, voice=name, speed=0.82, lang="en-us")
    sf.write(os.path.join(out, "%02d.wav" % i), audio, sr, subtype="PCM_16")
    flag = "" if len(audio) / sr <= t1 - t0 - 0.1 else "   <-- longer than its slot"
    print("%02d  %.2f s of %.2f  %s%s" % (i, len(audio) / sr, t1 - t0, say, flag))
