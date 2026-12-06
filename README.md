# PaletteCraft

Turn one color into endless possibilities.

PaletteCraft is a mobile-style color palette generator built with Python and [Kivy](https://kivy.org). Pick a starting color (or let the app surprise you), choose a color theory, and get a ready-to-use palette. Lock the colors you love, shuffle the rest, and save your favorites.

<!-- Add your screenshots here, for example:
![Home screen](screenshots/home.png)
![Theory list](screenshots/theories.png)
![Palette result](screenshots/result.png)
![Saved palettes](screenshots/saved.png)
-->

## Features

- **Start with any color.** Type a hex code, use the Hue / Saturation / Brightness sliders, or tap a Quick Pick.
- **Five color theories:**
  - **Complementary** - two colors opposite each other on the color wheel
  - **Triadic** - three colors, evenly spaced
  - **Tetradic (Square)** - four colors forming a square on the wheel
  - **Adjacent (Analogous)** - neighbouring colors on the wheel
  - **Same Hue (Different Values)** - shades, tints and tones of one color
- **Random mode.** "Surprise me" picks a random color and a random theory and always gives a 5-color palette. Keep shuffling until you find one you like.
- **Lock colors.** Lock any color in the top strip, then hit Shuffle. Locked colors stay in place and the rest are replaced with new colors that suit them. The palette always keeps the same number of colors.
- **Copy hex codes.** Tap any color to copy its hex code.
- **Save palettes.** Saved palettes are stored locally on the device and can be reopened or deleted from the Saved tab.

## Run it

You need Python 3 and Kivy.

```bash
pip install -r requirements.txt
python main.py
```

On Windows you can also use `py main.py`. On desktop the app opens in a phone-shaped window.

## Project structure

```
main.py          Kivy user interface and app logic
palette.py       Color theory logic (no UI code)
buildozer.spec   Android build configuration
requirements.txt Python dependencies
```

The color math lives in `palette.py`, separate from the interface, so it can be tested or reused on its own:

```python
from palette import generate, reshuffle_keys

palette = generate("#7B61FF", "triadic")
print(palette["key"])   # the theory's main colors
print(palette["full"])  # the 5-color palette

# keep the first color, replace the others
new = reshuffle_keys(palette["key"], {0}, "triadic")
```

## How it works

Colors are converted to HSV (hue, saturation, value). Each theory rotates the hue by a fixed amount around the color wheel (180 degrees for complementary, 120 for triadic, 90 for square). Analogous and same-hue palettes step through nearby hues or vary saturation and brightness instead. Tints of the main colors fill the palette up to five colors.

When you shuffle with locked colors, the app builds new partner colors around the ones you kept, adds a little random variation so each shuffle is different, and avoids colors that are too close to the ones you locked.

## Android

The project includes a `buildozer.spec` for packaging with [Buildozer](https://github.com/kivy/buildozer). I have not published an APK, and the Android build is untested, so treat the spec as a starting point. Buildozer needs Linux or WSL.

## Built with

- Python
- Kivy
