# EARS (Easy Approach to Requirements Syntax) - Complete Reference

## Pattern Templates

### 1. Ubiquitous (No Keyword)
**Template:** `The <system> shall <action>.`
**Use:** Requirements that must always hold, unconditionally.

**Automotive Examples:**
- "The braking system shall comply with ISO 26262 ASIL-D requirements."
- "The ECU shall use a 32-bit CRC for all message integrity checks."
- "The vehicle communication gateway shall support CAN FD protocol."
- "The powertrain controller shall log all safety-critical events to non-volatile memory."

### 2. Event-Driven ("When")
**Template:** `When <event>, the <system> shall <action>.`
**Use:** Response triggered by a discrete event at the system boundary.

**Automotive Examples:**
- "When the driver presses the emergency stop button, the powertrain controller shall cut fuel injection within 50 ms."
- "When a CAN bus-off condition is detected, the gateway ECU shall attempt bus recovery."
- "When vehicle speed exceeds 120 km/h, the speed limiter shall restrict throttle input."
- "When the ignition key is turned to OFF, the body controller shall initiate controlled shutdown within 5 seconds."
- "When a rear collision is detected, the restraint control module shall deploy rear airbags within 30 ms."

### 3. State-Driven ("While")
**Template:** `While <state>, the <system> shall <action>.`
**Use:** Behavior that must hold continuously during a state.

**Automotive Examples:**
- "While the vehicle speed exceeds 5 km/h, the door lock system shall prevent door opening."
- "While the ignition is in ACC mode, the infotainment system shall remain powered."
- "While adaptive cruise control is engaged, the ACC module shall maintain the driver-set following distance."
- "While the parking brake is applied, the transmission controller shall prevent shift to Drive."
- "While the ambient temperature is below -20C, the battery management system shall limit fast charging to 50% of nominal rate."

### 4. Unwanted Behavior ("If...then")
**Template:** `If <unwanted condition>, then the <system> shall <action>.`
**Use:** Handling faults, failures, and off-nominal conditions. Critical for safety.

**Automotive Examples:**
- "If the radar sensor returns no valid object data for more than 200 ms, then the ACC system shall disengage and alert the driver."
- "If the battery voltage drops below 9 V, then the ECU shall enter safe-state mode."
- "If the steering angle sensor signal is lost, then the EPS controller shall apply a fixed steering assistance torque and illuminate the warning lamp."
- "If a memory allocation failure occurs, then the ADAS computing platform shall log the event and restart the affected service within 100 ms."
- "If the driver monitoring system detects driver inattention for more than 5 seconds during L2 operation, then the ADAS controller shall issue an escalating warning sequence."

### 5. Optional ("Where")
**Template:** `Where <feature/configuration>, the <system> shall <action>.`
**Use:** Requirements for specific configurations, variants, or optional features.

**Automotive Examples:**
- "Where the vehicle is equipped with a head-up display, the ADAS controller shall provide lane departure warnings on the HUD."
- "Where the market variant is EU, the lighting controller shall support automatic headlight leveling."
- "Where the vehicle has all-wheel drive, the traction control module shall distribute torque independently to each axle."
- "Where the trim level includes premium audio, the infotainment system shall support Dolby Atmos decoding."

### 6. Complex (Combinations)
**Template:** `While <state>, when <event>, the <system> shall <action>.`
**Use:** Multi-condition requirements combining state and event triggers.

**Automotive Examples:**
- "While adaptive cruise control is active, when the lead vehicle brakes, the ACC system shall reduce vehicle speed to maintain the set following distance."
- "While the vehicle is in reverse, when an obstacle is detected within 0.5 m, the parking assist system shall apply emergency braking."
- "While the engine is running, when coolant temperature exceeds 110C, the thermal management system shall activate the electric cooling fan at maximum speed."
- "While the vehicle is stationary with the engine off, when the key fob is detected within 2 m, the body controller shall unlock the driver door."

## Common Defects Checklist

### Ambiguity Indicators
- "appropriate", "sufficient", "adequate", "normal", "reasonable"
- "etc.", "and/or", "as applicable", "as needed"
- "if possible", "if practical", "when feasible"
- "user-friendly", "easy to use", "intuitive"
- "state-of-the-art", "best practice", "industry standard" (without specific reference)

### Missing Measurability
- No quantified timing: "quickly" -> "within 50 ms"
- No quantified accuracy: "accurately" -> "within +/- 0.5 degrees"
- No quantified range: "long range" -> "at distances up to 200 m"
- No quantified frequency: "periodically" -> "every 100 ms"

### Compound Requirements (Split These)
- Multiple "shall" statements in one requirement
- "and" connecting independent behaviors
- "also" or "additionally" within a single requirement

### Implementation Bias
- Requirement specifies HOW instead of WHAT
- Names specific components, algorithms, or technologies when the need is functional
- Prescribes a design solution rather than a need

### Missing Failure Modes
For every functional requirement, ask: "What if this fails?" 
The answer should be an Unwanted Behavior (If...then) requirement.
