"""How hard a word is to spell, for the spelling bee's rounds (spelltest.py): its letters, and a little more for
each spot where the spelling doesn't follow the sound. These include silent letters, double letters, accents and
letters that sound like others. Each language has its own spots (TRICKS). A language without any here (Japanese,
Korean, Chinese) goes by its length alone.

The scores only order words, easier first. They aren't a level or an age."""

import re
import unicodedata

_DOUBLE = r"([^\W\d_aeiouy])\1"   # a doubled consonant (Latin, Cyrillic and Greek letters alike)

# (pattern, weight) on the word in lower case, each match counted
TRICKS = {
    "en": [(r"^kn|^wr|^gn|^ps|^rh|^wh|mb$|mn$|bt", 2), (r"ght|igh|ough|augh|eigh", 2),
           (r"ph|(?<=[^aeiou])y(?=[^aeiou])", 1.5),
           (r"tion|sion|cian|ture|ous$|ious", 1.5), (r"(?<!t)ch|tch|dge|ck|qu|x", 0.5), (_DOUBLE, 1),
           (r"ie|ei", 1), (r"c(?=[eiy])", 1), (r"g(?=[eiy])", 0.5), (r"[aeiou][^aeiouw]e$", 1),
           (r"[^aeiou]le$", 1), (r"ou|ow|au|aw|ew|oo|ea|ai|ay|oa|oi|oy|ue", 0.5), (r"[aeiou]r", 0.5)],
    "fr": [(r"(?:s|t|x|d|p|z|ent|es)$", 1), (r"eau|aux|au|ai|ei|oe", 1), (r"^h|(?<![cs])h", 1), (r"ph|th|y", 1.5),
           (_DOUBLE, 1), (r"[éèêëàâîïôûùüç]", 1), (r"gn|ill|ou|oi|qu|ch", 0.5),
           (r"(?:[ae][mn]|[io]n|un)(?![aeiouyn])", 0.5), (r"c(?=[eiy])|g(?=[eiy])", 0.5)],
    "de": [(r"ie", 0.5), (r"[äöüß]", 1), (r"(?<=[aeiouäöü])h", 1.5), (_DOUBLE, 1), (r"tsch|sch|ch", 0.5),
           (r"ck|tz", 1), (r"v", 1), (r"th|ph|y|c(?!h|k)", 1.5), (r"eu|äu|ei|ai", 1), (r"(?:dt|d|b|g)$", 1)],
    "es": [(r"^h|(?<!c)h", 1.5), (r"[bv]", 0.5), (r"ll|y", 0.5), (r"[áéíóúü]", 1), (r"g(?=[ei])|j", 1),
           (r"c(?=[ei])|z", 0.5), (r"qu|gu(?=[ei])", 0.5), (r"x|w|k", 1), (r"rr", 0.5)],
    "it": [(_DOUBLE, 1.5), (r"gli|gn|sc(?=[ie])", 1), (r"h", 1), (r"c(?=[ie])|g(?=[ie])", 0.5),
           (r"[àèéìòù]", 1), (r"qu|cu(?=[aeiou])", 0.5), (r"[jkwxy]", 1.5)],
    "pt": [(r"^h|lh|nh|ch", 1), (r"ç|ss|sc|xc|sç", 1), (r"[áéíóúâêôãõàü]", 1), (r"x", 1),
           (r"g(?=[ei])|j", 0.5), (r"(?<=[aeiou])s(?=[aeiou])|z", 0.5), (_DOUBLE, 0.5), (r"[kwy]", 1.5)],
    "nl": [(r"ij|ei", 1), (r"au|ou", 1), (_DOUBLE, 0.5), (r"sch|ch|g", 0.5), (r"(?:d|dt)$", 1), (r"[éëïèö]", 1),
           (r"ui|eu|oe|ie", 0.5), (r"ph|th|c|y|x|q", 1)],
    "sv": [(r"^[dhgl]j", 2), (r"sj|skj|stj|sk(?=[eiyäö])|tj|kj|ch|sch", 1.5), (r"[åäö]", 0.5), (_DOUBLE, 1),
           (r"ng|nk|g(?=[eiyäö])|k(?=[eiyäö])", 0.5), (r"[cqwzx]", 1)],
    "pl": [(r"rz|ż", 1.5), (r"ch|h", 1), (r"ó", 1.5), (r"[ąęćłńśź]", 1), (r"dz|dź|dż|cz|sz", 0.5),
           (r"(?<=[dt])zi|[cs]i(?=[aeouąę])", 0.5), (r"[vxq]", 1.5)],
    "ru": [(r"[ьъ]", 1.5), (r"вств|стн|здн|лнц|рдц|нтск|стл", 2), (r"(?:тс|тьс)я", 1.5), (r"[щцэё]", 0.5),
           (_DOUBLE, 1), (r"(?<=[жшч])[ие]|(?<=[жшц])[ыо]", 0.5), (r"о(?=[^аеёиоуыэюя]*[аеёиоуыэюя])", 0.25)],
    "uk": [(r"[ьʼ'’]", 1.5), (r"[єїґ]", 0.5), (r"ться|шся|сть|зть", 1), (_DOUBLE, 1), (r"щ|дж|дз", 0.5),
           (r"[ео](?=[^аеєиіїоуюя]*[аеєиіїоуюя])", 0.25)],
    "ar": [(r"[ءأإؤئآ]", 1.5), (r"ى", 1), (r"ة", 0.5), (r"[ضظذثص]", 0.5), (r"ّ", 1), (r"^ال[تثدذرزسشصضطظلن]", 1)],
    "he": [(r"[אע]", 0.5), (r"[כךק]", 0.5), (r"[תט]", 0.5), (r"[סשׂ]", 0.5), (r"[ב]", 0.25), (r"[חה]", 0.5),
           (r"[ו](?=[ו])", 0.5)],
}
_COMPILED = {lang: [(re.compile(p), w) for p, w in rules] for lang, rules in TRICKS.items()}


def letters(word):
    """How many letters a word has (a Chinese character is one; a joining mark, space or hyphen none)."""
    return sum(1 for ch in word if ch.isalpha())


def tricks(word, lang="en"):
    """[(the spot, its weight)] where word's spelling doesn't follow its sound, as TRICKS has them for lang."""
    w = unicodedata.normalize("NFC", word.lower())
    return [(m.group(0), weight) for rx, weight in _COMPILED.get(lang, ()) for m in rx.finditer(w)]


def difficulty(word, lang="en"):
    """How hard word is to spell in lang: its letters and its tricks' weights. Only for ordering words."""
    return letters(word) + sum(weight for _spot, weight in tricks(word, lang))
