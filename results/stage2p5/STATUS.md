# Stage 2.5 status

Full Stage 2.5 was not started. The preregistered smoke projection is 43.36
hours at six workers, above the 12-hour hard gate. Only smoke artifacts exist
under this directory. No calibration mapping, world-level result CSV, selection
or backtest result was generated.

The projection separates 16.02 hours of model construction from 27.34 hours
of Growing-Spheres search. It uses 1,170 preregistered worlds and 638 models
per world, including M, 25 references, maximum certified pools and the
inflate-delta Bootstrap pool.

## Reduced-plan proposal requiring an amendment

Priority-preserving option: HELOC only, retain F0--F4, retain F1/F2 before F3,
use kappa `{1,4,16,64}`, and use seeds 345--347. This has 351 worlds and an
estimated 10.47 hours at six workers. It cannot establish the preregistered
both-dataset G2 condition, so its only permissible conclusion is an HELOC
feasibility result, not GO/PIVOT verdict evidence.

Cross-dataset option: retain both datasets and F0--F4, use kappa
`{1,4,16,64}`, and use only seed 345. This has 234 worlds and an estimated
6.99 hours at six workers. It preserves dataset coverage but leaves only one
replicate seed, making rotation-level inference weak. It also requires an
amendment.

No gate-compliant plan preserves both datasets, all three F1--F3 families,
the full five-seed replicate plan, and the requested kappa grid.
