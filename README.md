# Tilt VTOL Drone

A tandem-wing drone that takes off vertically and flies on its wings. Four motors tilt between hover and forward flight, and two ailerons and two elevons steer it in cruise. This repository holds the complete design: the Blender model, CAD for every made part, print and cut files, drawings, the parts list, and the Python code that generates it all.

![The drone in hover](docs/images/drone_hover.png)

> **Status: design only.** Nothing has been built, flown or strength tested. Mass and all other figures are calculated from the CAD. Read [Before you build](#before-you-build) first.

| Cruise | Tilt unit |
| --- | --- |
| ![The drone in cruise](docs/images/drone_cruise.png) | ![Close-up of a tilt unit](docs/images/drone_tilt_unit.png) |

## Specifications

| | |
| --- | --- |
| Span | 1650 mm front wing, 1350 mm rear wing |
| Length and height | 1139 mm including the nose probe, 261 mm |
| Wing area, both wings | 0.67 m² |
| Take-off mass | 6.16 kg, including a 250 g allowance for wiring, glue and paint |
| Centre of gravity | 449 mm aft of the nose datum |
| Motor tilt | -5° to 105° (0° is forward flight, 90° is hover) |
| Aileron and elevon travel | ±25° |
| Parts in the model | 466 |

## Main components

| Component | Qty | Part |
| --- | --- | --- |
| Motor | 4 | Hobbywing XRotor 3115 900KV |
| Propeller | 4 | aero-naut CAMcarbon Light 10x7, two CW and two CCW |
| Speed controller | 4 | Holybro Tekko32 F4 45A |
| Servo | 8 | KM1203MD class |
| Battery | 1 | Molicel P50B 6S3P, 324 Wh |
| Flight controller | 1 | Holybro Pixhawk 6C |

The structure is 7075-T6 aluminium, carbon tube and plate, and birch/balsa ply ribs, with carbon/foam sandwich skins and PA12-CF prints. The [parts list](docs/parts_list.xlsx) covers every made part, bought part and fastener.

## What's in the repository

| Folder | Contents |
| --- | --- |
| [`model/`](model) | Blender file with working tilt, propeller and control-surface motion |
| [`cad/assembly/`](cad/assembly) | The whole aircraft as one STEP file. It is zipped because it unpacks to 226 MB, over GitHub's file limit |
| [`cad/parts/`](cad/parts) | 222 STEP files, one for each made part, sorted into `part`, `print`, `sheet` and `shell` |
| [`manufacturing/print/`](manufacturing/print) | 83 STL files for 3D printing |
| [`manufacturing/cut/`](manufacturing/cut) | 64 DXF files at 1:1 for cutting ribs, frames and plates |
| [`docs/`](docs) | A3 drawings, parts list and pictures |
| [`source/`](source) | Python code that generates the design |
| [`checks/`](checks) | Logs from the interference checks |

Names ending in `_L` and `_R` are the left and right parts. All dimensions are in millimetres.

## Moving the Blender model

Open `model/dolphin_vtol.blend`, select the object named `CONTROLS`, and change its custom properties. There is one tilt and one spin value for each motor, and one angle for each aileron and elevon.

## Making the parts

Print the STL files in the material given in the parts list: PA12-CF for most, with a few in TPU 95A or polycarbonate. Cut the DXF files from the sheet material and thickness given there. Four sheet parts have no DXF, so use their STEP files. Use the STEP files for machined parts and for making the skin moulds.

## Before you build

- **Measure a real servo before you print the arm heads.** The maker doesn't publish full dimensions, so the pockets use assumed sizes. They are the `SV_` values in [`source/params.py`](source/params.py).
- Structural strength, flutter and motor thrust have not been analysed or tested.
- Wiring is not modelled. The mass only has an allowance for it.
- There is no flight-controller configuration here, and no flight simulation has been done.
- Check the drone rules where you live before you fly.

## Interference checks

No overlaps were found between the 466 parts at rest, or in 136 tilt and control-surface positions. The closest a propeller disc comes to the airframe is 11.9 mm, at the rear wing. The logs are in [`checks/`](checks).

## Changing the design

The main sizes are in `source/params.py`. The scripts write to `out/` and `log/`, which git ignores.

```bash
cd source
pip install -r requirements.txt
mkdir -p ../out ../log
python3 build.py             # build every part
python3 mesh_out.py          # make the meshes
bash checkall.sh             # run the interference checks
python3 export.py steps      # part STEP and STL files; also: flat, bom, assembly
python3 blend.py save        # write the Blender file
```
