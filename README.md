# cadforge

3D modelling and design for hardware projects. Reusable parts (clips, arms, mounts, cases) and
assemblies that combine them into a device configuration.

Tools: **FreeCAD** for housings and assemblies, **OpenSCAD** for parametric parts regenerated from
measurements. Printable STL/3MF files go to `exports/`.

| Folder | Holds |
|---|---|
| `cadforge/` | Python tools. `ring_light.py`: pictures of a model lit by a ring light, see [docs/ring-light.md](docs/ring-light.md) |
| `parts/` | Reusable parts: head mounts, camera arms, pan-tilt mounts, display/optics holders, battery cases |
| `components/` | Reference models of bought components (boards, displays, cameras, radios) taken from datasheets |
| `assemblies/` | Device configurations built from parts + components, for trying layouts |
| `exports/` | Printable files |

Status: planning. Configurations wait until the hardware list is settled.
