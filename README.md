# Do Holders React to Cyberattack News? Short-Run Evidence on Cryptoasset Custody

Event lists and analysis code for the paper by Antonio Mendes (2026).

Preprint: [SSRN](https://ssrn.com/abstract=7732759), DOI: [10.2139/ssrn.7732759](https://doi.org/10.2139/ssrn.7732759).

## Citation
Mendes, A. (2026). Do Holders React to Cyberattack News? Short-Run Evidence on Cryptoasset Custody. Preprint, SSRN. https://doi.org/10.2139/ssrn.7732759

## lists/
Set numbering follows the paper.
- `set_i_ai_enabled_disclosures.csv`: set (i), 14 disclosures of attacks or official reports describing the use of generative AI, with source per row.
- `set_ii_non_ai_incidents.csv`: set (ii), 22 large incidents with no reported AI component. The `verify` column gives the public source each date was checked against.
- Set (iii), cryptoasset hacks of at least USD 100M, is taken directly from the DefiLlama hacks dataset.
- `extra_exchange_events_not_in_paper.csv`: 30 hacks and failures at custodial platforms (exchanges and crypto lenders), classified by whether customers were made whole. Analysed in `05_confidence_intervals.py` but not reported in the paper. The Terra collapse is excluded, and Genesis is dated at its withdrawal suspension.
- `sets_iv_v_incidents_2026.csv`: major incidents from December 2025 to November 2026 with sector, type and custody layer (`crypto_custody`). Sets (iv) DeFi exploits and (v) self-custody incidents are the rows with `in_set_v` true and `crypto_custody` equal to `defi` or `self_custody`; `set_v_note` explains the rows excluded because their windows overlap the Binance hack, and the merged Ledger event. `date_basis` states whether the date is an incident date or a roundup listing date.

## code/
Run in order from the repository root (for example `python code/01_abnormal_changes.py`), with the public source data in `data/` (Coin Metrics community API, DefiLlama, FRED, alternative.me, ransomware.live, CISA KEV, NVD, GDELT) and an `out/` folder for intermediate files.
1. `01_abnormal_changes.py`: daily abnormal changes (outcomes winsorised at 0.5% per tail; run again with `--no-winsor` for the unwinsorised check).
2. `02_local_projections.py`: weekly attack-count shocks and local projections.
3. `03_event_studies.py`: event studies with year-matched placebo intervals, period test, venue-level reserves.
4. `04_figures.py`: Figures 1 and 2.
5. `05_confidence_intervals.py`: event-study estimates relative to the same calendar year, with cluster-robust and year-clustered 95% intervals and minimum detectable effects (Table 1). Pass `out/abnormal_daily_nowins.csv out/ci_events_nowins.csv` for the unwinsorised check.
6. `06_randomisation_and_checks.py`: year-matched randomisation test and share of negative events for the pooled set, estimates without controls, tests across six outcomes, and cluster counts G.
7. `07_attention_first_stage.py`: news-attention check on the dates in sets (i) and (ii) (GDELT shares on days 0 to 2 against the prior month); the paper reports the cyber-news definition (6 spike dates against the other 30, with a difference test). Wider definitions are printed as exploratory output.
8. `08_day0_and_reserve_placebo.py`: Table 3 (day-0 change in exchange-tagged supply against coins stolen) and the placebo for Fig. 2 (the same reserve ratio for every other exchange).

`03_event_studies.py` also runs exploratory variants (other windows and subsets) that are not reported in the paper.

Requires Python 3 with pandas, numpy, scipy, statsmodels and matplotlib.

## License
Code is released under the MIT License. Event lists are provided with their public sources; source data remain subject to their providers' terms.
