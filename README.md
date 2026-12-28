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
- `extra_exchange_events_not_in_paper.csv`: 30 hacks and failures at custodial platforms (exchanges and crypto lenders), classified by whether customers were made whole. Analysed in `05_confidence_intervals.py`; summarised in Section 5.2. The Terra collapse is excluded, and Genesis is dated at its withdrawal suspension.
- `sets_iv_v_incidents_2026.csv`: major incidents from December 2025 to November 2026 with sector, type and custody layer (`crypto_custody`). Sets (iv) DeFi exploits and (v) self-custody incidents are the rows with `in_set_v` true and `crypto_custody` equal to `defi` or `self_custody`; `set_v_note` explains the rows excluded because their windows overlap the Binance hack, and the merged Ledger event. `date_basis` states whether the date is an incident date or a roundup listing date.
- `hacked_exchange_panel.csv`: the ten exchange hacks with tracked reserves, where the coins were taken from, when withdrawals were suspended and reopened (UTC), compensation, coins brought in to cover the loss, and data quality, with sources per row. `core` marks set (vii).

## code/
Requires Python 3 with pandas, numpy, scipy, statsmodels, matplotlib and requests. Run from the repository root after creating `out/` and `manuscript/tables/`. Data go to `data/raw/`. The sample ends on 20 December 2026; set `SAMPLE_END=YYYY-MM-DD` to change it.

- `00_fetch_data.py`: downloads all sources. Groups needed: `hacks tvl cex cex_tokens stables market macro gdelt cyber nvd derived` (run `derived` last). GDELT is rate limited and slow. Providers revise their data, so a fresh download may differ slightly from the paper.
- `01_abnormal_changes.py`: daily abnormal changes. Run again with `--no-winsor` for the check.
- `02_local_projections.py`, `09_shock_table.py`: weekly shocks (Tables 3 and 4).
- `03_event_studies.py`: earlier event-study variants, mostly exploratory.
- `05_confidence_intervals.py`: listed events (Table 2a). Pass `out/abnormal_daily_nowins.csv out/ci_events_nowins.csv` for the check.
- `06_randomisation_and_checks.py`: randomisation test and other checks.
- `07_attention_first_stage.py`, `13_attention_events.py`: news attention (Table 2b).
- `08_day0_and_reserve_placebo.py`: day-0 change against coins stolen (Table 6).
- `10_gross_flows.py`: gross exchange flows (Table 5).
- `11_venue_panel.py`, `12_venue_placebo.py`: hacked exchanges in constant prices (Table 7, Fig. 2).
- `16_sensitivity.py`, `17_news_spacing.py`: sensitivity of Table 7 and Table 2b.
- `18_reserve_identity.py`, `19_control_checks.py`: refill, data quality and placebo checks for Table 7; controls, shock definitions and winsorising for Tables 2 to 5.
- `20_episode_details.py`: lending TVL around DeFi exploits, the Binance path and gaps in token feeds (Section 6 text).
- `21_subperiods.py`: event studies estimated separately for 2019-2022 and 2023-2026, with the difference between the two.
- `news_data.py`: removes days on which GDELT coverage failed (news series end on 2 October 2026). Used by the scripts above.
- `04_figures.py`, `14_tables.py`, `15_macros.py`: figures, tables and numbers quoted in the text. Run after the scripts above.
- `22_short_version_tables.py`: tables of a shorter version of the paper. Run last.

## Changes
- December 2026: sample extended to 20 December 2026. News series end on 2 October 2026, because GDELT coverage failed after that date; the first version of the paper used them until 14 November 2026. New analysis of gross flows, news-defined events and hacked exchanges in constant prices. Download script added. DefiLlama stocks are dated to the day that has just ended (they were one day late), the daily regression no longer includes the lagged outcome, intervals include the uncertainty of the same-year mean, and short gaps in token feeds are filled. Event studies by period (2019-2022 and 2023-2026) added.
- November 2026: first version.

## License
Code is released under the MIT License. Event lists are provided with their public sources; source data remain subject to their providers' terms.
