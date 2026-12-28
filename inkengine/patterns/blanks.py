"""Fill in the blanks: sentences each with a word left out, and a word bank to choose the words from.

The sentences are Inkline's own, written in each language with the missing word in [brackets] (the shorter ones
for complexity 1-3), or your own: type words (separated by commas or spaces) and Inkline finds a sentence for each
word it has one for (else a plain one: "My word is ___."), or type your own sentences with the word in [brackets],
separated by ; or new lines. How many: 6, 8, 10 or 12. The word bank (on by default) lists the missing words mixed
up, and from complexity 7 two more words that don't fit any gap. Every gap is the same length, so it gives nothing
away. The answer page writes the words in, in grey.

What's typed is checked as other text fields are: control and direction-changing characters taken out, a word up to
20 characters, a sentence up to 140, a list up to 600 (page.LENGTHS).
"""

import re
import unicodedata

from .. import i18n, words_ko, words_zh
from ..i18n import tr
from ..listsep import COMMAS, SEMICOLONS
from ..rng import pick

SOURCES = {"sentences": "Inkline's sentences", "custom": "Your words"}
COUNTS = [(6, "6"), (8, "8"), (10, "10"), (12, "12")]
MAX_TEXT = 600
MAX_WORD = 20
MAX_SENTENCE = 140
GAP = re.compile(r"\[([^\[\]]+)\]")

SENTENCES = {
    "en": ["The [cat] sat on the mat.", "I can [see] a big red bus.", "We [play] in the park after school.",
           "The [sun] is hot today.", "My dog likes to [run] fast.", "She put on her [coat] because it was cold.",
           "A [fish] swims in the pond.", "Please [help] me carry the box.", "The bird built a [nest] in the tree.",
           "I [like] to eat apples.", "He went to [sleep] at eight o'clock.", "The baby is very [happy] today.",
           "We read a [book] about dragons.", "Can you [jump] over the puddle?", "The [frog] hopped onto a lily pad.",
           "My friend gave me a [present] for my birthday.", "It started to [rain], so we went inside.",
           "The [farmer] milks the cows every morning.", "I brush my [teeth] before bed.",
           "The old castle was [dark] and full of cobwebs.", "We need [water] to grow the seeds.",
           "The rabbit hid [under] the bush.", "There are seven days in a [week].",
           "The children [laughed] at the funny clown."],
    "es": ["El [gato] duerme en el sofá.", "Puedo [ver] un autobús rojo.", "Jugamos en el [parque] después del cole.",
           "Hoy el [sol] calienta mucho.", "A mi perro le gusta [correr].", "Se puso el [abrigo] porque hacía frío.",
           "Un [pez] nada en el estanque.", "Por favor, [ayúdame] con la caja.", "El pájaro hizo un [nido] en el árbol.",
           "Me [gusta] comer manzanas.", "Se fue a [dormir] a las ocho.", "El bebé está muy [contento] hoy.",
           "Leímos un [libro] de dragones.", "¿Puedes [saltar] el charco?", "La [rana] saltó a una hoja.",
           "Mi amiga me dio un [regalo] por mi cumpleaños.", "Empezó a [llover] y entramos en casa.",
           "El [granjero] ordeña las vacas cada mañana.", "Me lavo los [dientes] antes de dormir.",
           "El castillo viejo estaba [oscuro] y lleno de telarañas.", "Las semillas necesitan [agua] para crecer.",
           "El conejo se escondió [debajo] del arbusto.", "Una [semana] tiene siete días.",
           "Los niños se [rieron] con el payaso."],
    "fr": ["Le [chat] dort sur le canapé.", "Je [vois] un grand bus rouge.", "Nous jouons au [parc] après l'école.",
           "Le [soleil] est chaud aujourd'hui.", "Mon chien aime [courir] vite.", "Elle a mis son [manteau] car il faisait froid.",
           "Un [poisson] nage dans la mare.", "Peux-tu m'[aider] à porter la boîte ?", "L'oiseau a fait un [nid] dans l'arbre.",
           "J'[aime] manger des pommes.", "Il est allé [dormir] à huit heures.", "Le bébé est très [content] aujourd'hui.",
           "Nous avons lu un [livre] sur les dragons.", "Peux-tu [sauter] par-dessus la flaque ?",
           "La [grenouille] a sauté sur une feuille.", "Mon amie m'a offert un [cadeau] pour mon anniversaire.",
           "Il s'est mis à [pleuvoir], alors nous sommes rentrés.", "Le [fermier] trait les vaches chaque matin.",
           "Je me brosse les [dents] avant de dormir.", "Le vieux château était [sombre] et plein de toiles d'araignée.",
           "Les graines ont besoin d'[eau] pour pousser.", "Le lapin s'est caché [sous] le buisson.",
           "Il y a sept jours dans une [semaine].", "Les enfants ont [ri] devant le clown."],
    "pt": ["O [gato] dorme no sofá.", "Eu [vejo] um ônibus vermelho.", "Brincamos no [parque] depois da escola.",
           "Hoje o [sol] está quente.", "Meu cachorro gosta de [correr].", "Ela vestiu o [casaco] porque estava frio.",
           "Um [peixe] nada no lago.", "Por favor, me [ajude] com a caixa.", "O passarinho fez um [ninho] na árvore.",
           "Eu [gosto] de comer maçã.", "Ele foi [dormir] às oito horas.", "O bebê está muito [feliz] hoje.",
           "Lemos um [livro] sobre dragões.", "Você consegue [pular] a poça?", "O [sapo] pulou numa folha.",
           "Minha amiga me deu um [presente] de aniversário.", "Começou a [chover] e entramos em casa.",
           "O [fazendeiro] ordenha as vacas toda manhã.", "Eu escovo os [dentes] antes de dormir.",
           "O castelo velho estava [escuro] e cheio de teias.", "As sementes precisam de [água] para crescer.",
           "O coelho se escondeu [debaixo] do arbusto.", "Uma [semana] tem sete dias.",
           "As crianças [riram] do palhaço."],
    "de": ["Die [Katze] schläft auf dem Sofa.", "Ich [sehe] einen roten Bus.", "Nach der Schule spielen wir im [Park].",
           "Heute scheint die [Sonne].", "Mein Hund kann schnell [rennen].", "Sie zog ihre [Jacke] an, weil es kalt war.",
           "Ein [Fisch] schwimmt im Teich.", "Kannst du mir mit der Kiste [helfen]?", "Der Vogel baut ein [Nest] im Baum.",
           "Ich [esse] gern Äpfel.", "Er ging um acht Uhr [schlafen].", "Das Baby ist heute sehr [fröhlich].",
           "Wir lesen ein [Buch] über Drachen.", "Kannst du über die Pfütze [springen]?", "Der [Frosch] hüpft auf ein Blatt.",
           "Meine Freundin hat mir ein [Geschenk] zum Geburtstag gegeben.", "Es fing an zu [regnen], also gingen wir hinein.",
           "Der [Bauer] melkt jeden Morgen die Kühe.", "Vor dem Schlafen putze ich mir die [Zähne].",
           "Die alte Burg war [dunkel] und voller Spinnweben.", "Die Samen brauchen [Wasser], um zu wachsen.",
           "Der Hase versteckte sich [unter] dem Busch.", "Eine [Woche] hat sieben Tage.",
           "Die Kinder [lachten] über den Clown."],
    "it": ["Il [gatto] dorme sul divano.", "Io [vedo] un autobus rosso.", "Giochiamo al [parco] dopo la scuola.",
           "Oggi il [sole] è caldo.", "Al mio cane piace [correre].", "Ha messo il [cappotto] perché faceva freddo.",
           "Un [pesce] nuota nello stagno.", "Per favore, [aiutami] con la scatola.", "L'uccellino ha fatto un [nido] sull'albero.",
           "Mi [piace] mangiare le mele.", "È andato a [dormire] alle otto.", "Il bambino oggi è molto [felice].",
           "Abbiamo letto un [libro] sui draghi.", "Riesci a [saltare] la pozzanghera?", "La [rana] è saltata su una foglia.",
           "La mia amica mi ha fatto un [regalo] per il compleanno.", "Ha cominciato a [piovere] e siamo entrati.",
           "Il [contadino] munge le mucche ogni mattina.", "Mi lavo i [denti] prima di dormire.",
           "Il vecchio castello era [buio] e pieno di ragnatele.", "I semi hanno bisogno di [acqua] per crescere.",
           "Il coniglio si è nascosto [sotto] il cespuglio.", "Una [settimana] ha sette giorni.",
           "I bambini hanno [riso] del pagliaccio."],
    "nl": ["De [kat] slaapt op de bank.", "Ik [zie] een rode bus.", "Na school spelen we in het [park].",
           "Vandaag schijnt de [zon].", "Mijn hond kan hard [rennen].", "Ze deed haar [jas] aan, want het was koud.",
           "Een [vis] zwemt in de vijver.", "Wil je me met de doos [helpen]?", "De vogel bouwt een [nest] in de boom.",
           "Ik [eet] graag appels.", "Hij ging om acht uur [slapen].", "De baby is vandaag heel [vrolijk].",
           "We lezen een [boek] over draken.", "Kun jij over de plas [springen]?", "De [kikker] springt op een blad.",
           "Mijn vriendin gaf me een [cadeau] voor mijn verjaardag.", "Het begon te [regenen], dus gingen we naar binnen.",
           "De [boer] melkt elke ochtend de koeien.", "Voor het slapen poets ik mijn [tanden].",
           "Het oude kasteel was [donker] en vol spinnenwebben.", "Zaadjes hebben [water] nodig om te groeien.",
           "Het konijn verstopte zich [onder] de struik.", "Een [week] heeft zeven dagen.",
           "De kinderen [lachten] om de clown."],
    "pl": ["[Kot] śpi na kanapie.", "[Widzę] czerwony autobus.", "Po szkole bawimy się w [parku].",
           "Dzisiaj [słońce] mocno grzeje.", "Mój pies lubi szybko [biegać].", "Włożyła [kurtkę], bo było zimno.",
           "W stawie pływa [ryba].", "Czy możesz mi [pomóc] z pudełkiem?", "Ptak uwił [gniazdo] na drzewie.",
           "[Lubię] jeść jabłka.", "Poszedł [spać] o ósmej.", "Dzidziuś jest dziś bardzo [wesoły].",
           "Czytamy [książkę] o smokach.", "Czy umiesz [przeskoczyć] kałużę?", "[Żaba] skoczyła na liść.",
           "Koleżanka dała mi [prezent] na urodziny.", "Zaczęło [padać], więc weszliśmy do domu.",
           "[Rolnik] co rano doi krowy.", "Przed snem myję [zęby].",
           "Stary zamek był [ciemny] i pełen pajęczyn.", "Nasiona potrzebują [wody], żeby rosnąć.",
           "Zając schował się [pod] krzakiem.", "[Tydzień] ma siedem dni.",
           "Dzieci [śmiały] się z klauna."],
    "sv": ["[Katten] sover i soffan.", "Jag [ser] en röd buss.", "Efter skolan leker vi i [parken].",
           "Idag är [solen] varm.", "Min hund tycker om att [springa].", "Hon tog på sig [jackan] för att det var kallt.",
           "En [fisk] simmar i dammen.", "Kan du [hjälpa] mig med lådan?", "Fågeln byggde ett [bo] i trädet.",
           "Jag [gillar] att äta äpplen.", "Han gick och [sov] klockan åtta.", "Bebisen är väldigt [glad] idag.",
           "Vi läser en [bok] om drakar.", "Kan du [hoppa] över vattenpölen?", "[Grodan] hoppade upp på ett blad.",
           "Min kompis gav mig en [present] på min födelsedag.", "Det började [regna], så vi gick in.",
           "[Bonden] mjölkar korna varje morgon.", "Jag borstar [tänderna] innan jag lägger mig.",
           "Det gamla slottet var [mörkt] och fullt av spindelväv.", "Fröna behöver [vatten] för att växa.",
           "Kaninen gömde sig [under] busken.", "En [vecka] har sju dagar.",
           "Barnen [skrattade] åt clownen."],
    "uk": ["[Кіт] спить на дивані.", "Я [бачу] червоний автобус.", "Після школи ми граємося в [парку].",
           "Сьогодні [сонце] сильно гріє.", "Мій пес любить швидко [бігати].", "Вона вдягла [куртку], бо було холодно.",
           "У ставку плаває [риба].", "Допоможи мені, будь ласка, [нести] коробку.", "Пташка звила [гніздо] на дереві.",
           "Я [люблю] їсти яблука.", "Він пішов [спати] о восьмій.", "Малюк сьогодні дуже [веселий].",
           "Ми читаємо [книжку] про драконів.", "Ти вмієш [перестрибнути] калюжу?", "[Жаба] стрибнула на листок.",
           "Подруга подарувала мені [подарунок] на день народження.", "Почався [дощ], тож ми зайшли додому.",
           "[Фермер] щоранку доїть корів.", "Перед сном я чищу [зуби].",
           "Старий замок був [темний] і повний павутиння.", "Насінню потрібна [вода], щоб рости.",
           "Заєць сховався [під] кущем.", "У [тижні] сім днів.", "Діти [сміялися] з кумедного клоуна."],
    "ru": ["[Кот] спит на диване.", "Я [вижу] красный автобус.", "После школы мы играем в [парке].",
           "Сегодня [солнце] сильно греет.", "Моя собака любит быстро [бегать].",
           "Она надела [куртку], потому что было холодно.", "В пруду плавает [рыба].",
           "Помоги мне, пожалуйста, [нести] коробку.", "Птица свила [гнездо] на дереве.", "Я [люблю] есть яблоки.",
           "Он лёг [спать] в восемь часов.", "Малыш сегодня очень [весёлый].", "Мы читаем [книгу] о драконах.",
           "Ты можешь [перепрыгнуть] через лужу?", "[Лягушка] прыгнула на листок.",
           "Подруга подарила мне [подарок] на день рождения.", "Пошёл [дождь], и мы зашли в дом.",
           "[Фермер] каждое утро доит коров.", "Перед сном я чищу [зубы].",
           "Старый замок был [тёмным] и полным паутины.", "Семенам нужна [вода], чтобы расти.",
           "Заяц спрятался [под] кустом.", "В [неделе] семь дней.", "Дети [смеялись] над клоуном."],
    # Japanese: hiragana with a space between phrases, as children's books write it; a particle stays beside the gap
    "ja": ["[ねこ]が ソファで ねて います。", "あかい [バス]が みえます。", "がっこうの あとで [こうえん]で あそびます。",
           "きょうは [たいよう]が あついです。", "いぬは はやく [はしる]のが すきです。", "さむいので [コート]を きました。",
           "いけで [さかな]が およいで います。", "はこを はこぶのを [てつだって] ください。",
           "とりが きに [す]を つくりました。", "わたしは [りんご]が すきです。", "おとうとは はちじに [ねました]。",
           "あかちゃんは きょう とても [ごきげん]です。", "ドラゴンの [ほん]を よみました。",
           "みずたまりを [とびこえ]られますか。", "[かえる]が はっぱの うえに とびのりました。",
           "ともだちが たんじょうびに [プレゼント]を くれました。", "[あめ]が ふってきたので いえに はいりました。",
           "まいあさ [のうか]の ひとが うしの ちちを しぼります。", "ねる まえに [は]を みがきます。",
           "ふるい おしろは [くらくて] くものすだらけでした。", "たねを そだてるには [みず]が ひつようです。",
           "うさぎは しげみの [した]に かくれました。", "いっしゅうかんは [なのか]です。",
           "こどもたちは おもしろい ピエロを みて [わらいました]。"],
    "ar": ["جلست [القطة] على السجادة.", "أرى حافلة حمراء [كبيرة].", "نلعب في [الحديقة] بعد المدرسة.",
           "[الشمس] حارة اليوم.", "يحب كلبي أن [يركض] بسرعة.", "لبست [معطفها] لأن الجو بارد.",
           "تسبح [سمكة] في البركة.", "من فضلك [ساعدني] في حمل الصندوق.", "بنى العصفور [عشًا] على الشجرة.",
           "أحب أن آكل [التفاح].", "ذهب إلى [النوم] في الساعة الثامنة.", "الطفل [سعيد] جدًا اليوم.",
           "قرأنا [كتابًا] عن التنانين.", "هل تستطيع أن [تقفز] فوق البركة؟", "قفز [الضفدع] على ورقة الزنبق.",
           "أعطاني صديقي [هدية] في عيد ميلادي.", "بدأ [المطر] فدخلنا البيت.", "يحلب [المزارع] البقرات كل صباح.",
           "أنظف [أسناني] قبل النوم.", "كانت القلعة القديمة [مظلمة] ومليئة بخيوط العنكبوت.",
           "نحتاج إلى [الماء] لتنمو البذور.", "اختبأ الأرنب [تحت] الشجيرة.", "في [الأسبوع] سبعة أيام.",
           "[ضحك] الأطفال كثيرًا من حركات المهرج."],
    "he": ["[החתול] ישב על השטיח.", "אני רואה אוטובוס אדום [גדול].", "אנחנו משחקים [בגינה] אחרי בית הספר.",
           "[השמש] חמה היום.", "הכלב שלי אוהב [לרוץ] מהר.", "היא לבשה [מעיל] כי היה קר.", "[דג] שוחה בבריכה.",
           "בבקשה [תעזור] לי לסחוב את הארגז.", "הציפור בנתה [קן] על העץ.", "אני אוהב לאכול [תפוחים].",
           "הוא הלך [לישון] בשמונה בערב.", "התינוק [שמח] מאוד היום.", "קראנו [ספר] על דרקונים.",
           "אתה יכול [לקפוץ] מעל השלולית?", "[הצפרדע] קפצה על עלה.", "החבר שלי נתן לי [מתנה] ליום ההולדת.",
           "התחיל לרדת [גשם], אז נכנסנו הביתה.", "[החקלאי] חולב את הפרות כל בוקר.", "אני מצחצח [שיניים] לפני השינה.",
           "הטירה הישנה הייתה [חשוכה] ומלאה בקורי עכביש.", "צריך [מים] כדי שהזרעים יצמחו.",
           "הארנב התחבא [מתחת] לשיח.", "יש שבעה ימים [בשבוע].", "הילדים [צחקו] מהליצן המצחיק."],
}
SENTENCES["zh"] = words_zh.BLANKS   # (inkengine/words_zh.py and words_ko.py)
SENTENCES["ko"] = words_ko.BLANKS
# a plain sentence for a typed word Inkline has none for
PLAIN = {"en": ["My word is [{}].", "Can you spell [{}]?", "I can read the word [{}]."],
         "es": ["Mi palabra es [{}].", "¿Sabes escribir [{}]?", "Sé leer la palabra [{}]."],
         "fr": ["Mon mot est [{}].", "Sais-tu écrire [{}] ?", "Je sais lire le mot [{}]."],
         "pt": ["Minha palavra é [{}].", "Você sabe escrever [{}]?", "Eu sei ler a palavra [{}]."],
         "de": ["Mein Wort ist [{}].", "Kannst du [{}] schreiben?", "Ich kann das Wort [{}] lesen."],
         "it": ["La mia parola è [{}].", "Sai scrivere [{}]?", "So leggere la parola [{}]."],
         "nl": ["Mijn woord is [{}].", "Kun jij [{}] schrijven?", "Ik kan het woord [{}] lezen."],
         "pl": ["Moje słowo to [{}].", "Czy umiesz napisać [{}]?", "Umiem przeczytać słowo [{}]."],
         "sv": ["Mitt ord är [{}].", "Kan du stava [{}]?", "Jag kan läsa ordet [{}]."],
         "ja": ["わたしの ことばは [{}]です。", "[{}]を かけますか。", "[{}]と いう ことばが よめます。"],
         "uk": ["Моє слово — [{}].", "Чи вмієш ти написати [{}]?", "Я вмію прочитати слово [{}]."],
         "ru": ["Моё слово — [{}].", "Ты умеешь писать слово [{}]?", "Я умею читать слово [{}]."],
         "ar": ["كلمتي هي [{}].", "هل تستطيع أن تتهجى [{}]؟", "أستطيع أن أقرأ كلمة [{}]."],
         "he": ["המילה שלי היא [{}].", "אתה יודע לאיית [{}]?", "אני יודע לקרוא את המילה [{}]."]}
PLAIN["zh"] = words_zh.PLAIN   # (inkengine/words_zh.py and words_ko.py)
PLAIN["ko"] = words_ko.PLAIN
_HIDDEN = {"‎", "‏", "‪", "‫", "‬", "‭", "‮", "⁦", "⁧", "⁨", "⁩"}


def clean(text, most):
    """Text as it may be printed: no control or direction-changing characters, spaces as one, at most most long."""
    text = "".join(" " if unicodedata.category(ch)[0] == "C" else ch for ch in (text or "") if ch not in _HIDDEN)
    return " ".join(text.split())[:most].strip()


def split(sentence):
    """(before, word, after) for a sentence with its word in [brackets], or None."""
    m = GAP.search(sentence)
    if not m or not m.group(1).strip():
        return None
    return sentence[:m.start()], m.group(1).strip(), GAP.sub(lambda g: g.group(1), sentence[m.end():])


def _known():
    return {split(s)[1].lower(): s for s in SENTENCES.get(i18n.LANG, SENTENCES["en"])}


def parse(text):
    """(sentences, words with no sentence of Inkline's) from what's typed: sentences with [a word] as typed, and for
    each other word Inkline's sentence for it, else a plain one. Without repeats."""
    out, plain, seen = [], [], set()
    known = _known()
    templates = PLAIN.get(i18n.LANG, PLAIN["en"])
    for part in re.split(rf"[{SEMICOLONS}\n]+", text or ""):
        part = clean(part, MAX_SENTENCE)
        if not part:
            continue
        if "[" in part:
            got = split(part)
            if got and any(ch.isalpha() for ch in got[1]) and len(got[1]) <= MAX_WORD and got[1].lower() not in seen:
                seen.add(got[1].lower())
                out.append(f"{got[0]}[{got[1]}]{got[2]}")
            continue
        for w in re.split(rf"[\s{COMMAS}]+", part):
            w = w.strip(".!?¿¡:\"'()。、！？「」，；：“”")[:MAX_WORD]
            if not w or not any(ch.isalpha() for ch in w) or w.lower() in seen:
                continue
            seen.add(w.lower())
            if w.lower() in known:
                found = known[w.lower()]
                b, word, a = split(found)
                out.append(f"{b}[{w if word[0].isupper() == w[0].isupper() else word}]{a}")
            else:
                plain.append(w)
                out.append(templates[(len(plain) - 1) % len(templates)].format(w))
    return out, plain


def how_many(settings):
    n = getattr(settings, "blanks_count", 8)
    return n if n in dict(COUNTS) else 8


def note(settings):
    """What the sidebar says about your words, or ""."""
    if getattr(settings, "blanks_source", "sentences") != "custom":
        return ""
    sentences, plain = parse(getattr(settings, "blanks_text", ""))
    if not sentences:
        return tr("Type words, or sentences with the missing word in [brackets].")
    out = []
    if plain:
        out.append(tr("No sentence for: {words}. Type your own with the word in [brackets].").format(words=i18n.join_list(plain[:6])))
    if len(sentences) > how_many(settings):
        out.append(tr("Only the first {n} are used.").format(n=how_many(settings)))
    return " ".join(out)


def _shuffle(items, rnd):
    for i in range(len(items) - 1, 0, -1):
        j = pick(rnd, i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def make_sheet(rnd, c, settings=None):
    """{"sentences": [(before, word, after)], "bank": [words, mixed up, with extras from complexity 7]}."""
    n = how_many(settings)
    pool = SENTENCES.get(i18n.LANG, SENTENCES["en"])
    chosen = []
    if getattr(settings, "blanks_source", "sentences") == "custom":
        chosen = parse(getattr(settings, "blanks_text", ""))[0][:n]
    extras = 2 if c >= 7 else 0
    if not chosen:
        ranked = sorted(pool, key=len)
        usable = ranked[:max(n + extras, len(ranked) * 2 // 3)] if c <= 3 else list(pool)
        chosen = _shuffle(list(usable), rnd)[:n]
    items = [split(s) for s in chosen]
    words = [w for _b, w, _a in items]
    # the bank writes a word that starts its sentence without the capital that would give it away (but German
    # nouns keep theirs)
    shown = [w if b.strip() or i18n.LANG == "de" else w[:1].lower() + w[1:] for b, w, _a in items]
    spare = [w if b.strip() or i18n.LANG == "de" else w[:1].lower() + w[1:]
             for b, w, _a in (split(s) for s in _shuffle(list(pool), rnd)) if w.lower() not in {x.lower() for x in words}]
    return {"sentences": items, "bank": _shuffle(shown + spare[:extras], rnd)}


def _layout(ctx, parts, width, gap_w):
    """Lines of (text or None for the gap) words, wrapped to width; the gap is gap_w wide."""
    lines, line, used = [], [], 0.0
    space = ctx.measure_text(" ")
    for tok in parts:
        w = gap_w if tok is None else ctx.measure_text(tok)
        if line and used + space + w > width:
            lines.append(line)
            line, used = [], 0.0
        used += (space if line else 0) + w
        line.append(tok)
    return lines + ([line] if line else [])


def _tokens(before, after):
    toks = before.split()
    glue_left = bool(before) and not before[-1].isspace()
    glue_right = bool(after) and not after[0].isspace()
    rest = after.split()
    # punctuation stuck to the gap ("[cat]." or "l'[eau]") stays beside it
    left = toks.pop() if glue_left and toks else ""
    right = rest.pop(0) if glue_right and rest else ""
    return toks, left, right, rest


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    sheet = make_sheet(rnd, c, settings)
    bank_on = bool(getattr(settings, "blanks_bank", True))
    items = sheet["sentences"]
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    ctx.text_align, ctx.text_baseline = "left", "alphabetic"
    head = min(dpi * 0.15, box.h * 0.03, box.w * 0.045)
    ctx.set_font(head, 500)
    ins = tr("Fill in the gaps with words from the word bank.") if bank_on else tr("Fill in the gaps.")
    ctx.fill_text(ins, box.x, box.y + head, box.w)
    y = box.y + head * 1.7
    if bank_on:   # the bank: the words in a framed box, as many rows as they take
        bf = head * 1.05
        ctx.set_font(bf, 600)
        sp = bf * 1.6
        rows, row, used = [], [], 0.0
        for w in sheet["bank"]:
            ww = ctx.measure_text(w)
            if row and used + sp + ww > box.w - bf * 2:
                rows.append(row)
                row, used = [], 0.0
            used += (sp if row else 0) + ww
            row.append(w)
        rows.append(row)
        bh = bf * (1.0 + 1.6 * len(rows))
        ctx.line_width = max(1.0, lw * 0.9)
        ctx.stroke_rect(box.x, y, box.w, bh)
        for i, row in enumerate(rows):
            total = sum(ctx.measure_text(w) for w in row) + sp * (len(row) - 1)
            x = box.x + (box.w - total) / 2
            for w in row:
                ctx.fill_text(w, x, y + bf * (1.55 + 1.6 * i))
                x += ctx.measure_text(w) + sp
        y += bh + head
    # the sentences: as big as fits the room left
    room = box.y + box.h - y
    num_w_of = lambda: ctx.measure_text(f"{len(items)}. ")
    fs = min(dpi * 0.2, box.w * 0.05)
    while True:
        ctx.set_font(fs, 400)
        gap_w = max(ctx.measure_text(w) for _b, w, _a in items) * 1.25 + fs * 1.2
        num_w = num_w_of()
        laid = []
        for before, word, after in items:
            toks, left, right, rest = _tokens(before, after)
            parts = toks + [None] + rest
            laid.append((_layout(ctx, parts, box.w - num_w, gap_w + ctx.measure_text(left + right)), left, right, word))
        need = sum(len(lines) for lines, *_ in laid) * fs * 1.9 + len(laid) * fs * 0.9
        if need <= room or fs < dpi * 0.06:
            break
        fs *= 0.94
    step = fs * 1.9
    spare = max(0.0, (room - need) / max(1, len(laid)))
    space = ctx.measure_text(" ")
    for k, (lines, left, right, word) in enumerate(laid):
        y += step * 0.9
        ctx.fill_style = "#000"
        ctx.fill_text(f"{k + 1}.", box.x, y)
        for line in lines:
            x = box.x + num_w
            for tok in line:
                if tok is None:
                    if left:
                        ctx.fill_text(left, x, y)
                        x += ctx.measure_text(left)
                    ctx.line_width = max(1.0, lw * 0.6)
                    ctx.begin_path()
                    ctx.move_to(x + fs * 0.1, y + fs * 0.15)
                    ctx.line_to(x + gap_w - fs * 0.1, y + fs * 0.15)
                    ctx.stroke()
                    if solve:
                        ctx.fill_style = "#666"
                        ctx.text_align = "center"
                        ctx.fill_text(word, x + gap_w / 2, y)
                        ctx.text_align = "left"
                        ctx.fill_style = "#000"
                    x += gap_w
                    if right:
                        ctx.fill_text(right, x, y)
                        x += ctx.measure_text(right)
                    x += space
                else:
                    ctx.fill_text(tok, x, y)
                    x += ctx.measure_text(tok) + space
            y += step
        y += -step + fs * 0.9 + spare
    ctx.restore()
    return {"sentences": [f"{b}[{w}]{a}" for b, w, a in items], "bank": sheet["bank"], "answers": [w for _b, w, _a in items]}
