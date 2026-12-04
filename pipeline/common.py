"""Shared helpers: load the job, find phrases in the transcript."""
import json, os, re


def load(path, default=None):
    if default is not None and not os.path.exists(path):
        return default
    return json.load(open(path))


def norm(t):
    return re.sub(r"[^a-z0-9']", "", t.lower().replace("’", "'"))


def find_phrase(words, phrase, after=0.0, key="s"):
    """Return (start_index, end_index) of the first occurrence of `phrase` whose first
    word starts at or after `after` seconds. Words are dicts with w/s/e."""
    toks = [norm(t) for t in phrase.split() if norm(t)]
    nw = [norm(w["w"]) for w in words]
    for i in range(len(words) - len(toks) + 1):
        if words[i][key] + 1e-6 < after:
            continue
        if all(nw[i + k] == toks[k] for k in range(len(toks))):
            return i, i + len(toks) - 1
    raise KeyError(f'phrase not found in transcript: "{phrase}" (after {after:.2f}s)')


def t_of(words, anchor, after=0.0, edge="start"):
    """anchor: a phrase string, or {"phrase": "...", "edge": "start|end", "offset": -0.1}"""
    if isinstance(anchor, (int, float)):
        return float(anchor)
    off = 0.0
    if isinstance(anchor, dict):
        edge = anchor.get("edge", edge)
        off = anchor.get("offset", 0.0)
        after = anchor.get("after", after)
        anchor = anchor["phrase"]
    i, j = find_phrase(words, anchor, after)
    return (words[i]["s"] if edge == "start" else words[j]["e"]) + off
