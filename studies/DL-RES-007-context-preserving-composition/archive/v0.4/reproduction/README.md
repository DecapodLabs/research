# Finite reference experiment

Run in the study directory:

```sh
python3 reproduction/model.py | diff -u reproduction/results.json -
```

Python standard library only. No services, agents, external data, or network. The deterministic experiment uses two contexts, all nine pairs of nonempty scope masks, and five events from three writers. It enumerates all 120 delivery permutations and checks 600 prefixes, including repeat delivery, dependency closure and withdrawal behavior. Six final equivocation permutations are also tested; a separate fixture isolates a transitive scope error. The baseline is a deliberately lossy projection, not a reproduction of an existing product. The oracle independently evaluates context membership but shares the reference lifecycle materializer.

The observations are not measurements of Memoria or of other published graph CRDTs. Production and comparative qualification remain planned. No random seeds are needed for this finite exhaustive model.


## Enhanced reference and Git transport (v0.2)

```sh
python3 reproduction/qualification.py | diff -u reproduction/qualification-results.json -
```

The second executable requires Python 3.10+ and a Git CLI supporting SHA-1 repositories. It creates isolated disposable local repositories, writes ordinary Git objects and disjoint custom writer refs, concurrently pushes to a local bare origin, replays an identical transaction, attempts a stale local ref CAS, and reconstructs views in all six fresh-reader fetch orders. No remote hosted service, real agent or Memoria binary is used. It measures logical correctness, not latency.

Git version is part of the output; on different Git versions compare the invariant counts and logical digests, not byte equality of that version string. Seed 7007 determines the randomized history and order schedule. The exhaustive atomic-envelope oracle enumerates legal orders independently of the primary materializer, but shares structural validation and the input domain. The full scope and identity witness is checked rather than a count alone.

## Indexed frontier reference (v0.3)

```sh
python3 reproduction/frontier.py | diff -u reproduction/frontier-results.json -
```

Python 3.10+; seed 70073. A transient indexed rebuild and independent bounded enumeration oracle compare exact admitted, live, scope and witness sets. This is not a persistent incremental index. Chain readiness/wakeup/edge counts exclude structural validation and index construction; factor counts are identity slots and represented tuples, not bytes. Explicit tuple equality is checked at small sizes only. No timings or Memoria execution.

## Proof portfolio and prefix controls (v0.4)

```sh
python3 reproduction/proof-portfolio.py | diff -u reproduction/proof-portfolio-results.json -
python3 reproduction/write-trace.py | diff -u reproduction/write-trace-results.json -
```

Python 3.10+ standard library; deterministic finite portfolio and three-world disagreement fixtures plus a bounded synthetic stage/read trace scorer. The portfolio model preserves declared clause correlation; the scorer receives synthetic trusted observations and does not execute native Git, Memoria or actual durable I/O. Neither is a complete general oracle; no production performance or correctness claim.
