#include "itm.h"
#include "Enums.h"
#include "Errors.h"
#include <vector>
#include <cmath>

// Thin C ABI wrapper around the official NTIA ITS ITM point-to-point engine.
// Returns 0 on success, 1 on success with warnings, or an NTIA error code.
extern "C" int itm_path_loss(
    double h_tx_meter,
    double h_rx_meter,
    const double* elevations_meter,
    int point_count,
    double spacing_meter,
    double frequency_mhz,
    double time_percent,
    double location_percent,
    double situation_percent,
    double* path_loss_db
) {
    if (elevations_meter == nullptr || path_loss_db == nullptr ||
        point_count < 3 || point_count > 2001 ||
        !(spacing_meter > 0.0) || !(frequency_mhz >= 20.0 && frequency_mhz <= 20000.0)) {
        return 2000;
    }

    // NTIA PFL format: [number of intervals, interval spacing, elevations...]
    std::vector<double> pfl(static_cast<size_t>(point_count) + 2);
    pfl[0] = static_cast<double>(point_count - 1);
    pfl[1] = spacing_meter;
    for (int i = 0; i < point_count; ++i) {
        if (!std::isfinite(elevations_meter[i])) return 2000;
        pfl[static_cast<size_t>(i) + 2] = elevations_meter[i];
    }

    long warnings = 0;
    double loss = 0.0;
    const int result = ITM_P2P_TLS(
        h_tx_meter,
        h_rx_meter,
        pfl.data(),
        CLIMATE__CONTINENTAL_TEMPERATE,
        314.0,                 // Surface refractivity, N-units
        frequency_mhz,
        POLARIZATION__VERTICAL,
        15.0,                  // Average-ground relative permittivity
        0.005,                 // Average-ground conductivity, S/m
        BROADCAST_MODE,
        time_percent,
        location_percent,
        situation_percent,
        &loss,
        &warnings
    );

    if (result == SUCCESS || result == SUCCESS_WITH_WARNINGS) {
        *path_loss_db = loss;
    }
    return result;
}
