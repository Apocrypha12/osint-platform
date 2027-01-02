"""Name variant generation. Offline."""
import itertools
import re

NICK = {
    "james": ["jim", "jimmy", "jamie"], "robert": ["bob", "rob", "bobby"],
    "william": ["will", "bill", "billy"], "richard": ["rick", "dick", "rich"],
    "margaret": ["maggie", "meg", "peggy"], "elizabeth": ["liz", "beth", "betty"],
    "katherine": ["kate", "kathy", "katie"], "jennifer": ["jen", "jenny"],
    "daniel": ["dan", "danny"], "michael": ["mike", "mikey"],
    "christopher": ["chris"], "anthony": ["tony"], "patricia": ["pat", "patty"],
    "deborah": ["deb", "debbie"], "susan": ["sue"], "thomas": ["tom", "tommy"],
    "charles": ["chuck", "charlie"], "joseph": ["joe", "joey"],
    "edward": ["ed", "eddie", "ted"], "david": ["dave"], "steven": ["steve"],
}


def variants(full_name):
    """Reasonable alias set: nicknames, initials, middle-name forms."""
    parts = [p for p in re.split(r"\s+", re.sub(r"[^A-Za-z \-']", " ", full_name or "")) if p]
    if len(parts) < 2:
        return []
    first, last = parts[0], parts[-1]
    mids = parts[1:-1]
    out = {f"{first} {last}"}
    for n in NICK.get(first.lower(), []):
        out.add(f"{n.title()} {last}")
    out.add(f"{first[0]} {last}")
    out.add(f"{first[0]}. {last}")
    if mids:
        out.add(f"{first} {mids[0][0]} {last}")
        out.add(f"{first} {mids[0]} {last}")
        for n in NICK.get(first.lower(), []):
            out.add(f"{n.title()} {mids[0][0]} {last}")
    if len(mids) >= 2:
        for a, b in itertools.permutations(mids, 2):
            out.add(f"{first} {a} {b} {last}")
    return sorted(out - {f"{first} {last}"})
