"""Synonym-replacement attack: a closer imitation of real paraphrasing.

Uses WordNet (via nltk) when it is available and falls back to a small
built-in dictionary, so the attack still works offline.
"""

from __future__ import annotations

import random
import re
from functools import lru_cache

_STOP = frozenset(
    "that this with from have been were they them their there then than "
    "what when where which while will would could should about into over "
    "also because only some such these those very your just more most "
    "other being does done each both after before under again".split()
)

# Offline fallback. Deliberately small; WordNet gives far wider coverage.
_FALLBACK = {
    "important": ["crucial", "vital", "significant"],
    "harms": ["damages", "hurts", "injures"],
    "harm": ["damage", "hurt", "injure"],
    "life": ["existence", "being"],
    "marine": ["maritime", "oceanic"],
    "ocean": ["sea", "main"],
    "pollution": ["contamination", "impurity"],
    "useful": ["helpful", "handy", "practical"],
    "energy": ["power", "vigor"],
    "large": ["big", "huge", "sizable"],
    "small": ["little", "tiny", "minor"],
    "good": ["fine", "decent", "great"],
    "bad": ["poor", "awful", "harmful"],
    "many": ["numerous", "several"],
    "show": ["display", "reveal"],
    "shows": ["displays", "reveals"],
    "help": ["assist", "aid"],
    "helps": ["assists", "aids"],
    "make": ["create", "produce"],
    "makes": ["creates", "produces"],
    "people": ["persons", "folks"],
    "world": ["globe", "earth"],
    "change": ["alter", "modify"],
    "water": ["liquid", "fluid"],
    "increase": ["raise", "boost"],
    "reduce": ["lower", "cut"],
    "problem": ["issue", "trouble"],
    "reason": ["cause", "motive"],
    "causes": ["triggers", "leads"],
    "species": ["kinds", "types"],
    "environment": ["surroundings", "habitat"],
    "protect": ["defend", "guard", "shield"],
    "effect": ["impact", "result"],
    "effects": ["impacts", "results"],
    "system": ["structure", "scheme"],
    "development": ["growth", "progress"],
    "natural": ["organic", "native"],
    "human": ["person", "mortal"],
    "climate": ["weather", "conditions"],
}

_wn = None
_wn_tried = False


def _wordnet():
    """Return the nltk WordNet reader, or None if it cannot be loaded."""
    global _wn, _wn_tried
    if _wn_tried:
        return _wn
    _wn_tried = True
    try:
        from nltk.corpus import wordnet

        try:
            wordnet.synsets("test")
        except LookupError:
            import nltk

            nltk.download("wordnet", quiet=True)
            wordnet.synsets("test")
        _wn = wordnet
    except Exception:
        _wn = None
    return _wn


def wordnet_available() -> bool:
    return _wordnet() is not None


@lru_cache(maxsize=4096)
def synonyms(word: str) -> tuple[str, ...]:
    """Single-word synonyms from the two most common senses of `word`."""
    w = word.lower()
    found: list[str] = []
    wn = _wordnet()
    if wn is not None:
        try:
            for syn in wn.synsets(w)[:2]:
                for lemma in syn.lemmas():
                    name = lemma.name().lower()
                    if name.isalpha() and name != w and name not in found:
                        found.append(name)
        except Exception:
            pass
    if not found:
        found = list(_FALLBACK.get(w, ()))
    return tuple(found[:6])


def replace_synonyms(text: str, percent: int, seed: int = 7) -> str:
    """Replace about `percent`% of the words with a synonym (reproducible)."""
    if percent <= 0:
        return text
    parts = re.split(r"([A-Za-z]+)", text)  # odd positions are words
    word_idx = list(range(1, len(parts), 2))
    candidates = [
        i
        for i in word_idx
        if len(parts[i]) > 3 and parts[i].lower() not in _STOP and synonyms(parts[i])
    ]
    if not candidates:
        return text
    wanted = max(1, round(len(word_idx) * percent / 100))
    rng = random.Random(seed)
    for i in rng.sample(candidates, min(wanted, len(candidates))):
        old = parts[i]
        new = rng.choice(synonyms(old))
        if old.isupper() and len(old) > 1:
            new = new.upper()
        elif old[0].isupper():
            new = new.capitalize()
        parts[i] = new
    return "".join(parts)
