# Product Requirements Document (PRD): Backyard Studio (`backyard-studio`)

**Status:** Draft v0.5 (canonical) · **Last updated:** 2026-11-29 · **Changes in this version:** contingency is allocated to phases pro rata by phase cost; deferral removed from v1 (tradeoffs = drop + per-phase tier); satellite view is wizard-only (never sent to Gemini for measurement, never in the PDF) per Google Maps Platform terms; existing-footprint auto-fill moved to v1.1. Supersedes all earlier PRD drafts.

## 1. Overview & Goal
`backyard-studio` is a web application for homeowners and friends exploring backyard remodels and room additions. Users upload photos of their current yard/structure (and optional floor/site plans) and enter property and project parameters in the UI to compare remodeling options across:
1. **Visual simulation** (how the yard or room addition could look),
2. **Cost estimation** (transparent, itemized cost breakdown and ranges), and
3. **Timeline, cash flow & permitting path** (phase-by-phase duration, what each phase costs and when money goes out, and advisory permit considerations).

The primary device is a **phone**; every screen and the exported PDF must work well on a narrow viewport.

**Geographic scope: United States only.** v1 supports properties in the 50 U.S. states and Washington, D.C. All locations, costs, units, and permitting guidance assume U.S. context:
- Location input accepts only valid **5-digit U.S. ZIP codes** (or a U.S. state/region picker); non-U.S. postal codes are rejected with a clear "U.S. properties only" message. The optional street address (§3.2.1) must geocode to a U.S. location.
- All costs are in **USD**; all dimensions and areas are in **U.S. customary units** (feet, sq. ft.).
- Rate tables and regional multipliers cover U.S. ZIP prefixes only.
- The Permit & Jurisdiction Checklist references U.S. permitting concepts only (city/county building departments, state ADU rules, HOAs).

## 2. Multi-User & Privacy Design (No Hardcoded Personal Data)
- **Zero hardcoded homeowner data:** Property attributes (lot sq. ft., existing structure sq. ft., remodel/addition sq. ft., jurisdiction/zoning notes, budget) are entered dynamically by each user in the UI or loaded from generic, anonymized sample presets.
- **No hardcoded addresses:** No personal address exists anywhere in code, config, presets, or tests. Sample presets use fictional, non-geocodable placeholders.
- **ZIP required, street address optional:** The only required location field is a **U.S. ZIP code** (or region). A user *may* enter their street address to auto-fill property details (§3.2.1). When they do:
  - A clear consent line explains that the address is sent to Google (geocoding, satellite imagery, Gemini grounding) and, from v1.1, a parcel-data provider, only to pre-fill values.
  - The address is **session-only**: never persisted, never written to logs, analytics, or error reports, and discarded when the session ends.
  - The address is **hidden on the PDF by default**; a "Show address on PDF" toggle (off by default) controls inclusion.
  - Users can clear the address at any time; auto-filled values remain editable.
- **Friend-ready usability:** Any friend opening the app can test their own scenario or click a generic sample preset without seeing personal addresses or private details.
- **Session-scoped handling:** Uploaded photos and inputs are processed per session and never committed to source control or persisted server-side beyond the session.
- **Sharing = PDF export only:** Users share results by downloading/printing a PDF they save on their own device. No accounts, no saved projects, no share links in v1. PDFs are generated on demand and not stored on the server.

## 3. Core User Workflows (P0)

### 3.1 Supported Project Types (v1)
| Code | Project type | Examples |
|---|---|---|
| **A** | Outdoor hardscape & landscaping | Patio, deck, pergola, turf, planting, lighting, drainage |
| **B** | Detached studio / ADU-style structure | Backyard office, studio, guest room, gym |
| **C** | Attached room / bath addition | Bedroom, bath, or family-room bump-out tied into the existing house |

Each type has its own intake fields, cost line items, and timeline phases. Type C carries a mandatory "structural work requires a licensed engineer/architect" notice on every output.

### 3.2 Project & Property Intake
Intake is a **mobile-first step-by-step wizard**. Step 1 offers "Start your own" or "Try a sample preset."

**Required inputs (all types)**
| Field | Notes |
|---|---|
| Project type | A / B / C |
| Photo(s) | ≥ 1 photo of the yard / house wall; sample photos available in presets |
| Target sq. ft. | Area to remodel or add |
| Finish tier | Budget / Mid / Premium |
| Location | 5-digit U.S. ZIP code or U.S. state/region picker (U.S. only) |
| Budget ceiling | Used to flag options that exceed it |

**Optional inputs (all types):** site plan or floor plan (image or PDF; passed to Gemini with the photos for dimension and placement context), lot size, existing structure sq. ft., setback/zoning notes, intended use (office, gym, guest room, etc.), must-haves (bathroom, kitchenette, HVAC).

**Additional optional inputs for Type C:** attachment wall, existing roof style (gable / hip / flat), existing foundation (slab / crawlspace), plumbing/HVAC tie-in needed, match existing exterior (yes/no).

**Optional street address:** An "Auto-fill from my address" step (skippable) appears right after location. See §3.2.1.

**Placement (optional):** The user may draw a box or drop a pin on the photo (or on the site plan, if uploaded) to mark where the build goes. The satellite view is a reference only and is not a placement surface in v1 (see §3.2.1). If they skip it, the model proposes a placement and shows it for confirmation.

#### 3.2.1 Address Auto-Fill (Optional)
Entering a U.S. street address pre-fills property details. **Every auto-filled value is labeled "Auto-filled — please confirm" and is editable;** the user confirms before values feed cost or timeline calculations. If any lookup fails, the wizard falls back to manual entry without blocking.

| Data | v1 source | v1.1 source | Treatment |
|---|---|---|---|
| Geocode / ZIP consistency | Google Maps Platform Geocoding | same | Must resolve to a U.S. location; ZIP is auto-filled/validated from it |
| Overhead satellite view | Google Maps Platform (Static Maps satellite / aerial imagery) | same | **Shown in the wizard for orientation only**, with "Google Maps" attribution. Never sent to Gemini or any model for measurement, tracing, or estimation; never included in the PDF; not cached beyond the session |
| Lot size | Gemini grounded search (e.g., public assessor/county records) | Parcel-data API (e.g., county GIS, Regrid, ATTOM) | Pre-filled with source, user confirms; blank if no grounded source |
| Parcel outline | — (approximate only) | Parcel-data API | Overlaid on satellite view; labeled approximate |
| Zoning designation (e.g., R-1) | Gemini grounded search | Parcel-data API | Pre-filled, user confirms |
| Likely setbacks / height / lot-coverage limits | Gemini grounded search of the city/county zoning code | same, keyed by parcel zoning | **Advisory only** — shown in the Permit & Jurisdiction Checklist as "likely, verify locally," with sources; never treated as a computed or authoritative value |
| Existing structure footprint | — (manual entry) | Parcel/building data | v1: user enters it; v1.1: pre-filled, user confirms |

**Google Maps Platform terms:** The Maps terms prohibit creating content from Google Maps Content (e.g., "don't trace or digitize features from satellite imagery"). v1 therefore uses the satellite image only as a visual reference. Geocoded coordinates are held for the session only, well within the 30-day geocode caching limit. Before launch, confirm the Maps terms and Static Maps policies directly (see §8).

Setbacks cannot be reliably computed from an address (they depend on local zoning text, overlays, corner-lot rules, ADU laws, and surveyed property lines), so the app presents them as advisory guidance only.

### 3.3 Option Generation
The system generates **2–3 distinct options** per project (e.g., *Budget Refresh*, *Balanced Functional*, *Expanded / Architectural*). Each option produces the visual simulation (§3.4), cost estimate (§3.5), and timeline/cash flow (§3.6).

### 3.4 Visual Simulation (Spec-First, Image Second)
1. **Photo analysis:** Gemini analyzes uploaded photos (existing structures, materials, orientation, usable area), the optional site plan, the placement marker, and any confirmed lot/structure/zoning values. The satellite view is never sent to Gemini.
2. **Design spec (source of truth):** For each option, Gemini returns a **structured design spec** (JSON validated against a schema) covering footprint and placement, dimensions, materials, roof style, openings, finishes, and landscaping elements.
3. **Spec drives everything downstream:** The same spec feeds the cost model's quantities (§3.5) and the image-generation prompt, so the picture and the price describe the same design.
4. **Generated image:** Gemini edits the uploaded photo to show the option. For Type C the prompt must preserve and match the existing house's exterior (siding, roofline, trim) when "match existing exterior" is set.
5. **Display:** Original photo, generated image, and a human-readable rendering of the spec are shown together. If image generation fails, the spec and original photo are still shown.

### 3.5 Cost Model (Level 2: Itemized Line Items)
All cost math is done in deterministic Python; the LLM supplies only quantities from the design spec, never prices or totals.

**Formula per line item:**
`cost = quantity × unit_rate × finish_tier_factor × regional_multiplier`, computed at **low / likely / high** unit rates per line item (ranges are per-item, not a flat ±% on the total). Subtotal = sum of line items; **contingency %** is applied last, separately at low, likely, and high.

**Line items by type**
| Scope | Line items |
|---|---|
| Common (all types) | Design/drafting, permit & plan-check fees, site prep/demo, contingency % |
| A – Hardscape & landscaping | Grading/drainage, base & paving or decking, pergola/structures, irrigation, planting/turf, lighting |
| B – Detached studio | Foundation, framing/shell, roofing, windows/doors, electrical, plumbing (optional), HVAC, interior finishes, utility trenching |
| C – Attached addition | All of B, plus existing-wall opening, roof tie-in, siding match, possible electrical panel upgrade |

**Cost category breakdown:** Every line item is tagged with one cost category: **Labor**, **Materials**, **Design & permits/fees**, or **Contingency**. Scope items that mix labor and materials (e.g., framing/shell) are split into separate labor and materials line items using a configured labor share. Each option shows a per-category subtotal and its share of the total at low/likely/high, so users can see how much goes to labor vs. materials vs. design and permits. Category subtotals are deterministic and sum exactly to the option total.

**Rate tables:** Unit rates, labor shares, tier factors, contingency defaults, and regional multipliers live in editable, versioned YAML/JSON config (not code). Regional multiplier is looked up by **3-digit ZIP prefix**, with a national default fallback.

**Rate overrides:** Not user-facing in v1; the per-item rate structure is designed so overrides can be added later.

**Budget check:** Options whose *likely* total (after any drop/tier tradeoffs) exceeds the budget ceiling are flagged.

### 3.6 Timeline, Cash Flow & Permitting
**Timeline durations (deterministic):** The user selects a **permit complexity level**, which maps to a configured week range:
| Level | Meaning |
|---|---|
| None | No permit expected (e.g., some landscaping) |
| Over-the-counter | Simple permit issued quickly |
| Standard review | Full plan review |
| Design review / HOA | Plan review plus design/HOA approval |

Type C defaults to at least *Standard review*. Construction phase durations come from configured per-type durations scaled by sq. ft.

**Phase table with cash outflow:** Every cost line item is assigned to a phase. **Contingency is allocated across phases in proportion to each phase's pre-contingency cost** (computed separately at low/likely/high, in integer cents, with largest-remainder rounding), so phase costs sum exactly to the estimate total. Each phase row shows its contingency share.

| Column | Content |
|---|---|
| Phase | e.g., Design & drafting → Permitting → Site prep & demo → Foundation & shell → Systems → Finishes & landscaping → Final inspection & closeout (phases vary by type; e.g., Type A skips Systems) |
| Weeks | Low–high range |
| What you're paying for | Line items in that phase |
| Phase cost | Low / likely / high |
| Cumulative spend | Running total |
| Typical payment timing | Upfront fee, deposit, progress payment, final payment / retainage |

A **stepped cumulative cash-flow chart** (spend vs. weeks) accompanies the table, and the critical path is highlighted.

**Tradeoff controls:** Per line item, users can **drop** it (only items marked droppable in config, e.g., not foundation or required permit fees), and can **switch finish tier per phase**. Totals, category breakdown, contingency allocation, cash-flow curve, and weeks are recalculated deterministically in Python. Deferring items to a later build phase is out of scope for v1 (§4): this app is for exploring options and planning, not sequencing execution.

**Permit & Jurisdiction Checklist (advisory, prominent):**
- Shown as a dedicated, prominent panel on every option, not a footnote, with a clear "Advisory — verify with your local building department" banner.
- Gemini drafts it per project type and location — scoped to the specific city/county when an address is provided, otherwise to the ZIP/region: likely permits; likely setbacks/height/lot-coverage limits (advisory, see §3.2.1); items to verify (setbacks, height and lot-coverage limits, ADU rules, HOA approval, utilities/easements); expected inspections; and **questions to ask your building department**.
- Uses Gemini Google Search grounding to cite sources where available; ungrounded items are labeled "general guidance."
- **Never changes durations or costs**; those come only from the selected permit complexity level and rate tables.

### 3.7 Side-by-Side Comparison
Users compare options side by side on generated image, likely total (with low–high range), labor vs. materials vs. design/permit share, total weeks, budget-ceiling flag, and peak cash outflow.

### 3.8 PDF Export
A **"Download / Print PDF"** action produces a phone-readable (single-column) and printer-friendly report containing:
- Input summary (street address omitted unless the user turned on "Show address on PDF"; auto-filled values marked as such)
- Options side by side (original photo, generated image, design spec summary)
- Itemized low/likely/high costs, with the labor / materials / design & permits / contingency breakdown
- Phase table with cash outflow and cash-flow chart
- Permit & Jurisdiction Checklist with its advisory banner
- Applied tradeoffs (dropped items, per-phase tier changes) clearly labeled
- Disclaimers (estimates only; not engineering or permit approval; Type C structural notice)

## 4. Non-Goals (Out of Scope for v1)
- Properties outside the United States, non-USD currencies, metric units, and non-U.S. permitting regimes.
- Binding architectural engineering stamps, licensed structural calculations, or official municipal permit approval.
- Real-time lookup of official municipal codes or fee schedules (the permit checklist is advisory only).
- Authoritative or computed setbacks, property lines, or buildable-area determinations (address-derived setbacks are advisory only; a survey is required for accuracy).
- Parcel-data API integration (planned for v1.1).
- Requiring a street address (it stays optional).
- User accounts, saved projects, share links, billing/payments, or native mobile app packaging.
- User-editable unit-rate overrides (planned for a later version).
- Deferring line items to a later "phase 2" build, phased financing, or execution sequencing (v1 is for exploring options and planning).
- Using Google Maps imagery as model input for measurement, tracing, or footprint/lot estimation; including Maps imagery in the PDF.
- Local LLM/image model hosting inside the browser or small cloud container.

## 5. Technical & Architectural Principles
- **Cloud-first development:** Built and run in GitHub Codespaces (`uv` + Python 3.12) and deployed to Google Cloud Run.
- **Current Gemini API & SDK:** Use the `google-genai` SDK with current Gemini models for multimodal photo analysis, structured design-spec generation (schema-validated JSON), image editing, and grounded permit checklists.
- **Deterministic math separation:** Cost totals, ranges, contingencies, phase cash flow, tradeoff recalculation, and timeline rollups are calculated in deterministic Python functions — never left to unverified LLM mental arithmetic.
- **Google Maps Platform:** Geocoding for address validation and ZIP/jurisdiction lookup, and satellite/aerial imagery shown to the user as a reference only; use complies with the Maps terms (no derived content from imagery, attribution shown); API keys held in Secret Manager / environment, never in source.
- **Config-driven rates:** Unit rates, labor shares, tier factors, regional multipliers, permit-level week ranges, and phase definitions live in versioned config files.

## 6. Acceptance Criteria (v1)
1. A user can complete intake on a phone for each of Types A, B, and C, or load a sample preset, **without** entering a street address.
2. Each run yields 2–3 options, each with a schema-valid design spec; the generated image (when produced) is derived from that spec.
3. For every option, the estimate total equals the sum of line items plus contingency, computed in Python, at low/likely/high.
4. Phase costs in the timeline table sum exactly to the estimate total; cumulative spend matches the cash-flow chart.
5. Changing permit complexity changes weeks; changing the permit checklist text never changes weeks or costs.
6. Dropping a line item or switching a phase's tier updates totals, category breakdown, contingency allocation, cash flow, and weeks consistently; phase costs still sum exactly to the total.
7. The Permit & Jurisdiction Checklist appears on every option with the advisory banner; Type C outputs include the structural notice.
8. The PDF downloads and is readable on a phone, includes all §3.8 sections, and is not stored server-side.
9. No uploaded photos or user inputs persist after the session or appear in the repository.
10. Entering a non-U.S. or invalid ZIP code is rejected with a "U.S. properties only" message; all outputs show USD and sq. ft.
11. When a U.S. street address is entered, the wizard shows the satellite view (with Google Maps attribution) and pre-fills lot size and zoning when a grounded source is found, each labeled "Auto-filled — please confirm" and editable; no auto-filled value is used in calculations until confirmed.
12. Setbacks derived from an address appear only in the advisory Permit & Jurisdiction Checklist, never as computed constraints.
13. If geocoding or any lookup fails, the user can continue with manual entry.
14. The street address never appears in logs, persisted storage, or the repository, and is omitted from the PDF unless "Show address on PDF" is on (default off).
15. Every line item carries exactly one cost category; per-category subtotals (labor, materials, design & permits/fees, contingency) sum exactly to the option total at low/likely/high and are shown on screen and in the PDF.
16. A user can optionally attach a site or floor plan (image or PDF); intake works the same without one.
17. Each phase's contingency share equals the total contingency × (phase pre-contingency cost ÷ subtotal), within one cent, at low/likely/high.
18. The satellite image is never sent to Gemini and never appears in the PDF.

## 7. Decisions Log
| Date | Decision | Rationale |
|---|---|---|
| 2026-11-28 | v1 supports Types A (hardscape/landscaping), B (detached studio/ADU), and C (attached addition) | Cover the full "backyard studio" range from day one; Type C gets extra intake fields, line items, and a structural notice |
| 2026-11-28 | Visual simulation is spec-first: structured design spec drives both cost quantities and image generation | Keeps the picture and the price consistent |
| 2026-11-28 | Placement marking on the photo is optional; model proposes placement if skipped | Low friction on phones while allowing control |
| 2026-11-28 | ~~Defer regional/city multipliers and material tiers; single national-baseline rate table~~ — superseded by the Level 2 cost model below | Early cost-model call made before the refined spec; the labor-vs-permit share part is kept (see next rows) |
| 2026-11-28 | Each line item is tagged Labor / Materials / Design & permits / Contingency; per-category share shown per option | Users want to see how much goes to labor vs. design/permits vs. materials |
| 2026-11-28 | Cost model is Level 2: itemized line items with per-item low/likely/high rates, tier factors, ZIP-prefix regional multipliers, contingency last | Transparency and meaningful ranges |
| 2026-11-28 | ~~Location is ZIP/region only; no street address~~ — superseded below | Privacy for friends using the app |
| 2026-11-28 | ZIP required; street address optional for auto-fill (session-only, consented, hidden on PDF by default) | Better UX and grounding (lot size, satellite view, zoning, local permit guidance) without forcing friends to share an address |
| 2026-11-28 | Address-derived values are pre-filled for user confirmation; setbacks are advisory only | Setbacks depend on local code text and surveyed lines and can't be reliably computed from an address |
| 2026-11-28 | Rollout: v1 = geocoding + satellite imagery + Gemini grounding; v1.1 = parcel-data API for lot lines and zoning | Ship the auto-fill UX quickly; add more accurate parcel data once the core flow works |
| 2026-11-28 | No user rate overrides in v1 | Keep v1 simple; structure allows adding later |
| 2026-11-28 | Timeline weeks come from a user-selected permit complexity level; Gemini permit checklist is advisory but prominent, with grounded sources where possible | Deterministic schedule while still giving useful jurisdiction guidance |
| 2026-11-28 | ~~Timeline is a phase table showing cost and cash outflow per phase, with tradeoff controls (defer/drop, per-phase tier)~~ — tradeoffs revised 2026-11-29 | Lets users see cost buildup and make tradeoffs |
| 2026-11-28 | Intake is a mobile-first wizard with sample presets | Phone is the primary device |
| 2026-11-28 | Sharing via downloadable/printable PDF only; no accounts | Simple sharing without storing user data |
| 2026-11-28 | United States only: U.S. ZIPs, USD, U.S. customary units, U.S. permitting context | Keeps rate tables, regional multipliers, and permit guidance accurate and tractable for v1 |
| 2026-11-29 | v0.4 is the canonical base; earlier drafts retired | Single source of truth before implementation |
| 2026-11-29 | Contingency allocated to phases pro rata by phase cost | Phase costs sum exactly to the total; contingency risk follows where the money is spent |
| 2026-11-29 | No deferral in v1; tradeoffs are drop + per-phase tier (P0) | v1 is for exploring options and planning; deferral is an execution/financing concern |
| 2026-11-29 | Satellite view is wizard-only reference: not sent to Gemini, not in the PDF; footprint auto-fill moves to v1.1 parcel data; lot size from grounded search only | Google Maps terms prohibit creating content from imagery (tracing/digitizing); avoids the PDF-inclusion question entirely |
| 2026-11-29 | "Show address on PDF" toggle controls the street address only | Satellite imagery is never in the PDF, so no separate toggle is needed |

## 8. Open Questions
- Initial source and sanity-check method for unit-rate, labor-share, and regional-multiplier tables (published cost guides vs. hand-tuned defaults).
- Exact Gemini model IDs for analysis, spec generation, and image editing (to be pinned at implementation time against current docs).
- Confirm the Google Maps Platform Terms §3.2.3 and Static Maps policies directly before launch (an automated fetch could read only the Geocoding policies page), including attribution in the wizard.
- PDF layout: a compact options comparison table plus full per-option sections stacked in a single column (proposed), on Letter page size.
- Line-item cost basis: per-unit vs. lump-sum vs. percent-of-subtotal (e.g., design fees), and which items take tier factor / regional multiplier.
- Definition of "peak cash outflow" (§3.7) and "likely weeks" per phase for the cash-flow chart; whether phases may overlap (critical path).
- Photo privacy: strip EXIF/GPS metadata from uploads (proposed P0).
- v1.1 parcel-data provider choice (county GIS vs. Regrid vs. ATTOM) based on coverage, cost, and terms.
- Google Maps Platform usage budget and per-session quota limits.
