"""Number formatting that behaves exactly like the HTML's JavaScript, so texts match.

JavaScript rounds .5 up (Math.round, toFixed); Python's round() rounds .5 to even.
"""
import math
from decimal import Decimal, ROUND_HALF_UP


def js_round(x):
    """Math.round: half rounds towards +infinity."""
    return int(math.floor(x + 0.5))


def js_fixed(x, digits):
    """Number.prototype.toFixed."""
    q = Decimal(1).scaleb(-digits)
    return str(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


def num(v):
    """parseFloat: number or None."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def avg(values):
    """avg(): mean of the non-missing values, None if there are none. Summed in order, like the HTML."""
    vals = [v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if not vals:
        return None
    s = 0.0
    for v in vals:
        s += v
    return s / len(vals)


def js_str(x):
    """String(x) for a JS number: 100.0 → '100', 33.333… → '33.333333333333336' (shortest round-trip)."""
    if x is None:
        return "null"
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return repr(x)


def js_int_au(x):
    """Math.round(x).toLocaleString('en-AU'): 12345.6 → '12,346'."""
    return f"{js_round(x):,}"


def esc_str(v):
    """What esc(v) shows in the HTML: '' for missing, 89.0 → '89', otherwise String(v)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    return js_str(v) if isinstance(v, float) else str(v)


def js_sort(items, cmp):
    """Array.prototype.sort as V8 runs it, for comparators that are not consistent
    (e.g. (a,b) => a.date < b.date ? 1 : -1, which never returns 0). For short arrays V8's
    TimSort is one run plus binary insertion, so equal items land in the same order as in the HTML."""
    a = list(items)
    n = len(a)
    if n < 2:
        return a
    if n >= 64:                                   # long lists: plain stable sort (order of ties may differ)
        import functools
        return sorted(a, key=functools.cmp_to_key(cmp))
    # CountAndMakeRun
    run, desc = 2, cmp(a[1], a[0]) < 0
    prev = a[1]
    for i in range(2, n):
        o = cmp(a[i], prev)
        if (desc and o >= 0) or (not desc and o < 0):
            break
        prev, run = a[i], run + 1
    if desc:
        a[:run] = a[:run][::-1]
    # BinaryInsertionSort for the rest
    for start in range(run, n):
        pivot, left, right = a[start], 0, start
        while left < right:
            mid = left + ((right - left) >> 1)
            if cmp(pivot, a[mid]) < 0:
                right = mid
            else:
                left = mid + 1
        a[left + 1:start + 1] = a[left:start]
        a[left] = pivot
    return a
