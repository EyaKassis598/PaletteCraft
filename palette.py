"""Color theory logic for PaletteCraft. No UI code in here."""
import colorsys
import random
import re

THEORY_ORDER = ["complementary", "triadic", "square", "analogous", "monochrome"]

THEORIES = {
    "complementary": {
        "title": "Complementary",
        "desc": "The color opposite on the color wheel.",
        "info_title": "Complementary colors",
        "info": "Complementary colors create a high contrast and vibrant look, "
                "perfect for making elements stand out.",
    },
    "triadic": {
        "title": "Triadic",
        "desc": "Three colors, evenly spaced on the color wheel.",
        "info_title": "Triadic colors",
        "info": "Triadic colors give a balanced and lively look, "
                "with great visual harmony.",
    },
    "square": {
        "title": "Tetradic (Square)",
        "desc": "Four colors, forming a square on the color wheel.",
        "info_title": "Tetradic colors",
        "info": "Tetradic colors offer rich and versatile combinations, "
                "with plenty of contrast and variety.",
    },
    "analogous": {
        "title": "Adjacent (Analogous)",
        "desc": "Colors next to each other on the color wheel.",
        "info_title": "Analogous colors",
        "info": "Analogous colors create a calm and natural feel, "
                "usually found next to each other on the wheel.",
    },
    "monochrome": {
        "title": "Same Hue (Different Values)",
        "desc": "Different shades, tints and tones of the same color.",
        "info_title": "Monochromatic colors",
        "info": "Monochromatic palettes feel cohesive and elegant, "
                "since every color shares the same hue.",
    },
}

# hue offsets (fraction of the wheel) for the rule-based theories
_OFFSETS = {
    "complementary": [0, 1 / 2],
    "triadic": [0, 1 / 3, 2 / 3],
    "square": [0, 1 / 4, 2 / 4, 3 / 4],
}

_HEX_RE = re.compile(r"^[0-9A-Fa-f]{6}$")


def normalize_hex(text):
    """'#abc' / 'aabbcc' / '#AABBCC' -> '#AABBCC'. Raises ValueError if invalid."""
    t = text.strip().lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    if not _HEX_RE.match(t):
        raise ValueError("Invalid hex color: %r" % text)
    return "#" + t.upper()


def hex_to_hsv(hex_):
    t = normalize_hex(hex_).lstrip("#")
    r, g, b = (int(t[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hsv(r, g, b)


def hsv_to_hex(h, s, v):
    h = h % 1.0
    s = min(1.0, max(0.0, s))
    v = min(1.0, max(0.0, v))
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def random_base():
    """A random, pleasant (not muddy) starting color."""
    return hsv_to_hex(random.random(), random.uniform(0.5, 0.9),
                      random.uniform(0.8, 1.0))


def _tint(h, s, v, amount):
    """Lighter, softer version of a color."""
    return hsv_to_hex(h, s * (1 - amount), v + (1 - v) * amount * 0.5)


def _j(h, s, v, vary, hue_amt=0.03):
    """Small random wobble in hue/saturation/value (only when vary=True)."""
    if not vary:
        return h, s, v
    return (h + random.uniform(-hue_amt, hue_amt),
            s * random.uniform(0.8, 1.1),
            v * random.uniform(0.85, 1.0))


def _rule_full(keys, vary=False):
    """Expand 2-4 key colors to a 5-color palette by adding tints.
    Returns (full, positions of the key colors inside full)."""
    n = len(keys)
    extras = 5 - n
    full, key_idx = [], []
    for i, k in enumerate(keys):
        key_idx.append(len(full))
        full.append(k)
        count = extras // n + (1 if i < extras % n else 0)
        kh, ks, kv_ = hex_to_hsv(k)
        for j in range(count):
            amt = 0.35 * (j + 1)
            if vary:
                amt = min(0.8, random.uniform(0.25, 0.5) * (j + 1))
            full.append(_tint(kh, ks, kv_, amt))
    return full, key_idx


def _full_from_keys(theory, keys, vary=False):
    """Always returns exactly 5 colors for the given key colors."""
    if theory in _OFFSETS:
        return _rule_full(keys, vary)[0]
    if theory == "analogous":
        return list(keys)
    hs = [hex_to_hsv(k) for k in keys]  # monochrome: fill between the 3 keys

    def mid(a, b):
        return hsv_to_hex(a[0], (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)

    return [keys[0], mid(hs[0], hs[1]), keys[1], mid(hs[1], hs[2]), keys[2]]


def generate(base_hex, theory, vary=False):
    """Return {'theory','base','key','full','key_idx','base_idx'}.

    full     = 5 colors, key = the theory's main colors,
    key_idx  = positions of the key colors inside full,
    base_idx = position of the base color inside full.
    vary=True adds randomness (used when reshuffling around locked colors).
    """
    base = normalize_hex(base_hex)
    h, s, v = hex_to_hsv(base)

    if theory in _OFFSETS:
        keys = []
        for n, o in enumerate(_OFFSETS[theory]):
            if n == 0:
                keys.append(base)
            else:
                keys.append(hsv_to_hex(*_j(h + o, s, v, vary)))
        full, key_idx = _rule_full(keys, vary)
        return {"theory": theory, "base": base, "key": keys, "full": full,
                "key_idx": key_idx, "base_idx": 0}

    if theory == "analogous":
        sign = random.choice([-1, 1]) if vary else -1
        step = random.uniform(1 / 16, 1 / 9) if vary else 1 / 12
        full = [base]
        for k in range(1, 5):
            full.append(hsv_to_hex(*_j(h + sign * k * step, s, v, vary, 0)))
        return {"theory": theory, "base": base, "key": list(full),
                "full": full, "key_idx": list(range(5)), "base_idx": 0}

    if theory == "monochrome":
        # light -> dark ladder with the base in the middle
        steps = [(0.35, 1.0), (0.65, 1.0), (1.0, 1.0), (1.0, 0.72), (1.0, 0.45)]
        full = []
        for n, (sm, vm) in enumerate(steps):
            if vary and n != 2:
                sm = min(1.0, max(0.15, sm + random.uniform(-0.1, 0.1)))
                vm = min(1.0, max(0.25, vm + random.uniform(-0.1, 0.1)))
            full.append(hsv_to_hex(h, s * sm, v * vm))
        full[2] = base
        return {"theory": theory, "base": base,
                "key": [full[0], full[2], full[4]], "full": full,
                "key_idx": [0, 2, 4], "base_idx": 2}

    raise ValueError("Unknown theory: %s" % theory)


def _rgb(hex_):
    t = hex_.lstrip("#")
    return tuple(int(t[i:i + 2], 16) for i in (0, 2, 4))


def _dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** 0.5


def reshuffle_full(colors, locked, theory):
    """Keep the locked colors, replace the others with new colors that suit
    them under the given theory.

    colors : current list of 5 hex colors
    locked : set/list of indexes (into colors) to keep
    """
    locked = sorted(locked)
    anchor = colors[locked[0]]
    gen = generate(anchor, theory, vary=True)
    cands = [(c, i in gen["key_idx"]) for i, c in enumerate(gen["full"])
             if i != gen["base_idx"]]
    free = [i for i in range(len(colors)) if i not in locked]
    picks = sorted(random.sample(range(len(cands)), min(len(free), len(cands))))

    new = list(colors)
    keys = {locked[0]: anchor}
    taken = [colors[i] for i in locked]
    for slot, ci in zip(free, picks):
        c, is_key = cands[ci]
        tries = 0
        # avoid near-duplicates of colors the user locked
        while any(_dist(c, t) < 45 for t in taken) and tries < 6:
            ch, cs, cv = hex_to_hsv(c)
            c = hsv_to_hex(ch, cs, cv * random.uniform(0.55, 0.85))
            is_key = False
            tries += 1
        new[slot] = c
        taken.append(c)
        if is_key:
            keys[slot] = c
    return {"theory": theory, "base": anchor,
            "key": [keys[k] for k in sorted(keys)], "full": new}


def _reshuffle_analogous(keys, locked):
    """Keep the hue direction and spacing of the current palette."""
    n = len(keys)
    a = locked[0]
    h0, s, v = hex_to_hsv(keys[a])
    # direction and spacing taken from the current neighbouring colors
    hues = [hex_to_hsv(k)[0] for k in keys]
    diffs = [((hues[i + 1] - hues[i] + 0.5) % 1.0) - 0.5 for i in range(n - 1)]
    avg = sum(diffs) / len(diffs)
    direction = 1 if avg > 0 else -1
    step = abs(avg) if abs(avg) > 0.02 else 1 / 12
    step *= random.uniform(0.85, 1.2)
    new = list(keys)
    for i in range(n):
        if i in locked:
            continue
        hh, ss, vv = _j(h0 + direction * (i - a) * step, s, v, True, 0)
        new[i] = hsv_to_hex(hh, ss, vv)
    return new


def _reshuffle_mono(keys, locked):
    """Light / mid / dark slots of the same hue, whatever was locked."""
    h, s, _ = hex_to_hsv(keys[locked[0]])
    s_ref = max(s, 0.55)
    levels = [(0.25, 0.5, 0.95, 1.0),    # light tint
              (0.85, 1.0, 0.85, 1.0),    # mid
              (0.9, 1.0, 0.35, 0.55)]    # dark shade
    new = list(keys)
    for i in range(len(keys)):
        if i in locked:
            continue
        s_lo, s_hi, v_lo, v_hi = levels[i]
        new[i] = hsv_to_hex(h, s_ref * random.uniform(s_lo, s_hi),
                            random.uniform(v_lo, v_hi))
    return new


def reshuffle_keys(keys, locked, theory):
    """Theory mode. Keep the locked key colors in their slots and replace the
    others with new partners that suit them. The number of key colors never
    changes, and the full palette is rebuilt to exactly 5 colors.

    keys   : current key colors (2-5, depends on the theory)
    locked : indexes into keys to keep
    """
    n = len(keys)
    locked = sorted(locked)
    anchor = keys[locked[0]]

    if theory == "analogous":
        new = _reshuffle_analogous(keys, locked)
    elif theory == "monochrome":
        new = _reshuffle_mono(keys, locked)
    else:
        gen = generate(anchor, theory, vary=True)
        a_pos = gen["key_idx"].index(gen["base_idx"])
        others = [k for j, k in enumerate(gen["key"]) if j != a_pos]
        free = [i for i in range(n) if i not in locked]
        new = list(keys)
        taken = [keys[i] for i in locked]
        for slot in free:
            # take the partner that is farthest from what is already kept
            c = max(others, key=lambda x: min(_dist(x, t) for t in taken))
            others.remove(c)
            tries = 0
            while any(_dist(c, t) < 45 for t in taken) and tries < 6:
                ch, cs, cv = hex_to_hsv(c)
                c = hsv_to_hex(ch, cs, cv * random.uniform(0.55, 0.85))
                tries += 1
            new[slot] = c
            taken.append(c)
    return {"theory": theory, "base": anchor, "key": new,
            "full": _full_from_keys(theory, new, vary=True)}


if __name__ == "__main__":
    for t in THEORY_ORDER:
        p = generate("#7B61FF", t)
        print("%-14s key=%s\n%14s full=%s" % (t, p["key"], "", p["full"]))
