"""Compare the models and measure the best one.

    python -m sorter.evaluate                       practice score only
    python -m sorter.evaluate data/exams            every exam in a folder
    python -m sorter.evaluate data/collected.txt    one file, such as your own real messages
"""

import sys
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict

from sorter.data import DATA, GROUPS, UNKNOWN, read_messages
from sorter.model import BEST, LEAST_SURE, decide, make_model
from sorter.text import simplify

KINDS = ["words", "letters", "simplified letters", "simplified letters + words"]


def families(messages: list[str]) -> np.ndarray:
    """Give the same number to messages that say nearly the same thing.

    Many training messages are written twice, in Nepali script and in Roman letters. If one is
    hidden and its twin is not, guessing it is too easy and the practice score is too high.
    """
    table = TfidfVectorizer(preprocessor=simplify, analyzer="char_wb",
                            ngram_range=(2, 4)).fit_transform(messages)
    return connected_components(cosine_similarity(table) > 0.6, directed=False)[1]


def share(right, total) -> str:
    return f"{right}/{total} ({right / total:.1%})" if total else "0/0"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    train, train_groups = read_messages(DATA / "train.txt")
    truth = np.array(train_groups)
    print(f"{len(train)} training messages\n")

    print("Practice score: 5 rounds, each time a different fifth is hidden and guessed")
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=0)
    twins = families(train)
    print(f"  ({len(set(twins))} families of similar messages, always hidden together)")
    for kind in KINDS:
        guesses = cross_val_predict(make_model(kind), train, train_groups, cv=folds, groups=twins)
        print(f"  {kind:28} {share(int((guesses == truth).sum()), len(train))}")
    table = cross_val_predict(make_model(), train, train_groups, cv=folds, groups=twins,
                              method="predict_proba")
    classes = np.array(sorted(GROUPS))
    print("\nHow sure must the model be? (practice messages, best model)")
    known = truth != UNKNOWN
    for least in (0, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5):
        guesses = np.array(decide(table, classes, least))
        wrong = int((known & (guesses != truth) & (guesses != UNKNOWN)).sum())
        unsure = int((known & (guesses == UNKNOWN)).sum())
        missed = int((~known & (guesses != UNKNOWN)).sum())
        balance = (guesses == truth)[known].mean() / 2 + (1 - missed / (~known).sum()) / 2
        print(f"  {least:.2f}: wrong group {wrong}, not sure {unsure}, of {known.sum()}; "
              f"unrelated messages given a group {missed} of {(~known).sum()}; "
              f"balance {balance:.3f}")

    if len(sys.argv) < 2:
        return
    path = Path(sys.argv[1])
    for file in sorted(path.glob("*.txt")) if path.is_dir() else [path]:
        measure(file, train, train_groups)


def measure(file: Path, train: list[str], train_groups: list[str]) -> None:
    test, test_groups = read_messages(file)
    right = np.array(test_groups)
    print(f"\n===== {file.name}, {len(test)} messages =====")
    for kind in KINDS:
        guesses = make_model(kind).fit(train, train_groups).predict(test)
        print(f"  {kind:28} {share(int((guesses == right).sum()), len(test))}, "
              f"macro F1 {f1_score(right, guesses, average='macro'):.3f}")
    model = make_model().fit(train, train_groups)
    guesses = np.array(decide(model.predict_proba(test), model.classes_))
    known = right != UNKNOWN
    wrong = known & (guesses != right) & (guesses != UNKNOWN)
    print(f"The web page ({BEST}, 'not sure' below {LEAST_SURE:.2f})")
    print(f"  right group     {share(int((known & (guesses == right)).sum()), known.sum())}")
    print(f"  said 'not sure' {share(int((known & (guesses == UNKNOWN)).sum()), known.sum())}")
    print(f"  wrong group     {share(int(wrong.sum()), known.sum())}")
    refused = int((~known & (guesses == UNKNOWN)).sum())
    print(f"  unrelated messages refused {share(refused, (~known).sum())}")
    print("Mistakes")
    for message, group, guess in zip(test, right, guesses, strict=True):
        if group != guess:
            print(f"  {group} -> {guess}: {message}")


if __name__ == "__main__":
    main()
