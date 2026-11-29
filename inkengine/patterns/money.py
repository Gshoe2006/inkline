"""Money sums for the maths drill, in pounds, euros, dollars, złoty, kronor, yen, hryvnias or roubles, written as people write them where
that money is used.

- Complexity 1-4: coins to count, eight to a sheet. Two or three small coins at 1-2, up to four of any coin at
  3-4, each drawn as a circle with its value, and the total to write ("= ____").
- 5-10: at most 18 sums to a sheet.
- 5-6: adding amounts in steps of ten pence (cents), up to 5.00.
- 7-8: adding and taking away amounts to the penny, up to 10.00.
- 9-10: the same up to 20.00, and change: what's left of a note after spending.

Swedish money has no öre coins any more (the smallest coin is 1 krona), so kronor sums are in whole kronor and ten
times bigger: steps of 1 kr up to 50 kr, then up to 100 kr and 200 kr, and change from a 100 or 200 kr note.

Yen have no smaller unit either: coins of 1, 5, 10, 50, 100 and 500 yen (the youngest count 1, 5 and 10 yen coins),
sums a hundred times bigger in whole yen (steps of 10 yen up to 500 yen, then up to 1000 and 2000 yen), and change
from a 1000 or 5000 yen note. They're written 120円, as Japanese children write them.

Hryvnias have had no coins smaller than 10 kopiyok since 2020 (coins of 10 and 50 kopiyok, 1, 2, 5 and 10 hryvnias),
so their sums go in steps of 10 kopiyok: 1,20 грн and 50 коп. Roubles keep their kopecks (coins of 1, 5, 10 and 50
kopecks, 1, 2, 5 and 10 roubles): 1,20 ₽ and 45 коп.

Amounts are kept in pennies (cents, grosze, öre) and written for the currency and the language: £1.20 and 45p,
$1.20 and 45¢, €1.20 and 45c in English; 1,20 € and 0,45 € in Spanish and French; 1,20 zł and 45 gr; 12 kr.
"""

from .. import i18n
from ..rng import pick

CURRENCIES = {"auto": "Your language's money", "GBP": "Pounds (£)", "EUR": "Euros (€)", "USD": "Dollars ($)",
              "PLN": "Złoty (zł)", "SEK": "Kronor (kr)", "JPY": "Yen (¥)", "UAH": "Hryvnias (₴)",
              "RUB": "Roubles (₽)"}
# (yen are kept in hundredths too, so 1 yen is 100: the sums' arithmetic is the same for every currency)
COINS = {"GBP": (1, 2, 5, 10, 20, 50, 100, 200), "EUR": (1, 2, 5, 10, 20, 50, 100, 200), "USD": (1, 5, 10, 25),
         "PLN": (1, 2, 5, 10, 20, 50, 100, 200, 500), "SEK": (100, 200, 500, 1000),
         "JPY": (100, 500, 1000, 5000, 10000, 50000), "UAH": (10, 50, 100, 200, 500, 1000),
         "RUB": (1, 5, 10, 50, 100, 200, 500, 1000)}
AUTO = {"es": "EUR", "fr": "EUR", "it": "EUR", "nl": "EUR", "pl": "PLN", "sv": "SEK", "ja": "JPY", "uk": "UAH",
        "ru": "RUB"}   # else the pound


def currency(choice):
    """The currency for a setting: auto is the euro in Spanish, French, Italian and Dutch, the złoty in Polish, the
    krona in Swedish, the yen in Japanese, the hryvnia in Ukrainian, the rouble in Russian, the pound otherwise."""
    if choice in COINS:
        return choice
    return AUTO.get(i18n.LANG, "GBP")


def fmt(cents, cur):
    """An amount written as it's written where the money is used."""
    units, rest = divmod(cents, 100)
    if cur == "PLN":
        return f"{cents} gr" if cents < 100 else f"{units},{rest:02d} zł"
    if cur == "SEK":
        return f"{units} kr" if not rest else f"{units},{rest:02d} kr"
    if cur == "JPY":   # 120円, as Japanese children write it
        return f"{units}円"
    if cur in ("UAH", "RUB"):   # 1,20 грн and 50 коп.; 1,20 ₽ and 45 коп.
        return f"{cents} коп." if cents < 100 else f"{units},{rest:02d} {'грн' if cur == 'UAH' else '₽'}"
    comma = cur == "EUR" and i18n.LANG in ("es", "fr", "it", "nl")
    if comma:
        return f"{units},{rest:02d} €"
    if cents < 100:
        return f"{cents}{ {'GBP': 'p', 'EUR': 'c', 'USD': '¢'}[cur] }"
    sign = {"GBP": "£", "EUR": "€", "USD": "$"}[cur]
    return f"{sign}{units}.{rest:02d}"


def coin_label(cents, cur):
    """The value printed on a coin: 5p, 20c, 25¢, £1, 2 €, 50 gr, 5 zł, 10 kr."""
    if cur == "PLN":
        return f"{cents} gr" if cents < 100 else f"{cents // 100} zł"
    if cur == "SEK":
        return f"{cents // 100} kr"
    if cur == "JPY":
        return f"{cents // 100}円"
    if cur in ("UAH", "RUB"):
        return f"{cents} коп." if cents < 100 else f"{cents // 100} {'грн' if cur == 'UAH' else '₽'}"
    if cents >= 100:
        units = cents // 100
        return f"{units} €" if cur == "EUR" and i18n.LANG in ("es", "fr") else f"{ {'GBP': '£', 'EUR': '€', 'USD': '$'}[cur] }{units}"
    return f"{cents}{ {'GBP': 'p', 'EUR': 'c', 'USD': '¢'}[cur] }"


def _between(rnd, lo, hi):
    return lo + pick(rnd, hi - lo + 1)


def make_sum(rnd, c, cur):
    """One money sum, in the maths drill's form (left, sign, right, answer, blank), its amounts written out; coins
    to count are (labels, "coins", values, total, "result")."""
    coins = COINS[cur]
    whole = cur == "SEK"   # kronor: whole kronor only, and amounts ten times bigger
    yen = cur == "JPY"     # yen: whole yen, amounts a hundred times bigger (347円 + 128円)
    if c <= 4:
        # the youngest: 1, 2 and 5 kr, 1, 5 and 10 yen, or the smallest coins (10 and 50 kopiyok)
        small = 500 if whole else 1000 if yen else 50 if cur == "UAH" else 10
        big = 1000 if whole else 50000 if yen else 500 if cur in ("PLN", "UAH", "RUB") else 200
        pool = [v for v in coins if v <= (small if c <= 2 else big)]
        n = _between(rnd, 2, 3 if c <= 2 else 4)
        chosen = sorted((pool[pick(rnd, len(pool))] for _ in range(n)), reverse=True)
        return tuple(coin_label(v, cur) for v in chosen), "coins", tuple(chosen), fmt(sum(chosen), cur), "result"
    step, top = (10, 500) if c <= 6 else (1, 1000) if c <= 8 else (1, 2000)
    if whole:
        step, top = 100, top * 10
    if yen:
        step, top = step * 100, top * 100
    if cur == "UAH":   # no coins under 10 kopiyok
        step = max(step, 10)
    if c >= 9 and pick(rnd, 3) == 0:   # change from a note (1000 or 5000 yen)
        note = (1000 if pick(rnd, 2) else 2000) * (10 if whole else 1) if not yen else (100000 if pick(rnd, 2) else 500000)
        spent = _between(rnd, 1, note // step - 1) * step
        return fmt(note, cur), "−", fmt(spent, cur), fmt(note - spent, cur), "result"
    a = _between(rnd, 1, top // step - 1) * step
    if c >= 7 and pick(rnd, 2):
        b = _between(rnd, 1, a // step) * step if a > step else step
        if b < a:
            return fmt(a, cur), "−", fmt(b, cur), fmt(a - b, cur), "result"
    b = _between(rnd, 1, max(1, (top - a) // step)) * step
    return fmt(a, cur), "+", fmt(b, cur), fmt(a + b, cur), "result"
