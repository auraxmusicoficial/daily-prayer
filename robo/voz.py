"""Voz do narrador: Kokoro (código aberto, licença Apache 2.0), voz masculina americana "am_michael".
Corre dentro del propio robot (CPU del GitHub), sin clave, sin límite diario y sin depender de Google.
Tratamento: um pouco mais lenta e grave, corpo nos graves e eco leve (estilo oração)."""
import os, re, urllib.request
from pathlib import Path
from comum import run

VOZ = "am_michael"
CACHE = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache" / "kokoro"))
ARQ = {"kokoro.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
       "voices.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"}
TRATAMENTO = "asetrate=24000*0.97,aresample=24000,bass=g=3:f=120,aecho=0.8:0.6:60:0.15,loudnorm=I=-16:TP=-1.5"
_k = None


def modelo():
    global _k
    if _k is None:
        CACHE.mkdir(parents=True, exist_ok=True)
        for nome, url in ARQ.items():
            if not (CACHE / nome).exists():
                urllib.request.urlretrieve(url, CACHE / nome)
        from kokoro_onnx import Kokoro
        _k = Kokoro(str(CACHE / "kokoro.onnx"), str(CACHE / "voices.bin"))
    return _k


def falar(texto, saida):
    import numpy as np, soundfile as sf
    saida = Path(saida); bruto = saida.with_suffix(".raw.wav")
    k = modelo()
    partes, sr = [], 24000
    # fala frase a frase (mais estável) com pausas naturais; "..." vira pausa maior
    for trecho in [t.strip() for t in re.split(r"(?<=[.!?…])\s+", texto.replace("...", "… ")) if t.strip()]:
        a, sr = k.create(trecho, voice=VOZ, speed=0.88, lang="en-us")
        partes += [a, np.zeros(int(sr * (0.55 if trecho.endswith("…") else 0.35)), dtype=a.dtype)]
    sf.write(bruto, np.concatenate(partes), sr)
    run(["ffmpeg", "-y", "-v", "error", "-i", bruto, "-af", TRATAMENTO, "-ar", "44100", saida])
    bruto.unlink(missing_ok=True)
    return saida


if __name__ == "__main__":
    falar("If your heart is tired today... this prayer is for you. Lord, give me peace. Amen.", "/tmp/teste_voz.wav")
