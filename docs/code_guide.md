# Code guide

This page says what each file in [`model/`](../model) does and how the data is held, so that you can find the code for a process and change it. For the physics itself, read [How it works](how_it_works.md).

CLAuDE is written in Python because it is easy to read, even if it isn't the fastest language. One process should be one function that a newcomer can follow.

## Where to start reading

`simulation.run()` moves the model forward one timestep by calling each process in order. Read it first, then follow the call you are interested in.

To change something:

1. Find the process in the tables below.
2. Change its function, or a constant at the top of its file or in `claude_constants.py`.
3. Run `python check_model.py` and `python regression_test.py` (see [Check that it works](getting_started.md#check-that-it-works)).

A new process should be its own function, off until it is tested, with a new check. Processes of the land or sea surface belong in `land_sea_processes.py` or beside it.

## The files

### Running the model

| File | What it does |
|---|---|
| `main.py` | The program to run: reads a settings file and runs the model |
| `start_claude.py` | Checks for Python and the packages, offers to install them, and opens the window; the `start_claude` files in the main folder call it |
| `CLAuDE.pyw` | Opens the window without a console; `--self-test` checks that the model works and writes `self_test.txt` |
| `settings.toml` | The settings for a run, each explained |
| `run_settings.py` | Reads and writes settings files, holds the defaults, and sets the planet's constants |
| `model_run.py` | `ModelRun`, a whole run: builds the grid or loads a saved state, steps forward, switches from the spin-up grid, saves regularly |
| `simulation.py` | `run()`, one timestep |
| `parallel.py` | Shares the slowest calculation between processor cores; the results are the same whatever the number |
| `examples/` | Example settings: Earth, mid-latitude weather, a spin-up into 2,400 pixels, a faster-spinning planet |

### The grid and the state

| File | What it does |
|---|---|
| `grid.py` | The `Atmosphere`, `Pixel`, `Boundary` and `Fields` classes, and `build_atmosphere()`, which makes the grid |
| `fibonacci_spiral.py` | Spreads points evenly over a sphere |
| `gradient_operators.py` | Builds the matrices for gradients and interpolation, once at the start |
| `trisk.py` | The geometry and operators of the wind scheme, and the hyperviscosity |
| `terrain.py` | Reads height and land maps, fits them to the pixels, places extra pixels |
| `maps/` | The bundled maps of Earth's height and land |
| `regrid.py` | Moves a state onto a different grid |
| `saving.py` | Saves a state to a file and loads it again |
| `construct_atmosphere.py` | Keeps older scripts working; passes on the contents of `grid.py` |
| `common_functions.py` | Small shared calculations, such as converting coordinates |

### The physics

| File | What it does |
|---|---|
| `claude_constants.py` | Physical constants, and those that make a planet, such as its radius |
| `thermodynamics.py` | Temperature: radiation, the greenhouse effect, and heat from the ground |
| `dynamics.py` | The winds, hydrostatic balance and the surface pressure |
| `advection.py` | Carrying heat, water or a tracer with the wind |
| `boundary_layer.py` | Turbulent mixing near the ground, and the ground's drag |
| `convection.py` | Dry convection |
| `moisture.py` | Water: evaporation, moist convection, rain and clouds |
| `land_sea_processes.py` | What the surface is like: sea ice, heat capacity and albedo |
| `snow.py` | Snow on land |
| `ocean.py` | The ocean moving heat near the surface (off by default) |
| `overturning.py` | The ocean's overturning circulation (off by default) |

### The window and the plots

| File | What it does |
|---|---|
| `gui.py` | The window: settings, then a live plot with controls |
| `terrain_gui.py` | The window's Terrain tab, with a preview |
| `claude_plotting.py` | The plots, for live display and for diagnosis |
| `globe_plot.py` | The globe that turns when dragged |

### Tests and packaging

| File | What it does |
|---|---|
| `check_model.py` | 54 numbered checks of the physics against exact answers; `check_balanced_150.npz` is a settled climate they start from |
| `regression_test.py` | Two 10-day runs, one dry and one with water, compared with the saved `regression_baseline*.npz` |
| `build_app.py` | Builds the stand-alone Windows program |
| `requirements.txt` | The packages CLAuDE needs, and the versions it was tested with |
| `standard_atmosphere.txt` | Earth's temperature, density and pressure by height, for reference |
| `claude_icon.ico` | The program's icon |

The height map is NASA's Blue Marble topography (from SRTM), 4,096 × 2,048 pixels, with 27 m to each grey level. Black is sea level and white is 6,890 m, so the highest peaks are cut off. It was checked against 20 lakes, salt flats and ice sheets of known height, to within 23 m.

## How the data is held

All the physics is calculated for every pixel, or every boundary, at once. The values are in arrays with one row per pixel or boundary and one column per layer, starting from the ground:

- `atmosphere.pixel_fields` holds temperature, humidity, surface pressure and so on;
- `atmosphere.boundary_fields` holds the winds.

You can also look at one pixel at a time. `pixel.air_temp`, `pixel.ground_temp` and `boundary.wind_u` read and write that row of the same arrays, so a change in one is a change in the other.

`atmosphere.levels` holds the σ of the middle of each layer, and `atmosphere.interfaces` the σ between them. The `Atmosphere` also keeps lists of each variable by layer, for plotting.

## Using the model from your own script

```py
from grid import build_atmosphere

atmosphere = build_atmosphere(600, n_levels=20)
```

`build_atmosphere()` can also take `extra_points`, a list of (longitude, colatitude) pairs in radians for finer detail, `dt` for a timestep of your own in seconds, and `gradient_method`. Its docstring gives the full list.

The planet's constants are read each time they are used, as `constants.GRAVITY` and so on. They can therefore change between runs in one session.

## Saved states

`saving.save_state(path, atmosphere, time, sun_lon)` writes everything into one compressed numpy file (`.npz`): every variable, the time, the terrain, and how the grid was made. `saving.load_state(path)` rebuilds the same grid and fills it. A run that is saved, loaded and carried on gives exactly the same results as one that was never interrupted (check 8).

The file can be read without the model, with `numpy.load`. It includes the positions of the boundaries and the σ of each layer for that purpose.

`regrid.change_resolution(atmosphere, n_points, n_levels)` moves a state onto a different grid; [How it works](how_it_works.md#moving-to-a-finer-grid) explains how.
