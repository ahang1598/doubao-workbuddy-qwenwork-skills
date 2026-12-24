# AUTOSAR & SOTIF (ISO 21448) Reference

## AUTOSAR Classic Architecture

```
┌─────────────────────────────────┐
│     Application Layer (SWCs)    │
│   ┌─────┐ ┌─────┐ ┌─────┐     │
│   │SWC 1│ │SWC 2│ │SWC N│     │
│   └──┬──┘ └──┬──┘ └──┬──┘     │
├──────┴────────┴───────┴────────┤
│     RTE (Runtime Environment)   │
├────────────────────────────────┤
│     Basic Software (BSW)        │
│  ┌────────────────────────────┐│
│  │ Services Layer              ││
│  │ OS, COM, DCM, DEM, NvM,   ││
│  │ BswM, WdgM, FiM            ││
│  ├────────────────────────────┤│
│  │ ECU Abstraction Layer       ││
│  ├────────────────────────────┤│
│  │ MCAL (uC Abstraction)      ││
│  │ ADC, DIO, SPI, CAN, GPT   ││
│  └────────────────────────────┘│
├────────────────────────────────┤
│     Microcontroller Hardware    │
└────────────────────────────────┘
```

### Key Concepts
- **SWC (Software Component):** Encapsulates application logic, communicates only through ports
- **RTE:** Generated middleware connecting SWCs, abstracts from BSW
- **VFB (Virtual Functional Bus):** Conceptual bus for SWC design independent of ECU
- **ARXML:** XML configuration/description format
- **Ports:** Sender-Receiver (data flow) or Client-Server (service calls)
- **Runnables:** Smallest schedulable units within SWC, mapped to OS tasks
- **BSW Modules:** OS, COM (communication), DCM (diagnostics), DEM (event manager), NvM (non-volatile memory), BswM (mode management), WdgM (watchdog)

### Classic AUTOSAR Checklist
- [ ] SWCs access HW only through RTE/BSW (never direct)
- [ ] Port interfaces defined (Sender-Receiver vs Client-Server)
- [ ] ARXML descriptions complete
- [ ] Runnable-to-task mapping defined
- [ ] BSW configuration generated (not hand-coded)
- [ ] Memory partitioning for safety (ASIL decomposition)
- [ ] E2E protection on safety-critical communication
- [ ] OS configuration (tasks, ISRs, alarms, counters)
- [ ] Timing protection enabled for safety tasks

---

## AUTOSAR Adaptive Platform

For high-performance computing: ADAS, autonomous driving, connectivity.

### ara:: Services
| Service | Purpose |
|---------|---------|
| ara::com | Communication (SOME/IP, DDS) |
| ara::exec | Execution management, process lifecycle |
| ara::diag | Diagnostics (UDS over DoIP) |
| ara::per | Persistency (key-value, file storage) |
| ara::log | Logging and tracing |
| ara::crypto | Cryptographic services |
| ara::iam | Identity and access management |
| ara::phm | Platform health management |
| ara::ucm | Update and configuration management |

### Classic vs Adaptive Decision Guide

| Factor | Choose Classic | Choose Adaptive |
|--------|---------------|-----------------|
| Real-time | Hard real-time required | Soft real-time acceptable |
| Resources | < 4MB RAM, < 100MHz | > 1GB RAM, multi-core |
| Language | C only | C++14/17 |
| OS | Static RTOS | POSIX (Linux, QNX) |
| Communication | Signal-based CAN/LIN | Service-oriented SOME/IP |
| Updates | Full ECU reflash | OTA per-application |
| Domain | Body, powertrain, chassis | ADAS, connectivity, HPC |
| Safety | Up to ASIL D | ASIL B typical, D possible |

---

## SOTIF (ISO 21448) - Safety of the Intended Functionality

### The Gap SOTIF Fills

| | System Working | System Broken |
|---|---|---|
| **ISO 21448 (SOTIF)** | Hazards from limitations | - |
| **ISO 26262** | - | Hazards from malfunctions |

**Example:** Camera-based pedestrian detection works as designed but fails to detect pedestrian in dark clothing at night. No malfunction -- sensor has inherent limitations.

### Scenario Classification

```
                    Known                Unknown
         ┌──────────────────┬──────────────────┐
  Safe   │  Area 1          │  Area 3          │
         │  Known safe      │  Unknown safe    │
         │  (nominal ops)   │                  │
         ├──────────────────┼──────────────────┤
Hazardous│  Area 2          │  Area 4          │
         │  Known hazardous │  Unknown haz.    │
         │  (must mitigate) │  (must minimize) │
         └──────────────────┴──────────────────┘

Goal: Grow Areas 1 & 2, shrink Area 4 to acceptable risk
```

### Triggering Conditions

**Environmental:**
- Direct sunlight / glare causing camera saturation
- Rain / snow / fog degrading sensor performance
- Night / low light conditions
- Road surface reflections (wet road, puddles)
- Tunnels (sudden light change)
- Dust, smoke, spray from vehicles

**Scenario-Based:**
- Unusual road geometry (sharp curves, steep grades)
- Construction zones with temporary markings
- Unmarked roads, missing lane markings
- Complex intersections
- Merging/diverging traffic patterns

**Object-Based:**
- Edge-case object appearances (unusual vehicle shapes, loads)
- Partially occluded objects
- Small objects on road (debris, animals)
- Pedestrians in unusual poses or clothing
- Motorcycles and bicycles (thin profile)
- Emergency vehicles with flashing lights

**System-Internal:**
- Sensor calibration drift
- Algorithm edge cases in ML models
- Timing variations in perception pipeline
- Map data staleness

### SOTIF Analysis Process

1. **Specification:** Define intended functionality, ODD, system architecture
2. **Identify hazardous behaviors:** How can functional insufficiencies + triggering conditions -> hazard?
3. **Evaluate triggering conditions:** Systematic identification via scenarios, field data, simulation
4. **Functional modification:** Redesign to eliminate or mitigate identified hazards
5. **Verification & validation:**
   - Scenario-based testing (millions of km in simulation)
   - Real-world driving data analysis
   - Edge-case injection testing
   - Statistical confidence arguments
   - Corner case generation (adversarial testing)

### SOTIF Checklist
- [ ] Intended functionality and ODD formally defined
- [ ] Triggering conditions systematically identified
- [ ] Functional insufficiencies analyzed per sensor/algorithm
- [ ] Triggering condition x insufficiency matrix completed
- [ ] Scenarios classified into Areas 1-4
- [ ] Mitigations defined for all Area 2 scenarios
- [ ] Methods for discovering Area 4 scenarios defined
- [ ] Residual risk argument documented
- [ ] Validation test cases cover known triggering conditions
- [ ] ML model robustness tested against edge cases

### Related Standards

| Standard | Relationship to SOTIF |
|----------|----------------------|
| ISO 26262 | Complementary: 26262 = malfunctions, SOTIF = limitations |
| ISO 21434 | Cybersecurity attacks create triggering conditions |
| SAE J3016 | SOTIF critical at L2+ and above |
| UNECE R157 | L3 ALKS regulation references both 26262 and 21448 |
| UL 4600 | Safety case framework for autonomous systems |
