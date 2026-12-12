# Stage 1 gap analysis

Source: finalized Stage 1 comparison.csv. Differences are ours minus paper. Provisional limits are 0.03 ER and 15% other metrics. Adjusted decisions also require all three seed estimates. GS distance metrics pool scenarios.

| Dataset | Scenario | Delta/method | Metric | Paper | A | B | C |
|---|---|---|---|---:|---:|---:|---:|
| diabetes | Architecture | 0.8 | dist | 0.488 | 0.27711172950372803 | 0.2201027217056334 | 0.1554810344482226 |
| diabetes | Architecture | 0.8 | er | 0.966 | 0.9429012345679012 | 0.9630555555555556 | 0.9376344086021505 |
| diabetes | Architecture | 0.9 | dist | 0.607 | 0.3696894616504854 | 0.2553151356383443 | 0.25277403975068885 |
| diabetes | Architecture | 0.9 | er | 0.975 | 0.9790123456790123 | 1.0 | 0.9774193548387097 |
| diabetes | Architecture | GS | er | 0.939 | 0.4703703703703704 | 0.6230555555555556 | 0.6231944444444445 |
| diabetes | Bootstrap | 0.8 | dist | 0.445 | 0.5094389331978746 | 0.3231016254971145 | 0.40818304109479303 |
| diabetes | Bootstrap | 0.8 | er | 0.903 | 0.927027027027027 | 0.9523148148148148 | 0.9219931271477664 |
| diabetes | Bootstrap | 0.9 | dist | 0.583 | 0.7734652512143357 | 0.4668507987576225 | 0.5694190989810199 |
| diabetes | Bootstrap | 0.9 | er | 0.937 | 0.9774774774774775 | 1.0 | 0.9777011494252874 |
| diabetes | Bootstrap | GS | er | 0.852 | 0.44682539682539685 | 0.4984126984126984 | 0.4722222222222222 |
| diabetes | Seed | 0.8 | dist | 0.247 | 3.1593709785887145 | 0.13100763665965226 | 0.1301867598190114 |
| diabetes | Seed | 0.8 | er | 0.871 | 0.9366666666666666 | 0.9601550387596899 | 0.941321044546851 |
| diabetes | Seed | 0.9 | dist | 0.315 | 0.3308640163275688 | 0.19726981941000282 | 0.19395505734150667 |
| diabetes | Seed | 0.9 | er | 0.902 | 0.9763333333333334 | 1.0 | 0.9789554531490016 |
| diabetes | Seed | GS | er | 0.853 | 0.4614814814814815 | 0.6383333333333333 | 0.6565277777777778 |
| fico | Architecture | 0.8 | dist | 1.538 | 1.8012066924561017 | 0.47720236039384417 | 0.482709992254776 |
| fico | Architecture | 0.8 | er | 0.904 | 0.9291358024691359 | 0.9614814814814815 | 0.9414814814814815 |
| fico | Architecture | 0.9 | dist | 1.697 | 2.4886635795930734 | 0.7264478864679411 | 0.6996634302261672 |
| fico | Architecture | 0.9 | er | 0.935 | 0.9768721090136268 | 1.0 | 0.9787654320987654 |
| fico | Architecture | GS | er | 0.862 | 0.47074074074074074 | 0.6285185185185185 | 0.6246913580246913 |
| fico | Bootstrap | 0.8 | dist | 2.288 | 1.3434509617853587 | 0.9741821794724923 | 1.0592519291903388 |
| fico | Bootstrap | 0.8 | er | 0.833 | 0.9334682860998651 | 0.9558024691358025 | 0.92 |
| fico | Bootstrap | 0.9 | dist | 3.547 | 1.8479768401683845 | 1.4177755335089366 | 1.4839309663522764 |
| fico | Bootstrap | 0.9 | er | 0.88 | 0.9791327913279133 | 1.0 | 0.9683950617283951 |
| fico | Bootstrap | GS | er | 0.794 | 0.5248148148148148 | 0.5545679012345679 | 0.48419753086419753 |
| fico | Seed | 0.8 | dist | 1.42 | 1.4415500667837637 | 0.5321578151135284 | 0.5472891851395806 |
| fico | Seed | 0.8 | er | 0.826 | 0.9295953317265001 | 0.9588888888888889 | 0.9395061728395062 |
| fico | Seed | 0.9 | dist | 1.927 | 1.8583834054334651 | 0.7356036601728392 | 0.8010792616107673 |
| fico | Seed | 0.9 | er | 0.902 | 0.9775537634408602 | 1.0 | 0.9769135802469135 |
| fico | Seed | GS | er | 0.752 | 0.48790123456790124 | 0.5755555555555556 | 0.5775308641975309 |

## Family results

- diabetes, er, A: 3/9 provisional passes; 1/9 adjusted passes. Failures are 3 below and 3 above the target.
- diabetes, er, B: 2/9 provisional passes; 2/9 adjusted passes. Failures are 3 below and 4 above the target.
- diabetes, er, C: 3/9 provisional passes; 3/9 adjusted passes. Failures are 3 below and 3 above the target.
- diabetes, l1, A: 2/7 provisional passes; 2/7 adjusted passes. Failures are 3 below and 2 above the target.
- diabetes, l1, B: 2/7 provisional passes; 2/7 adjusted passes. Failures are 5 below and 0 above the target.
- diabetes, l1, C: 2/7 provisional passes; 2/7 adjusted passes. Failures are 5 below and 0 above the target.
- diabetes, l2, A: 0/7 provisional passes; 2/7 adjusted passes. Failures are 4 below and 3 above the target.
- diabetes, l2, B: 2/7 provisional passes; 2/7 adjusted passes. Failures are 5 below and 0 above the target.
- diabetes, l2, C: 2/7 provisional passes; 2/7 adjusted passes. Failures are 5 below and 0 above the target.
- diabetes, plaus, A: 6/7 provisional passes; 3/7 adjusted passes. Failures are 0 below and 1 above the target.
- diabetes, plaus, B: 6/7 provisional passes; 6/7 adjusted passes. Failures are 1 below and 0 above the target.
- diabetes, plaus, C: 5/7 provisional passes; 5/7 adjusted passes. Failures are 2 below and 0 above the target.
- diabetes, dist, A: 2/6 provisional passes; 2/6 adjusted passes. Failures are 2 below and 2 above the target.
- diabetes, dist, B: 0/6 provisional passes; 2/6 adjusted passes. Failures are 6 below and 0 above the target.
- diabetes, dist, C: 2/6 provisional passes; 2/6 adjusted passes. Failures are 4 below and 0 above the target.
- fico, er, A: 1/9 provisional passes; 1/9 adjusted passes. Failures are 3 below and 5 above the target.
- fico, er, B: 0/9 provisional passes; 0/9 adjusted passes. Failures are 3 below and 6 above the target.
- fico, er, C: 0/9 provisional passes; 0/9 adjusted passes. Failures are 3 below and 6 above the target.
- fico, l1, A: 4/7 provisional passes; 4/7 adjusted passes. Failures are 3 below and 0 above the target.
- fico, l1, B: 1/7 provisional passes; 1/7 adjusted passes. Failures are 6 below and 0 above the target.
- fico, l1, C: 1/7 provisional passes; 1/7 adjusted passes. Failures are 6 below and 0 above the target.
- fico, l2, A: 4/7 provisional passes; 4/7 adjusted passes. Failures are 3 below and 0 above the target.
- fico, l2, B: 1/7 provisional passes; 1/7 adjusted passes. Failures are 6 below and 0 above the target.
- fico, l2, C: 1/7 provisional passes; 1/7 adjusted passes. Failures are 6 below and 0 above the target.
- fico, plaus, A: 5/7 provisional passes; 5/7 adjusted passes. Failures are 2 below and 0 above the target.
- fico, plaus, B: 5/7 provisional passes; 5/7 adjusted passes. Failures are 2 below and 0 above the target.
- fico, plaus, C: 6/7 provisional passes; 6/7 adjusted passes. Failures are 1 below and 0 above the target.
- fico, dist, A: 2/6 provisional passes; 3/6 adjusted passes. Failures are 2 below and 2 above the target.
- fico, dist, B: 0/6 provisional passes; 0/6 adjusted passes. Failures are 6 below and 0 above the target.
- fico, dist, C: 0/6 provisional passes; 0/6 adjusted passes. Failures are 6 below and 0 above the target.

## Every cell and difference

| Dataset | Scenario | Delta/method | Metric | Protocol | Difference | Provisional pass | Adjusted pass |
|---|---|---|---|---|---:|---|---|
| diabetes | Architecture | 0.8 | dist | A | -0.210888 | False | False |
| diabetes | Architecture | 0.8 | dist | B | -0.267897 | False | False |
| diabetes | Architecture | 0.8 | dist | C | -0.332519 | False | False |
| diabetes | Architecture | 0.8 | er | A | -0.023099 | True | False |
| diabetes | Architecture | 0.8 | er | B | -0.002944 | True | True |
| diabetes | Architecture | 0.8 | er | C | -0.028366 | True | True |
| diabetes | Architecture | 0.8 | l1 | A | -0.189777 | False | False |
| diabetes | Architecture | 0.8 | l1 | B | -0.177780 | False | False |
| diabetes | Architecture | 0.8 | l1 | C | -0.244021 | False | False |
| diabetes | Architecture | 0.8 | l2 | A | -0.087793 | False | False |
| diabetes | Architecture | 0.8 | l2 | B | -0.078683 | False | False |
| diabetes | Architecture | 0.8 | l2 | C | -0.107244 | False | False |
| diabetes | Architecture | 0.8 | plaus | A | -0.028179 | True | False |
| diabetes | Architecture | 0.8 | plaus | B | -0.048735 | True | True |
| diabetes | Architecture | 0.8 | plaus | C | -0.059809 | False | False |
| diabetes | Architecture | 0.9 | dist | A | -0.237311 | False | False |
| diabetes | Architecture | 0.9 | dist | B | -0.351685 | False | False |
| diabetes | Architecture | 0.9 | dist | C | -0.354226 | False | False |
| diabetes | Architecture | 0.9 | er | A | +0.004012 | True | False |
| diabetes | Architecture | 0.9 | er | B | +0.025000 | True | True |
| diabetes | Architecture | 0.9 | er | C | +0.002419 | True | True |
| diabetes | Architecture | 0.9 | l1 | A | -0.192023 | False | False |
| diabetes | Architecture | 0.9 | l1 | B | -0.248726 | False | False |
| diabetes | Architecture | 0.9 | l1 | C | -0.257400 | False | False |
| diabetes | Architecture | 0.9 | l2 | A | -0.097829 | False | False |
| diabetes | Architecture | 0.9 | l2 | B | -0.109472 | False | False |
| diabetes | Architecture | 0.9 | l2 | C | -0.118074 | False | False |
| diabetes | Architecture | 0.9 | plaus | A | -0.026905 | True | False |
| diabetes | Architecture | 0.9 | plaus | B | -0.058154 | False | False |
| diabetes | Architecture | 0.9 | plaus | C | -0.059103 | False | False |
| diabetes | Architecture | GS | er | A | -0.468630 | False | False |
| diabetes | Architecture | GS | er | B | -0.315944 | False | False |
| diabetes | Architecture | GS | er | C | -0.315806 | False | False |
| diabetes | Bootstrap | 0.8 | dist | A | +0.064439 | True | True |
| diabetes | Bootstrap | 0.8 | dist | B | -0.121898 | False | True |
| diabetes | Bootstrap | 0.8 | dist | C | -0.036817 | True | True |
| diabetes | Bootstrap | 0.8 | er | A | +0.024027 | True | True |
| diabetes | Bootstrap | 0.8 | er | B | +0.049315 | False | False |
| diabetes | Bootstrap | 0.8 | er | C | +0.018993 | True | True |
| diabetes | Bootstrap | 0.8 | l1 | A | +0.119979 | True | True |
| diabetes | Bootstrap | 0.8 | l1 | B | -0.077599 | True | True |
| diabetes | Bootstrap | 0.8 | l1 | C | -0.012523 | True | True |
| diabetes | Bootstrap | 0.8 | l2 | A | +0.058153 | False | True |
| diabetes | Bootstrap | 0.8 | l2 | B | -0.019931 | True | True |
| diabetes | Bootstrap | 0.8 | l2 | C | +0.000590 | True | True |
| diabetes | Bootstrap | 0.8 | plaus | A | +0.001003 | True | True |
| diabetes | Bootstrap | 0.8 | plaus | B | -0.023975 | True | True |
| diabetes | Bootstrap | 0.8 | plaus | C | -0.019994 | True | True |
| diabetes | Bootstrap | 0.9 | dist | A | +0.190465 | False | True |
| diabetes | Bootstrap | 0.9 | dist | B | -0.116149 | False | True |
| diabetes | Bootstrap | 0.9 | dist | C | -0.013581 | True | True |
| diabetes | Bootstrap | 0.9 | er | A | +0.040477 | False | False |
| diabetes | Bootstrap | 0.9 | er | B | +0.063000 | False | False |
| diabetes | Bootstrap | 0.9 | er | C | +0.040701 | False | False |
| diabetes | Bootstrap | 0.9 | l1 | A | +0.246463 | False | True |
| diabetes | Bootstrap | 0.9 | l1 | B | -0.072277 | True | True |
| diabetes | Bootstrap | 0.9 | l1 | C | -0.020737 | True | True |
| diabetes | Bootstrap | 0.9 | l2 | A | +0.111815 | False | True |
| diabetes | Bootstrap | 0.9 | l2 | B | -0.020937 | True | True |
| diabetes | Bootstrap | 0.9 | l2 | C | -0.002053 | True | True |
| diabetes | Bootstrap | 0.9 | plaus | A | +0.048829 | True | True |
| diabetes | Bootstrap | 0.9 | plaus | B | -0.022283 | True | True |
| diabetes | Bootstrap | 0.9 | plaus | C | -0.012160 | True | True |
| diabetes | Bootstrap | GS | er | A | -0.405175 | False | False |
| diabetes | Bootstrap | GS | er | B | -0.353587 | False | False |
| diabetes | Bootstrap | GS | er | C | -0.379778 | False | False |
| diabetes | Seed | 0.8 | dist | A | +2.912371 | False | False |
| diabetes | Seed | 0.8 | dist | B | -0.115992 | False | False |
| diabetes | Seed | 0.8 | dist | C | -0.116813 | False | False |
| diabetes | Seed | 0.8 | er | A | +0.065667 | False | False |
| diabetes | Seed | 0.8 | er | B | +0.089155 | False | False |
| diabetes | Seed | 0.8 | er | C | +0.070321 | False | False |
| diabetes | Seed | 0.8 | l1 | A | +2.745871 | False | False |
| diabetes | Seed | 0.8 | l1 | B | -0.181029 | False | False |
| diabetes | Seed | 0.8 | l1 | C | -0.175296 | False | False |
| diabetes | Seed | 0.8 | l2 | A | +1.085575 | False | False |
| diabetes | Seed | 0.8 | l2 | B | -0.069417 | False | False |
| diabetes | Seed | 0.8 | l2 | C | -0.065719 | False | False |
| diabetes | Seed | 0.8 | plaus | A | +1.061611 | False | False |
| diabetes | Seed | 0.8 | plaus | B | -0.036158 | True | True |
| diabetes | Seed | 0.8 | plaus | C | -0.029932 | True | True |
| diabetes | Seed | 0.9 | dist | A | +0.015864 | True | False |
| diabetes | Seed | 0.9 | dist | B | -0.117730 | False | False |
| diabetes | Seed | 0.9 | dist | C | -0.121045 | False | False |
| diabetes | Seed | 0.9 | er | A | +0.074333 | False | False |
| diabetes | Seed | 0.9 | er | B | +0.098000 | False | False |
| diabetes | Seed | 0.9 | er | C | +0.076955 | False | False |
| diabetes | Seed | 0.9 | l1 | A | -0.119785 | True | False |
| diabetes | Seed | 0.9 | l1 | B | -0.180583 | False | False |
| diabetes | Seed | 0.9 | l1 | C | -0.175405 | False | False |
| diabetes | Seed | 0.9 | l2 | A | -0.055975 | False | False |
| diabetes | Seed | 0.9 | l2 | B | -0.069266 | False | False |
| diabetes | Seed | 0.9 | l2 | C | -0.066095 | False | False |
| diabetes | Seed | 0.9 | plaus | A | -0.004549 | True | False |
| diabetes | Seed | 0.9 | plaus | B | -0.035636 | True | True |
| diabetes | Seed | 0.9 | plaus | C | -0.030534 | True | True |
| diabetes | Seed | GS | er | A | -0.391519 | False | False |
| diabetes | Seed | GS | er | B | -0.214667 | False | False |
| diabetes | Seed | GS | er | C | -0.196472 | False | False |
| fico | Architecture | 0.8 | dist | A | +0.263207 | False | True |
| fico | Architecture | 0.8 | dist | B | -1.060798 | False | False |
| fico | Architecture | 0.8 | dist | C | -1.055290 | False | False |
| fico | Architecture | 0.8 | er | A | +0.025136 | True | True |
| fico | Architecture | 0.8 | er | B | +0.057481 | False | False |
| fico | Architecture | 0.8 | er | C | +0.037481 | False | False |
| fico | Architecture | 0.8 | l1 | A | -0.294483 | True | True |
| fico | Architecture | 0.8 | l1 | B | -0.658065 | False | False |
| fico | Architecture | 0.8 | l1 | C | -0.628051 | False | False |
| fico | Architecture | 0.8 | l2 | A | -0.076510 | True | True |
| fico | Architecture | 0.8 | l2 | B | -0.165146 | False | False |
| fico | Architecture | 0.8 | l2 | C | -0.164271 | False | False |
| fico | Architecture | 0.8 | plaus | A | -0.042530 | True | True |
| fico | Architecture | 0.8 | plaus | B | -0.086701 | True | True |
| fico | Architecture | 0.8 | plaus | C | -0.087818 | True | True |
| fico | Architecture | 0.9 | dist | A | +0.791664 | False | False |
| fico | Architecture | 0.9 | dist | B | -0.970552 | False | False |
| fico | Architecture | 0.9 | dist | C | -0.997337 | False | False |
| fico | Architecture | 0.9 | er | A | +0.041872 | False | False |
| fico | Architecture | 0.9 | er | B | +0.065000 | False | False |
| fico | Architecture | 0.9 | er | C | +0.043765 | False | False |
| fico | Architecture | 0.9 | l1 | A | +0.267615 | True | True |
| fico | Architecture | 0.9 | l1 | B | -0.553555 | False | False |
| fico | Architecture | 0.9 | l1 | C | -0.518838 | False | False |
| fico | Architecture | 0.9 | l2 | A | +0.073504 | True | True |
| fico | Architecture | 0.9 | l2 | B | -0.137095 | False | False |
| fico | Architecture | 0.9 | l2 | C | -0.136181 | False | False |
| fico | Architecture | 0.9 | plaus | A | +0.079758 | True | True |
| fico | Architecture | 0.9 | plaus | B | -0.058991 | True | True |
| fico | Architecture | 0.9 | plaus | C | -0.056842 | True | True |
| fico | Architecture | GS | er | A | -0.391259 | False | False |
| fico | Architecture | GS | er | B | -0.233481 | False | False |
| fico | Architecture | GS | er | C | -0.237309 | False | False |
| fico | Bootstrap | 0.8 | dist | A | -0.944549 | False | False |
| fico | Bootstrap | 0.8 | dist | B | -1.313818 | False | False |
| fico | Bootstrap | 0.8 | dist | C | -1.228748 | False | False |
| fico | Bootstrap | 0.8 | er | A | +0.100468 | False | False |
| fico | Bootstrap | 0.8 | er | B | +0.122802 | False | False |
| fico | Bootstrap | 0.8 | er | C | +0.087000 | False | False |
| fico | Bootstrap | 0.8 | l1 | A | -1.033612 | False | False |
| fico | Bootstrap | 0.8 | l1 | B | -0.989865 | False | False |
| fico | Bootstrap | 0.8 | l1 | C | -0.944363 | False | False |
| fico | Bootstrap | 0.8 | l2 | A | -0.267228 | False | False |
| fico | Bootstrap | 0.8 | l2 | B | -0.250319 | False | False |
| fico | Bootstrap | 0.8 | l2 | C | -0.240805 | False | False |
| fico | Bootstrap | 0.8 | plaus | A | -0.117696 | True | True |
| fico | Bootstrap | 0.8 | plaus | B | -0.129814 | False | False |
| fico | Bootstrap | 0.8 | plaus | C | -0.125829 | True | True |
| fico | Bootstrap | 0.9 | dist | A | -1.699023 | False | False |
| fico | Bootstrap | 0.9 | dist | B | -2.129224 | False | False |
| fico | Bootstrap | 0.9 | dist | C | -2.063069 | False | False |
| fico | Bootstrap | 0.9 | er | A | +0.099133 | False | False |
| fico | Bootstrap | 0.9 | er | B | +0.120000 | False | False |
| fico | Bootstrap | 0.9 | er | C | +0.088395 | False | False |
| fico | Bootstrap | 0.9 | l1 | A | -1.675031 | False | False |
| fico | Bootstrap | 0.9 | l1 | B | -1.738352 | False | False |
| fico | Bootstrap | 0.9 | l1 | C | -1.711195 | False | False |
| fico | Bootstrap | 0.9 | l2 | A | -0.428790 | False | False |
| fico | Bootstrap | 0.9 | l2 | B | -0.439710 | False | False |
| fico | Bootstrap | 0.9 | l2 | C | -0.438161 | False | False |
| fico | Bootstrap | 0.9 | plaus | A | -0.251076 | False | False |
| fico | Bootstrap | 0.9 | plaus | B | -0.280141 | False | False |
| fico | Bootstrap | 0.9 | plaus | C | -0.283891 | False | False |
| fico | Bootstrap | GS | er | A | -0.269185 | False | False |
| fico | Bootstrap | GS | er | B | -0.239432 | False | False |
| fico | Bootstrap | GS | er | C | -0.309802 | False | False |
| fico | Seed | 0.8 | dist | A | +0.021550 | True | True |
| fico | Seed | 0.8 | dist | B | -0.887842 | False | False |
| fico | Seed | 0.8 | dist | C | -0.872711 | False | False |
| fico | Seed | 0.8 | er | A | +0.103595 | False | False |
| fico | Seed | 0.8 | er | B | +0.132889 | False | False |
| fico | Seed | 0.8 | er | C | +0.113506 | False | False |
| fico | Seed | 0.8 | l1 | A | -0.123784 | True | True |
| fico | Seed | 0.8 | l1 | B | -0.369414 | True | True |
| fico | Seed | 0.8 | l1 | C | -0.227978 | True | True |
| fico | Seed | 0.8 | l2 | A | -0.031289 | True | True |
| fico | Seed | 0.8 | l2 | B | -0.093589 | True | True |
| fico | Seed | 0.8 | l2 | C | -0.058881 | True | True |
| fico | Seed | 0.8 | plaus | A | +0.003287 | True | True |
| fico | Seed | 0.8 | plaus | B | -0.023640 | True | True |
| fico | Seed | 0.8 | plaus | C | +0.003724 | True | True |
| fico | Seed | 0.9 | dist | A | -0.068617 | True | True |
| fico | Seed | 0.9 | dist | B | -1.191396 | False | False |
| fico | Seed | 0.9 | dist | C | -1.125921 | False | False |
| fico | Seed | 0.9 | er | A | +0.075554 | False | False |
| fico | Seed | 0.9 | er | B | +0.098000 | False | False |
| fico | Seed | 0.9 | er | C | +0.074914 | False | False |
| fico | Seed | 0.9 | l1 | A | -0.171317 | True | True |
| fico | Seed | 0.9 | l1 | B | -0.640413 | False | False |
| fico | Seed | 0.9 | l1 | C | -0.481918 | False | False |
| fico | Seed | 0.9 | l2 | A | -0.045615 | True | True |
| fico | Seed | 0.9 | l2 | B | -0.163621 | False | False |
| fico | Seed | 0.9 | l2 | C | -0.125646 | False | False |
| fico | Seed | 0.9 | plaus | A | -0.005466 | True | True |
| fico | Seed | 0.9 | plaus | B | -0.065907 | True | True |
| fico | Seed | 0.9 | plaus | C | -0.036451 | True | True |
| fico | Seed | GS | er | A | -0.264099 | False | False |
| fico | Seed | GS | er | B | -0.176444 | False | False |
| fico | Seed | GS | er | C | -0.174469 | False | False |
| diabetes | pooled | GS | l1 | A | -0.262599 | False | False |
| diabetes | pooled | GS | l1 | B | -0.244071 | False | False |
| diabetes | pooled | GS | l1 | C | -0.243534 | False | False |
| diabetes | pooled | GS | l2 | A | -0.115186 | False | False |
| diabetes | pooled | GS | l2 | B | -0.101342 | False | False |
| diabetes | pooled | GS | l2 | C | -0.103926 | False | False |
| diabetes | pooled | GS | plaus | A | -0.051249 | True | True |
| diabetes | pooled | GS | plaus | B | -0.049803 | True | True |
| diabetes | pooled | GS | plaus | C | -0.046924 | True | True |
| fico | pooled | GS | l1 | A | -1.212376 | False | False |
| fico | pooled | GS | l1 | B | -0.779224 | False | False |
| fico | pooled | GS | l1 | C | -0.736016 | False | False |
| fico | pooled | GS | l2 | A | -0.313196 | False | False |
| fico | pooled | GS | l2 | B | -0.197868 | False | False |
| fico | pooled | GS | l2 | C | -0.189781 | False | False |
| fico | pooled | GS | plaus | A | -0.128105 | False | False |
| fico | pooled | GS | plaus | B | -0.078587 | True | True |
| fico | pooled | GS | plaus | C | -0.071800 | True | True |