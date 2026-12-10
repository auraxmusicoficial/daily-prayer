"""RESPOSTAS AUTOMÁTICAS AOS COMENTÁRIOS — Father's Embrace (em inglês) — acolhedoras e ligadas ao que a pessoa escreveu.
- Responde só comentários sem resposta e que ainda não respondemos (estado/comentarios_respondidos.json).
- Usa os nomes que a pessoa escreveu; nunca promete cura, não dá conselho médico/financeiro, não fala como Jesus/Deus,
  sem links e sem pedir nada.
- Sinal de risco de suicídio/autolesão: NÃO responde sozinho — avisa o Felipe no celular (ntfy) com o link.
- Spam, ofensa ou propaganda: pula.
(Curtir/coração em comentário não existe na API do YouTube.)"""
import json, os, re, time, urllib.parse, urllib.request
from comum import EST, ler, salvar
from ia import gerar
from youtube import token

RISCO = re.compile(r"me matar|tirar (a )?minha (pr[oó]pria )?vida|n[aã]o quero mais viver|quero morrer|suic[ií]d|acabar com (a )?minha vida|"
                   r"me cortar|automutila|sem vontade de viver|vou sumir de vez|quiero morir|matarme|quitarme la vida|no quiero vivir|acabar con mi vida|suicid|hacerme da[ñn]o|cortarme", re.I)
SISTEMA = """You reply to comments on the Christian prayer channel "Father's Embrace" (YouTube), in natural American English.
The reply comes from the channel team (NEVER speak as if you were Jesus or God in the first person).
Rules:
- Reply TO WHAT THE PERSON WROTE. If they wrote names (theirs or people they want to bless), mention ALL those names.
- Use the "commenter's name" only if it's a real person's name (e.g. "Mary Johnson" -> "Mary"); NEVER write @ or usernames
  with numbers or dashes. If in doubt, don't use a name.
- Tone: loving, warm, simple, like a brother or sister in faith. 1 or 2 short sentences (max 220 characters). You may use 1 emoji (🙏 ❤️ ✨).
- If they asked for prayer about something (health, job, family, grief...), say you are praying with them for it, in your own words.
- NEVER promise healing, a miracle or a result; no medical, financial or legal advice; no links; don't ask for anything (not even to subscribe).
- Vary the beginning ("Amen", "How beautiful", "We're praying", "God bless you"...).
- If the comment is in another language, reply in that language.
- If it's spam, advertising, offensive or unrelated to the channel: reply exactly PULAR.
- If there is any sign the person is thinking of ending their life or harming themselves: reply exactly ALERTA."""


def api(url, dados=None):
    tok = token()
    req = urllib.request.Request(url, json.dumps(dados).encode() if dados else None,
                                 {"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def avisar(msg):
    topico = os.environ.get("NTFY_TOPIC")
    if topico:
        try:
            urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{topico}", msg.encode(), {"Title": "Fathers Embrace - atencao"}), timeout=30)
        except Exception as e:
            print("ntfy falhou:", e)


def pendentes(feitos, limite=300):
    canal = api("https://www.googleapis.com/youtube/v3/channels?part=id&mine=true")["items"][0]["id"]
    out, pagina = [], ""
    while len(out) < limite:
        r = api("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&maxResults=100&order=time"
                f"&allThreadsRelatedToChannelId={canal}" + (f"&pageToken={pagina}" if pagina else ""))
        for it in r.get("items", []):
            s = it["snippet"]; c = s["topLevelComment"]["snippet"]
            if s["totalReplyCount"] == 0 and it["id"] not in feitos and c.get("authorChannelId", {}).get("value") != canal:
                out.append({"id": it["id"], "video": s.get("videoId"), "autor": c.get("authorDisplayName", ""),
                            "texto": re.sub(r"<[^>]+>", " ", c.get("textOriginal") or c.get("textDisplay", "")).strip()})
        pagina = r.get("nextPageToken")
        if not pagina:
            break
    return out, canal


def titulos(ids):
    ids = [i for i in set(ids) if i]; nomes = {}
    for k in range(0, len(ids), 50):
        for v in api("https://www.googleapis.com/youtube/v3/videos?part=snippet&id=" + ",".join(ids[k:k + 50])).get("items", []):
            nomes[v["id"]] = v["snippet"]["title"].split(" 🙏")[0]
    return nomes


POR_DIA = 60   # cota do YouTube: 10.000/dia neste projeto (só deste canal); cada resposta gasta 50, cada vídeo ~1.700


def main(maximo=15):
    from datetime import datetime
    from comum import BRT
    feitos = ler(EST / "comentarios_respondidos.json", [])
    hoje = datetime.now(BRT).strftime("%Y-%m-%d")
    cont = ler(EST / "comentarios_cota.json", {})
    usados_hoje = cont.get(hoje, 0)
    if usados_hoje >= POR_DIA:
        print("limite de respostas de hoje atingido"); return
    lista, canal = pendentes(set(feitos))
    print("comentários sem resposta:", len(lista))
    lista = lista[:min(maximo, POR_DIA - usados_hoje)]   # mais novos primeiro; os antigos vão sendo respondidos aos poucos
    recentes = []
    nomes = titulos([c["video"] for c in lista])
    feitos_agora, alertas = 0, 0
    for c in lista:
        if not c["texto"]:
            feitos.append(c["id"]); continue
        if RISCO.search(c["texto"]):
            avisar(f"⚠️ Comentário que precisa de você (possível risco à vida), NÃO respondi sozinho:\n\"{c['texto'][:300]}\"\n"
                   f"https://www.youtube.com/watch?v={c['video']}&lc={c['id']}\nSugestão: responder com acolhimento e indicar ajuda profissional / linha de crise do país da pessoa.")
            feitos.append(c["id"]); alertas += 1; continue
        nome_bruto = c["autor"].lstrip("@")
        # só passa o nome se parecer nome de pessoa ("Maria Souza" -> "Maria"); apelido de usuário (ex.: brenoreliquia123) fica de fora
        autor = nome_bruto.split()[0] if (" " in nome_bruto and nome_bruto.split()[0].isalpha() and not c["autor"].startswith("@")) else "(sem nome)"
        pedido = (f"Vídeo: \"{nomes.get(c['video'], 'prayer')}\"\nNome de quem comentou: {autor}\n"
                  f"Comentário: \"{c['texto'][:600]}\"\nNão comece igual a estas respostas recentes: {recentes[-4:]}\n"
                  "Escreva só a resposta.")
        try:
            resp = gerar(pedido, sistema=SISTEMA, max_tokens=300).strip().strip('"')
        except Exception as e:
            print("IA falhou:", e); break
        if resp.upper().startswith("ALERTA"):
            avisar(f"⚠️ Comentário delicado, não respondi sozinho:\n\"{c['texto'][:300]}\"\n"
                   f"https://www.youtube.com/watch?v={c['video']}&lc={c['id']}")
            feitos.append(c["id"]); alertas += 1; continue
        if resp.upper().startswith("PULAR") or len(resp) < 3:
            feitos.append(c["id"]); continue
        resp = re.sub(r"@\S+", "", re.sub(r"https?://\S+", "", resp)).replace("  ", " ").strip()[:400]
        try:
            api("https://www.googleapis.com/youtube/v3/comments?part=snippet", {"snippet": {"parentId": c["id"], "textOriginal": resp}})
            feitos.append(c["id"]); feitos_agora += 1; recentes.append(resp[:40])
            print(f"respondido: {c['texto'][:50]!r} -> {resp[:80]!r}")
        except Exception as e:
            print("YouTube recusou:", str(e)[:150])
        time.sleep(4)
    salvar(EST / "comentarios_respondidos.json", feitos[-5000:])
    cont[hoje] = usados_hoje + feitos_agora
    salvar(EST / "comentarios_cota.json", {k: v for k, v in cont.items() if k >= hoje})
    print(f"ok comentários: {feitos_agora} respondidos, {alertas} alertas")


def estatisticas():
    """Números do canal e de cada vídeo (inscritos, visualizações, curtidas) -> estado/estatisticas.json."""
    tk = token(); h = {"Authorization": "Bearer " + tk}
    def get(u):
        return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60))
    ch = get("https://www.googleapis.com/youtube/v3/channels?part=statistics,snippet&mine=true")["items"][0]
    ids = [x["video_id"] for x in (ler(EST / "publicacoes.json", []) + ler(EST / "longas.json", [])) if x.get("video_id")]
    vids = []
    for i in range(0, len(ids), 50):
        r = get("https://www.googleapis.com/youtube/v3/videos?part=statistics,snippet,status,contentDetails&id=" + ",".join(ids[i:i + 50]))
        for v in r.get("items", []):
            st = v.get("statistics", {})
            vids.append({"id": v["id"], "titulo": v["snippet"]["title"][:70], "publicado": v["snippet"].get("publishedAt"),
                         "status": v["status"].get("privacyStatus"), "duracao": v["contentDetails"].get("duration"),
                         "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)), "coment": int(st.get("commentCount", 0))})
    dados = {"canal": ch["snippet"]["title"], "inscritos": ch["statistics"].get("subscriberCount"),
             "views_total": ch["statistics"].get("viewCount"), "videos": ch["statistics"].get("videoCount"), "lista": vids}
    salvar(EST / "estatisticas.json", dados)
    print(f"ESTATISTICAS: {dados['inscritos']} inscritos, {dados['views_total']} views, {len(vids)} vídeos")


if __name__ == "__main__":
    main()
    try:
        estatisticas()
    except Exception as e:
        print("estatísticas falharam:", e)
