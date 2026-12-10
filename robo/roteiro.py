"""Script of the prayer (free AI: Groq). American English.
Formato que fazia o canal crescer: oração direcionada a quem assiste, gentil, pedindo o nome de alguém nos comentários."""
import json, random, re
from comum import EST, ler, salvar
from ia import gerar

# (prayer name — becomes the title and is what people search for, theme for the AI)
ORACIONES = [("Prayer for Anxiety", "anxiety and racing thoughts"), ("Prayer for When You Feel Alone", "loneliness"),
             ("Prayer for the Exhausted Mom", "tired mothers carrying everything"), ("Prayer for Financial Stress", "bills, debt and provision"),
             ("Prayer for My Marriage", "a marriage going through a hard season"), ("Prayer for My Children", "protection and guidance for children"),
             ("Prayer for Healing", "sickness and healing"), ("Prayer for a Fresh Start", "starting over after failure"),
             ("Prayer for Peace of Mind", "overthinking and worry"), ("Prayer for Strength at Work", "stress and burnout at work"),
             ("Prayer for a Broken Heart", "grief, heartbreak and loss"), ("Prayer for Protection", "protection for home and family"),
             ("Prayer for Direction", "big decisions and God's guidance"), ("Prayer of Gratitude", "gratitude for small things"),
             ("Prayer for a Prodigal Child", "a child who walked away"), ("Prayer for Rest", "weariness and rest in God"),
             ("Prayer Against Fear", "fear of the future"), ("Prayer for a New Job", "unemployment and job search"),
             ("Prayer for Forgiveness", "forgiving and being forgiven"), ("Prayer for Hope", "hope in a dark season")]
ORACOES = ORACIONES
NOITE = [("Prayer for Peaceful Sleep", "restful sleep"), ("Night Prayer", "giving the day to God and resting"),
         ("Prayer to Calm the Mind", "peace of mind before sleep"), ("Night Prayer for Protection", "protection through the night")]
PERIODO = {"manha": ("this morning", "good morning"), "tarde": ("this afternoon", "good afternoon"), "noite": ("tonight", "good evening")}

SISTEMA = """You write short prayer videos (Shorts of 40 to 50 seconds) for the Christian channel "Father's Embrace", in natural AMERICAN ENGLISH.
The speaker is a NARRATOR who prays for the viewer (NEVER speak as if you were Jesus or God in the first person).
Tone: gentle, warm, real, like a friend who prays for you; never aggressive, never promises of healing or money, no fear, no guilt,
no pressure ("type amen or...", "if you scroll past...", "share or...") — that kind of manipulation is forbidden.
Every video must feel handmade and different from the last one: specific details of real life, not generic church phrases.
Rules:
- The FIRST sentence is the hook: at most 10 words, speaks straight to the viewer's exact situation (e.g. "If your test results come tomorrow, stay one minute.").
  Never open with "Have you ever", "Are you feeling", "Good morning/afternoon/evening".
- Quote in your own words ONE Bible verse, with the reference IN WORDS (e.g. "as Psalm twenty-three says").
- Short spoken sentences with pauses (use ellipses ... ). No emojis. Numbers in words.
- End with "Amen" and then ONE short closing line with ONE call to action, the one given in the request. Never "goodbye", "thanks for watching".
"""

FORMATOS = {
    "momento": "A prayer for ONE very specific moment: {x}. Name the moment in the first sentence, describe it with 1 or 2 concrete details "
               "(what the person sees, holds or feels), then pray for exactly that.",
    "versiculo": "Take ONE Bible verse that speaks to {x}. Say what it means in plain words with one image from everyday life, then a short prayer built on it.",
    "pergunta": "Ask the viewer ONE honest question about {x} that people really want to answer in the comments (not yes/no), share one sentence of hope, "
                "then pray briefly for everyone who will answer.",
    "bencao": "Speak a blessing over the viewer for {x} (\"May you...\", \"I pray that...\"), concrete and warm, like someone laying a hand on their shoulder.",
}
MOMENTOS = ["the night before a job interview", "waiting for medical test results", "driving to a job you dread", "lying awake at three a.m.",
            "right before a difficult conversation", "sitting in a hospital waiting room", "after an argument with someone you love",
            "the night before surgery", "when the rent is due and the account is almost empty", "the first day at a new job",
            "missing someone who passed away", "studying the night before an exam", "when your teenager stops talking to you",
            "a lunch break on a terrible workday", "a Monday morning that already feels heavy", "caring for an aging parent",
            "the end of a long night shift", "the first week in a new city", "folding laundry with a tired heart", "waiting for a phone call that matters",
            "putting your kids to bed after a hard day", "sitting in the car before walking into the house", "a birthday that feels lonely",
            "watching the bills on the kitchen table", "the drive home after bad news", "the first Christmas without someone",
            "the busy days before Christmas", "a quiet December night", "the last days of the year", "starting the new year afraid"]
TEMAS_CURTOS = ["anxiety", "loneliness", "a tired mother", "money worries", "a hard season in marriage", "your children", "healing", "starting over",
                "overthinking", "burnout at work", "a broken heart", "protection for your home", "a big decision", "gratitude", "a child who walked away",
                "rest", "fear of the future", "finding a job", "forgiveness", "hope in a dark season", "the peace of Christmas", "a new year"]
CTAS = {"momento": ["invite them to write in the comments the moment they are facing, so others can pray too",
                    "invite them to send this to the one person who is living this right now"],
        "versiculo": ["invite them to save this verse for the day they need it", "invite them to write the verse in the comments to make it theirs"],
        "pergunta": ["remind them to answer the question in the comments; we will pray for every answer"],
        "bencao": ["invite them to follow the channel to receive tomorrow's blessing", "invite them to write their name in the comments to receive this blessing"]}
PROIBIDO_TIT = re.compile(r"find (calm|peace|rest|comfort|strength)|this prayer is for you|with this prayer|pray this with me|in his arms|a gentle prayer|a prayer for", re.I)
GANCHOS = ["a short, direct statement about the exact situation (e.g. 'Tomorrow they call your name in that waiting room.')",
           "a tiny concrete scene with one object (e.g. 'Your phone is face down on the table... and you keep checking it.')",
           "a short question that is NOT 'have you ever' or 'are you' (e.g. 'Who taught you that you have to carry this alone?')",
           "a surprising truth from the verse said in plain words (e.g. 'God never asked you to have it all figured out.')",
           "speaking to them like a friend sitting next to them (e.g. 'Hey... I know today was a lot.')"]


def _recentes():
    return [p.get("titulo", "") for p in ler(EST / "publicacoes.json", [])[-20:]]


def escolher_tema(periodo):
    usados = ler(EST / "temas_usados.json", [])
    fmts = [f for f in FORMATOS if f not in usados[-2:]] or list(FORMATOS)
    fmt = random.choice(fmts)
    base = MOMENTOS if fmt == "momento" else TEMAS_CURTOS
    livres = [x for x in base if x not in usados[-30:]] or base
    x = random.choice(livres)
    salvar(EST / "temas_usados.json", (usados + [fmt, x])[-80:])
    return fmt, x


def criar(periodo="manha", tema=None, palavras=(90, 118)):
    fmt, x = tema if isinstance(tema, tuple) else escolher_tema(periodo)
    quando, _ = PERIODO[periodo]
    cta = random.choice(CTAS[fmt]); gancho = random.choice(GANCHOS)
    recentes = _recentes()
    aberturas = ler(EST / "aberturas.json", [])
    pedido = f"""FORMAT: {FORMATOS[fmt].format(x=x)}
It will be published {quando}. Call to action at the end: {cta}.
Hook style for the first sentence: {gancho}. Do NOT start with "If you" and never use "pause a moment"/"pause a breath".
Write the SPOKEN text with {palavras[0]} to {palavras[1]} words (about 45 seconds).
Do NOT repeat these recent openings: {json.dumps(aberturas[-10:], ensure_ascii=False)}
The title must NOT look like these recent titles (different structure, different words): {json.dumps(recentes, ensure_ascii=False)}
Answer only in JSON (all in English):
{{"titulo": "4 to 9 words, specific to THIS video, curiosity or emotion, written like a real person would (no clickbait in capitals, no template)",
 "tela_final": "the same call to action, written for the screen, up to 7 words (e.g. 'Write your moment below', 'Save this verse')",
 "versiculo_ref": "ONLY with numbers, e.g. Psalm 23:1",
 "frase_tela": "the main idea in up to 10 words, in your own words",
 "texto": "spoken text",
 "descricao": "2 lines for the description",
 "hashtags": ["#prayer", "... 4 to 6 total, specific to the theme"]}}"""
    for tentativa in range(5):
        r = json.loads(gerar(pedido, sistema=SISTEMA, json_saida=True))
        txt = r.get("texto", "").strip(); low = txt.lower(); tit = r.get("titulo", "")
        n = len(txt.split()); problemas = []
        if n < palavras[0] - 8 or n > palavras[1] + 12:
            problemas.append(f"the spoken text must have {palavras[0]} to {palavras[1]} words (it has {n})")
        primeira = re.split(r"(?<=[.!?…])\s", txt)[0]
        if len(primeira.split()) > 12 or low.startswith(("have you ever", "are you feeling", "good morning", "good afternoon", "good evening")):
            problemas.append("the first sentence must be a hook of at most 10 words, without 'have you ever'/'are you feeling'/greetings")
        if PROIBIDO_TIT.search(tit):
            problemas.append("the title uses a worn-out template phrase; write a fresh, specific title")
        rec = [t.lower() for t in recentes]
        if any(" ".join(tit.lower().split()[:2]) == " ".join(t.split()[:2]) for t in rec):
            problemas.append("the title starts like a recent title; change it")
        if re.search(r"\d", txt):
            problemas.append("write every number and Bible reference IN WORDS in the spoken text (e.g. 'First Corinthians thirteen')")
        depois = low.rsplit("amen", 1)[-1] if "amen" in low else ""
        if len(depois.split()) < 4:
            problemas.append("after 'Amen' add ONE short closing line with the call to action given")
        if low.startswith("if you") or re.search(r"pause (a|for a) (moment|breath|second)", low):
            problemas.append("do not start with 'If you' and do not use 'pause a moment'; use the hook style given")
        if not problemas:   # conferência bíblica: a citação tem que bater com o versículo real
            try:
                ck = json.loads(gerar(f"Bible check. Reference given: {r.get('versiculo_ref')}. Text that paraphrases it: \"{txt}\". "
                                      "Does the paraphrase really match what that exact verse says (any common translation)? "
                                      'Answer JSON: {"ok": true/false, "correct_ref": "the right reference with numbers if you know it, else empty"}',
                                      sistema="You are a careful Bible scholar.", json_saida=True, max_tokens=200))
                if not ck.get("ok"):
                    problemas.append(f"the verse quoted does not match {r.get('versiculo_ref')}"
                                     + (f" (it is {ck['correct_ref']}: use that reference, in the text too)" if ck.get("correct_ref") else "; choose a verse you are sure about"))
            except Exception as e:
                print("conferência bíblica indisponível:", str(e)[:80])
        if "amen" not in low:
            problemas.append("include 'Amen' before the closing line")
        if re.search(r"type amen|scroll past|or else|don't ignore|bad luck", low):
            problemas.append("remove any pressure or manipulation from the call to action")
        if not problemas:
            break
        pedido += "\nATTENTION, redo it: " + "; ".join(problemas) + "."
    salvar(EST / "aberturas.json", (aberturas + [" ".join(r.get("texto", "").split()[:10])])[-30:])
    r.update({"tema": x, "nome_oracao": x, "formato": fmt, "periodo": periodo})
    def _maiuscula(t):
        t = (t or "").strip(); i = next((k for k, c in enumerate(t) if c.isalpha()), None)
        return t if i is None else t[:i] + t[i].upper() + t[i + 1:]
    r["titulo"] = _maiuscula(r.get("titulo")); r["tela_final"] = _maiuscula(r.get("tela_final"))
    r["fim_tela"] = (r.get("tela_final") or "Follow for tomorrow's prayer").strip(" '\"“”")
    return r


if __name__ == "__main__":
    import sys
    print(json.dumps(criar(sys.argv[1] if len(sys.argv) > 1 else "manha"), ensure_ascii=False, indent=1))
