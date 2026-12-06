"""Script of the prayer (free AI: Groq). American English.
Formato que fazia o canal crescer: oração direcionada a quem assiste, gentil, pedindo o nome de alguém nos comentários."""
import json, random
from comum import EST, ler, salvar
from ia import gerar

# (prayer name — becomes the title and is what people search for, theme for the AI)
ORACIONES = [("Prayer for Healing", "healing and health of the body"), ("Prayer for Deliverance", "freedom from everything that oppresses"),
             ("Prayer for Open Doors", "doors and paths opened by God"), ("Prayer for My Family", "protection and unity of the family"),
             ("Prayer for Protection", "God's protection during the day and on the road"), ("Prayer for Anxiety", "anxiety and peace of heart"),
             ("Prayer for Financial Breakthrough", "provision, debts and a financial miracle"), ("Prayer of Gratitude", "gratitude to God"),
             ("Prayer for My Children", "children and grandchildren"), ("Prayer for My Marriage", "marriage and home"),
             ("Prayer for Forgiveness", "forgiveness and a new beginning"), ("Prayer for Comfort", "grief, pain and comfort"),
             ("Prayer for Faith", "faith that moves mountains"), ("Prayer for a New Job", "work and employment"),
             ("Prayer for Strength", "strength not to give up"), ("Prayer for Wisdom", "wisdom in decisions"),
             ("Prayer for Hope", "hope in hard days"), ("Prayer Against Fear", "freedom from fear"),
             ("Prayer of God's Love", "God's love that embraces"), ("Prayer for a Miracle", "a miracle in life")]
ORACOES = ORACIONES
NOITE = [("Prayer for Peaceful Sleep", "restful sleep"), ("Night Prayer", "giving the day to God and resting"),
         ("Prayer to Calm the Mind", "peace of mind before sleep"), ("Night Prayer for Protection", "protection through the night")]
PERIODO = {"manha": ("this morning", "good morning"), "tarde": ("this afternoon", "good afternoon"), "noite": ("tonight", "good evening")}

SISTEMA = """You write prayers for the Christian channel "Father's Embrace" (Shorts of ~1min45), in natural AMERICAN ENGLISH.
The speaker is a NARRATOR who prays for the viewer (NEVER speak as if you were Jesus or God in the first person).
Tone: gentle, warm, reverent; never aggressive, never absolute promises of healing or money, no fear or guilt.
Structure:
1) A HOOK in the first 3 seconds tied to a MOMENT OF THE DAY or a real STRUGGLE of the viewer, different every video
   (e.g. "Before you step out today, pause for a moment and pray this with me...", "Before you go to sleep tonight, give it all to God...",
   "If you woke up today with a heavy heart, this prayer is for you...", "Before you start your day, cover your family with this prayer...").
   Say the NAME OF THE PRAYER in the first or second sentence. Do NOT start with "Good morning/afternoon/evening";
   a greeting may appear in the middle, naturally, and only the right one ({saudacao}).
2) a short invitation to write in the comments THEIR NAME and the name of someone they want to bless;
3) the prayer itself, speaking to God ("Lord...", "Father..."), personal and real (tiredness, worries, family, work),
   quoting in your own words ONE Bible verse (reference IN WORDS, e.g. "as Psalm twenty-three says");
4) "Amen";
5) right after the Amen: "If you receive this prayer, type in the comments: '<PHRASE>'" (the PHRASE is short, 3 to 6 words, tied to the
   theme, exactly the same as the frase_comentario field); then ask them to share it with someone who needs it and to SUBSCRIBE to receive
   a prayer every day; the LAST sentence is comforting (e.g. "and remember: you are not walking alone").
   NEVER end with "goodbye", "see you next time" or "thanks for watching".
Short sentences with pauses (use ellipses ... ). No emojis in the spoken text. Write numbers in words."""


def escolher_tema(periodo):
    usados = ler(EST / "temas_usados.json", [])
    base = NOITE + [o for o in ORACIONES if "Fear" in o[0] or "Anxiety" in o[0] or "Comfort" in o[0]] if periodo == "noite" else ORACIONES
    livres = [o for o in base if o[0] not in usados[-14:]] or base
    nome, tema = random.choice(livres)
    salvar(EST / "temas_usados.json", (usados + [nome])[-60:])
    return nome, tema


def criar(periodo="manha", tema=None, palavras=(240, 280)):
    nome, tema = (tema, tema) if isinstance(tema, str) else (tema or escolher_tema(periodo))
    quando, saudacao = PERIODO[periodo]
    aberturas = ler(EST / "aberturas.json", [])
    pedido = f"""Prayer name: {nome}. Theme: {tema}. Time of day: {quando}.
Write the SPOKEN text with {palavras[0]} to {palavras[1]} words (the video lasts ~1min45 with a calm voice).
Do NOT repeat any of these recent openings: {json.dumps(aberturas[-10:], ensure_ascii=False)}
Answer only in JSON (all in English):
{{"titulo": "a title with a promise and emotion, 5 to 10 words, containing the type of prayer, in the style of: 'Before You Sleep Tonight, Say This Prayer for Protection', 'This Prayer Is for Anyone Who Needs Healing Today', 'Before You Leave Home, Pray This Over Your Family'",
 "frase_comentario": "a short phrase of 3 to 6 words the viewer will type in the comments, tied to the theme, e.g. 'Lord, guide my steps', 'I receive Your healing, Amen'",
 "versiculo_ref": "ONLY with numbers, e.g. Psalm 23:1 or Philippians 4:7 (shown on screen)",
 "frase_tela": "the idea of the verse in up to 12 words, in your own words",
 "texto": "spoken text",
 "descricao": "2 lines for the description, with the prayer name",
 "hashtags": ["#prayer", "#god", "#jesus", "... 5 to 7 total, including one with the prayer type"]}}"""
    sistema = SISTEMA.replace("{saudacao}", saudacao)
    errado = [x for p, (q, sd) in PERIODO.items() if p != periodo for x in (q, sd)]
    usadas = {" ".join(a.lower().split()[:5]) for a in aberturas[-10:]}
    primeiras = {a.lower().split()[0] for a in aberturas[-2:] if a.split()}
    for tentativa in range(4):
        r = json.loads(gerar(pedido, sistema=sistema, json_saida=True))
        txt = r.get("texto", "").lower()
        inicio = " ".join(txt.split()[:5])
        problemas = []
        if len(txt.split()) < palavras[0] - 15:
            problemas.append(f"write AT LEAST {palavras[0]} words")
        if any(e in txt for e in errado):
            problemas.append("do not use the greeting of another time of day")
        if txt.startswith(("good morning", "good afternoon", "good evening", "good night")) or inicio in usadas:
            problemas.append("start in a NEW way, tied to the theme, without 'good morning'")
        if "name" not in txt:
            problemas.append("ask for their name and the name of someone they want to bless")
        if "subscrib" not in txt[-400:]:
            problemas.append("at the end ask them to subscribe to the channel")
        fc = (r.get("frase_comentario") or "").lower().strip(" '\"“”.")
        if not fc or fc[:12] not in txt[-600:]:
            problemas.append("missing: after the Amen, 'If you receive this prayer, type in the comments:' with the frase_comentario")
        if not problemas:
            break
        pedido += "\nATTENTION, redo it: " + "; ".join(problemas) + "."
    salvar(EST / "aberturas.json", (aberturas + [" ".join(r.get("texto", "").split()[:12])])[-30:])
    r.update({"tema": tema, "nome_oracao": nome, "periodo": periodo})
    if r.get("frase_comentario"):
        r["fim_tela"] = "Type in the comments:\\N“{}”".format(r["frase_comentario"].strip(" '\"“”."))
    return r


if __name__ == "__main__":
    import sys
    print(json.dumps(criar(sys.argv[1] if len(sys.argv) > 1 else "manha"), ensure_ascii=False, indent=1))
