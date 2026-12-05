# 📓 Laser memo

From the generator settings to the assembled part: what to check so that a plan cuts
and fits the first time.

## Before generating

- **Measure the real thickness** of the material with a caliper, in several places.
  "3 mm" plywood is often 2.7 to 3.2 mm. Enter this value in *thickness*: every finger
  joint depends on it.
- **Set the *burn* correction**: half the width of the laser cut (the *kerf*). Usual
  value: 0.05 to 0.15 mm. The bigger it is, the tighter the fit.
- **Find the right value once and for all** with the **BurnTest** generator: it cuts
  parts with several *burn* values; keep the one that fits without forcing or play, and
  write it down with the material and the machine.
- **Check the sheet size** in **⚙ Machine**: the generator page tells whether the plan
  fits on one sheet and estimates its price.

## Colors of the file

Each color of the SVG is one operation. Create one layer per color in the machine
software (LightBurn, xTool Creative Space, LaserGRBL…).

| Color | Role | Machine setting |
|---|---|---|
| 🟥 Red | Outer cut: the outline of the part | Cut, **last** |
| 🟪 Magenta | Inner cut: holes, slots, notches | Cut, **before** red |
| 🟦 Blue | Etching: texts, numbers, marks | Engrave or score (vector), low power |
| 🩵 Cyan | Deep etching | Engrave harder or in several passes |
| ⬛ Black | Solid areas | Engrave as fill (raster) |
| 🟩 Green | Annotations: assembly guides | **Do not send**: turn this layer off |

If your software expects other colors, change them in **🎨 Colors**: the downloaded file
will use your colors.

## Order of operations

1. **Engravings** (blue, cyan, black): the part is still held by the sheet.
2. **Inner cuts** (magenta): the scraps fall out before the part can move.
3. **Outer cuts** (red): the part comes free last.

Most programs follow the order of the layers: put them in this order.

## On the machine

1. **Import the SVG at 1:1 scale**, in millimetres. Check a known dimension (the width
   of a part) before starting.
2. **Assign speed, power and number of passes** to each layer.
3. **Lay the sheet flat** and hold it down (magnets, clamps, honeycomb bed).
4. **Focus** on the surface of the material.
5. **Run the frame** to check that the plan fits on the sheet.
6. **Test on a scrap** when the material or the settings are new.
7. **Cut and watch**: never leave the machine during a job.

Speed and power depend on the laser, the lens and the material: start from the
manufacturer's settings and record those that work in a table, per material and
thickness.

## Assembly

- **Too tight**: lower *burn* by 0.02 to 0.05 mm. **Too loose**: raise it.
- **Don't recut everything** for one defect: lightly sand the fingers.
- **Glue** wood with wood glue and acrylic with acrylic cement; a well-tuned joint often
  holds without glue.
- **Burn marks** come off with fine sandpaper; masking tape applied before cutting
  prevents them on visible faces.

## Safety

- **Never PVC, vinyl or faux leather**: they release toxic, corrosive chlorine.
- **Extraction and air assist** always on.
- **Stay next to the machine** and keep a fire extinguisher within reach.
- **Clean the lens** regularly: a dirty lens loses power and can crack.
