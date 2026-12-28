"""The separators a typed list is read at: the ASCII ones, and what Chinese and Japanese keyboards (full-width) and
Arabic ones type for them. None of them is special inside a regular expression's [...], so they go straight in:
re.split(rf"[{COMMAS}{SEMICOLONS}\\n]+", text)."""

COMMAS = ",，、،"        # a comma, the full-width one, the ideographic enumeration comma 、 and the Arabic one
SEMICOLONS = ";；؛"      # a semicolon, the full-width one and the Arabic one
COLONS = ":："           # a colon and the full-width one, between a word and its clue

# a separator as a word or clue keeps it in a field, so it isn't split there: ；→ ，, ؛ → ،
SEMICOLON_TO_COMMA = str.maketrans({";": ",", "；": "，", "؛": "،"})


def partition_colon(text):
    """text.partition(":") at the first colon of either width: "猫：喵喵叫" is ("猫", "：", "喵喵叫"); later colons stay in
    what's after it."""
    at = min((i for i in (text.find(c) for c in COLONS) if i >= 0), default=-1)
    return (text, "", "") if at < 0 else (text[:at], text[at], text[at + 1:])
