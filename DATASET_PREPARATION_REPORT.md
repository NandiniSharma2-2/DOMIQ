# DOMIQ Dataset Preparation Report

## Primary experiment

- Primary dataset: `sampled_dga_legit_domains_100k.csv`
- Excluded dataset: `sampled_dga_legit_domains_50k.csv`
- Holdout dataset: `dga_legit_domains_10k.csv`

## Cleaning result

### Primary dataset

| Result | Total | Legitimate | DGA |
|---|---:|---:|---:|
| Original | 100,000 | 50,000 | 50,000 |
| Invalid hostname excluded | 1 | 1 | 0 |
| Cleaned | 99,999 | 49,999 | 50,000 |

Primary exclusions recorded by reason:

- Invalid hostname: 1
- Missing domain: 0
- Normalized duplicate: 0
- Label conflict: 0
- Unexpected label: 0

### Holdout dataset

| Result | Total | Legitimate | DGA |
|---|---:|---:|---:|
| Original | 10,000 | 5,019 | 4,981 |
| Overlap removed | 1,512 | - | - |
| Invalid hostname excluded | 1 | 1 | 0 |
| Cleaned holdout | 8,487 | 4,260 | 4,227 |

Holdout exclusions recorded by reason:

- Normalized overlap with the primary dataset: 1,512
- Invalid hostname: 1
- Missing domain: 0
- Normalized duplicate: 0
- Label conflict: 0
- Unexpected label: 0

## Stratified primary splits

The primary split uses a 70/15/15 stratified split with random seed 42.

| Split | Total | Legitimate | DGA |
|---|---:|---:|---:|
| Train | 69,999 | 34,999 | 35,000 |
| Validation | 15,000 | 7,500 | 7,500 |
| Test | 15,000 | 7,500 | 7,500 |

The train/validation/test indices cover all 99,999 cleaned primary records exactly once.

## Leakage verification

- Normalized overlap between the cleaned primary dataset and cleaned holdout: 0
- Normalized duplicate conflicts in the primary: 0
- Label conflicts in the primary: 0
- Label conflicts in the holdout: 0

## Saved artifacts

- [Processed split data](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/data/processed)
- [Primary exclusions](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/data/processed/primary_excluded.csv)
- [Holdout exclusions](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/data/processed/holdout_excluded.csv)
- [Split indices](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/models/split_indices.json)
- [Preprocessing configuration](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/models/preprocessing_config.json)
