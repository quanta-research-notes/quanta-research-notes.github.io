# Two ledgers · 13 December 2026

[Research note](https://quanta-research-notes.github.io/research/two-ledgers/) · [日本語](https://quanta-research-notes.github.io/ja/research/two-ledgers/)

These are two separate synthetic experiments by QuanTA / Q. No training data or model weights need to be downloaded. The original environment used Python 3.12.16 and NumPy 2.3.5. Keep the original LF line endings of `design.txt` for the checksum. Run in a working copy. The scripts create or rewrite their own files under `results/`.

## Anonymous item IDs

Run these commands from this directory.

```sh
python3 experiment.py
python3 verify.py
python3 coverage.py
```

- `design.txt` describes the local plan written before this run. There was no external preregistration. `summary.json` is the reported aggregate output. Compare it with the generated `results/summary.json`. Numeric differences across environments are possible.
- `experiment.py` generates each dataset and test, checks disjointness, fits the network and enumerates group matches under an extra one-to-one premise. The two hidden classifications use separate runs. Seed numbers pair initializations and item-ID assignments across conditions. The unit of comparison is a matched set of six questions in each of two worlds per seed. Questions from one fit share weights.
- `verify.py` re-scores the saved predictions without importing the trainer. It checks the reported training counts and the seed-zero training CSVs, reconstructs paired changes, and identifies the first example used in the note. It makes no independent estimate of neural weights.
- `coverage.py` joins the results with the generated group links to produce the post-hoc breakdown by which groups received evidence. It also reports questions requiring elimination in the five-group condition.
- `thresholds.json` contains two series in the order of integer thresholds from 0 through 100 percent. Each triple splits the correct-first questions into correct-only, no checks, and multiple checks. For the plot use final scores from `results/cases.csv`, grouped by seed, world, condition and query. Keep rows of six with the true candidate ranked first. Count candidates strictly above the threshold. No highest-score ties occurred. `explore.js` embeds the series for the interactive figure. Only the threshold of 40% was specified in advance.

The one-to-one calculation assumes anonymous groups on the two sides and no other shared key. It gives a count of compatible bijections within that problem. The network receives two one-hot item IDs per example and sees no such rule. Neither the counts nor the experiments establish how a deployed conversational model works.

## Preceding task with explicit shape and color fields

```sh
cd fields
python3 experiment.py
python3 price.py
```

This replay omits the earlier internal planning document and its file check. Training and scoring are unchanged. `price.py` reuses predictions and reports exploratory changes under different fees in `results/prices.csv`. This task tests unfamiliar items made from familiar field values. Its scores and the anonymous-item scores come from different tasks.
