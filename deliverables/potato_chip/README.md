# Renders of the "potato chip" blade

One blade of the CAD model, with the seven saw cuts drawn on it in blue (the same planes as the `.dat` files in
`../xfoil_dat/`).

| File | View |
|---|---|
| `blade_views.png` | All four views on one labelled sheet |
| `hero.png` | One blade, from above |
| `tip.png` | Looking in along the blade from past its tip: the cut lines stack up and show the twist |
| `edge.png` | From the leading edge: every cut line is an S near the hub and a single curve further out |
| `fan.png` | The blade in place on the fan (other blades see-through) |

Each render is 3200 × 2200 px on white. They come from `analysis/potato_chip/` (`make_data.py` cuts the blade,
`web/blade.html` draws it in three.js, `shoot.js` takes the pictures, `sheet.py` makes the sheet).
