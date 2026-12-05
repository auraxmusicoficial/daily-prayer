"""Olhos do robô sem Gemini: o modelo Qwen da Groq (mesma chave GROQ_KEY) olha imagens e diz quais servem.
Uso: indices_ok = escolher(arquivos, instrucao)   (manda no máx. 3 imagens por vez, que é o limite desse modelo na Groq)."""
import base64, json, os, time, urllib.error, urllib.request
from pathlib import Path

MODELO = "qwen/qwen3.8-27b"


def _miniatura(arq):
    from PIL import Image
    import io
    im = Image.open(arq).convert("RGB"); im.thumbnail((256, 256))   # imagem menor = menos tokens (limite da Groq: 8.000 tokens/min)
    b = io.BytesIO(); im.save(b, "JPEG", quality=80)
    return base64.b64encode(b.getvalue()).decode()


def escolher(arquivos, instrucao, modo="ok"):
    """modo="ok": devolve os índices APROVADOS; modo="ruins": devolve os índices com defeito.
    Se a Groq falhar, devolve tudo aprovado (ok) / nada ruim (ruins), para não travar o robô."""
    k = os.environ.get("GROQ_KEY")
    if not k or not arquivos:
        return list(range(len(arquivos))) if modo == "ok" else []
    saida = []
    for ini in range(0, len(arquivos), 3):
        lote = arquivos[ini:ini + 3]
        conteudo = [{"type": "text", "text": f"{instrucao}\nThere are {len(lote)} images, index 0..{len(lote) - 1} in order. "
                                             f'Answer JSON only: {{"{modo}": [indexes]}}'}]
        for a in lote:
            try:
                conteudo.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + _miniatura(a)}})
            except Exception:
                conteudo.append({"type": "text", "text": "[image missing]"})
        corpo = {"model": MODELO, "messages": [{"role": "user", "content": conteudo}], "max_tokens": 600, "temperature": 0.1,
                 "response_format": {"type": "json_object"}}
        idx = None
        for tent in range(3):
            try:
                r = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", json.dumps(corpo).encode(),
                                           {"Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "robo-fathers"})
                txt = json.load(urllib.request.urlopen(r, timeout=120))["choices"][0]["message"]["content"]
                idx = [int(i) for i in json.loads(txt).get(modo, []) if 0 <= int(i) < len(lote)]
                break
            except urllib.error.HTTPError as e:
                print("visão (Groq) falhou:", e.code)
                if e.code == 429:
                    time.sleep(40); continue
                break
            except Exception as e:
                print("visão (Groq) falhou:", str(e)[:120]); break
        if idx is None:
            idx = list(range(len(lote))) if modo == "ok" else []
        time.sleep(8)   # espaça os pedidos para não estourar o limite por minuto
        saida += [ini + i for i in idx]
    return saida
