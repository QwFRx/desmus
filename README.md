![banner](banner.jpg)

# Desmus

**A fast, elegant 2D graphing calculator for the OXY plane — built with Python, PySide6, NumPy and SymPy.**

Desmus is a Desmos-inspired desktop function explorer. Type an expression, drag the plane, and watch curves stay razor-sharp at every zoom level thanks to adaptive antialiased sampling. Parameters become live sliders, derivatives are one click away, and inequalities render as translucent regions.

## Highlights

- **Interactive OXY canvas** — infinite pan, cursor-centred wheel zoom, reset view, smooth 60 FPS repainting.
- **Smart rendering** — high-DPI `QPainter` drawing with adaptive sampling that refines only where the curve needs it.
- **Expressions that feel natural** — implicit multiplication (`2x`, `sin(x)cos(x)`), `^` powers, `π`, `log` base 10, `ln`, and the usual trigonometry/hyperbolic functions.
- **Multiple curves** — add, delete, hide/show, recolour and switch between solid and dashed lines.
- **Inequalities** — `y < f(x)`, `y > f(x)`, `y <= f(x)`, `y >= f(x)` with translucent shading.
- **Derivatives** — toggle `f′(x)` beside any function; computed symbolically with SymPy and overlaid on the canvas.
- **Explicit points** — plot coordinates such as `(1.5, 1.8)`, optionally driven by parameters.
- **Live parameters** — any undefined letter (`a`, `b`, `k`, …) becomes a slider with editable min/max/step and a Play/Pause animation.
- **Key points** — roots, y-intercepts, local extrema and curve-to-curve intersections are detected automatically and highlighted.
- **Hover intelligence** — crosshair snapping shows live `(x, y)` coordinates and the nearest point of interest.
- **Export & workspaces** — save a 2× high-resolution PNG or a complete `.json` workspace (expressions, colours, parameters, viewport).
- **Settings** — instant English/Russian switching, configurable output folder, grid and axis-label toggles, and Dark/Light themes.
- **Strictly 2D** — standard Cartesian coordinates only. No 3D, no polar plots.

## Quickstart

Requires **Python 3.13+**.

```bash
pip install -r requirements.txt
python main.py
```

The default export folder is `exports/` next to the source files and is created automatically.

## Controls

| Action | How |
| --- | --- |
| Pan the plane | Drag with the left mouse button |
| Zoom at the cursor | Scroll wheel / trackpad |
| Reset the view | **Reset view** in the toolbar, or press `R` |
| Inspect a curve | Hover — coordinates and nearest key point appear in the status bar |
| Add a function | **Add expression**, then type `sin(x)`, `a*x^2 - 2`, … |
| Add a point | Type `(x0, y0)` |
| Add an inequality | Type `y < f(x)` or `y >= f(x)` |
| Plot the derivative | Click `f′` in the expression row |
| Animate a parameter | Press `▶` next to the parameter |
| Export a PNG | **Export PNG** (2× resolution) |
| Save / load workspace | **Save** / **Load** (`.json`) |
| Change language, theme, folder | **Settings** |

## Expression Syntax

| Input | Meaning |
| --- | --- |
| `sin(x) + a*x` | Function with parameter `a` |
| `2x^2 - 3x + 1` | Implicit multiplication and powers |
| `sin(x)cos(x)` | Juxtaposed functions multiply |
| `exp(-x^2)` | Gaussian bell |
| `exp(-0.2x) * sin(3x)` | Damped wave |
| `y <= 0.5x^2 - 2` | Shaded inequality |
| `(1.5, 1.8)` | Explicit point |
| `log(x)`, `ln(x)` | Base-10 logarithm / natural logarithm |
| `sqrt(x)`, `abs(x)`, `floor(x)` | Common numeric functions |

Presets in the **Presets** menu cover trigonometric, polynomial, Gaussian, rational, inequality and animated-parameter examples.

## Project Structure

```
desmus/
├── main.py           # application entry point
├── engine.py         # safe parsing, evaluation, parameters, derivatives, root/extrema/intersection search
├── canvas.py         # OXY viewport, adaptive rendering, grid, hover and key points
├── ui.py             # sidebar, sliders, settings, translations, export / workspace I/O
├── requirements.txt
├── ruff.toml        # lint configuration
├── banner.jpg       # README banner
├── exports/          # default PNG and workspace output
└── README.md
```

## Screenshots

<!-- Replace the placeholders below with your own screenshots. -->

### Dark theme

<!--
![Desmus dark theme](docs/screenshots/desmus-dark.png)
_Dark theme with trigonometric, polynomial and inequality plots._
-->

_Placeholder — add a dark-theme screenshot here._

### Light theme

<!--
![Desmus light theme](docs/screenshots/desmus-light.png)
_Light theme with parameter sliders and derivative overlay._
-->

_Placeholder — add a light-theme screenshot here._

### Parameters & derivative

<!--
![Desmus parameter animation](docs/screenshots/desmus-parameters.png)
_Animated parameters and a symbolic derivative plotted alongside the function._
-->

_Placeholder — add a parameter/derivative screenshot here._

### Russian interface

<!--
![Desmus Russian UI](docs/screenshots/desmus-ru.png)
_Instant Russian localization of the full interface._
-->

_Placeholder — add a Russian-UI screenshot here._

## Notes

- Parsing is restricted to a safe SymPy namespace; arbitrary Python is not evaluated.
- Numerical evaluation is vectorised with NumPy, and derivative/root work is symbolic where possible.
- Points of interest are recomputed with a short debounce after pan, zoom or parameter changes so interaction stays responsive.
- Pan and zoom reuse a cached scene while the view moves; a full-quality rebuild follows ~150 ms after interaction stops, keeping motion fluid even with several curves and derivatives.
- Workspaces are plain JSON — easy to diff, share or generate.

---

Built for people who like their graphs fast, clean and interactive.
