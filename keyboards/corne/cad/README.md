# Corne LP case

Two-piece PETG wrap case for the Corne LP (corne-chocolate v3 / Helidox), nice!nano, left OLED, right holykeebs TrackPoint.

![pair](renders/pair.jpg)
![TrackPoint section](renders/right_section.jpg)

- `shell`: deck, walls and controller hump in one piece. The switches are soldered, so the deck is a cover with 15.8 mm holes rather than a switch plate. Take the keycaps off, then slide the PCB with its switches in from below; the cavity runs straight down and clears the switch housings that overhang the PCB edge. The hump covers the nice!nano, OLED, reset switch and TRRS jack (no opening for the jack); the left one has a window the size of the OLED module less its header
- The 6.3 mm rim leaves keytops 0.4 mm below its edge. The inner rim ends above the angled thumb key. All three thumbs use 1u caps, including the 1.5u position, and stay open from the bottom edge.
- `floor`: drops in from below, so the only seam is on the bottom; has the MagSafe ring recess and battery fences
- 5 × M2×12 countersunk screws go up through the floor and PCB and thread straight into 1.8 mm pilot holes in bosses under the deck, which clamps shell, PCB and floor together. Lay the PCB into the upturned shell, then screw the floor on; go gently, it is ~2.5 mm of thread in PETG. Heads sit 1.6 mm up in wells in the floor
- TrackPoint (right hump): the holykeebs module stacks on the nice!nano as in their guide: header pins up through the nano, a 2.5 mm header spacer on top, the adapter PCB on that with the driver board in the gap, and the sensor flat on the adapter. The stock headers are too short for this, so fit pins long enough to reach through the nano, spacer and adapter. The stick comes up through a 9.5 mm hole (cap + 1.5 mm, so the cap can tilt). The cap stands ~2.3 mm proud; the sensor clears the roof by 0.6 mm. Fit the cap after the PCB is in
- Feet: 3M SJ5376 bumpons (Ø8) in 0.6 mm recesses, 4 per half. The two halves' feet are staggered so they nest when stacked back to back
- No power switch: use `&soft_off`, and press reset to wake. `reset_pin` is a loose printed pin in the hump's reset hole: it rests on the switch with its top 0.3 mm under the surface, and a flange stops it falling out. The halves' humps differ in height, so print `left_reset_pin` and `right_reset_pin`, standing on the flange. Its length assumes a 4.3 mm tall switch (`reset_sw`)

## Face-to-face carry

![Exploded stack](renders/stack_exploded.jpg)
![Section through the TrackPoint and OLED](renders/stack_section.jpg)

Flip the left half about Y (front to back axis) onto the right. The two rims meet at M = 9.8 mm above each PCB. Opposing keys have 0.8 mm between them. The 8 mm TrackPoint cap enters the left bezel by 1.5 mm with 3.1 mm to the glass. The opening also admits the 9.5 mm tilt envelope. Check alignment before closing. The magnets provide no positive lock against sideways movement.

Each shell encloses five Ø5 × 2 mm discs in Ø5.1 mm bores. Coordinates are left-half KiCad mm, mirrored on the right.

| Location | Centre |
| --- | --- |
| Top edge above column two | (86, 61.5) |
| Top inner edge beside USB-C | (171, 61.2) |
| Rounded end before the thumb opening | (106.5, 123.9), (113.3, 123.9) |
| Inner rim above the angled thumb | (193.5, 124.6) |

The top edge runs level from column two across column six, then curves back before the USB-C opening. The well follows the key stagger to make room for both upper discs. The 13.5 × 8 mm opening stays at its original depth. The build sweeps a 12.35 × 6.5 mm plug overmold through it to the nano edge.

The thumb pair shares a rounded rim end with 1.7 mm between bores. Beyond reset, the roof rises smoothly over TRRS to the lower inner disc at the mating plane. The 8 mm corner radii meet a straight edge parallel to the angled thumb key, with 1.3 mm clearance.

![Top inner rim beside USB-C](renders/top_inner.jpg)
![Lower inner rim above the thumb](renders/bottom_inner.jpg)
![Thumb clearance from above](renders/bottom_inner_top.jpg)

The 3.3 mm rim has a 1.0 mm key-side fillet and a 0.7 mm outer round, leaving a 1.6 mm flat mating land along the narrow runs. The build checks for at least 1.6 mm of material beside and below every bore and a full 0.6 mm skin extending at least 0.25 mm beyond each bore at the mating plane.

![Rounded rim end at the thumb opening](renders/thumb_rim.jpg)
![Upper pinky rim](renders/magnet_rim.jpg)
![Section through the upper pinky disc](renders/magnet_section.jpg)

Heights from the bottom without feet, in mm

| Feature | Left | Right |
| --- | ---: | ---: |
| Deck | 14.6 | 14.6 |
| Keytops | 20.5 | 20.5 |
| Main roof | 18.7 | 20.1 |
| Rim | 20.9 | 20.9 |
| Highest point including cap | 20.9 | 22.4 |

Previously the main roofs reached 23.5 and 22.3 mm. The stack is 41.8 mm thick, or 46.2 mm with feet (2.2 mm per side). The 6 mm EEMB 603449 battery sets the PCB height of 11.1 mm above the base. The USB-C centre is 1.1 mm above the PCB. The OLED window is 4.6 mm deep to the glass. The left reset pin runs in the roof alone because there is no room for an extended guide.

## Build

```sh
nix shell nixpkgs#uv -c uv run --python 3.12 --with manifold3d==3.3.2 --with shapely --with numpy case.py   # -> models/*.stl
/Applications/Blender.app/Contents/MacOS/Blender -b -P render.py                                       # -> renders/*.jpg
```

Dimensions live in `P` at the top of `case.py`; the build asserts that the PCB with everything soldered on slides in from below. `pcb.json` holds the PCB outline and footprint positions from [foostan/crkbd v3-final](https://github.com/foostan/crkbd/blob/v3-final/corne-chocolate/pcb/corne-chocolate.kicad_pcb).

## Print

Use PETG with a 0.3 mm first layer and 0.2 mm layers thereafter. Print the floor flat. Print the shell upright (open side down) with tree supports under the deck and hump roof. The rim narrows as it rises, so the fillet needs no supports. The underside tucks in 1.75 mm and ends in a self-supporting 45° chamfer. The bottom wall stays at least 1.6 mm thick around the rounded corners. Use a 0.2–0.25 mm support top gap, since PETG fuses to tight supports.

**Pause once at 20.3 mm above the bed**, after layer 101 and before layer 102 (one-based, **0.3 mm first layer**, then 0.2 mm). Check the slicer preview for the first layer bridging the bores and block supports inside them. Test the fit on a coupon first and tune `mag_fit` as a diameter allowance. Mark each pair so **opposite poles face out** on matching halves. With the nozzle parked, seat all five discs flush and resume for three 0.2 mm layers of skin (`mag_skin`). The two skins separate each pair by 1.2 mm and reduce pull. Test retention and twisting before carrying.

Direct-solder both nanos over Kapton without sockets or spacers (underside `nano_z` 0.3 mm, components `nano_parts` 1.2 mm, USB-C centred on the board). Direct-solder the OLED with its underside (`oled_z` 3.6 mm, allowing 0.5 mm above components). Verify those estimates before printing. Also measure the TrackPoint spacer (`tp_gap` 2.5 mm), adapter (`tp_adapter_t` 1.6 mm), cap (`tp_cap` Ø8 × 4.5 mm above sensor), stick position (`tp_at`), reset switch height, keycap skirt depth (the deck top is 1.5 mm below the switch housing top).
