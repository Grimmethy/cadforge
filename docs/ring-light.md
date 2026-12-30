# Ring light pictures

`cadforge/ring_light.py` draws a 3D shape as a camera sees it with a ring light round the lens: real shadows, dull or glossy paint, a little even room light. It needs only numpy and no graphics card.

![Three balls on a floor: one dull, two glossy](ring-light-demo.png)

`python examples/ring_light_demo.py out.png` draws this picture.

## Use

```python
from cadforge.ring_light import Ring, picture, srgb
light = picture(T, col, lens=(0, -17, 8), look=(0, 0, 1), half=22, W=1200, H=700, gloss=gloss, ring=Ring(up=2.5))
screen = (srgb(light * 1.6) * 255).astype('u1')
```

- `T`: triangles, shape (n, 3, 3), corners anticlockwise seen from outside. Any mesh works once it is a list of triangles.
- `col`: a colour per triangle, 0 to 1. `gloss`: True for the shiny ones.
- `half`: half the camera's view across, in degrees.
- `Ring(...)`: sizes, brightness, room light, number of small lights, shadow tolerance. Lengths are inches by default; for millimetres multiply `inner`, `outer`, `up` and `skin` by 25.4 and leave the brightness alone.
- Draw at twice the size and shrink for smooth edges.
- Round shapes that should look round: pass `soft=soften(T)` to `shade`. Edges sharper than 50 degrees stay sharp.
- Several views of one moment (a wide view and the camera's own view): call `lamps` once and `shade` per view.

## How good is it

Checked against Blender on the [photo rig](https://github.com/Grimmethy/automatic-photo-rig/blob/master/docs/machine.md) (about 400,000 triangles): average brightness within 1%, 81 to 86% of the dots within 10%. A picture took 20 to 40 seconds on one core of a 2014 desktop processor, Blender about 210 seconds on two.

## Limits

- No light bouncing between surfaces, nothing see-through.
- Very smooth paint (roughness under about 0.2) shows the small lights as separate dots: raise `count`.
- Small lights look 48 degrees to each side; things outside that throw no shadow. `reach` changes it.
- Anything closer than 0.5 to the eye or a light is cut off (`near` in `fill`).
- The camera cannot look straight up or down.
