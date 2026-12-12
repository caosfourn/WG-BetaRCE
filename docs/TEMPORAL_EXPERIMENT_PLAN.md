# Temporal cohort experiment plan · 2026-12-12

## Evidence and estimand

The Lending Club audit counted 2,260,701 CSV records, including 33 records missing issue month, status and term. Inspect these records as malformed/trailer candidates before exclusion. Source SHA-256 is 3eae03c28fd9d2e8a076ebeb73507e8d4d0f44d90500decdb0936e0933d1f36a.

For 36-month loans, all records issued in 2011–2014 have Fully Paid or Charged Off status. Counts are 14,101, 43,470, 100,422 and 162,570. Charge-offs are 1,499, 5,903, 12,378 and 22,315 respectively. In 2015, 147 of 283,173 remain outside these two statuses. In 2016–2018 the resolved share falls sharply.

Primary interpretation is retrospective model-update robustness across origination cohorts using final observed loan outcomes. Exact historical availability of labels is unverified. These data alone cannot establish a deployment-faithful early-warning backtest. Snapshot loan_status and last_pymnt_d do not identify the default event date reliably enough to define a fixed-horizon default target.

## Lending Club pilot proposal

Use 36-month loans issued in 2011–2014, target Charged Off=1 and Fully Paid=0. The desired CFE target is non-default=0. Keep both classes at their observed proportions. Each annual window is a separate cohort. Preserve immutable raw data and report excluded rows.

Calibration transition uses T0=2011, T1=2012 and T2=2013. Freeze κ from that transition before evaluating T0=2012, T1=2013 and T2=2014. This gives one held-out annual transition; seed repetitions do not increase the number of independent historical transitions. Report uncertainty conditional on these cohorts and show every seed. Expanding to shorter windows is a separate, declared sensitivity after sample and class counts are checked.

Within each cohort, reserve held-out query/model-quality rows using a fixed split. Fit all feature transforms on the current training window only, transform the historical and future windows with that fixed transform. Internal validation uses current-cohort training rows. Evaluate fixed CFEs on 100 independent NN retrains from the future cohort. Use the same query cohort and evaluation models for all methods.

Initial candidate numeric features are loan_amnt, annual_inc, dti, delinq_2yrs, inq_last_6mths, open_acc, pub_rec, revol_bal, revol_util, total_acc, fico_range_low and fico_range_high. Confirm availability and units before freezing the final feature list. Identifiers, employment text, zip codes and post-origination payment/recovery/settlement fields are excluded from predictors. FICO must remain internally consistent; use a single derived midpoint if this feature is retained. Feature feasibility is separate from distributional robustness.

Start with Bootstrap, WassFull, WassTrans and a constant-budget comparator. Use κ grid {1,4,16,64,256}, α=.95, (k,δ)=(32,.8),(64,.9). Fit κ only on calibration cohorts. A ceiling result remains unevaluable rather than motivating retrospective grid expansion. The constant budget is calibrated from the same past data. History W2-squared uses squared Euclidean costs on scaled numeric features, fixed subsampling and recorded seeds.

The first smoke run uses two queries and one seed to measure runtime. No full grid is authorized by this document alone before the measured budget and feature audit are reviewed. Runs exceeding 25 seconds are delivered as user-run launchers.

## SBA

The supplied file has 2,102 loans and only terminal outcomes. Approval dates interpreted as days since 1960-01-01 agree with fiscal years in every row. The sample is small and selected, and source feature availability remains unresolved. Use it initially as a secondary retrospective cohort study. Choose chronological blocks after tabulating class counts. Do not manufacture independent time replicates by repeating seeds.

Exclude Term, RealEstate and daysterm from the initial feature proposal pending origination-time verification. Exclude outcome fields, Selected, unidentified xx and post-approval derived fields. ApprovalDate/FY determine splits, not mutable CFE dimensions. A documented data dictionary is needed to freeze the remaining feature set.

## Reporting

Report base failure, conditional robust failure, certification yield, ER, coverage, fallback validity, L1/L2, distance-to-base, plausibility, sparsity and model/search runtime. Report model disagreement and probability difference on fixed held-out rows and CFEs. Preserve original dataset class proportions. All claims are restricted to these sampled cohorts and observed labels.
