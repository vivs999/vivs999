# ascii3d

Renders a 3D model as ASCII and writes it to an animated SVG that GitHub can show in a README. Molecules come from mmCIF files. Edge cells get the character whose shape best matches the outline, following [Alex Harri's method](https://alexharri.com/blog/ascii-rendering); filled cells get a shading ramp.

```bash
uv run --with numpy --with pillow python tools/ascii3d/build.py
```
