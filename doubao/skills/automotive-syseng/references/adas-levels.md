# SAE J3016 ADAS Levels Reference (0-5)

## Level Definitions

### Level 0: No Driving Automation
**Description:** Human performs all driving tasks. System may warn or provide momentary intervention.
**Examples:** AEB (automatic emergency braking), blind spot warning, lane departure warning (alert only), forward collision warning.
**Key:** System never controls steering or speed continuously. Only warnings and brief interventions.

**Sensors:** Basic camera, ultrasonic (parking)
**Safety:** No continuous control -> basic safety requirements
**Fallback:** Human driver at all times

---

### Level 1: Driver Assistance
**Description:** System controls EITHER steering OR acceleration/braking (not both) in specific scenarios. Driver monitors continuously.
**Examples:** Adaptive Cruise Control (ACC), Lane Keeping Assist (LKA), parking assist (steering only), traffic jam assist (single axis).

**Sensors:** Forward radar, front camera, ultrasonic
**Safety:** ASIL B minimum for control functions, clear ODD definition
**Fallback:** Human driver at all times
**Requirements:**
- Single-axis control only
- Continuous driver monitoring (implicit)
- ODD boundaries defined and communicated

---

### Level 2: Partial Driving Automation
**Description:** System controls BOTH steering AND acceleration/braking simultaneously. Driver must supervise continuously and intervene at any time.
**Examples:** Tesla Autopilot, GM Super Cruise, highway assist, traffic jam assist (L2).

**Sensors:** Multi-camera (surround), front radar, corner radars, ultrasonic array, optional lidar
**Safety:** ASIL B-D for critical functions
**Fallback:** Human driver (hands off, eyes on)
**Requirements:**
- Dual-axis simultaneous control
- Driver Monitoring System (DMS) - increasingly camera-based
- Sensor fusion architecture
- Path planning capability
- ODD boundary detection with warnings
- Degradation strategy when leaving ODD

---

### Level 3: Conditional Driving Automation
**Description:** System performs ALL dynamic driving tasks within ODD. Driver need not monitor but must be ready to take over when requested.
**Examples:** Mercedes Drive Pilot (first certified L3), Honda SENSING Elite, traffic jam pilot on highways.

**Sensors:** Lidar (typically mandatory), radar array, cameras, ultrasonic, high-precision GNSS, HD maps, V2X (optional)
**Safety:** ASIL C-D for all safety-critical paths
**Fallback:** Human driver, but system handles transition period and reaches MRC if driver fails to respond
**Requirements:**
- Takeover request with sufficient lead time (10+ seconds typical)
- Minimum Risk Condition (MRC) capability (system can safe-stop autonomously if driver doesn't respond)
- Redundant sensing
- Redundant actuation (braking + steering)
- Redundant power supply
- DMS verifying driver readiness for takeover
- SOTIF analysis (ISO 21448)
- Cybersecurity assessment (ISO 21434)
- ODD monitoring (system knows when it's leaving ODD)
- Data recording (event data recorder for liability)

**Key Distinction from L2:** The system, not the driver, monitors the driving environment. The driver is a fallback, not a supervisor.

---

### Level 4: High Driving Automation
**Description:** System performs all driving tasks and handles all fallback within ODD. No human intervention needed within ODD. Outside ODD, vehicle achieves MRC autonomously.
**Examples:** Waymo robotaxi (geofenced), Cruise, Nuro delivery, Zoox, automated valet parking.

**Sensors:** Redundant lidar (multiple units), redundant radar, redundant cameras, thermal cameras, ultrasonic, IMU, HD maps with real-time updates, V2X
**Safety:** ASIL D for all safety-critical paths
**Fallback:** System itself (autonomous safe stop)
**Requirements:**
- Full redundancy: compute, sensing, actuation, power, communication
- No driver monitoring needed (no driver required within ODD)
- Remote monitoring/teleoperations capability
- Autonomous safe stop in all failure modes
- Comprehensive SOTIF analysis
- Cybersecurity hardening
- OTA update capability
- All L3 requirements, universalized within ODD
- Geofencing / ODD enforcement

---

### Level 5: Full Driving Automation
**Description:** System performs all driving tasks under ALL conditions. No ODD restrictions. No steering wheel or pedals required.
**Examples:** No production vehicles exist (as of 2026).

**Sensors:** All L4 sensors plus additional modalities for all-weather, all-terrain capability
**Safety:** ASIL D universal, all-condition validation
**Fallback:** System itself, in all conditions
**Requirements:**
- All L4 requirements with NO ODD restrictions
- All-weather operation (rain, snow, fog, ice, dust)
- All road types (highway, urban, rural, unpaved)
- All geographies and traffic law jurisdictions
- Construction zone handling
- No human-operable controls required

---

## Sensor Comparison

| Sensor | Range | Weather | Resolution | Cost | L0 | L1 | L2 | L3 | L4 | L5 |
|--------|-------|---------|-----------|------|----|----|----|----|----|----|
| Camera | ~150m | Low | Very High | Low | * | * | * | * | * | * |
| Radar | ~250m | High | Low | Med | - | * | * | * | * | * |
| Lidar | ~200m | Medium | High (3D) | High | - | - | opt | typ | req | req |
| Ultrasonic | <5m | High | Low | V.Low | opt | opt | * | * | * | * |
| HD Map+GNSS | N/A | N/A | High (loc) | Med | - | - | opt | req | req | req |
| V2X | ~300m | High | N/A | Med | - | - | - | opt | opt | * |
| Thermal | ~100m | V.High | Med | High | - | - | - | - | opt | opt |
| IMU | N/A | N/A | High (motion) | Med | - | - | opt | * | * | * |

Legend: * = standard, opt = optional, typ = typically required, req = required, - = not used

---

## ODD (Operational Design Domain) Parameters

For each ADAS level, the ODD must specify:

| Parameter | Examples |
|-----------|---------|
| Road type | Highway, urban, rural, parking |
| Speed range | 0-60 km/h (TJP), 0-130 km/h (HWP) |
| Weather | Clear, rain, snow, fog, night |
| Lane markings | Required, not required |
| Traffic | Free-flow, congested, mixed |
| Geography | Geofenced area, specific routes |
| Connectivity | V2X required, not required |
| Map coverage | HD map available, not required |
