# The research record

These documents record how CLAuDE reached its current form: what was tested, what was measured, what was kept and what was dropped. You don't need them to run the model or to learn how it works; for that, start at the [documentation index](../README.md).

They are kept as they were written, so an early document can describe a default that has since changed. The current defaults are in [`model/settings.toml`](../../model/settings.toml), and [HISTORY.md](HISTORY.md) shows the order of events. Comments in the code cite these files by name and section number, so neither is changed.

## The documents

| Document | What it covers | Written | What came after |
|---|---|---|---|
| [HISTORY.md](HISTORY.md) | A dated record of the work: what each step fixed, and what was tried and dropped | October to December 2026 | The best place to start |
| [CHANGES.md](CHANGES.md) | Every change to the code and the settings | October to December 2026 | |
| [DRY_CORE_ASSESSMENT.md](DRY_CORE_ASSESSMENT.md) | How well the winds work without water, and their weaknesses | 9 October 2026 | The radiation was calibrated and the default resolution raised the next day; water and terrain followed |
| [MOISTURE_ASSESSMENT.md](MOISTURE_ASSESSMENT.md) | Water vapour, rain and clouds: how they were added and checked | 16-18 October 2026 | Its greenhouse settings were replaced: see the next document |
| [RADIATION_ASSESSMENT.md](RADIATION_ASSESSMENT.md) | Sunlight absorbed in the air, the greenhouse effect from the gases, the layers | 19-20 October 2026; section 10 in November | The computed greenhouse effect became the default on 18 November |
| [SURFACE_PRESSURE_OPTIONS.md](SURFACE_PRESSURE_OPTIONS.md) | Why the subtropical highs and the surface westerlies were too weak, and the options | 20-21 October 2026 | Continued in the next document |
| [DYNAMICS_ASSESSMENT.md](DYNAMICS_ASSESSMENT.md) | The circulation, energy flows, deserts, ocean and ice, in 42 sections | 21 October to 9 December 2026 | Section 42 set the current defaults |

What is still wrong, and what might fix it, is in [NEXT_STEPS.md](../NEXT_STEPS.md).

## DYNAMICS_ASSESSMENT.md by topic

The sections are in the order the work was done. Here they are by topic; some appear twice.

**Where the model stood, and changes of defaults**

- [1. Summary](DYNAMICS_ASSESSMENT.md#1-summary)
- [2. What was found, and what was done, item by item](DYNAMICS_ASSESSMENT.md#2-what-was-found-and-what-was-done-item-by-item)
- [5. What is still wrong, and what each would take](DYNAMICS_ASSESSMENT.md#5-what-is-still-wrong-and-what-each-would-take)
- [6. Settings changed (now the defaults)](DYNAMICS_ASSESSMENT.md#6-settings-changed-now-the-defaults)
- [34. The new default measured again, and the surface's evaporation (23-24 Nov)](DYNAMICS_ASSESSMENT.md#34-the-new-default-measured-again-and-the-surfaces-evaporation-23-24-nov)
- [42. The proposed default at 1,200, 2,400 and 4,800 pixels (7-9 Dec): adopted](DYNAMICS_ASSESSMENT.md#42-the-proposed-default-at-1200-2400-and-4800-pixels-7-9-dec-adopted)

**How the results were measured**

- [7. The diagnostics (scratchpad `night2/`)](DYNAMICS_ASSESSMENT.md#7-the-diagnostics-scratchpad-night2)
- [8. A graded biome score: where the remaining accuracy is lost (22 Oct)](DYNAMICS_ASSESSMENT.md#8-a-graded-biome-score-where-the-remaining-accuracy-is-lost-22-oct)

**Radiation, the greenhouse effect and the climate's sensitivity**

- [12. Non-grey longwave radiation in bands (23 Oct)](DYNAMICS_ASSESSMENT.md#12-non-grey-longwave-radiation-in-bands-23-oct)
- [13. Making the four-band scheme usable: the weekend's work (23-25 Oct)](DYNAMICS_ASSESSMENT.md#13-making-the-four-band-scheme-usable-the-weekends-work-23-25-oct)
- [32. Why the air rises over subtropical land: the deserts' energy budget, and the greenhouse that follows the water (17-18 Nov)](DYNAMICS_ASSESSMENT.md#32-why-the-air-rises-over-subtropical-land-the-deserts-energy-budget-and-the-greenhouse-that-follows-the-water-17-18-nov)
- [33. The radiation: can a better longwave scheme make the deserts sinks, and how sensitive is the new default? (18-23 Nov)](DYNAMICS_ASSESSMENT.md#33-the-radiation-can-a-better-longwave-scheme-make-the-deserts-sinks-and-how-sensitive-is-the-new-default-18-23-nov)
- [39. The climate's sensitivity, the subtropical highs and the deserts, measured again (2-3 Dec)](DYNAMICS_ASSESSMENT.md#39-the-climates-sensitivity-the-subtropical-highs-and-the-deserts-measured-again-2-3-dec)
- [40. Why the computed greenhouse made the air more stable, and where the deserts' water comes from (3 Dec)](DYNAMICS_ASSESSMENT.md#40-why-the-computed-greenhouse-made-the-air-more-stable-and-where-the-deserts-water-comes-from-3-dec)

**Winds, momentum and pressure**

- [3. The angular momentum budget](DYNAMICS_ASSESSMENT.md#3-the-angular-momentum-budget)
- [17. The subtropical highs: a diagnostic year, second-order pressure upwinding, the vapour band, resolution and the ocean (28-29 Oct)](DYNAMICS_ASSESSMENT.md#17-the-subtropical-highs-a-diagnostic-year-second-order-pressure-upwinding-the-vapour-band-resolution-and-the-ocean-28-29-oct)
- [35. The circulation: diagnostics, damping and stability (24-25 Nov)](DYNAMICS_ASSESSMENT.md#35-the-circulation-diagnostics-damping-and-stability-24-25-nov)
- [39. The climate's sensitivity, the subtropical highs and the deserts, measured again (2-3 Dec)](DYNAMICS_ASSESSMENT.md#39-the-climates-sensitivity-the-subtropical-highs-and-the-deserts-measured-again-2-3-dec)
- [41. The weak trade winds: convective momentum transport and snow on land (4-7 Dec)](DYNAMICS_ASSESSMENT.md#41-the-weak-trade-winds-convective-momentum-transport-and-snow-on-land-4-7-dec)

**Why the subtropical air doesn't sink**

- [17. The subtropical highs: a diagnostic year, second-order pressure upwinding, the vapour band, resolution and the ocean (28-29 Oct)](DYNAMICS_ASSESSMENT.md#17-the-subtropical-highs-a-diagnostic-year-second-order-pressure-upwinding-the-vapour-band-resolution-and-the-ocean-28-29-oct)
- [26. Why the subtropical air doesn't sink: first investigations (8-9 Nov)](DYNAMICS_ASSESSMENT.md#26-why-the-subtropical-air-doesnt-sink-first-investigations-8-9-nov)
- [28. What drives the subtropical descent: zonal against regional, monsoon heating, and the missing inversion (10 Nov)](DYNAMICS_ASSESSMENT.md#28-what-drives-the-subtropical-descent-zonal-against-regional-monsoon-heating-and-the-missing-inversion-10-nov)
- [31. Levers on the subtropical descent: cooler eastern seas, an inversion, weaker radiative cooling, and the moisture's vertical transport (16-17 Nov)](DYNAMICS_ASSESSMENT.md#31-levers-on-the-subtropical-descent-cooler-eastern-seas-an-inversion-weaker-radiative-cooling-and-the-moistures-vertical-transport-16-17-nov)

**Deserts, rain and the land**

- [10. Reducing the rain over land (22 Oct)](DYNAMICS_ASSESSMENT.md#10-reducing-the-rain-over-land-22-oct)
- [11. Four years each: the defaults against the lower evaporation coefficient (23 Oct)](DYNAMICS_ASSESSMENT.md#11-four-years-each-the-defaults-against-the-lower-evaporation-coefficient-23-oct)
- [14. Why the deserts are too wet: convection by the column's moisture, thinner surface layers (26 Oct)](DYNAMICS_ASSESSMENT.md#14-why-the-deserts-are-too-wet-convection-by-the-columns-moisture-thinner-surface-layers-26-oct)
- [15. The deserts again: the score's coasts, terrain, a water-vapour band, whole pixels, sub-cloud moistening (27 Oct)](DYNAMICS_ASSESSMENT.md#15-the-deserts-again-the-scores-coasts-terrain-a-water-vapour-band-whole-pixels-sub-cloud-moistening-27-oct)
- [18. The land's rain: runoff, a surface resistance to evaporation, and a smaller evaporation coefficient (30 Oct - 1 Nov)](DYNAMICS_ASSESSMENT.md#18-the-lands-rain-runoff-a-surface-resistance-to-evaporation-and-a-smaller-evaporation-coefficient-30-oct---1-nov)
- [20. Where the score is lost, and a soil resistance that rises as the soil dries (2-3 Nov)](DYNAMICS_ASSESSMENT.md#20-where-the-score-is-lost-and-a-soil-resistance-that-rises-as-the-soil-dries-2-3-nov)
- [21. The stricter convection trigger at 2,400 pixels, the deserts' humidity budget, the monsoon, and rain that evaporates as it falls (3-4 Nov)](DYNAMICS_ASSESSMENT.md#21-the-stricter-convection-trigger-at-2400-pixels-the-deserts-humidity-budget-the-monsoon-and-rain-that-evaporates-as-it-falls-3-4-nov)
- [22. Bright deserts: a land albedo that rises as the soil dries (4-5 Nov)](DYNAMICS_ASSESSMENT.md#22-bright-deserts-a-land-albedo-that-rises-as-the-soil-dries-4-5-nov)
- [23. The check over Tibet: the plateau's height and heating, and the monsoon (5 Nov)](DYNAMICS_ASSESSMENT.md#23-the-check-over-tibet-the-plateaus-height-and-heating-and-the-monsoon-5-nov)
- [32. Why the air rises over subtropical land: the deserts' energy budget, and the greenhouse that follows the water (17-18 Nov)](DYNAMICS_ASSESSMENT.md#32-why-the-air-rises-over-subtropical-land-the-deserts-energy-budget-and-the-greenhouse-that-follows-the-water-17-18-nov)
- [40. Why the computed greenhouse made the air more stable, and where the deserts' water comes from (3 Dec)](DYNAMICS_ASSESSMENT.md#40-why-the-computed-greenhouse-made-the-air-more-stable-and-where-the-deserts-water-comes-from-3-dec)

**Convection and the air near the ground**

- [14. Why the deserts are too wet: convection by the column's moisture, thinner surface layers (26 Oct)](DYNAMICS_ASSESSMENT.md#14-why-the-deserts-are-too-wet-convection-by-the-columns-moisture-thinner-surface-layers-26-oct)
- [21. The stricter convection trigger at 2,400 pixels, the deserts' humidity budget, the monsoon, and rain that evaporates as it falls (3-4 Nov)](DYNAMICS_ASSESSMENT.md#21-the-stricter-convection-trigger-at-2400-pixels-the-deserts-humidity-budget-the-monsoon-and-rain-that-evaporates-as-it-falls-3-4-nov)
- [24. The convection's parameters: a sweep at 2,400 pixels (5-6 Nov)](DYNAMICS_ASSESSMENT.md#24-the-convections-parameters-a-sweep-at-2400-pixels-5-6-nov)
- [25. Downdraughts, the sub-cloud layers and the land's daily cycle (6-7 Nov)](DYNAMICS_ASSESSMENT.md#25-downdraughts-the-sub-cloud-layers-and-the-lands-daily-cycle-6-7-nov)
- [27. Why the tropical boundary layer is too dry, and a sweep of cloud absorption (9-10 Nov)](DYNAMICS_ASSESSMENT.md#27-why-the-tropical-boundary-layer-is-too-dry-and-a-sweep-of-cloud-absorption-9-10-nov)
- [41. The weak trade winds: convective momentum transport and snow on land (4-7 Dec)](DYNAMICS_ASSESSMENT.md#41-the-weak-trade-winds-convective-momentum-transport-and-snow-on-land-4-7-dec)

**The ocean and sea ice**

- [9. Wind-driven ocean gyres (22 Oct)](DYNAMICS_ASSESSMENT.md#9-wind-driven-ocean-gyres-22-oct)
- [19. The ocean heat test again, on the new defaults (2 Nov)](DYNAMICS_ASSESSMENT.md#19-the-ocean-heat-test-again-on-the-new-defaults-2-nov)
- [29. An ocean circulation for the eastern seas: thermocline, gyres and the return of the heat (11-12 Nov)](DYNAMICS_ASSESSMENT.md#29-an-ocean-circulation-for-the-eastern-seas-thermocline-gyres-and-the-return-of-the-heat-11-12-nov)
- [30. The ocean's heat export from the tropics, the spin-up, and the dry subtropics (13-16 Nov)](DYNAMICS_ASSESSMENT.md#30-the-oceans-heat-export-from-the-tropics-the-spin-up-and-the-dry-subtropics-13-16-nov)
- [36. The frozen northern seas and the summer polar high (25-26 Nov)](DYNAMICS_ASSESSMENT.md#36-the-frozen-northern-seas-and-the-summer-polar-high-25-26-nov)
- [37. A two-layer ocean: long spin-ups, and the gyres on top (26-30 Nov)](DYNAMICS_ASSESSMENT.md#37-a-two-layer-ocean-long-spin-ups-and-the-gyres-on-top-26-30-nov)
- [38. The ocean's overturning circulation for the slab sea (30 Nov - 2 Dec)](DYNAMICS_ASSESSMENT.md#38-the-oceans-overturning-circulation-for-the-slab-sea-30-nov---2-dec)

**Resolution and numerical stability**

- [4. Resolution](DYNAMICS_ASSESSMENT.md#4-resolution)
- [16. A numerical instability over steep terrain, and its fix (27 Oct)](DYNAMICS_ASSESSMENT.md#16-a-numerical-instability-over-steep-terrain-and-its-fix-27-oct)
- [35. The circulation: diagnostics, damping and stability (24-25 Nov)](DYNAMICS_ASSESSMENT.md#35-the-circulation-diagnostics-damping-and-stability-24-25-nov)
- [42. The proposed default at 1,200, 2,400 and 4,800 pixels (7-9 Dec): adopted](DYNAMICS_ASSESSMENT.md#42-the-proposed-default-at-1200-2400-and-4800-pixels-7-9-dec-adopted)

## Files these documents mention that are not here

- **`WORK_REPORT.md`** and the **`Diagnostic-tools/`** folder, including `earth_score.py`, which gave the biome scores, are not in this repository.
- **"The README's Water section"** and other mentions of `model/README.md` mean its text before December 2026. That text is now in [How it works](../how_it_works.md) and the [code guide](../code_guide.md).
- **Scripts in a "scratchpad"**, and folders such as `night2/`, `polar/` and `terrain/`, were working files and were not kept here.
