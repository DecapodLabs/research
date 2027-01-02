# Finite reference experiment

Run in the study directory:

```sh
python3 reproduction/model.py | diff -u reproduction/results.json -
```

Python standard library only. No services, agents, external data, or network. The deterministic experiment uses two contexts, all nine pairs of nonempty scope masks, and five events from three writers. It enumerates all 120 delivery permutations and checks 600 prefixes, including repeat delivery, dependency closure and withdrawal behavior. Six final equivocation permutations are also tested; a separate fixture isolates a transitive scope error. The baseline is a deliberately lossy projection, not a reproduction of an existing product. The oracle independently evaluates context membership but shares the reference lifecycle materializer.

The observations are not measurements of Memoria or of other published graph CRDTs. Production and comparative qualification remain planned. No random seeds are needed for this finite exhaustive model.
