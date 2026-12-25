# NTIA Longley-Rice ITM engine for INgmrsMAP

The GitHub Actions workflow in `.github/workflows/build-itm-wasm.yml` compiles the official NTIA ITS ITM C++ source into WebAssembly. The compiled `itm_engine.js` and `itm_engine.wasm` files are published alongside this site so the Repeater Coverage tab can run point-to-point ITM calculations in the browser.

The adapter in `itm_wrapper.cpp` accepts an evenly spaced terrain elevation profile in metres and calls NTIA's `ITM_P2P_TLS` function. INgmrsMAP supplies USGS NED elevation samples, transmitter and receiver antenna heights, frequency, and time/location/situation percentages.

Default ITM assumptions: continental temperate climate (5), surface refractivity 314 N-units, vertical polarization, relative permittivity 15, ground conductivity 0.005 S/m, and broadcast variability mode. The map's reception bands are a separate interpretation of predicted path loss and assumed receiver sensitivity thresholds; they are not official ITM output categories.

See `NTIA-LICENSE.md` for the required NTIA software disclaimer.
