# Glossary

These are the terms used in CLAuDE's documentation, in plain words. Those that need more detail link to it.

### Advection

The wind carrying something along: heat, water, or the wind's own momentum.

### Albedo

The share of sunlight that a surface reflects, from 0 (none) to 1 (all). Fresh snow is about 0.8 and open sea about 0.06.

### Angular momentum

How much spin something has around an axis. The atmosphere gains and loses it only by pushing on the ground, so it ties the winds near the ground to those far above.

### Betts-Miller scheme

A simple way to stand in for thunderstorms, which are too small for the grid. It nudges an unstable column of air towards the state that storms would leave behind. [More](HOW_IT_WORKS.md#moist-convection)

### Biome score

How much of Earth's land gets the right kind of landscape in the model, compared with a map of observed climates. The records give two figures, such as 51.8 / 58.6: the share that is exactly right, and a 'graded' score with part marks for near misses. Even real weather-station data scores only about 86 graded.

### Blow-up

A numerical failure. A small error feeds on itself and grows until the values are absurd and the run stops.

### Boundary

The edge shared by two neighbouring pixels. Winds are stored there. Not to be confused with the boundary layer.

### Boundary layer

The lowest kilometre or two of air, which is stirred by contact with the ground. [More](HOW_IT_WORKS.md#friction-and-the-boundary-layer)

### Coriolis effect

The turning of moving air by the planet's rotation: to the right in Earth's northern hemisphere, to the left in the southern.

### Eddies

Swirls that depart from the average wind around a line of latitude. At mid-latitudes they are the highs and lows of the weather map.

### Geopotential

Height multiplied by gravity: the energy needed to lift 1 kg of air to that height.

### Grey radiation

A simplification that treats all heat radiation as one colour, absorbed equally. Real gases absorb some wavelengths strongly and let others through.

### Hadley circulation

The large tropical overturning: air rises near the equator, moves towards the poles high up, sinks in the subtropics and returns near the ground.

### Held-Suarez test

A standard benchmark for the winds of an atmosphere model. It replaces the physics with a simple recipe, so that models can be compared.

### Hyperviscosity

A smoothing that removes noise at the smallest scale of the grid and leaves larger motion almost untouched. [More](HOW_IT_WORKS.md#smoothing-the-smallest-scales)

### Köppen classes

A system that sorts climates by temperature and rain into groups such as tropical (A), arid (B) and polar (E). The biome score uses it.

### Layer

One slice of the column of air above a pixel. There are 20 by default.

### Optical depth

How opaque the air is to radiation. At 0 it is transparent; at 1, about 37% gets straight through; at 3, about 5%.

### Pixel

One cell of the model's grid, with the column of air above it. The planet is divided into about 150 to 5,000 irregular cells, like a football with more patches.

### Relative humidity

The water vapour in the air as a share of the most it could hold at that temperature.

### Sigma (σ)

The model's measure of height: the pressure as a fraction of the pressure at the ground. It is 1 at the ground, about 0.5 at 5 km up, and 0 at the top of the atmosphere. [More](HOW_IT_WORKS.md#vertical-layers)

### Specific humidity

The mass of water vapour in each kilogram of air.

### Spin-up

The first part of a run, while the climate settles from its artificial start. CLAuDE can do it on a coarser, faster grid. [More](HOW_IT_WORKS.md#moving-to-a-finer-grid)

### Sponge layer

A zone near the model's lid where winds are damped, so that false winds don't build up beneath it. [More](HOW_IT_WORKS.md#the-sponge-layer)

### Timestep

The jump in simulated time between one state of the model and the next: at most 17 minutes, and less on fine grids. [More](HOW_IT_WORKS.md#the-timestep)

### TRiSK

The scheme that calculates the winds on CLAuDE's irregular grid. Its name joins those of its authors: Thuburn, Ringler, Skamarock and Klemp. [More](HOW_IT_WORKS.md#what-pushes-the-air)
