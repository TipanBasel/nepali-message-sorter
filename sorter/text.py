"""Bring the many spellings of one Nepali word closer together.

People write the same word as छ, chha, cha or xa. A model that sees four different words needs
four times as many examples. So Nepali script is changed to Roman letters, and then all common
Roman spellings are changed to one simple form.
"""

import re
import unicodedata

CONSONANTS = dict(zip(
    "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
    ("k kh g gh ng ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l b s s s h").split(),
    strict=True))
VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ri", "ए": "e",
          "ऐ": "ai", "ओ": "o", "औ": "au"}
SIGNS = {"ा": "aa", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri", "े": "e", "ै": "ai",
         "ो": "o", "ौ": "au"}
NASAL = {"ं": "n", "ँ": ""}
VIRAMA = "्"
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# In this order. Each rule joins spellings that Nepali people really mix.
SPELLINGS = [
    (r"(?<=[a-z])6|6(?=[a-z])", "ch"),  # "6aina" is a common short form of "chhaina"
    (r"(?<=[a-z]{2})(ey|ay)\b", "e"),  # garney, garne
    (r"\bke\b", "k"), (r"x", "ch"), (r"chh", "ch"), (r"ph", "f"),
    (r"bh|v|w", "b"), (r"sh", "s"), (r"z", "j"),
    (r"ee", "i"), (r"oo", "u"), (r"(.)\1+", r"\1"), (r"(?<=[aeo])y(?=e)", ""),  # bhayena, bhaena
    (r"(?<=[a-z]{3})a\b", ""),  # खुल्दैन has no written "a" at the end, but "khuldaina" has
]
# English words that people also write in Nepali script or in a short form.
LOANWORDS = {
    "order": "अर्डर", "app": "एप", "delivery": "डेलिभरी डेलिभेरी", "refund": "रिफन्ड रिफण्ड",
    "cancel": "क्यान्सल क्यान्सिल cancle cancil", "error": "एरर", "parcel": "पार्सल",
    "login": "लगइन", "account": "एकाउन्ट अकाउन्ट acc acct", "payment": "पेमेन्ट", "size": "साइज",
    "number": "नम्बर nambar", "phone": "फोन fon", "bill": "बिल", "password": "पासवर्ड pw",
    "website": "वेबसाइट site साइट", "message": "मेसेज म्यासेज msg", "please": "प्लिज plz pls",
    "customer care": "कस्टमर केयर", "screen": "स्क्रिन", "button": "बटन", "otp": "ओटीपी",
    "code": "कोड", "email": "इमेल gmail", "stock": "स्टक", "discount": "डिस्काउन्ट",
    "warranty": "वारेन्टी guarantee ग्यारेन्टी", "card": "कार्ड", "bank": "बैंक", "esewa": "ईसेवा इसेवा",
    "khalti": "खल्ती", "cash on delivery": "cod", "return": "रिटर्न", "update": "अपडेट",
    "download": "डाउनलोड", "office": "अफिस", "manager": "म्यानेजर", "agent": "एजेन्ट",
    "staff": "स्टाफ", "profile": "प्रोफाइल", "photo": "फोटो", "call": "कल",
}
ENDINGS = "ma?|ko|lai|le|bat|sang|haru"  # small Nepali words, often joined: एपमा, orderko


def _word_to_roman(word: str) -> str:
    output, index = [], 0
    while index < len(word):
        letter = word[index]
        following = word[index + 1] if index + 1 < len(word) else ""
        if letter in CONSONANTS:
            output.append(CONSONANTS[letter])
            if following in SIGNS:
                output.append(SIGNS[following])
                index += 1
            elif following == VIRAMA:
                index += 1
            # The last "a" is written but usually not spoken: सामान is "saman", but छ is "cha".
            elif following or index == 0 or word[index - 1] == VIRAMA:
                output.append("a")
        else:
            output.append({**SIGNS, **VOWELS, **NASAL}.get(letter, letter))
        index += 1
    return "".join(output)


def to_roman(text: str) -> str:
    text = re.sub("[\u200b-\u200d\ufeff\u093c]", "", unicodedata.normalize("NFD", text))
    return re.sub("[\u0900-\u0963]+", lambda word: _word_to_roman(word.group()), text)


def _spell(text: str) -> str:
    text = to_roman(text.translate(DIGITS)).lower()
    for pattern, replacement in SPELLINGS:
        text = re.sub(pattern, replacement, text)
    return re.sub(r"\d+", " 0 ", text)  # an order number says nothing about the group


_SAME = {_spell(other): _spell(word) for word, others in LOANWORDS.items()
         for other in [word, *others.split()]}
_JOINED = re.compile(f"(.+?)({ENDINGS})")


def _known_word(word: str) -> str:
    if word in _SAME:
        return _SAME[word]
    joined = _JOINED.fullmatch(word)
    # In एपमा the hidden "a" after प is written out: "epama". So try the first part without it.
    first = joined and (_SAME.get(joined[1]) or _SAME.get(joined[1].removesuffix("a")))
    if first:
        return f"{first} {'ma' if joined[2] == 'm' else joined[2]}"
    return word


def simplify(text: str) -> str:
    """'मेरो सामान कहाँ छ?' and 'mero saaman kaha chha' both become 'mero saman kaha cha'."""
    return " ".join(_known_word(word) for word in re.findall(r"[^\W_]+", _spell(text)))
