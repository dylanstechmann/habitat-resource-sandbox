# Life-support scope and exclusions

## Synthetic resource software only

Habitat Resource Sandbox is an AI-assisted hobby and learning model of aggregate electrical energy and bulk water. The subsurface autonomy study also tracks dry food mass in a pantry. The [wastewater study](wastewater-recycling.md) tracks reclaimed water, fertilizer-equivalent nutrients, and residual waste using assumed recovery fractions. The [atmosphere](atmosphere.md), [heat-rejection](thermal-rejection.md) and [maintenance](maintenance-spares.md) studies add aggregate gas inventories, a lumped heat content, and scheduled failures with spares and labor budgets. Its scenarios, outage windows, recovery fractions, stock calculations, and reports are synthetic illustrations. They are not occupancy approval, life-support certification, a safety case, or recommendations for a real habitat.

No output establishes that a habitat is safe to occupy or operate. The reserve calculation applies only to the entered synthetic loads and its stated idealized assumptions; it is not an occupancy sizing method and does not establish required reserves for people.

## Explicitly unmodeled requirements

The software does **not** model or verify any of the following:

- **Atmosphere:** partial pressures, ventilation, trace contaminants, trace-gas regeneration, or breathable-air quality. The atmosphere study tracks only aggregate oxygen and carbon-dioxide mass with invented rates and an ideal scrubber.
- **Thermal conditions and humidity:** heat generation or rejection beyond the lumped single-content ledger, real temperature control, condensation, humidity, or environmental limits.
- **Water quality:** potability, contaminants, microbial control, treatment performance, or whether the simplified recovered-water stream is usable for any particular purpose.
- **Food:** nutrition, calories, spoilage, food preparation, and agricultural production. The autonomy study takes potential harvest as an input and tracks its mass through ideal storage.
- **Waste:** collection and sanitation, solid and hazardous waste handling, and wastewater chemistry. The wastewater study starts with captured feed and accounts for the quantities kept in storage, recovered, and discharged.
- **Structural integrity and construction:** loads, materials, fatigue, damage, foundations, structural safety factors, construction readiness or authorization. The construction-resource adapter only checks synthetic one-time quantity and energy arithmetic; unknown energy is not zero and no recurring operating or shared-electricity integration is inferred.
- **Power systems:** the opt-in shared-electricity bus dispatches modeled demand traces under an invented generation/storage budget and records priority-order shedding. It does not model distribution, protection, reliability, voltage or frequency, storage degradation, emergency load-shedding policy, or certify power availability.
- **Pressure:** vessel or compartment integrity, pressure differentials, leaks, decompression, or pressure-control systems.
- **Radiation:** source terms, shielding, dose, exposure limits, or radiation monitoring.
- **Fire:** ignition, detection, smoke, combustion, suppression, or fire-safe materials and atmosphere interactions.
- **Egress:** escape routes, emergency exits, accessibility, evacuation timing, or compartment isolation.
- **Rescue:** detection, alarms, communications, emergency response, rescue access, or external support availability.
- **Occupancy requirements:** headcount-dependent needs, metabolic loads, habitability, human factors, medical support, or regulatory occupancy criteria.

Also outside the model are failure physics and reliability statistics (the maintenance study takes scheduled failures as inputs), common-cause failures, storage degradation, sensor and control behavior, detailed fluid inventories, redundancy, emergency procedures, and applicable codes or standards. The exercise generation calculation uses a fixed, assumed conversion efficiency. Electrical and water quantities are not tied to named devices or verified engineering loads.

## Appropriate interpretation

Use the outputs only to inspect the documented arithmetic and explore synthetic what-if inputs. A shortfall, restoration hour, or zero-unmet result describes only this ledger over the selected steps. It says nothing about survival, health, mission success, code compliance, or the completeness of a life-support system.

Construction exports remain nonhabitable, blocked and unapproved, and SHA-256 pins do not establish authenticity or engineering review. Spacecraft scenarios remain deferred. Real habitat analysis requires separately scoped engineering, safety, medical, regulatory, and operational work with validated requirements and data. This repository neither performs nor substitutes for that work.
