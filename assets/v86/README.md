# v86 (third-party)

These files run the "Try BooleOS" page. They are copied unchanged from other
projects; nothing here is written by BooleSystems.

| File | From | License |
| --- | --- | --- |
| `libv86.js`, `v86.wasm` | v86 0.5.494 (npm package `v86`), https://github.com/copy/v86 | BSD-2-Clause, see `LICENSE` in this folder |
| `seabios.bin` | SeaBIOS, as shipped in the `bios/` folder of https://github.com/copy/v86 | LGPL-3.0, source at https://www.seabios.org |
| `vgabios.bin` | SeaVGABIOS (part of SeaBIOS), same place | LGPL-3.0, source at https://www.seabios.org |

`libv86.js` also contains code from Berkeley SoftFloat and zstd, under their
own licenses, listed in the v86 README.

To update: `npm pack v86`, copy `build/libv86.js` and `build/v86.wasm` here,
take the BIOS files from the v86 repository's `bios/` folder, and change the
version in this table and in the credit line of the try page (`T` in
`src/build.py`, key `try_credit`).
