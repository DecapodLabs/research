"""Exact budget frontier for one self-contained handoff, n = 1 through 4.

Enumerate conservative codebooks. Independently check every winning codebook
against every old/future pair. For n <= 3 also enumerate unlabeled partitions.
"""
from itertools import combinations
from pathlib import Path
import sys
import json


def require(test):
    if not test:
        raise ValueError("Independent checks disagree")


def partitions(n):
    """All set partitions in restricted-growth order, by intersection and size."""
    out = [0] * ((1 << n) + 1)
    groups = []
    def visit(s):
        if s == (1 << n):
            score = sum(size * (1 << bits.bit_count()) for bits, size in groups)
            out[len(groups)] = max(out[len(groups)], score)
            return
        for i, (bits, size) in enumerate(groups):
            groups[i] = (bits & s, size+1)
            visit(s+1)
            groups[i] = (bits, size)
        groups.append((s, 1))
        visit(s+1)
        groups.pop()
    visit(0)
    return out[1:]


def frontier(n):
    N = 1 << n
    def encode(s, codes):
        return max((x for x in codes if x & s == x), key=int.bit_count)
    entries = []
    for k in range(1, N+1):
        best, winners, optimal = -1, 0, ()
        for others in combinations(range(1, N), k-1):
            codes = (0, *others)
            score = sum(1 << encode(s,codes).bit_count() for s in range(N))
            if score > best:
                best, winners, optimal = score, 1, codes
            elif score == best:
                winners += 1
        allowed = false_allows = false_refusals = 0
        for s in range(N):
            x = encode(s, optimal)
            for t in range(N):
                actual, expected = (x | t) == N-1, (s | t) == N-1
                allowed += actual
                false_allows += actual and not expected
                false_refusals += expected and not actual
        require(allowed == best and not false_allows and best + false_refusals == 3**n)
        entries.append(dict(messages=k, allowed=best, false_refusals=false_refusals,
                            optimal_codebooks=winners, example_bitmasks=optimal))
    require(entries[1]['allowed'] == 2*N-1 and entries[1]['optimal_codebooks'] == 1)
    if n <= 3:
        require(partitions(n) == [r['allowed'] for r in entries])
    return dict(n=n, total_pairs=N*N, eligible=3**n, enumerated_codebooks=1 << (N-1),
                checked_all_partitions=n<=3, frontier=entries)


def main():
    data = [frontier(n) for n in range(1, 5)]
    raw = (json.dumps(data, indent=2)+'\n').encode()
    file = Path(__file__).with_suffix('.json')
    if sys.argv[1:] == ['--check']:
        require(file.read_bytes() == raw)
        print('Compression frontier matches the archived bytes.')
    elif not sys.argv[1:]:
        file.write_bytes(raw)
        for item in data:
            print(item['n'],[(r['messages'],r['allowed'],r['example_bitmasks'])
                             for r in item['frontier'] if r['messages'].bit_count()==1])
    else:
        raise SystemExit("usage: python3 compression.py [--check]")


if __name__ == '__main__':
    main()
