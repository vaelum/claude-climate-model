# Getting started

This page takes you from a fresh copy of CLAuDE to a running model. There are two ways in: a double-click, or a terminal. Both need [Python 3.11 or later](https://www.python.org/downloads/). On Windows, tick "Add python.exe to PATH" when you install it.

## Start with a double-click

In the main folder, double-click the file for your system:

- **Windows:** `start_claude.bat`
- **Mac:** `start_claude.command` (the first time, right-click it and choose Open)
- **Linux:** `start_claude.sh` (or run `./start_claude.sh` in a terminal)

It checks your Python version and the packages CLAuDE needs, offers to install any that are missing, and opens CLAuDE's window. There you can set up a planet, press run and watch its climate form.

On Linux, two things may need your help:

- **tkinter**, which draws the window, is often a separate system package, such as `python3-tk` on Debian and Ubuntu, `python3-tkinter` on Fedora or `tk` on Arch.
- **Some distributions don't let `pip` install packages into the system's Python.** Follow the terminal steps below instead, then run `../start_claude.sh` from the same terminal.

If it finds older copies of CLAuDE next to this one, such as earlier downloads, it offers to move each to the Recycle Bin or Trash. It removes only the ones you agree to, and never touches git repositories.

## Start from a terminal

Set up an environment for CLAuDE's packages once.

On Mac and Linux:

```
cd model
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

On Windows:

```
cd model
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

In a new terminal, go to `model` and run the `activate` line again. Then start the model:

| Command | What it does | Time |
|---|---|---|
| `python main.py --gui` | Shows the settings in a window, then runs there | |
| `python main.py` | The default run: 120 days of a flat planet that is all land | 3 to 15 minutes |
| `python main.py examples/weather_1200.toml` | The same run, saved in a folder of its own; a short settings file to copy and change | 3 to 15 minutes |
| `python main.py examples/earth.toml` | Earth with its mountains and seas, for 3 years | about 3.5 hours |

The times depend on your computer: the longer ones were measured on an older desktop. [PERFORMANCE.md](PERFORMANCE.md) says how they change with the settings.

## What you will see

While the model runs, a plot shows the atmosphere averaged around each line of latitude. Latitude runs along the bottom and height up the side. The height is given as σ ([sigma](glossary.md#sigma-σ)), the fraction of the air that lies above: 1 is the ground and 0.2 is about 12 km up.

- **Colours:** temperature.
- **White lines:** the east-west wind in m/s. Solid lines blow from the west, dashed lines from the east.
- **Black arrows:** the large-scale overturning circulation.

For a weather map or a globe instead, set `plot = "map"` or `plot = "globe"` in the settings.

Every 10 simulated days, the model saves its state and a picture of the plot in the `output` folder. A later run can carry on from any saved state: set `start_from` to its file. The new run may use a different resolution.

## Set up your own run

A settings file controls everything about a run: the grid, the length, what to save and plot, which physics to use, and the planet itself.

1. Copy [`model/settings.toml`](../model/settings.toml), which explains every setting. You can delete the ones you don't change.
2. Edit the copy.
3. Run `python main.py my_run.toml`, with your file's name.

[`model/examples/`](../model/examples) has some to start from. The window from `python main.py --gui` changes the same settings.

By default, a run spends its first 90 days on a coarser grid. This [spin-up](glossary.md#spin-up) lets the climate settle quickly before the full grid takes over.

### Mountains and seas

The default planet is flat and all land. To give it terrain, use the `[terrain]` settings or the window's Terrain tab, which shows a preview. You need:

- **A height map:** a greyscale picture of the whole planet, brighter where the ground is higher. It uses the latitude-longitude layout, twice as wide as tall.
- **The heights** that black and white stand for.
- **A land map**, if the planet has seas: white for land and black for sea. The seas can also be wherever the ground is below height 0.

For Earth, use `examples/earth.toml` or the Terrain tab's **Use Earth** button. For a planet covered by ocean, set `seas = "everywhere"`; no map is needed.

Water comes only from seas, so a planet without them stays dry.

## Check that it works

Run these in `model`, after installing or after changing the code:

| Command | What it checks | Time |
|---|---|---|
| `python start_claude.py --check` | Python and the packages | seconds |
| `python regression_test.py` | The results haven't changed | about 15 seconds |
| `python check_model.py` | The physics, against exact answers | about 2 minutes |

GitHub runs the last two on every push and pull request. If you meant to change the results, update the saved ones with `python regression_test.py --update` and say why in the commit.

## Share it without Python (Windows)

`python build_app.py` builds a stand-alone program in `model/dist/CLAuDE_model/`. Run `pip install pyinstaller` first. Double-clicking `CLAuDE_model.exe` opens CLAuDE's window, with nothing else to install. To share it, zip the whole `CLAuDE_model` folder (about 150 MB) and keep `_internal` next to the program. The `settings.toml` beside it sets what the program starts with.

## Where to go next

- [How it works](how_it_works.md) explains the model and its physics.
- [Performance](PERFORMANCE.md) helps you choose a resolution and says what each one can show.
- [Next steps](NEXT_STEPS.md) lists what the model still gets wrong.
