# DOMIQ Dataset Analysis Report

## Phase 1 status

The three supplied CSV files have been inspected read-only. Dataset preprocessing and
model training have not started.

## Files inspected

| File | Rows | Domain column | Label column | Legitimate | DGA |
|---|---:|---|---|---:|---:|
| `dga_legit_domains_10k.csv` | 10,000 | `Url` | `Label` | 5,019 | 4,981 |
| `sampled_dga_legit_domains_50k.csv` | 50,000 | `text` | `label` | 25,000 | 25,000 |
| `sampled_dga_legit_domains_100k.csv` | 100,000 | `text` | `label` | 50,000 | 50,000 |

## Schema and quality findings

- The two sampled files use `text,label`; the 10k file uses `Url,Label`.
- No missing or blank domain values were found.
- No URL-like values were found in any file.
- No exact duplicate domain/label rows were found.
- Each dataset has 100% unique normalized domain names.
- No label conflicts were found within or across the datasets.
- One domain in each file was flagged invalid under strict hostname rules:
  `8147968658683407756_a429da92addcb5b0a438da65d30a9c30d523fda2.blogspot.com`
  is invalid because of `_` in a hostname label. The 10k file contains a different but
  similarly underscored `blogspot.com` value.
- The invalid values are classified as legitimate. They should be checked and
  normalized or excluded according to the chosen preprocessing policy.

## Cross-dataset overlap

| Datasets | Exact raw/domain overlap | Normalized overlap |
|---|---:|---:|
| 10k vs 100k | 1,512 | 1,512 |
| 10k vs 50k | 797 | 797 |
| 50k vs 100k | 50,000 | 50,000 |

The 50k file is not independent: all 50,000 of its exact domain/label rows are present
in the 100k file.

## Leakage and proposed split policy

Do not blindly concatenate the three files.

Before training:

1. Use the 100k file as the primary corpus.
2. Treat the 50k file as a duplicate subset of the 100k file, not an additional sample.
3. Deduplicate normalized domains.
4. Resolve the one underscored hostname policy explicitly.
5. Use a stratified, domain-level split so no normalized domain appears in two splits.
6. Before selecting a final test set, remove all overlap with the 100k training corpus
   from the 10k file. This leaves the non-overlapping 10k rows available as an external
   holdout, subject to the same quality and domain-level checks.
7. Separately document whether the external holdout is used for tuning or final
   evaluation.

The proposed policy prevents both exact-domain leakage and normalized-domain leakage.
It does not assume the 10k file is wholly independent because 1,512 of its rows overlap
the 100k file.

## Reproducible inspection command

From the workspace root:

```powershell
python backend/src/data/inspect_datasets.py
```

## Decision required

Before Phase 2, please confirm:

- The underscored `blogspot.com` hostnames should be retained, normalized, or excluded.
- The 100k file should be the primary corpus and the 50k file treated as a duplicate
  subset.
- The non-overlapping portion of the 10k file should serve as an external holdout.
