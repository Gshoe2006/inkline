"""Phonics sound sort: columns headed by sounds (short a, e, i...; sh, ch, th...; or the language's own), and a word
bank to sort into them: written in the right column, or cut out and stuck there.

Each language has three stages of real phonics, written in that language (none translated from English): first
sounds or short vowels (ages 4-6), then the language's letter pairs (7-9), then harder spellings (10 and up). Stage
"auto" follows complexity: 1 at 1-3, 2 at 4-6, 3 at 7-10. Complexity also sets how many columns (2 at 1-2, 3, or
4 at 8 and up) and words for each (3, then 4 from 4 up). The seed picks the sounds of the stage and their words. The
first word of each sound is its example, written under the heading (with a picture where Inkline has one); a bank
word whose picture Inkline can draw (inkengine/pictures.py) has it beside it. No word fits two columns of a stage.

The answer page writes the words in their columns, in grey. All lists need a native speaker's review
(packaging/translations/review.json).
"""

import math

from .. import i18n, linebreak, pictures, words_ko, words_zh
from ..i18n import tr
from ..rng import pick

STAGES_NAMES = {"auto": "Automatic", "1": "Stage 1", "2": "Stage 2", "3": "Stage 3"}
TASKS = {"write": "Write them", "cut": "Cut and stick"}
HOW = {"start": "Sort the words by the sound they start with.", "in": "Sort the words by the sound you hear in them."}
DO = {"write": "Write each word in its column.", "cut": "Cut out the words and stick each one in its column."}

# {language: [(how, {sound: [example, words...]}) for stages 1, 2, 3]}
SOUNDS = {
    "en": [
        ("in", {"a": ["cat", "hat", "map", "bag", "jam", "pan", "van", "ham"],
                "e": ["bed", "hen", "pet", "leg", "web", "ten", "net", "jet"],
                "i": ["pig", "pin", "sit", "lid", "fin", "wig", "six", "bib"],
                "o": ["dog", "pot", "box", "fox", "mop", "log", "top", "cot"],
                "u": ["sun", "bus", "cup", "mug", "rug", "nut", "bug", "hut"]}),
        ("in", {"sh": ["ship", "shop", "fish", "dish", "shell", "shed", "brush", "wish"],
                "ch": ["chip", "chin", "lunch", "bench", "rich", "chop", "much", "chest"],
                "th": ["moth", "thin", "bath", "path", "cloth", "thumb", "three", "teeth"],
                "ng": ["ring", "king", "sing", "wing", "long", "song", "swing", "strong"],
                "ck": ["duck", "sock", "rock", "back", "kick", "neck", "clock", "sack"]}),
        ("in", {"ai": ["rain", "snail", "train", "paint", "tail", "mail", "nail", "wait"],
                "ee": ["tree", "bee", "feet", "seed", "sheep", "green", "queen", "sleep"],
                "oa": ["boat", "coat", "goat", "road", "soap", "toad", "coal", "loaf"],
                "oo": ["moon", "spoon", "boot", "food", "pool", "zoo", "roof", "broom"],
                "igh": ["light", "night", "high", "right", "fight", "bright", "sight", "tight"],
                "ar": ["star", "car", "park", "farm", "jar", "card", "shark", "barn"]}),
    ],
    "es": [
        ("start", {"m": ["mesa", "mono", "mano", "moto", "miel", "mar", "mula", "mamá"],
                   "p": ["pato", "pera", "pino", "puma", "pie", "pan", "pez", "papá"],
                   "s": ["sol", "sapo", "sopa", "sal", "sandía", "suma", "saco", "sofá"],
                   "l": ["luna", "lupa", "lago", "loro", "lima", "lobo", "lata", "lana"],
                   "t": ["taza", "toro", "tomate", "tubo", "tela", "tapa", "tortuga", "tigre"]}),
        ("in", {"ch": ["coche", "leche", "noche", "chico", "ducha", "cuchara", "mochila", "chocolate"],
                "ll": ["llave", "lluvia", "pollo", "silla", "gallina", "calle", "caballo", "estrella"],
                "rr": ["perro", "carro", "torre", "burro", "gorra", "tierra", "zorro", "barro"],
                "ñ": ["niño", "araña", "piña", "uña", "caña", "mañana", "año", "muñeca"]}),
        ("in", {"que/qui": ["queso", "quieto", "mosquito", "paquete", "raqueta", "máquina", "esquina", "parque"],
                "ce/ci": ["cena", "cine", "cielo", "cebra", "cereza", "dulce", "lápices", "cisne"],
                "gue/gui": ["guitarra", "juguete", "hoguera", "águila", "guisante", "manguera", "guiso", "guerra"],
                "bl": ["blusa", "blanco", "tabla", "cable", "mueble", "pueblo", "niebla", "doble"],
                "tr": ["tren", "tres", "trigo", "trompeta", "cuatro", "trueno", "letra", "estrella"]}),
    ],
    "fr": [
        ("in", {"a": ["sac", "papa", "ananas", "rat", "lac", "salade", "tasse", "banane"],
                "i": ["lit", "riz", "nid", "pipe", "kiwi", "ski", "vis", "pile"],
                "o": ["moto", "robe", "pomme", "rose", "bol", "sol", "col", "porte"],
                "u": ["lune", "mur", "bus", "tutu", "plume", "jupe", "puce", "rue"]}),
        ("in", {"ou": ["loup", "roue", "poule", "soupe", "hibou", "genou", "clou", "fourmi"],
                "on": ["pont", "ballon", "bonbon", "avion", "citron", "melon", "savon", "crayon"],
                "ch": ["chat", "cheval", "vache", "niche", "cloche", "chemise", "ruche", "biche"],
                "an": ["maman", "banc", "gant", "sandale", "orange", "ange", "plante", "éléphant"]}),
        ("in", {"oi": ["roi", "poire", "étoile", "noix", "bois", "toit", "voiture", "poisson"],
                "ai": ["lait", "balai", "fraise", "maison", "chaise", "craie", "aile", "aigle"],
                "in": ["lapin", "sapin", "moulin", "jardin", "dauphin", "poussin", "coussin", "matin"],
                "eau": ["bateau", "gâteau", "chapeau", "couteau", "seau", "peau", "rideau", "cadeau"]}),
    ],
    "pt": [
        ("start", {"m": ["mala", "macaco", "mesa", "mão", "menino", "moto", "mel", "mapa"],
                   "p": ["pato", "pipa", "pé", "pão", "porta", "peixe", "pente", "pera"],
                   "b": ["bola", "bolo", "boneca", "banana", "bota", "bule", "baleia", "barco"],
                   "v": ["vaca", "vela", "vaso", "vassoura", "vestido", "viola", "vulcão", "vidro"]}),
        ("in", {"ch": ["chave", "chuva", "chapéu", "chinelo", "bicho", "mochila", "chocolate", "machado"],
                "lh": ["folha", "palhaço", "abelha", "coelho", "milho", "olho", "ovelha", "telha"],
                "nh": ["ninho", "galinha", "aranha", "banho", "unha", "sonho", "minhoca", "rainha"],
                "rr": ["carro", "burro", "terra", "gorro", "ferro", "torre", "barro", "serra"]}),
        ("in", {"ç": ["maçã", "braço", "laço", "poço", "taça", "pescoço", "moça", "caçador"],
                "qu": ["queijo", "quilo", "parque", "máquina", "esquilo", "moleque", "quiabo", "aquilo"],
                "gu": ["guitarra", "foguete", "fogueira", "águia", "mangueira", "guindaste", "sangue", "guerra"],
                "ão": ["mão", "pão", "avião", "leão", "balão", "limão", "feijão", "botão"],
                "x": ["xícara", "peixe", "caixa", "abacaxi", "lixo", "xadrez", "bruxa", "enxada"]}),
    ],
    "de": [
        ("start", {"M": ["Maus", "Mond", "Mama", "Mütze", "Messer", "Mund", "Melone", "Möhre"],
                   "L": ["Löwe", "Lampe", "Löffel", "Lama", "Leiter", "Laus", "Lupe", "Laterne"],
                   "S": ["Sonne", "Sofa", "Säge", "Salat", "Seil", "Sand", "Socke", "Suppe"],
                   "A": ["Apfel", "Ast", "Affe", "Ameise", "Ananas", "Arm", "Anker", "Ampel"],
                   "O": ["Oma", "Ofen", "Ohr", "Obst", "Opa", "Orange", "Oktopus", "Ozean"]}),
        ("in", {"sch": ["Schaf", "Schuh", "Schule", "Schere", "Fisch", "Tisch", "Busch", "Flasche"],
                "ch": ["Buch", "Dach", "Milch", "Licht", "Koch", "Loch", "Kuchen", "Drache"],
                "ei": ["Eis", "Ei", "Bein", "Seil", "Leiter", "Kleid", "Stein", "Pfeil"],
                "au": ["Haus", "Maus", "Baum", "Auto", "Frau", "Zaun", "Raupe", "Traube"]}),
        ("in", {"ie": ["Biene", "Brief", "Ziege", "Tier", "Wiese", "Fliege", "Riese", "Knie"],
                "eu": ["Eule", "Feuer", "Heu", "Kreuz", "Leute", "Beule", "neun", "Freund"],
                "pf": ["Pferd", "Apfel", "Topf", "Kopf", "Pfanne", "Zopf", "Pflaume", "Tropfen"],
                "ng": ["Ring", "Schlange", "Zunge", "Junge", "Finger", "lang", "Engel", "Hunger"],
                "st": ["Stern", "Stuhl", "Stift", "Stein", "Stall", "Stadt", "Storch", "Straße"]}),
    ],
    "it": [
        ("start", {"m": ["mela", "mano", "mare", "moto", "mucca", "mulo", "miele", "matita"],
                   "p": ["pane", "pera", "pipa", "porta", "pupazzo", "penna", "pesca", "papà"],
                   "t": ["topo", "torta", "tavolo", "tazza", "tenda", "tetto", "treno", "tubo"],
                   "l": ["luna", "lupo", "latte", "libro", "limone", "lago", "letto", "lumaca"]}),
        ("in", {"gn": ["gnomo", "ragno", "cigno", "legno", "bagno", "lavagna", "montagna", "sogno"],
                "gl": ["aglio", "foglia", "coniglio", "famiglia", "maglia", "paglia", "figlio", "bottiglia"],
                "sc": ["sci", "scimmia", "pesce", "scena", "ascia", "piscina", "uscita", "scienza"],
                "ch": ["chiave", "chiodo", "chitarra", "occhio", "orecchio", "forchetta", "chiesa", "banchetto"]}),
        ("in", {"ce/ci": ["cielo", "cena", "cinema", "cipolla", "dolce", "cesto", "cervo", "pace"],
                "ge/gi": ["gelato", "giraffa", "gioco", "gelo", "gente", "giallo", "valigia", "angelo"],
                "qu": ["quadro", "quattro", "acqua", "quaderno", "squalo", "aquila", "questo", "liquido"],
                "zz": ["pizza", "pozzo", "tazza", "mazzo", "ragazzo", "piazza", "pezzo", "carrozza"]}),
    ],
    "nl": [
        ("in", {"a": ["kat", "pan", "tak", "man", "jas", "bal", "dak", "zak"],
                "e": ["bed", "pen", "hek", "net", "pet", "wesp", "mes", "bel"],
                "i": ["vis", "kip", "pit", "lip", "wip", "zit", "pil", "dik"],
                "o": ["pop", "bos", "vos", "rok", "mol", "hok", "pot", "kok"],
                "u": ["bus", "put", "mus", "kus", "hut", "stuk", "brug", "jurk"]}),
        ("in", {"aa": ["maan", "haan", "schaap", "raam", "kaas", "taart", "staart", "paard"],
                "ee": ["been", "zee", "beer", "peer", "veer", "steen", "teen", "fee"],
                "oo": ["boom", "boot", "roos", "oor", "rook", "boon", "kroon", "hoofd"],
                "uu": ["vuur", "muur", "schuur", "duur", "uur", "buur", "stuur", "zuur"]}),
        ("in", {"ei": ["trein", "ei", "klei", "geit", "plein", "reis", "wei", "brei"],
                "ij": ["ijs", "rijst", "pijl", "wijn", "prijs", "dijk", "kijker", "spijker"],
                "ui": ["huis", "muis", "duim", "ui", "kruik", "tuin", "fluit", "buik"],
                "oe": ["boek", "koe", "schoen", "voet", "hoed", "stoel", "broek", "poes"],
                "ou": ["hout", "goud", "zout", "oud", "touw", "mouw", "fout", "koud"]}),
    ],
    "pl": [
        ("start", {"m": ["mama", "mapa", "miś", "motyl", "mak", "mleko", "młotek", "małpa"],
                   "l": ["lis", "lew", "lody", "lampa", "lalka", "las", "lato", "list"],
                   "t": ["tata", "tort", "tygrys", "trawa", "torba", "tama", "teczka", "tęcza"],
                   "k": ["kot", "koń", "kura", "kasa", "kubek", "kos", "kask", "kwiat"]}),
        ("in", {"sz": ["szafa", "szal", "kosz", "szkoła", "mysz", "groszek", "puszka", "kasza"],
                "cz": ["czapka", "czajnik", "miecz", "beczka", "oczy", "klucz", "czekolada", "kaczka"],
                "ch": ["chleb", "dach", "mucha", "ucho", "chmura", "chomik", "duch", "chata"],
                "rz": ["rzeka", "morze", "burza", "rzepa", "drzewo", "wierzba", "korzeń", "brzoza"]}),
        ("in", {"ó": ["góra", "ogórek", "stół", "wóz", "kółko", "ołówek", "mróz", "królik"],
                "ą": ["ząb", "pająk", "mąka", "gołąb", "dąb", "pączek", "kąpiel", "sąsiad"],
                "ę": ["ręka", "gęś", "mięso", "wędka", "zęby", "pięć", "tęcza", "kręgle"],
                "ż": ["żaba", "żuk", "żyrafa", "jeż", "łyżka", "wieża", "żagiel", "plaża"]}),
    ],
    "sv": [
        ("start", {"s": ["sol", "sko", "sax", "soffa", "säl", "svamp", "sopa", "säng"],
                   "m": ["mus", "mat", "måne", "mjölk", "myra", "mössa", "moln", "mamma"],
                   "b": ["boll", "bil", "bok", "buss", "båt", "banan", "bord", "bi"],
                   "l": ["lampa", "lejon", "lök", "lamm", "lada", "lus", "läpp", "lov"]}),
        ("in", {"å": ["båt", "gås", "tå", "åsna", "sås", "måne", "hår", "ål"],
                "ä": ["äpple", "häst", "säl", "äng", "nät", "träd", "ägg", "bär"],
                "ö": ["öga", "öra", "björn", "lök", "mjölk", "höna", "smör", "kör"]}),
        ("in", {"sj": ["sjö", "sju", "sjal", "sjuk", "sjöhäst", "sjörövare"],
                "tj": ["tjej", "tjugo", "tjur", "tjära", "tjuv", "tjäder"],
                "ng": ["ring", "säng", "tunga", "kung", "sång", "ängel", "finger", "gunga"],
                "ck": ["kock", "docka", "säck", "klocka", "flicka", "sticka", "nacke", "lock"]}),
    ],
    # Ukrainian, as the буквар teaches it: first sounds, then the letters that can stand for two sounds (я, ю, є, ї),
    # then дж and дз (one sound each), щ and the soft sign
    "uk": [
        ("start", {"м": ["мама", "мак", "миша", "мед", "море", "мило", "мавпа", "м'яч"],
                   "л": ["лев", "ліс", "лампа", "лялька", "лимон", "липа", "лисиця", "літак"],
                   "с": ["сова", "сонце", "сир", "сад", "слон", "сани", "сумка", "сік"],
                   "т": ["тато", "торт", "тигр", "трава", "тачка", "телефон", "тюльпан", "тісто"],
                   "к": ["кіт", "кінь", "коза", "кит", "кран", "книжка", "квітка", "капуста"]}),
        ("in", {"я": ["яблуко", "м'яч", "ялинка", "яйце", "земля", "свиня", "п'ять", "каченя"],
                "ю": ["рюкзак", "ключ", "салют", "люди", "юшка", "сюрприз", "ключка", "дзюдо"],
                "є": ["єнот", "єдиноріг", "краєвид", "п'єса", "краєчок", "моє", "твоє", "своє"],
                "ї": ["їжак", "їжа", "поїзд", "країна", "мої", "їжачок", "солов'ї", "мрії"]}),
        ("in", {"дж": ["бджола", "джерело", "джинси", "джем", "джунглі", "бджілка", "джип"],
                "дз": ["дзвоник", "дзиґа", "дзеркало", "кукурудза", "дзвін", "дзвіночок"],
                "щ": ["щука", "ящик", "борщ", "кущ", "плащ", "щітка", "ящірка", "хрущ"],
                "ь": ["кінь", "день", "сіль", "лось", "олень", "тінь", "пень", "лебідь"]}),
    ],
    # Russian, as the букварь teaches it: first sounds, then ш, ж, ч, щ, then я, ё, ю and the soft sign
    "ru": [
        ("start", {"м": ["мама", "мак", "мышь", "мёд", "море", "мыло", "машина", "мяч"],
                   "л": ["лев", "лес", "лампа", "лиса", "лимон", "лодка", "ложка", "луна"],
                   "с": ["сова", "солнце", "сыр", "сад", "слон", "сани", "сок", "сумка"],
                   "т": ["торт", "тигр", "трава", "тачка", "телефон", "туча", "тыква", "тюльпан"],
                   "р": ["рыба", "рак", "роза", "ракета", "рука", "река", "ромашка", "рот"]}),
        ("in", {"ш": ["шар", "шапка", "мышь", "кошка", "шишка", "шуба", "груша", "каша"],
                "ж": ["жук", "жёлудь", "жираф", "лыжи", "жаба", "пижама", "снежинка", "ужин"],
                "ч": ["чай", "мяч", "ключ", "чайка", "ночь", "туча", "бочка", "дочка"],
                "щ": ["щука", "ящик", "борщ", "плащ", "щётка", "овощи", "роща", "клещи"]}),
        ("in", {"я": ["яблоко", "мяч", "яйцо", "дыня", "земля", "ягода", "поляна", "пятно"],
                "ё": ["ёлка", "ёж", "мёд", "лёд", "самолёт", "клён", "пёс", "шёлк"],
                "ю": ["юла", "утюг", "клюв", "юбка", "люди", "салют", "брюки", "крюк"],
                "ь": ["конь", "день", "соль", "лось", "олень", "тень", "пень", "гусь"]}),
    ],
    # Japanese children learn kana by the rows of the kana table: first the plain kana a word starts with, then
    # the ones with dakuten and handakuten (が ざ だ ば ぱ), then the small-kana sounds (拗音: しゃ, ちょ...) heard in
    # a word. Words in hiragana, loanwords too, as books for young children write them.
    "ja": [
        ("start", {"あ": ["あり", "あめ", "あし", "あさがお", "あひる", "あたま", "あき", "あお"],
                   "か": ["かさ", "かに", "かめ", "かき", "かお", "かばん", "かみ", "からす"],
                   "さ": ["さる", "さかな", "さら", "さくら", "さい", "さつまいも", "さめ", "さんま"],
                   "た": ["たこ", "たまご", "たいこ", "たぬき", "たけ", "たね", "たな", "たき"],
                   "ま": ["まど", "まめ", "まくら", "まつ", "まゆ", "まり", "まと", "まち"]}),
        ("start", {"が": ["がっこう", "がちょう", "がいこつ", "がけ", "がま", "がらす"],
                   "ざ": ["ざる", "ざりがに", "ざぶとん", "ざっし", "ざいく", "ざしき"],
                   "だ": ["だんご", "だるま", "だいこん", "だちょう", "だいく", "だんろ"],
                   "ば": ["ばなな", "ばった", "ばけつ", "ばら", "ばす", "ばいく"],
                   "ぱ": ["ぱん", "ぱんだ", "ぱんつ", "ぱじゃま", "ぱせり", "ぱずる"]}),
        ("in", {"しゃ": ["しゃしん", "でんしゃ", "しゃもじ", "かいしゃ", "いしゃ", "はいしゃ"],
                "しゅ": ["しゅくだい", "しゅりけん", "あくしゅ", "かしゅ", "しゅみ", "しゅっぱつ"],
                "しょ": ["しょくどう", "としょかん", "しょっき", "ばしょ", "しょうゆ", "しょくぶつ"],
                "ちゃ": ["おちゃ", "ちゃわん", "おもちゃ", "かぼちゃ", "あかちゃん", "ちゃいろ"],
                "ちょ": ["ちょうちょ", "ちょうちん", "ちょきん", "がちょう", "ちょくせん", "ちょうりし"],
                "きょ": ["きょうりゅう", "きょうしつ", "きょり", "きょねん", "きょうだい", "きょうかい"]}),
    ],
    # Arabic: first letters a word starts with, then the emphatic and throat letters children learn to tell
    # apart (ط ض ص ظ ع), then the long vowels heard in a word (ا و ي); words written without vowel marks
    "ar": [("start",
            {"ب": ["باب", "بيت", "بطة", "بحر", "بقرة", "بنت", "برتقال", "بطيخ"],
             "م": ["موز", "مفتاح", "مطر", "ملعقة", "مدرسة", "مكتب", "مرآة", "مظلة"],
             "س": ["سمكة", "سيارة", "سرير", "سماء", "سلحفاة", "ساعة", "سكين", "سلم"],
             "ق": ["قلم", "قطة", "قمر", "قرد", "قلب", "قارب", "قبعة", "قميص"],
             "ر": ["رجل", "رمل", "رمان", "ريشة", "رأس", "رسالة", "رف", "ربيع"]}),
           ("start",
            {"ط": ["طائرة", "طاولة", "طبل", "طفل", "طماطم", "طريق"],
             "ض": ["ضفدع", "ضوء", "ضيف", "ضرس", "ضباب", "ضحكة"],
             "ص": ["صقر", "صندوق", "صابون", "صورة", "صحن", "صوف"],
             "ظ": ["ظرف", "ظل", "ظهر", "ظبي", "ظفر", "ظلام"],
             "ع": ["عين", "عصفور", "عنب", "علم", "عسل", "عش"]}),
           ("in",
            {"ا": ["باب", "نار", "دار", "ساق", "جار", "تاج", "مال", "شال"],
             "و": ["نور", "سور", "حوت", "فول", "طول", "كوب", "صوت", "دود"],
             "ي": ["فيل", "تين", "ريش", "عيد", "طين", "ديك", "ريف", "زيت"]})],
    # Hebrew: first letters, more first letters, then the five final letters (ך ם ן ף ץ) heard at a word's end
    "he": [("start",
            {"ב": ["בית", "בננה", "בובה", "בלון", "ברווז", "בקבוק", "ביצה", "בגד"],
             "מ": ["מים", "מכונית", "מטרייה", "מלפפון", "מפתח", "מחברת", "מורה", "מגדל"],
             "ש": ["שמש", "שולחן", "שעון", "שוקולד", "שלג", "שבלול", "שועל", "שן"],
             "ד": ["דג", "דוב", "דלת", "דבורה", "דשא", "דלי", "דבש", "דודה"],
             "ל": ["לחם", "לימון", "לב", "ליצן", "לוח", "לטאה", "לביא", "לילה"]}),
           ("start",
            {"ג": ["גמל", "גזר", "גלידה", "גשם", "גיטרה", "גרב"],
             "פ": ["פרח", "פיל", "פרפר", "פרה", "פנס", "פטרייה"],
             "צ": ["צב", "צפרדע", "ציפור", "צבע", "צלחת", "צנון"],
             "ר": ["רכבת", "רגל", "רימון", "רופא", "ראש", "רקפת"],
             "ז": ["זברה", "זית", "זאב", "זנב", "זר", "זוג"]}),
           ("in",
            {"ך": ["מלך", "דרך", "ברך", "חושך", "כרך", "אורך"],
             "ם": ["שלום", "חלום", "יום", "אדום", "שמיים", "פעמים"],
             "ן": ["גן", "שעון", "חלון", "ארון", "לימון", "בלון"],
             "ף": ["כף", "עוף", "סוף", "חוף", "אף", "תוף"],
             "ץ": ["עץ", "ארץ", "קיץ", "מיץ", "חץ", "קופץ"]})],
}
SOUNDS["zh"] = words_zh.SOUNDS   # (inkengine/words_zh.py and words_ko.py)
SOUNDS["ko"] = words_ko.SOUNDS


def stage_for(c, settings=None):
    """0, 1 or 2: the stage chosen, else complexity's."""
    s = getattr(settings, "phonics_stage", "auto")
    if s in ("1", "2", "3"):
        return int(s) - 1
    return 0 if c <= 3 else 1 if c <= 6 else 2


def stage_sounds(stage, lang=None):
    """The sounds of a stage in a language (for the sidebar), e.g. ["sh", "ch", "th", "ng", "ck"]."""
    return list(SOUNDS.get(lang or i18n.LANG, SOUNDS["en"])[stage][1])


def _shuffle(items, rnd):
    for i in range(len(items) - 1, 0, -1):
        j = pick(rnd, i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def make_sort(rnd, c, settings=None):
    """{"how", "columns": [(sound, example, [words])], "bank": [(word, sound)]} for a sheet."""
    how, table = SOUNDS.get(i18n.LANG, SOUNDS["en"])[stage_for(c, settings)]
    want = 2 if c <= 2 else 3 if c < 8 else 4
    per = 3 if c <= 3 else 4
    sounds = _shuffle(list(table), rnd)[:min(want, len(table))]
    sounds.sort(key=list(table).index)          # the columns in the stage's own order
    columns, bank = [], []
    for sound in sounds:
        example, *rest = table[sound]
        chosen = _shuffle(list(rest), rnd)[:per]
        columns.append((sound, example, chosen))
        bank += [(w, sound) for w in chosen]
    return {"how": how, "columns": columns, "bank": _shuffle(bank, rnd)}


def picture_of(word, lang=None):
    """The name of Inkline's picture of a word in the language, or None."""
    names = pictures.WORDS.get(lang or i18n.LANG, pictures.WORDS["en"])
    w = word.lower()
    return next((n for n, v in names.items() if v.lower() == w), None)


def _fit(ctx, text, size, room, weight=600):
    ctx.set_font(size, weight)
    w = ctx.measure_text(text)
    if w > room:
        ctx.set_font(size * room / w, weight)
    return min(size, size * room / max(w, 1e-6))


def _wrap(ctx, text, width):
    """text broken into lines no wider than width (linebreak.wrap: at spaces, or between Japanese characters)."""
    return linebreak.wrap(ctx.measure_text, text, width)


def _card(ctx, word, x, y, w, h, lw, dashed, fs):
    """A word in the bank: in a box (dashed to cut out), with its picture where there is one."""
    ctx.line_width = max(1.0, lw * 0.6)
    if dashed:
        ctx.line_dash = (lw * 5, lw * 3.5)
    ctx.stroke_rect(x, y, w, h)
    ctx.line_dash = ()
    pic = picture_of(word)
    tx, room = x + w / 2, w * 0.86
    if pic:
        size = min(h * 0.72, w * 0.32)
        pictures.draw(ctx, pic, x + h * 0.14, y + (h - size) / 2, size, max(1.0, lw * 0.5))
        tx, room = x + h * 0.14 + size + (w - size - h * 0.14) / 2, w - size - h * 0.4
    _fit(ctx, word, fs, room, 500)
    ctx.fill_style = "#000"
    ctx.text_align, ctx.text_baseline = "center", "middle"
    ctx.fill_text(word, tx, y + h / 2)


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    task = getattr(settings, "phonics_task", "write")
    task = task if task in TASKS else "write"
    sort = make_sort(rnd, c, settings)
    cols, bank = sort["columns"], sort["bank"]
    per = max(len(ws) for _s, _e, ws in cols)
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    # the instructions, wrapped across the top
    fs = min(dpi * 0.16, box.h * 0.035, box.w * 0.045)
    ctx.set_font(fs, 500)
    ctx.text_align, ctx.text_baseline = "left", "alphabetic"
    lines = _wrap(ctx, f"{tr(HOW[sort['how']])} {tr(DO[task])}", box.w)
    for i, line in enumerate(lines):
        ctx.fill_text(line, box.x, box.y + fs * (1.0 + 1.3 * i))
    top = box.y + fs * (0.6 + 1.3 * len(lines))
    # the word bank at the bottom: as many cards across as fit a long word
    across = min(4 if box.w >= box.h * 0.7 else 3, len(bank))
    down = math.ceil(len(bank) / across)
    gap = min(box.w, box.h) * 0.02
    card_w = (box.w - gap * (across - 1)) / across
    card_h = min(card_w * 0.36, (box.h - (top - box.y)) * 0.38 / down - gap)
    bank_h = down * (card_h + gap) + fs * 1.6
    bank_y = box.y + box.h - bank_h
    ctx.set_font(fs, 700)
    ctx.fill_text(tr("Word bank"), box.x, bank_y + fs)
    card_fs = card_h * 0.42
    for k, (word, _sound) in enumerate(bank):
        x = box.x + (k % across) * (card_w + gap)
        y = bank_y + fs * 1.6 + (k // across) * (card_h + gap)
        _card(ctx, word, x, y, card_w, card_h, lw, task == "cut", card_fs)
    # the columns: a heading, its example, then a line (or a space for a card) for each word
    n = len(cols)
    cgap = min(box.w, box.h) * 0.025
    cw = (box.w - cgap * (n - 1)) / n
    col_top, col_h = top + fs * 0.4, bank_y - top - fs * 1.4
    head_h = min(col_h * 0.26, cw * 0.55)
    for i, (sound, example, ws) in enumerate(cols):
        x = box.x + i * (cw + cgap)
        ctx.line_width = max(1.0, lw * 1.1)
        ctx.stroke_rect(x, col_top, cw, col_h)
        ctx.begin_path()
        ctx.move_to(x, col_top + head_h)
        ctx.line_to(x + cw, col_top + head_h)
        ctx.stroke()
        ctx.text_align, ctx.text_baseline = "center", "middle"
        _fit(ctx, sound, head_h * 0.5, cw * 0.8, 700)
        ctx.fill_text(sound, x + cw / 2, col_top + head_h * 0.36)
        pic = picture_of(example)
        _fit(ctx, example, head_h * 0.2, cw * (0.62 if pic else 0.9), 400)
        ex_w = ctx.measure_text(example)
        if pic:
            size = head_h * 0.24
            pictures.draw(ctx, pic, x + cw / 2 - (ex_w + size * 1.15) / 2, col_top + head_h * 0.77 - size / 2, size,
                          max(1.0, lw * 0.4))
            ctx.fill_text(example, x + cw / 2 + size * 0.575, col_top + head_h * 0.78)
        else:
            ctx.fill_text(example, x + cw / 2, col_top + head_h * 0.78)
        slot = (col_h - head_h) / per
        ctx.line_width = max(1.0, lw * 0.5)
        for k in range(per):
            ly = col_top + head_h + slot * (k + 0.78)
            if task == "write":
                ctx.stroke_style = "#888"
                ctx.begin_path()
                ctx.move_to(x + cw * 0.08, ly)
                ctx.line_to(x + cw * 0.92, ly)
                ctx.stroke()
                ctx.stroke_style = "#000"
            if solve and k < len(ws):
                ctx.fill_style = "#666"
                ctx.text_align, ctx.text_baseline = "center", "alphabetic"
                _fit(ctx, ws[k], min(slot * 0.42, card_fs * 1.1), cw * 0.84, 500)
                ctx.fill_text(ws[k], x + cw / 2, ly - slot * 0.08)
                ctx.fill_style = "#000"
    ctx.restore()
    return {"how": sort["how"], "columns": cols, "bank": [w for w, _s in bank]}
