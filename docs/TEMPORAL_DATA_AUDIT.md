# Temporal data audit · 2026-12-12

Supplied sources are https://www.kaggle.com/datasets/wordsforthewise/lending-club and https://www.kaggle.com/datasets/larsen0966/sba-loans-case-data-set. The web reader retrieved page titles but no readable dataset description. Snapshot date and original feature availability remain unverified.

## SBA

The local breast_cancer.csv contains 2,102 unique loan IDs, 686 charge-offs and 1,416 paid-in-full loans. ApprovalFY spans 1989–2012. Interpreting ApprovalDate as days since 1960-01-01 produces calendar dates 1988-11-23 through 2011-10-11 and agrees with the October-start fiscal year in all 2,102 rows. This is a data-supported interpretation pending primary documentation.

Term is a leakage candidate requiring investigation. Among paid-in-full rows, 1,327/1,416 have Term divisible by 12. Among charge-offs, 633/686 have Term not divisible by 12. This association alone does not establish causation or prove a coding rule. Term and derived RealEstate/daysterm should be excluded from the initial feature proposal until their origination-time meaning is documented. ChgOffDate, ChgOffPrinGr and Default cannot serve as predictors of eventual default. Selection provenance of the 2,102-row subset remains unresolved.

## Lending Club

The accepted CSV has 151 columns and is about 1.68 GB. issue_d supplies an origination month. loan_status is a snapshot outcome; last_pymnt_d is not a verified default event date. Post-origination balances, payments, recoveries, hardship and settlement information require exclusion from origination-time prediction. Rejected applications have no repayment outcomes for this target.

The supplied files do not yet establish historical label availability. A chronological cohort comparison using final outcomes can be described as retrospective temporal evaluation. A deployment-faithful backtest additionally needs defensible rules for when each training label became available.

Next step is a streaming audit of accepted-loan cohort counts, statuses and terms. Run work/audit_lending_temporal.ps1. It writes aggregate counts and source hashes only. Calendar windows and prediction horizons will be selected after auditing sample and class counts, before any temporal model results.
