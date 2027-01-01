## Decisions

**D1. The licence number is evidence, not inference.** The permit record names its licence. The unit holds the licence by the
rule of `building-licence-numbers` (at least half of the licence's parcels, issued after the first approval).

**D2. Only for a unit without `links.permit`.** A permit that the parcels found stays, also when it is ambiguous.

**D3. Exactly one permit.** Several permits mean several buildings. `links.permit` holds one number, so these units wait.

**D4. After `_attach_licences`, which does not run again.** A licence list never depends on a permit found this way, so there is
no circle.

**D5. No date of the city takes part**, not even whether there is one. The 使照 date stays the thing that the permit witnesses.
The 16 permits have the day of the city; this is the independent check of the rehearsal, not a condition.
