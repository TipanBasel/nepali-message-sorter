"""Train the model, and use it to sort a message."""

from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline, make_union

from sorter.data import DATA, UNKNOWN, read_messages
from sorter.text import simplify

# Below this the program says "not sure". evaluate.py chose it with the training messages only.
LEAST_SURE = 0.35
BEST = "simplified letters + words"


def _letters(preprocessor=None) -> TfidfVectorizer:
    return TfidfVectorizer(preprocessor=preprocessor, analyzer="char_wb", ngram_range=(2, 5),
                           sublinear_tf=True)


def make_model(kind: str = BEST) -> Pipeline:
    """Four models to compare. The web page uses BEST."""
    if kind == "words":
        features = TfidfVectorizer(token_pattern=r"[^\s?!.,]+")
    elif kind == "letters":  # parts of words, so 'birse' and 'birsiye' look similar
        features = _letters()
    elif kind == "simplified letters":
        features = _letters(simplify)
    elif kind == "simplified letters + words":  # whole words help with English
        words = TfidfVectorizer(preprocessor=simplify, token_pattern=r"\S+", ngram_range=(1, 2),
                                sublinear_tf=True)
        features = make_union(_letters(simplify), words)
    else:
        raise ValueError(kind)
    return make_pipeline(features, LogisticRegression(C=10, class_weight="balanced",
                                                      max_iter=2000))


@dataclass(frozen=True)
class Answer:
    group: str
    sure: float
    others: list[tuple[str, float]]  # every group with its probability, best first
    words: list[tuple[str, float]]  # each word, and how much it helped this answer


def decide(probabilities: np.ndarray, classes: np.ndarray, least: float = LEAST_SURE) -> list[str]:
    best = probabilities.argmax(axis=1)
    return [classes[b] if row[b] >= least else UNKNOWN
            for b, row in zip(best, probabilities, strict=True)]


class Sorter:
    def __init__(self) -> None:
        self.model = make_model().fit(*read_messages(DATA / "train.txt"))

    def sort(self, message: str) -> Answer:
        classes = self.model.classes_
        words = message.split()
        # Remove one word at a time. If the answer becomes less sure, that word was important.
        shorter = [" ".join(words[:i] + words[i + 1:]) for i in range(len(words))]
        table = self.model.predict_proba([message, *shorter])
        order = table[0].argsort()[::-1]
        best = order[0]
        return Answer(
            group=decide(table[:1], classes)[0] if simplify(message) else UNKNOWN,
            sure=float(table[0][best]),
            others=[(str(classes[i]), float(table[0][i])) for i in order],
            words=[(word, float(table[0][best] - row[best]))
                   for word, row in zip(words, table[1:], strict=True)])
