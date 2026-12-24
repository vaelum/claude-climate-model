# How CLAuDE works

CLAuDE simulates the atmosphere of a rocky, perfectly round planet. This page starts with the idea in plain words, then explains each process and the equations behind it. You don't need the later sections to run the model.

## Overview

The model divides the planet's surface into cells called [pixels](GLOSSARY.md#pixel), 1,200 by default. Above each pixel stands a column of air, cut into 20 [layers](GLOSSARY.md#layer). For each piece of air the model stores its temperature and humidity; for each edge between two pixels, a [boundary](GLOSSARY.md#boundary), it stores the wind.

Time moves forward in small jumps, or [timesteps](GLOSSARY.md#timestep), of at most 17 minutes. In each one, the model works out:

1. **Sunlight and heat.** The sun warms the ground, the ground warms the air, and both lose heat to space.
2. **Wind.** Differences in pressure push the air, the planet's rotation turns it, and the ground slows it.
3. **Transport.** The wind carries air, heat and water from pixel to pixel.
4. **Rising and mixing.** Warm air under cold air overturns. Damp air rises, condenses and rains.
5. **The surface.** Water evaporates, soil wets and dries, sea ice and snow come and go.

Nobody tells the model where the jet streams, trade winds or deserts should be. They form, or fail to, from these steps. After months of simulated time the planet settles into its climate, and that climate is the result.

Two rules hold throughout. **What should be conserved is conserved:** the mass of the air, its water and its energy don't leak away through rounding or shortcuts, and automatic checks confirm it. And **each process can be switched off** in the settings, so you can see what it does.

### Names and numbers

The defaults given here are those in [`settings.toml`](../model/settings.toml) and the code in December 2026. Many are the result of long tests: the [research record](research/README.md) says how each was chosen. Names in `CAPITALS` are constants in the code, and "check 12" is a numbered test in [`check_model.py`](../model/check_model.py).

## The grid

### Pixels

The pixel centres are spread evenly over the planet along a Fibonacci spiral (`fibonacci_spiral.py`). Each pixel is the area closest to its own centre, which makes a pattern of irregular cells known as a Voronoi pattern. The code uses the 'offset' form of the spiral, because the plain form leaves an irregular cluster of points at each end that made the model unstable.

### Vertical layers

The height of a layer is given as σ, or [sigma](GLOSSARY.md#sigma-σ): the pressure there as a fraction of the pressure at the ground. At the ground σ is 1, and at the top of the atmosphere it is 0. The layers therefore follow the ground: they rise over a mountain, and none of them runs into it. There is less air above a mountain, so each layer holds less of it there.

By default the 20 layers are evenly spaced in σ, so each holds the same share of the column's air. The setting `level_spacing` can also make them finer near the ground and the top, or take a list. In tests, 20 even layers suited the physics best, and 15 stretched ones were nearly as good at three-quarters of the cost ([RADIATION_ASSESSMENT.md, section 4](research/RADIATION_ASSESSMENT.md#4-the-layers)).

Temperature and horizontal wind are held at the middle of each layer. The vertical velocity is held on the interfaces between layers, and is zero at the ground and at the top. This arrangement is called a Lorenz grid (Satoh 2014, section 22.2; `grid.vertical_grid()`).

### Wind on the boundaries

The horizontal wind is held at the midpoint between each pair of neighbouring pixels, because wind is what carries air from one to the other. `wind_u` is the wind towards the east, and `wind_v` the wind towards the south.

The vertical velocity in the equations is $\dot\sigma$, the rate of change of σ (`sigma_dot` in the code). The upward velocity in m/s, `wind_w`, is only for plotting: it is estimated from the overturning circulation averaged around each line of latitude, so it is the same at every longitude.

### Regions of finer detail

Extra pixels can be added where more detail is wanted, for example with `build_atmosphere(n, extra_points=...)` or around steep terrain (see [Terrain](#terrain)). The grid is then smoothed so that pixel size changes gradually: 20 passes of Lloyd's algorithm move each centre to the middle of its own cell (`grid.smooth_points()`). Without this, the pixels at the edge of a finer region can be 8 times larger than their neighbours, which makes the numerics inaccurate and, in long runs, unstable.

The gradual change uses up some of the extra pixels, so the region at full detail is smaller than the one you asked for, by about 5 degrees in radius. An evenly spread grid needs no smoothing.

### Gradients

Because the grid never moves, each horizontal gradient and each interpolation is the same fixed sum of nearby values. `gradient_operators.py` works these out once, as matrices, and each timestep applies them with one multiplication.

The method is called local RBF-FD. The weights come from at least 25 nearby points, using r³ radial basis functions and polynomials up to cubic. The points are chosen by following neighbours outward rather than by distance, because where resolution changes, the nearest points all lie on the finer side and make the model unstable. They are placed on a flat map that keeps each one's true distance and direction. The original global interpolation (`global_linear`) and a more accurate one for small grids (`global_cubic`) are available through `build_atmosphere(n, gradient_method=...)`.

## Sunlight and heat

The temperature equation is in `thermodynamics.update_temp()`. The [grey](GLOSSARY.md#grey-radiation) radiation scheme is based on [Frierson, Held and Zurita-Gotor (2006)](https://www.gfdl.noaa.gov/bibliography/related_files/dmwf0601.pdf), with changes.

### Sunlight

The sun is overhead at a latitude that moves between +`axial_tilt` and −`axial_tilt` over the year (23.5 degrees by default), which gives the seasons. A run starts at the northern spring equinox. Sunlight arriving at a place is `star_brightness` × the cosine of the sun's angle from overhead, and zero at night. The planet turns eastward as Earth does, so the sun crosses the sky westward; `spin = "retrograde"` reverses both.

On its way down, the sunlight meets:

- **the high atmosphere,** which absorbs 5% of it, as ozone does on Earth (`moisture.OZONE_ABSORPTION`);
- **water vapour,** which absorbs a share that depends on the water in the sun's slanting path (Lacis and Hansen 1974), about 15% in the moist tropics. It warms each layer in proportion to its water;
- **clouds,** which reflect 47% of the light that falls on them;
- **the surface,** which reflects its [albedo](GLOSSARY.md#albedo): 13% for ground and sea, and more for ice and snow.

The first two need a planet with water and `vapour_absorbs_sunlight` on; the third needs clouds too. Without clouds, a single planet-wide `albedo` (0.3) stands for clouds and ground together.

### Heat radiated to space

Air and ground give off heat as infrared, or longwave, radiation. Each layer lets through a fraction exp(−[optical depth](GLOSSARY.md#optical-depth)) of the radiation that enters it, absorbs the rest, and radiates as a black body in proportion. The fluxes are worked out on the interfaces between layers, and each layer is warmed or cooled by the difference between what enters and what leaves. The scheme treats all infrared wavelengths alike, which is what 'grey' means.

### The greenhouse effect

By default (`greenhouse = "computed"`), the optical depth comes from the gases in the air, so it needs no calibration for each planet:

- **Well-mixed gases,** such as carbon dioxide, count the same everywhere, spread evenly through the air (after Byrne and O'Gorman 2013). The setting `greenhouse_gases` is their amount as a multiple of Earth's. An extra 0.06 has about the effect of doubling Earth's carbon dioxide. The default, 1.06, is a calibration: it gives the model Earth's temperature with snow and convective momentum transport on.
- **Water vapour** counts by the water in each pixel's own column, averaged over a year, and mostly low down. A moist column holds in more heat; a dry desert column lets more escape.

A planet with no water has only the first part, and is much colder.

With `greenhouse = "fixed"`, you set the optical depth yourself: `greenhouse_equator` and `greenhouse_poles`, with a smooth change (sin² of latitude) in between. Earth with water needs about 7.5 and 1.9. A dry planet is Earth-like with 6 and 1.5; adding 1 to both warms the surface by about 7 K. Depth falls with height as a mix of σ and σ⁴, one-tenth of it linear. Without that linear part the stratosphere is almost transparent and takes decades to settle.

Pressure matters too. Thicker air holds more of the absorbing gases, and each absorbs more at higher pressure, so the fixed depths and the well-mixed gases are scaled by the square of the surface pressure compared with Earth's. For water vapour, whose amount is already counted, only the second effect is added.

Clouds have no effect on longwave radiation by default; the calibrated greenhouse effect stands in for theirs. Radiation in two or more bands exists as an option in the code ([DYNAMICS_ASSESSMENT.md, sections 12 and 13](research/DYNAMICS_ASSESSMENT.md#12-non-grey-longwave-radiation-in-bands-23-oct)).

### Heat from the ground to the air

Warm ground heats the lowest layer of air by:

```math
H = \rho \, c_p \, C_H \, V \, (T_\text{ground} - T_\text{air})
```

Here $\rho$ is the density of the air, $c_p$ its heat capacity and $V$ the wind speed. $C_H$ is `SURFACE_HEAT_TRANSFER_COEFF`, 0.001. The wind counts as at least 1 m/s. The equation is solved implicitly, so it is stable for any timestep.

### Land, sea and their heat

Land warms and cools quickly, the sea slowly:

- **Land** has two layers of ground: a thin one that follows the day, over a deep one that keeps the longer average (Deardorff 1978). Its surface swings by roughly 10-15 K a day.
- **The sea** is a 50 m deep layer of still water, which takes about a year to follow a change. During the [spin-up](GLOSSARY.md#spin-up) it is a tenth as deep, so that it settles in weeks rather than years.

A coastal pixel has a share of each. The temperature 2 m above the ground, where weather stations measure, is worked out from the ground and the lowest layer (Monin-Obukhov similarity).

### Checking a planet's energy

Once a climate has settled, `thermodynamics.energy_budget(atmosphere)` gives the sunlight absorbed, the heat sent to space and the mean temperatures. The first two should be close to equal.

## The wind

`dynamics.update_winds()` steps the wind forward with the momentum equation (Satoh 2014, equation 3.3.54).

### What pushes the air

The scheme is called [TRiSK](GLOSSARY.md#trisk) (Thuburn et al. 2009; Ringler et al. 2010), and the MPAS model uses it on the same kind of grid. Only the wind *across* each boundary, $u$, is stepped forward, since that is what carries air between pixels:

```math
\begin{split}
\frac{\partial u}{\partial t} = {} & (\zeta + f) \, u^\perp - \frac{\partial (K + \Phi)}{\partial n} \\
& - R T \, \frac{\partial \ln p_s}{\partial n} - \dot\sigma \, \frac{\partial u}{\partial \sigma} - \text{friction}
\end{split}
```

| Term | Meaning |
|---|---|
| $(\zeta + f) u^\perp$ | the turning of the wind: $f$ by the planet's rotation (the [Coriolis effect](GLOSSARY.md#coriolis-effect)), $\zeta$ by the wind's own spin; $u^\perp$ is the wind along the boundary |
| $\partial (K + \Phi) / \partial n$ | the change from one pixel to the other of kinetic energy $K$ and [geopotential](GLOSSARY.md#geopotential) $\Phi$ (gravity × height) |
| $R T \partial \ln p_s / \partial n$ | the push from differences in surface pressure $p_s$ |
| $\dot\sigma \partial u / \partial \sigma$ | wind carried up or down from other layers |

Every horizontal term is a difference between two neighbouring pixels or corners. The spin $\zeta$ is measured exactly at each corner of the grid, as the circulation around it.

### Turning without gaining speed

The Coriolis effect turns the wind but must not speed it up. The wind along each boundary is rebuilt from the flow across its neighbours with weights chosen so that this force does no work, and so that a wind in balance with the pressure stays balanced. The force uses the average of the wind before and after the step (the Crank-Nicolson method, solved with three passes). The full wind used for plots and for heat from the ground is rebuilt with the same weights, to about 2% at 1,200 pixels.

### Very short boundaries

Where four pixels almost meet, a boundary can be a thousandth of the usual length. Almost no air crosses it, so no pressure holds its wind back, and it could drift to about 90 m/s. Boundaries shorter than 1% of the distance between their pixels' centres are therefore left out, and their two corners merged (`trisk.MERGE_BOUNDARIES`). Merging more than that made the pressure force create spin of its own.

### Smoothing the smallest scales

Motion piles up at the smallest scale the grid can hold, as noise. [Hyperviscosity](GLOSSARY.md#hyperviscosity) removes it: a smoothing (∇⁴) that acts strongly on the finest scale and hardly at all on larger ones (`trisk.build_hyperviscosity()`). It damps the finest scale over 3 days where pixels are 1,850 km apart, and faster in proportion where they are closer.

Left as it is, this smoothing would also slow the rotation of the whole atmosphere, and with it the planet's total [angular momentum](GLOSSARY.md#angular-momentum). The smoothing is shifted, as in spectral models, to leave that rotation alone (`trisk.HYPERVISCOSITY_KEEPS_ROTATION`).

### Friction and the boundary layer

The ground slows the air with a drag proportional to the square of the wind speed, and stronger over land than over the smoother sea (coefficients 0.0025 and 0.0012). It acts on the lowest layer.

The [boundary layer](GLOSSARY.md#boundary-layer) scheme (`boundary_layer.py`) then mixes heat, water and wind through the lowest kilometre or two, as turbulence does (Frierson et al. 2006). The mixing reaches higher by day, when the ground is warm, and is weak on still nights.

With `boundary_layer = false`, there is no such mixing, and friction instead acts on all the air below σ = 0.7, weakening with height. The setting `surface_drag` then chooses its form: `"linear"`, the fixed rates of the [Held and Suarez](GLOSSARY.md#held-suarez-test) (1994) benchmark; `"quadratic"`, the square law; or `"mixed"`, the square law over land only.

### The sponge layer

The model has a lid at the top of the atmosphere, and without help spurious winds grow beneath it. A [sponge layer](GLOSSARY.md#sponge-layer) damps the wind above σ = 0.2, more strongly towards the lid.

By default (`sponge = "waves"`), it damps mostly the departures from the average around each line of latitude, over 1 day at the lid. The average itself is damped a tenth as fast: without any damping it could run away over a cold pole. The momentum this takes out is put back lower in the same column (after Shepherd and Shaw 2004), because otherwise the surface winds would have to supply it. `sponge = "all"` damps the whole wind, which halves the jets.

## Air, pressure and energy

### Mass is conserved

The flow of air through each boundary leaves one pixel and enters the other, so none is lost. Adding up the flow into a column gives the change of its surface pressure. Adding it up layer by layer from the ground gives the vertical velocity (Satoh 2014, equation 22.2.4; `dynamics.update_sigma_dot()`).

The flow uses the surface pressure of the pixel the air comes from ('upwind'), because the average of the two made the model unstable in very strong winds. Over terrain, only the departure from the pressure expected at that height is treated this way. Otherwise the scheme would smooth pressure across steep slopes and push air uphill ([DYNAMICS_ASSESSMENT.md, section 16](research/DYNAMICS_ASSESSMENT.md#16-a-numerical-instability-over-steep-terrain-and-its-fix-27-oct)).

### Weight and height

Each layer rests on the ones below it (hydrostatic balance). Adding up the layers' thicknesses from the ground gives the height of each, in the form of Simmons and Burridge (1981; `dynamics.update_geopotential()`).

### Energy is conserved

Air warms when it is compressed and cools when it expands. The model works this out from the same terms that push the wind, so the heat lost is exactly the kinetic energy gained (`dynamics.conversion_heating()`). Kinetic energy removed by friction, smoothing and the sponge returns as heat where it was lost. In all, energy is conserved to about 0.01 W/m² (check 13). [HISTORY.md](research/HISTORY.md#10-13-october-radiation-resolution-energy-and-seasons) describes the designs that were tried and were unstable.

### How much air a planet has

`surface_pressure` is the pressure at sea level: 1,013 hPa for Earth. Together with gravity it sets how thick the atmosphere is. Because the layers are fractions of the surface pressure, they follow the atmosphere whatever its depth. With Earth's gravity the middle of the top layer is about 25 km up; with ten times Earth's gravity, about 2.6 km.

Pressure matters for climate too. In tests with Earth's sunlight, the average ground temperature rose from about 247 K at 10 hPa, where there is almost no greenhouse effect, to about 302 K at 1,013 hPa and 344 K at 2,026 hPa. (These tests used the fixed greenhouse effect, scaled for pressure.)

### Setting up another planet

You can build a planet from its physical properties. Star brightness falls with the square of the distance from the star: twice as far means a quarter of the light. A dry desert world has little water vapour, so a weak and even greenhouse effect, which `greenhouse = "computed"` works out by itself. Mars has a pressure near 6 hPa and Titan near 1,470.

## Carrying heat and water

The wind carries temperature and humidity along ([advection](GLOSSARY.md#advection)). `advection.py` does this for any quantity.

### From pixel to pixel

The air crossing a boundary brings the value of the pixel it comes from, extended to the boundary along that pixel's gradient. It is limited to lie between the two pixels' values, so that it can't create new highs or lows (`advection.boundary_values()`).

This second-order scheme blurs much less than taking the pixel's plain value. When a smooth blob is carried once around the planet at 150 pixels, 70% of its peak survives, against 16% with the simple scheme (check 7). Less blurring keeps the contrast between equator and poles sharper, so the jet streams are stronger. `horizontal_advection_order = 1` selects the simple one.

### From layer to layer

Vertical transport works the same way, with a van Leer limiter on the slope (a 'MUSCL' scheme). In tests on a single column it was 5 to 10 times more accurate than the simple scheme.

### Nothing gained or lost

What leaves one pixel enters another, using exactly the same flow of air as the mass equation. Transport therefore conserves heat and water, and a uniform temperature stays uniform (check 14). Directions are worked out in three dimensions, so the poles need no special treatment.

`advect_temperature = false` stops the wind carrying heat sideways, to show what that does.

## Rising air

### Dry convection

When the ground heats the lowest air enough, warm air lies under colder air and overturns. In nature this happens on scales much smaller than a pixel, so the model can't show it directly. Without a scheme for it, it develops cells of rising air that grow without limit.

`convection.convective_adjustment()` mixes any unstable layers to one potential temperature, keeping their heat (Manabe and Strickler 1964). It finds the result for all columns at once from a formula. `convective_adjustment = false` switches it off.

### Moist convection

Damp air has fuel of its own: when its water condenses, it warms, and keeps rising. This is how thunderstorms work, and `moisture.convect()` uses the simplified [Betts-Miller scheme](GLOSSARY.md#betts-miller-scheme) of Frierson (2007).

1. Air from the lowest layer is lifted. It cools as dry air does until it is saturated, then more slowly as its water condenses and falls out.
2. If the lifted air would be warmer than its surroundings, and so has energy to rise, the column convects.
3. The column moves towards the lifted air's temperature and 70% relative humidity, over 2 hours.

If this would both dry and warm the column, it is deep convection, and it rains. The temperatures are shifted so that the heat released matches the water that rains out (check 21). Otherwise it is shallow: heat and water move within the column, and no rain falls.

Several other ways of triggering and shaping convection exist as options in `moisture.py`, all off. None made Earth's climates better overall ([RADIATION_ASSESSMENT.md, section 5](research/RADIATION_ASSESSMENT.md#5-the-subtropics-rain-and-the-convection-trigger); [DYNAMICS_ASSESSMENT.md, sections 24](research/DYNAMICS_ASSESSMENT.md#24-the-convections-parameters-a-sweep-at-2400-pixels-5-6-nov) and [25](research/DYNAMICS_ASSESSMENT.md#25-downdraughts-the-sub-cloud-layers-and-the-lands-daily-cycle-6-7-nov)).

### Convection mixes the wind

Rising air also takes its momentum with it. Where deep convection rains, the wind moves towards its average over the layers involved, over 12 hours (`convective_momentum_transport`). The column keeps its momentum, and the kinetic energy lost becomes heat. On Earth this reduces the excess rain in the tropics ([DYNAMICS_ASSESSMENT.md, section 41](research/DYNAMICS_ASSESSMENT.md#41-the-weak-trade-winds-convective-momentum-transport-and-snow-on-land-4-7-dec)).

## Water

Water vapour is held as [specific humidity](GLOSSARY.md#specific-humidity), in kg per kg of air. It comes only from the sea and from ground that rain has wetted, so a planet without seas stays dry. In that case, or with `moisture = false`, the model is exactly the dry model.

The water in the air changes only by evaporation and rain (check 24). Its weight is not counted in the mass of the air. Now and then transport leaves a tiny negative humidity in very dry air; the shortfall is taken from the rest of the column, or if need be from all the air.

### Evaporation

Water evaporates from sea, ice and wet ground (`moisture.surface_fluxes()`):

```math
E = \rho \, C_E \, V \, \beta \, (q_\text{ground} - q_\text{air})
```

Here $q_\text{air}$ is the humidity of the air, and $q_\text{ground}$ the saturation humidity at the ground's temperature: the most that air that warm can hold. $C_E$ equals $C_H$, and $\rho$ and $V$ are as for [heat](#heat-from-the-ground-to-the-air). Saturation humidity comes from the formula of Bolton (1980), and the ground loses the heat that evaporation takes (2.5 million J per kg). $\beta$ is 1 over sea and ice, and over land depends on the soil.

### Soil

The soil is a 'bucket' holding at most 150 mm of water (Manabe 1969). Rain fills it, evaporation empties it, and the overflow runs off and is not followed further. $\beta$ rises with the water in the bucket and reaches 1 when it is three-quarters full.

On land, plants and soil also hold water back. A surface resistance of 100 s/m, in series with the air's own, stands for this (`moisture.LAND_SURFACE_RESISTANCE`). The soil starts dry.

### Rain

Air that holds more vapour than it can condenses the excess, which warms it, and the water falls at once (`moisture.condense()`).

Rain partly evaporates on its way down, more in dry air and proportionally more when it is light (`moisture.RAIN_EVAPORATION`). On Earth this dries the Sahara and leaves heavy tropical rain almost unchanged.

The saved states hold both the current rain and the total since the start of the run, so the rain between two states is exact.

### Clouds

A layer is partly cloudy above 80% [relative humidity](GLOSSARY.md#relative-humidity) and fully cloudy at 100%. Rain from convection adds cloud (Slingo 1987), and so does a strong temperature inversion over the sea, as with the low cloud off California (Klein and Hartmann 1993). Neighbouring cloudy layers overlap as much as they can, separate ones at random (`moisture.update_clouds()`).

Clouds reflect sunlight, some of which bounces between cloud and ground. The ground absorbs `S (1 − C a_c)(1 − a_s) / (1 − a_s C a_c)`, where `S` is the sunlight reaching the clouds, `C` the cloud cover, and `a_c` and `a_s` the albedos of cloud and surface. When this was calibrated, Earth's overall albedo came out at 0.291 (measured: 0.29-0.30) with about 61% of the sky cloudy (measured: about 67%).

## Ice, snow and the ocean

### Sea ice

Sea water cooled to 271 K begins to freeze (`land_sea_processes.py`). Freezing releases heat, so the ice thickens over weeks, and it covers a pixel's sea fully once it is half a metre thick. Heat from the water below leaks up through it. Ice reflects 60% of the light and cuts the air off from the sea, so its surface can get much colder than open water. When warmed to 273 K, it melts.

`sea_ice_thermodynamics = false` selects a cruder form, in which a pixel's sea freezes or thaws all at once.

### Snow on land

Where the air 2 m above land is below freezing, rain and snowfall stay as snow, up to 2,000 mm of water (`snow.py`). Snow brightens the ground, fully from 20 mm: to an albedo of 0.65 in the open, but only 0.35 under forest, taken to grow where the warmest month is above 10 °C. It darkens as it nears melting. When it melts, it takes heat from the ground and wets the soil. Without snow, the model gave Earth's ice sheets a tundra climate ([DYNAMICS_ASSESSMENT.md, sections 41](research/DYNAMICS_ASSESSMENT.md#41-the-weak-trade-winds-convective-momentum-transport-and-snow-on-land-4-7-dec) and [42](research/DYNAMICS_ASSESSMENT.md#42-the-proposed-default-at-1200-2400-and-4800-pixels-7-9-dec-adopted)).

An option makes dry soil brighter as well (`land_sea_processes.DRY_LAND_ALBEDO`, off).

### The ocean

By default the sea stores heat but doesn't move it. Two options do:

- **`ocean_transport`** spreads heat through the surface water and lets the wind push it, with cold water welling up where it parts (`ocean.py`).
- **`ocean_overturning`** lets water sink where the sea is coldest and rise where it is warm, which carries heat to the cold seas (`overturning.py`). `"latitudes"` suits an Earth-like planet; `"coldest"` suits any, including one that always shows its star the same face.

Both are off because Earth's climates came out no better with them, or needed a different greenhouse setting.

## Terrain

Terrain comes from a height map (`terrain.py`; see [Mountains and seas](GETTING_STARTED.md#mountains-and-seas)).

### From picture to pixels

Each pixel gets the average height over its area, so the planet's average height is kept. Its share of land comes from the land map, or from which ground lies below height 0.

Features too small for the grid are then smoothed away. The default `smoothing` removes about 90% of a feature two pixels wide and 1% of one ten pixels wide. Broad plateaus such as Tibet keep their height; narrow ranges such as the Andes come out lower.

### Extra pixels on steep ground

`extra_points` places more pixels where the terrain is steepest. The error in representing terrain is the spread of heights within a pixel, and it is smallest when the density of pixels follows the slope. On Earth, 10,000 pixels plus 2,000 extra ones represent the terrain as well as 20,000 even ones, for about 85% of the cost. The smallest pixels set the timestep, so the run is slower everywhere.

### Air over mountains

The air starts at rest, with pressure falling with height as it should, so that nothing moves without a reason.

On sloping layers, the pressure force is a small difference between two large numbers, and a small error in it drives false winds. The model subtracts the error the force would have for still air at the planet's average temperature (Gary 1973; `dynamics.reference_pressure_force()`), and only departures from that state then give any error. In a test over a 5 km mountain two pixels wide, this cut the false wind after 10 days from 30 to 2.2 m/s. Total energy, now including the air's height over the ground, is still conserved (check 16).

Thinner air over high ground also has a weaker greenhouse effect, scaled by each pixel's own pressure.

## The timestep

A pressure wave must not cross more than about one pixel per step, or errors grow: the surface pressure swings ever wider, and the model stops with a message that says so (a [blow-up](GLOSSARY.md#blow-up)). In tests the limit was 2.2-2.5 seconds per kilometre between the two closest pixel centres.

The model picks 2 seconds per kilometre, and never more than 17 minutes. Grids of 150 pixels use the full 17 minutes; at 2,400 pixels, where the closest centres are 404 km apart, the limit is about 13 minutes. Below the limit, the length hardly matters: runs with steps from 255 to 3,570 seconds had the same climate to within 0.1 K.

## Moving to a finer grid

A climate takes months to settle, and coarse grids are much quicker, so a run can start on a coarse one and move over (`regrid.change_resolution()`). Each variable is interpolated from the old positions to the new, the terrain is read again for the new pixels, and the total mass of air is kept. A little random noise (0.1 K) is added to set off weather systems, which a smooth, coarse state doesn't contain.

## What the model can't do yet

[NEXT_STEPS.md](NEXT_STEPS.md) lists the known weaknesses and what might fix them. [PERFORMANCE.md](PERFORMANCE.md#what-you-will-and-wont-see) says what each resolution can and can't show.

## References

Equation and section numbers in the code, such as "Satoh eq. 22.2.4", refer to Satoh (2014). The book is under copyright, so it is not in the repository.

- Bolton, D. (1980). The computation of equivalent potential temperature. Monthly Weather Review, 108, 1046-1053.
- Frierson, D. M. W. (2007). The dynamics of idealized convection schemes and their effect on the zonally averaged tropical circulation. Journal of the Atmospheric Sciences, 64, 1959-1976.
- Frierson, D. M. W., Held, I. M. and Zurita-Gotor, P. (2006). A gray-radiation aquaplanet moist GCM. Part I. Journal of the Atmospheric Sciences, 63, 2548-2566.
- Geleyn, J.-F. and Hollingsworth, A. (1979). An economical analytical method for the computation of the interaction between scattering and line absorption of radiation. Contributions to Atmospheric Physics, 52, 1-16.
- Held, I. M. and Suarez, M. J. (1994). A proposal for the intercomparison of the dynamical cores of atmospheric general circulation models. Bulletin of the American Meteorological Society, 75, 1825-1830.
- Manabe, S. (1969). Climate and the ocean circulation: I. The atmospheric circulation and the hydrology of the earth's surface. Monthly Weather Review, 97, 739-774.
- Manabe, S. and Strickler, R. F. (1964). Thermal equilibrium of the atmosphere with a convective adjustment. Journal of the Atmospheric Sciences, 21, 361-385.
- Satoh, M. (2014). Atmospheric Circulation Dynamics and General Circulation Models, 2nd edition. Springer-Praxis.
- Simmons, A. J. and Burridge, D. M. (1981). An energy and angular-momentum conserving vertical finite-difference scheme and hybrid vertical coordinates. Monthly Weather Review, 109, 758-766.
- Slingo, J. M. (1987). The development and verification of a cloud prediction scheme for the ECMWF model. Quarterly Journal of the Royal Meteorological Society, 113, 899-927.

The other papers named on this page are cited in the code, next to what uses them.
