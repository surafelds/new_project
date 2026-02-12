from typing import Iterable, List, Dict, Tuple, Optional

from rapidfuzz import process, fuzz


def suggest_column_mapping(
    columns: Iterable[str], expected: Iterable[str], *, scorer=fuzz.token_sort_ratio
) -> Dict[str, Tuple[Optional[str], int]]:
    """Suggest a mapping from expected column names to actual columns.

    Returns a dict mapping each expected name to a tuple: (best_match_or_None, score)
    """
    cols = list(map(str, columns))
    mapping: Dict[str, Tuple[Optional[str], int]] = {}
    for exp in expected:
        match = process.extractOne(exp, cols, scorer=scorer)
        if match:
            name, score, _ = match
            mapping[exp] = (name, int(score))
        else:
            mapping[exp] = (None, 0)
    return mapping


def choose_mapping(mapping: Dict[str, Tuple[Optional[str], int]], threshold: int = 70) -> Dict[str, Optional[str]]:
    """Choose final mapping, keeping only matches with score >= threshold."""
    final: Dict[str, Optional[str]] = {}
    for k, (name, score) in mapping.items():
        final[k] = name if name is not None and score >= threshold else None
    return final
