# Product Requirements Document (PRD): Backyard Studio (`backyard-studio`)

**Status:** Draft v0.10 (canonical) · **Last updated:** 2026-11-29 · **Changes in this version (v0.10):** design professionals are costed as separate line items (architect/designer, structural engineer, energy calculations, surveyor, soils report), and design specs are rejected when they fail common-sense limits. **v0.9:** resolves the questions that blocked implementation. Because Google's grounding terms forbid extracting values from grounded results, lot size and zoning are no longer auto-filled: the user reads grounded property facts on screen and types the values in. Grounded results are never stored on the server. The checklist's city/county comes from bundled Census ZIP data rather than geocoding, and a ZIP mismatch is offered to the user instead of applied. The ZIP list is built from Census ZCTA files. There is one checklist per run instead of one per option. The rate-table reviewer and sanity-check regions are named, weekly low/high display is settled, and implementation defaults are set for the front end, charts, and PDF. **v0.8:** privacy and consent wording now separates what the app keeps from what Google keeps; the PDF permit checklist is generated without Search grounding; no Gemini Files API or stored interaction state; FastAPI chosen as the web framework; deferral stays out of scope. **v0.7:** resolves the PRD review — ZIP-only location with list validation; options differ by scope and size; spec gives dimensions and Python derives quantities; per-line-item payment timing (no separate retainage); permit fees as % of construction value plus impact/connection fees; per-type contingency; suggested permit level; session definition; app-wide daily Gemini limits; paid Gemini tier; shared access code; upload limits; PDF pages rasterized. **v0.6:** resolved the v0.5 open questions — rate-table sourcing (LLM-assisted research, human-reviewed, versioned; BLS wage data for regional labor multipliers); pinned Gemini model IDs (configurable); Google Maps terms confirmed and quoted; PDF layout (comparison table with one column per option, then per-option sections); line items shown as lump sums (quantity-driven internally); week-by-week cash flow with peak week; EXIF/GPS stripping as P0; Regrid for v1.1 parcels; Maps and Gemini usage caps. Supersedes all earlier PRD drafts.

## 1. Overview & Goal
`backyard-studio` is a web application for homeowners and friends exploring backyard remodels and room additions. Users upload photos of their current yard/structure (and optional floor/site plans) and enter property and project parameters in the UI to compare remodeling options across:
1. **Visual simulation** (how the yard or room addition could look),
2. **Cost estimation** (transparent, itemized cost breakdown and ranges), and
3. **Timeline, cash flow & permitting path** (phase-by-phase duration, what each phase costs and when money goes out, and advisory permit considerations).

The primary device is a **phone**; every screen and the exported PDF must work well on a narrow viewport.

**Geographic scope: United States only.** v1 supports properties in the 50 U.S. states and Washington, D.C. All locations, costs, units, and permitting guidance assume U.S. context:
- Location input accepts only **5-digit U.S. ZIP codes validated against a bundled ZIP list** (not just a 5-digit pattern). Non-U.S. postal codes, U.S. territory ZIPs (Puerto Rico 006–009, U.S. Virgin Islands, Guam and other territories), military APO/FPO/DPO ZIPs, and ZIPs with no residential delivery (PO-box-only and single-building ZIPs) are rejected with a clear "U.S. properties only" or "Enter the ZIP code of the property" message. The optional street address (§3.2.1) must geocode to a U.S. location.
- **ZIP list source:** built offline by a script from U.S. Census Bureau 2020 ZCTA files (public domain), keeping only the 50 states and D.C. ZCTAs leave out military ZIPs and most PO-box-only and single-building ZIPs. A small config deny-list covers any that remain. Each entry carries its state, its county (the county with the largest land-area overlap in the ZCTA–county relationship file), its city (the Census place with the largest overlap, or none if mostly unincorporated), and its 3-digit prefix for the regional multiplier. ZCTAs approximate USPS ZIPs, so a very new residential ZIP may be missing. The rejection message suggests a neighboring ZIP, and the list is rebuilt when the rate tables are refreshed (yearly).
- All costs are in **USD**; all dimensions and areas are in **U.S. customary units** (feet, sq. ft.).
- Rate tables and regional multipliers cover U.S. ZIP prefixes only.
- The Permit & Jurisdiction Checklist references U.S. permitting concepts only (city/county building departments, state ADU rules, HOAs).

## 2. Multi-User & Privacy Design (No Hardcoded Personal Data)
- **Zero hardcoded homeowner data:** Property attributes (lot sq. ft., existing structure sq. ft., remodel/addition sq. ft., jurisdiction/zoning notes, budget) are entered dynamically by each user in the UI or loaded from generic, anonymized sample presets.
- **No hardcoded addresses:** No personal address exists anywhere in code, config, presets, or tests. Sample presets use fictional, non-geocodable placeholders for any address, but carry a real ZIP (used only for the regional multiplier) and license-cleared sample photos.
- **ZIP required, street address optional:** The only required location field is a **U.S. ZIP code**; there is no state/region picker. A user *may* enter their street address to see a satellite view and look up public property records (§3.2.1). When they do:
  - A clear consent line reads: "Your address is sent to Google (geocoding, satellite imagery, and Gemini with Google Search) only to show your yard and look up public property records. This app deletes it when your session ends, but Google may keep it for a limited time, including 30 days for Google Search requests and results." From v1.1 the line also names the parcel-data provider.
  - In the app, the address is **session-only**: never persisted, never written to logs, analytics, or error reports, and discarded when the session ends. This does not cover what Google keeps (see below).
  - The address is **hidden on the PDF by default**; a "Show address on PDF" toggle (off by default) controls inclusion. Helper text under the toggle notes that hiding the address doesn't make the PDF anonymous: the house photo, the city/county in the permit checklist, and lot size and zoning can still identify the property.
  - Users can clear the address at any time; lot size and zoning they typed stay as entered.
- **Consent for photos:** Before the first upload, a consent line reads: "Your photos (and any site plan) are sent to Google's Gemini API to analyze the yard and create concept images. This app deletes its copies when your session ends, but Google may keep what is sent, and the results, for a limited time to detect misuse."
- **Paid Gemini API tier only:** The app uses a paid (billing-enabled) Gemini API project, never the unpaid tier, because on the unpaid tier Google may use prompts and uploads to improve its products.
- **What the app keeps vs. what Google keeps:** "Session-only" and "not persisted" in this PRD describe **this app's** storage, not Google's. No screen, consent line, or PDF may claim that Google deletes data when the session ends. Per the [Gemini API Additional Terms](https://ai.google.dev/gemini-api/terms) (effective 2026-03-23) and Google's usage-policy and zero-data-retention pages, as read 2026-11-29 through automated text extraction (re-read them before launch):
  - Paid-tier prompts, context, and outputs are logged for a limited time to detect policy violations (the usage policies page states 55 days).
  - Google Search grounding stores prompts, context, and outputs for 30 days, and this cannot be disabled.
- **Friend-ready usability:** Any friend opening the app can test their own scenario or click a generic sample preset without seeing personal addresses or private details.
- **Session-scoped handling:** Uploaded photos and inputs are processed per session and never committed to source control or persisted server-side beyond the session.
- **Session definition:** A session is one browser tab. It ends after **60 minutes idle** or when the tab is closed (best effort), and all the app's copies of its data (photos, inputs, address, geocode, generated images, specs, checklists) are held in server memory only and wiped when it ends. Reloading the tab within the idle window resumes the session; a new tab starts a new one.
- **Access code:** The app is for friends, so it's gated by a **shared access code** entered once per browser (kept in a cookie). The code is a server-side secret, can be rotated, and isn't personal data. This keeps strangers with the link from spending the API quota.
- **No personal data in logs:** Logs and error reports are redacted: no address, photo bytes, or Gemini prompt/response bodies (SDK exception messages are scrubbed before logging).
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
| Photo(s) | 1–5 photos of the yard / house wall; JPEG, PNG, HEIC, or WebP; ≤ 20 MB each before the browser re-encode; sample photos available in presets |
| Target sq. ft. | Area to remodel or add |
| Finish tier | Budget / Mid / Premium |
| Location | 5-digit U.S. ZIP code, validated against the ZIP list (§1) |
| Budget ceiling | Used to flag options that exceed it |

**Photo privacy (P0):** Photos are re-encoded in the browser before upload (resized to a long edge of ≤ 2048 px, HEIC converted to JPEG), which drops all EXIF metadata including GPS location, camera serial, and capture time; orientation is applied to the pixels first so nothing renders sideways. The server re-strips metadata on receipt as a backstop, so a photo that bypassed the browser step still never reaches Gemini, logs, or the PDF with location data. Uploaded site-plan PDFs are **rasterized on the server** (each page converted to an image, ≤ 5 pages, ≤ 20 MB file) and only the page images are kept and sent to Gemini; this removes document metadata and any location data in images embedded in the PDF.

**Off-topic photos:** Photo analysis (§3.4) checks that each photo shows a yard, house exterior, or building site. Photos that don't (people, documents, unrelated scenes) are rejected with "Please upload a photo of the yard or the wall you're building on," and no image is generated from them, so the app can't be used as a general image editor.

**Optional inputs (all types):** site plan or floor plan (image or PDF; passed to Gemini with the photos for dimension and placement context), lot size, existing structure sq. ft., setback/zoning notes, intended use (office, gym, guest room, etc.), must-haves (bathroom, kitchenette, HVAC).

**Must-haves map to required line items:** each must-have makes its line items required (non-droppable) in every option: bathroom → plumbing, plus a bathroom finish allowance; kitchenette → plumbing, kitchenette allowance, and a dedicated electrical circuit; HVAC → HVAC. The mapping lives in config.

**Additional optional inputs for Type C:** attachment wall, existing roof style (gable / hip / flat), existing foundation (slab / crawlspace), plumbing/HVAC tie-in needed, match existing exterior (yes/no).

**Optional street address:** A "Look up my address" step (skippable) appears right after location. See §3.2.1.

**Placement (optional):** The user may draw a box or drop a pin on the photo (or on the site plan, if uploaded) to mark where the build goes. The satellite view is a reference only and is not a placement surface in v1 (see §3.2.1). If they skip it, the model proposes a placement and shows it for confirmation.

#### 3.2.1 Address Lookup (Optional)
Entering a U.S. street address shows a satellite view and a panel of public property records found by Google Search. **In v1 the app pre-fills no property values.** The user reads the records and types lot size and zoning in themselves (see "Why no auto-fill in v1" below). From v1.1, parcel-API values are pre-filled, labeled "Auto-filled — please confirm", and editable, and the user confirms them before they feed cost or timeline calculations. If any lookup fails, the wizard falls back to manual entry without blocking.

| Data | v1 source | v1.1 source | Treatment |
|---|---|---|---|
| Geocode / ZIP consistency | Google Maps Platform Geocoding | same | Must resolve to an in-scope U.S. location (§1). If the address's ZIP differs from the ZIP the user typed, the user is asked "Your address looks like it's in ZIP 9xxxx. Use that ZIP?" and the ZIP changes only if they accept. Geocoding results are used only to check the location, offer the ZIP, and center the satellite view. They are never sent to Gemini |
| Overhead satellite view | Google Maps Platform (Static Maps satellite / aerial imagery) | same | **Shown in the wizard for orientation only**, with "Google Maps" attribution. Never sent to Gemini or any model for measurement, tracing, or estimation; never included in the PDF; not cached beyond the session |
| Lot size | Typed by the user, optionally reading the grounded property-records panel | Regrid parcel API, pre-filled, user confirms | Blank until the user enters it |
| Parcel outline | — | Regrid parcel API | Overlaid on the Google satellite view (no non-Google base map); labeled approximate |
| Zoning designation (e.g., R-1) | Typed by the user, optionally reading the grounded property-records panel | Regrid parcel API (zoning where the county publishes it), pre-filled, user confirms | Blank until the user enters it |
| Likely setbacks / height / lot-coverage limits | Gemini grounded search of the city/county zoning code | same, keyed by parcel zoning | **Advisory only** — shown in the on-screen Permit & Jurisdiction Checklist as "likely, verify locally," with sources (the PDF checklist is ungrounded, §3.6); never treated as a computed or authoritative value |
| Existing structure footprint | — (manual entry) | Parcel/building data | v1: user enters it; v1.1: pre-filled, user confirms |

**Grounded property-records panel (v1):** one Gemini call with Google Search grounding, given the street address, that looks for the parcel's lot size and zoning in public assessor or county records. The result is shown **unmodified, with its Google Search Suggestions, only to this user**. Under it sit empty, editable "Lot size (sq. ft.)" and "Zoning" fields with the helper text "Copy these from the records above if they look right." The app never parses, extracts, or stores values from the grounded result. Only what the user types is used, and it is treated like any other manual input.

**Why no auto-fill in v1:** the [Gemini API Additional Terms](https://ai.google.dev/gemini-api/terms) (effective 2026-03-23, read 2026-11-29), under "Grounding with Google Search › Use Restrictions", say the developer will not "cache, frame, syndicate, resell, analyze, train on, or otherwise learn from Grounded Results or Search Suggestions", will not "modify, or intersperse any other content with" them, and will display them "only … to the end user who submitted the prompt". The terms do allow end users "to copy and store individual Grounded Results that were displayed to them", which is why the user, not the app, carries the values over.

**Grounded results are not stored on the server:** a grounded response (property records or the on-screen checklist) is sent to the browser and held only in the page. The server keeps no copy after the response. The terms allow storage only for listed purposes, such as an end user's chat history or legal compliance, and a session buffer for reload-resume isn't clearly one of them. After a reload, the panel shows a "Load again" button that makes a new call, which counts against the usage limits (§5).

**Google Maps Platform terms (read directly 2026-11-29):** The rules that apply here:
- **§3.2.3(c), no creating content from Google Maps Content:** the terms say "Customer will not create content based on Google Maps Content," and their examples include tracing or digitizing features from satellite imagery and using Maps content to train or test AI models. v1 therefore uses the satellite image only as a visual reference and never sends it to Gemini.
- **§3.2.3(a)–(b), no scraping or caching** except as the service-specific terms allow. Geocoding §6.3.1 allows caching lat/lng for up to 30 consecutive days; v1 holds them for the session only. Static Maps images are fetched per view and not stored.
- **§3.2.3(e) and Geocoding §6.2, no use with a non-Google map:** geocoding results and Static Maps imagery are never shown on or next to a non-Google map. v1 has no other map; v1.1 parcel outlines are drawn on the Google satellite view.
- **Attribution:** the terms say "Customer will display all attribution that … Google provides through the Services," and must not modify, obscure, or delete it. The Static Maps image is shown uncropped with its embedded Google logo and copyright intact.
- **v1.1 parcel lookup:** to avoid deriving parcel data from Google content, the app sends the user's typed address (not Google's geocoded coordinates) to the parcel provider.
- **No geocoding output to Gemini:** the checklist's city/county comes from the bundled Census ZIP data (§1), not from the Geocoding API. That avoids the open question of whether geocoding results may be passed to another service.

Setbacks cannot be reliably computed from an address (they depend on local zoning text, overlays, corner-lot rules, ADU laws, and surveyed property lines), so the app presents them as advisory guidance only.

### 3.3 Option Generation
The system generates **3 options** per project, or 2 when a third doesn't fit (e.g., the larger size would exceed a user-entered lot size or the budget-ceiling flag would be certain at every tier). **Options differ in scope and size around the user's target sq. ft.:** about 0.8× (*Compact*), 1.0× (*Target*), and 1.25× (*Expanded*), with scope varying to match (e.g., Expanded may add a covered porch or extra glazing). All options start at the user's selected finish tier; tier changes are a tradeoff control (§3.6). Must-haves are included in every option. Each option produces the visual simulation (§3.4), cost estimate (§3.5), and timeline/cash flow (§3.6).

### 3.4 Visual Simulation (Spec-First, Image Second)
1. **Photo analysis:** Gemini analyzes uploaded photos (existing structures, materials, orientation, usable area), the optional site plan, the placement marker, and any lot size, structure size, and zoning the user entered. The satellite view is never sent to Gemini.
2. **Design spec (source of truth):** For each option, Gemini returns a **structured design spec** (JSON validated against a schema) covering footprint and placement, dimensions, materials, roof style, openings, finishes, and landscaping elements. The spec holds **dimensions and choices** (e.g., 12 × 16 ft footprint, gable roof at 6/12 pitch, 3 windows, 1 door), not quantities.
3. **Python derives quantities and validates the spec:** Deterministic Python computes every quantity from the spec (floor area, wall area, roof area from footprint and pitch, linear feet of trenching, etc.). The spec is rejected and regenerated once if it fails validation: footprint within ±10% of the option's size target, footprint ≤ a user-entered lot size, required elements (must-haves) present, and configured common-sense limits met (for B and C: at least one window, openings that fit the walls, minimum room dimensions, a consistent roof pitch; for B: an exterior door and a utility run; for C: a wall opening no wider than the attached wall; for every type: a size range). If it fails again, the option is dropped and the user sees why.
4. **Spec drives everything downstream:** The same spec feeds the cost model (§3.5) and the image-generation prompt, so the picture and the price describe the same design as generated.
5. **Generated image:** Gemini edits the uploaded photo to show the option. For Type C the prompt must preserve and match the existing house's exterior (siding, roofline, trim) when "match existing exterior" is set.
6. **Display:** Original photo, generated image (labeled "AI-generated concept"), and a human-readable rendering of the spec are shown together. If image generation fails, the spec and original photo are still shown.
7. **Images are not regenerated after tradeoffs:** Dropping items or switching tiers (§3.6) updates costs and schedule but not the image, which then carries a label: "Concept shows the original design; N items dropped, tier changed for M phases."

### 3.5 Cost Model (Level 2: Itemized Line Items)
All cost math is done in deterministic Python; the LLM supplies only the design spec (dimensions and choices), never quantities, prices, or totals.

**Formula for per-unit line items:**
`cost = quantity × unit_rate × finish_tier_factor × regional_multiplier`, computed at **low / likely / high** unit rates per line item (ranges are per-item, not a flat ±% on the total). Fixed and percent line items follow the basis table below. Subtotal = sum of all line items; **contingency %** is applied last, separately at low, likely, and high.

**Order of computation:** (1) construction subtotal = per-unit and fixed construction items; (2) percent items (design/drafting, permit & plan-check fees) = % of the construction subtotal, each with a configured minimum; (3) fixed fee items (impact/connection fees); (4) subtotal = (1) + (2) + (3); (5) contingency = contingency % × subtotal. Low, likely, and high totals each sum their own column, so the low–high range is wide (it assumes every item lands low or every item lands high); the UI says so.

**Line items by type**
| Scope | Line items |
|---|---|
| Common (all types) | Architect/designer, permit & plan-check fees, site prep/demo, contingency % |
| B and C only | Impact / utility-connection / school fees ("varies widely by city"); structural engineer, energy compliance calculations, land surveyor, soils report |
| A – Hardscape & landscaping | Structural engineer (only with a deck or pergola), grading/drainage, base & paving or decking, pergola/structures, irrigation, planting/turf, lighting |
| B – Detached studio | Foundation, framing/shell, roofing, windows/doors, electrical, plumbing (optional), HVAC, interior finishes, utility trenching |
| C – Attached addition | All of B, plus existing-wall opening, roof tie-in, siding match, possible electrical panel upgrade |

**Design professionals:** The architect/designer is a percent item with a minimum. The structural engineer, energy calculations, surveyor, and soils report are fixed fee items in the design phase: category Design & permits/fees, paid upfront, no tier factor, and scaled by the regional labor multiplier (an approximation until professional rates are researched). The architect/designer is paid as deposit + progress + final across the design phase, and inherits regional variation from the construction subtotal. The surveyor and soils report are droppable in B and C; the architect/designer and structural engineer are droppable only in A. All of these remain estimates to confirm with local quotes.

**Cost category breakdown:** Every line item is tagged with one cost category: **Labor**, **Materials**, **Design & permits/fees**, or **Contingency**. Scope items that mix labor and materials (e.g., framing/shell) are split into separate labor and materials line items using a configured labor share. Each option shows a per-category subtotal and its share of the total at low/likely/high, so users can see how much goes to labor vs. materials vs. design and permits. Category subtotals are deterministic and sum exactly to the option total.

**Lump-sum presentation:** Users see each line item as a single dollar amount at low / likely / high ("Framing — labor: $9,800–$14,200, likely $11,900"), never quantities or unit rates. Internally each line item has one of three cost bases:
| Basis | How it's computed | Examples | Tier factor | Regional multiplier |
|---|---|---|---|---|
| Per-unit (quantity-driven) | quantity from the design spec × unit rate | Decking, framing, roofing, siding match | Yes | Yes |
| Fixed | configured low/likely/high amount per project type | Utility trenching minimum, panel upgrade, impact/connection fees, structural engineer | No | Construction items and design professionals: yes; impact/connection fees: no |
| Percent of construction subtotal | % of the construction subtotal (excludes fees and contingency), with a configured minimum | Architect/designer; permit & plan-check fees (most U.S. jurisdictions charge by construction value) | No | No (it inherits regional variation from the subtotal) |

Contingency stays last, as a % of the subtotal (formula above). Every basis is displayed the same way, as a lump sum.

**Impact and connection fees:** For Types B and C, a fixed line item with a deliberately wide range (configured; e.g., $0 likely-low to five figures high) covers impact, school, and utility-connection fees, which vary enormously by city and can exceed the permit fee itself. It is not droppable, is tagged Design & permits/fees, and the Permit & Jurisdiction Checklist calls it out: "Ask your building department about impact and connection fees." When permit complexity is *None*, permit & plan-check and impact fees are $0.

**Contingency:** a per-type default of **10% (A), 10% (B), 15% (C)**, shown to the user as a line item with its percentage; not editable in v1.

**Rate tables:** Unit rates, labor shares, tier factors, contingency defaults, and regional multipliers live in editable, versioned YAML/JSON config (not code). Regional multiplier is looked up by **3-digit ZIP prefix**, with a national default fallback.

**Rate-table sourcing (one-time research, not live lookups):** Rates are **never** fetched or invented by an LLM at request time; that would make estimates non-deterministic and unauditable. Instead:
1. **Draft:** a Gemini or Claude research pass with web search compiles low/likely/high rates per line item and tier from public cost guides (e.g., homeowner cost guides from contractor marketplaces, published ADU cost studies, state and city ADU program reports), recording a source URL and access date for every number.
2. **Regional labor multipliers:** derived from U.S. Bureau of Labor Statistics OEWS construction-occupation median wages by metro area (public-domain federal data), mapped to 3-digit ZIP prefixes and normalized to the national median. Materials get a smaller regional factor (configured, default 1.0) because materials prices vary less by region than labor.
3. **Sanity check:** a script compares computed totals for three reference projects (a 300 sq. ft. paver patio, a 200 sq. ft. mid-tier studio, a 250 sq. ft. mid-tier addition) in five sample regions against published "typical cost" ranges and flags anything outside them. The regions span high- to low-cost labor markets: San Francisco Bay Area (ZIP3 941), New York City (100), Chicago (606), Houston (770), and Jackson, MS (392). Licensed datasets (e.g., RSMeans) are not used in v1.
4. **Review and version:** the repo owner reviews the draft before it is committed; the file carries a version and "last reviewed" date shown in the PDF footer. Refresh yearly.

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

**Choosing the level:** The Permit & Jurisdiction Checklist suggests a level with a one-line reason (e.g., "Detached structures over 120 sq. ft. usually need full plan review in this county"). The suggestion is pre-selected but nothing changes until the user accepts or picks a level, and costs and weeks change only from the user's selection. For **Type C, *Standard review* is an enforced minimum**: lower levels are disabled with a note that attached additions need full plan review.

**Level *None*:** the Permitting and Final inspection phases are removed and permit & plan-check and impact/connection fees are $0.

Construction phase durations come from configured per-type durations scaled by sq. ft. Each phase has low / likely / high weeks; durations are whole weeks.

**Phases are sequential in v1:** each phase starts when the previous one ends (no overlap). The project length is the sum of phase weeks, and the schedule shown uses the *likely* weeks, with the low–high total shown as a range. Every phase that remains in the schedule lasts at least 1 week; a phase whose configured duration rounds to 0 weeks but has cost is merged into the following phase's first week.

**Phase table with cash outflow:** Every cost line item is assigned to a phase. **Contingency is allocated across phases in proportion to each phase's pre-contingency cost** (computed separately at low/likely/high, in integer cents, with largest-remainder rounding), so phase costs sum exactly to the estimate total. Each phase row shows its contingency share.

| Column | Content |
|---|---|
| Phase | e.g., Design & drafting → Permitting → Site prep & demo → Foundation & shell → Systems → Finishes & landscaping → Final inspection & closeout (phases vary by type; e.g., Type A skips Systems) |
| Weeks | Low–high range |
| What you're paying for | Line items in that phase |
| Phase cost | Low / likely / high |
| Cumulative spend | Running total |
| Payment timing | Summary of its line items' payment timings (e.g., "Upfront fees + deposit/progress/final") |

**Week-by-week cash flow:** The app tells users how much cash to plan for in each week of the project, e.g., "Week 5 of 16: expect about $16,000 going out." The weekly figure is the total of everything paid that week (labor, materials, design and permit fees, and the allocated contingency).
- **Payment timing is set per line item** (in config); the phase only groups line items into weeks. Each line item's cost (including its share of the phase's contingency, pro rata) is spread over its phase's weeks by its timing:
  | Timing | Spread | Typical items |
  |---|---|---|
  | Upfront fee | 100% in the phase's first week | Permit & plan-check fees, impact/connection fees, structural engineer, energy calculations, surveyor, soils report |
  | Deposit + progress + final | 10% in the first week, 80% spread evenly over the phase's weeks, and 10% in its last week | Construction labor and materials, architect/designer |
  There is no separate retainage rule in v1: each phase's final 10% is its retainage. The split percentages live in config.
- **One-week phases:** deposit, progress, and final payments all land in that single week (100% of the phase cost).
- **Exact sums:** weekly amounts are computed in integer cents with largest-remainder rounding, so each phase's weeks sum exactly to its phase cost and all weeks sum exactly to the option total.
- **Display:** a weekly bar chart (likely $ per week) with a cumulative-spend line, plus a scrollable week list showing likely and low–high amounts per week and the phase each week belongs to. The chart shows likely amounts only, and the week list shows both, with the likely amount first and the low–high range in smaller text.
- **Peak week:** the week with the largest *likely* outflow is called out ("Biggest week: week 5, about $16,000; plan to have this available"). **Peak cash outflow** in §3.7 means this amount and its week number.
- Low and high weekly amounts use the same likely-weeks schedule with low and high costs; the schedule's weeks range is shown separately.

**Tradeoff controls:** Per line item, users can **drop** it (only items marked droppable in config, e.g., not foundation or required permit fees), and can **switch finish tier per phase**. Totals, category breakdown, contingency allocation, and the cash-flow curve are recalculated deterministically in Python. Weeks change only when every line item in a phase is dropped, which removes that phase from the schedule; otherwise durations depend only on project type, sq. ft., and permit level. Dropping one half of a split labor/materials item drops both halves (the user drops the scope item, e.g., "Pergola"). The tier switch is shown only for phases that contain tier-sensitive (per-unit) items. Deferring items to a later build phase is out of scope for v1 (§4): this app is for exploring options and planning, not sequencing execution.

**Permit & Jurisdiction Checklist (advisory, prominent):**
- Shown as a dedicated, prominent panel on every option, not a footnote, with a clear "Advisory — verify with your local building department" banner.
- **One checklist per run, not per option:** Gemini drafts it once for the project type, the *Target* option's size, the size range across the options (e.g., "160–250 sq. ft."), and the location. The same checklist appears on every option. The prompt asks it to point out any size threshold that falls inside that range (e.g., "Structures over 200 sq. ft. may need a full permit; your Expanded option is 250 sq. ft."). It is regenerated only when the project type, target size, or ZIP changes.
- **Location** is the city and county from the bundled ZIP data (§1), or the county alone when the ZIP has no Census place. It never comes from geocoding, so entering an address doesn't change it.
- **Contents:** likely permits; likely setbacks/height/lot-coverage limits (advisory, see §3.2.1); items to verify (setbacks, height and lot-coverage limits, ADU rules, HOA approval, utilities/easements); expected inspections; and **questions to ask your building department**.
- **No street address in checklist calls:** they receive only project type, sizes, and city/county or ZIP, never the street address, geocoding results, or photos.
- **Two versions, because of Google's grounding terms:**
  - **On screen (grounded):** uses Gemini Google Search grounding to cite sources where available; ungrounded items are labeled "general guidance." Grounded results are shown unmodified, with their Google Search Suggestions, only to the user who requested them, and the server doesn't store them (§3.2.1). The suggested permit level comes from the ungrounded call (below) so the app never pulls a value out of a grounded result. The grounded checklist may describe a level in its text, but the app doesn't parse it.
  - **In the PDF (ungrounded):** a separate Gemini call with Google Search turned off, given the same inputs and **never** the grounded text, links, or any value taken from them. It is labeled "General guidance — not checked against sources; may differ from the on-screen checklist" and has no source links. If this call fails or a limit is reached, the PDF shows the advisory banner and says to ask the local building department.
- Suggests a permit complexity level with a reason (see above), as a structured field of the ungrounded call's output. The suggestion never applies itself.
- **Never changes durations or costs**; those come only from the selected permit complexity level and rate tables.

### 3.7 Side-by-Side Comparison
Users compare options side by side on generated image, likely total (with low–high range), labor vs. materials vs. design/permit share, total weeks, budget-ceiling flag, and peak cash outflow (biggest week's likely outflow and its week number; see §3.6).

### 3.8 PDF Export
A **"Download / Print PDF"** action produces a phone-readable and printer-friendly report on **U.S. Letter** pages, laid out as:
1. **Input summary** (street address omitted unless the user turned on "Show address on PDF"; v1 has no auto-filled values, and from v1.1 they're marked as such).
2. **Comparison table, one column per option** (2–3 columns, which fit Letter portrait): a thumbnail of the generated image, then rows for likely total (low–high), labor / materials / design & permits / contingency share, total weeks, peak week and amount, and the budget-ceiling flag.
3. **Permit & Jurisdiction Checklist**, once for the run, ungrounded version (§3.6), with its advisory banner and "general guidance" label.
4. **One section per option**, each starting on a new page, in a single column:
   - Original photo, generated image, and design spec summary
   - Itemized low/likely/high lump-sum costs with the category breakdown
   - Phase table and week-by-week cash flow (weekly chart and week list)
   - Applied tradeoffs for that option
5. **Disclaimers** (below). The rate-table version and "last reviewed" date appear in the page footer only.

Disclaimers: estimates only; not engineering or permit approval; Type C structural notice.

## 4. Non-Goals (Out of Scope for v1)
- Properties outside the United States, non-USD currencies, metric units, and non-U.S. permitting regimes.
- Binding architectural engineering stamps, licensed structural calculations, or official municipal permit approval.
- Real-time lookup of official municipal codes or fee schedules (the permit checklist is advisory only).
- Authoritative or computed setbacks, property lines, or buildable-area determinations (address-derived setbacks are advisory only; a survey is required for accuracy).
- Parcel-data API integration (planned for v1.1).
- Auto-filling lot size, zoning, or any other value from Gemini grounded search results (Google's grounding terms forbid extracting them; the user types the values in, §3.2.1).
- Requiring a street address (it stays optional).
- User accounts, saved projects, share links, billing/payments, or native mobile app packaging.
- User-editable unit-rate overrides (planned for a later version).
- Deferring line items to a later "phase 2" build, phased financing, or execution sequencing (v1 is for exploring options and planning).
- Using Google Maps imagery as model input for measurement, tracing, or footprint/lot estimation; including Maps imagery in the PDF.
- Local LLM/image model hosting inside the browser or small cloud container.

## 5. Technical & Architectural Principles
- **Cloud-first development:** Built and run in GitHub Codespaces (`uv` + Python 3.12) and deployed to Google Cloud Run.
- **Web framework:** **FastAPI** serves the API and a small mobile-first web front end.
- **Implementation defaults (change freely if one doesn't work out):**
  - **Front end:** server-rendered Jinja2 templates with plain JavaScript, with no build step and no SPA framework. The wizard is one page per step, so it works on a phone and survives a reload within the session.
  - **Browser photo re-encode:** canvas resize and re-encode to JPEG. HEIC is decoded with a bundled WebAssembly decoder (e.g., `heic2any`). If the browser can't decode a file, it is uploaded as-is and the server converts it (`pillow-heif`) and strips metadata (the §3.2 backstop).
  - **Server image and PDF handling:** Pillow for metadata stripping and re-encoding, and PyMuPDF to rasterize site-plan pages.
  - **Charts:** server-rendered SVG from Python, so the screen and the PDF use the same chart and no charting JavaScript is needed.
  - **PDF:** HTML → PDF with WeasyPrint (U.S. Letter CSS page size), reusing the screen templates with print styles. It's generated in memory and streamed, never written to disk.
  - **Session:** a random session ID in an HttpOnly, SameSite=Lax, Secure cookie, mapped to an in-process dict with a 60-minute idle TTL (§5 "Session storage on Cloud Run"). The access-code cookie is separate and signed.
  - **Config:** rate tables, phases, durations, and must-have mappings in versioned YAML under `config/`, loaded and validated with Pydantic at startup. Model IDs and limits come from environment variables with config defaults.
- **Current Gemini API & SDK:** Use the `google-genai` SDK with current Gemini models for multimodal photo analysis, structured design-spec generation (schema-validated JSON), image editing, and grounded permit checklists.
- **No avoidable Google-side storage:** send photos and page images inline, not through the Files API; do not use explicit context caching; use `generateContent`, or if the Interactions API is ever used, set `store=false`. This does not remove the retention described in §2.
- **Pinned Gemini models (from the Gemini API models page, 2026-11-29; set in config/env, not hard-coded):**
  | Task | Model ID | Why |
  |---|---|---|
  | Photo analysis, design-spec JSON, permit checklist with Google Search grounding | `gemini-3.8-flash` | Labeled stable; strong multimodal and structured output at Flash cost |
  | Image editing of the user's photo | `gemini-3.1-flash-image` (Nano Banana 2) | Labeled stable; supports editing from an input photo |
  | Higher-quality image fallback (config switch) | `gemini-3-pro-image` (Nano Banana Pro) | Labeled stable; use if Type C exterior matching is poor with Flash |
  Only stable models are pinned. Newer models (`gemini-4-hydrogen`, `gemini-nano-banana-2.1`) are not labeled stable yet and can be evaluated by changing config. Do not use `gemini-2.5-flash` or `gemini-2.5-pro`: from 2026-12-01 requests to them are automatically rerouted to other models.
- **Deterministic math separation:** Cost totals, ranges, contingencies, phase cash flow, tradeoff recalculation, and timeline rollups are calculated in deterministic Python functions — never left to unverified LLM mental arithmetic.
- **Google Maps Platform:** Geocoding for address validation and ZIP/jurisdiction lookup, and satellite/aerial imagery shown to the user as a reference only; use complies with the Maps terms (no derived content from imagery, attribution shown); API keys held in Secret Manager / environment, never in source.
- **Usage limits (casual-use scale):**
  | Service | Per session | Project quota cap | Rationale |
  |---|---|---|---|
  | Geocoding API | ≤ 3 lookups (address edits) | 300/day | ~9,000/month max, inside the 10,000/month free usage for Essentials SKUs |
  | Maps Static API (satellite) | ≤ 3 image loads | 300/day | Same |
  | Gemini text (analysis, spec, on-screen and PDF checklists, property records) | ≤ 5 full runs (regenerations) | App-wide limit: 200 calls/day | A run makes about 6–10 calls: 1 analysis, 3 specs (plus up to 3 regenerations), 2 checklists (grounded and ungrounded), and 1 property-records lookup when an address is given. That's roughly 20–30 runs a day app-wide |
  | Gemini image | ≤ 3 images per option per run, ≤ 15 per session | App-wide limit: 100 images/day | Image calls are the most expensive part |
  - Maps quotas are set in the Google Cloud console. Gemini limits are enforced by an **app-wide daily counter** (resets at midnight Pacific) that refuses calls at the limit, because a billing budget only sends alerts and doesn't stop spending. Overruns fail closed: the wizard falls back to manual entry, and image generation degrades to spec + original photo (§3.4).
  - A Cloud Billing budget of **$25/month** with alerts at 50%, 90%, and 100%. Raise it if usage grows.
  - Per-session limits are a UX guard, counted in session memory; a new tab gets new limits, so the app-wide daily limits and the access code (§2) are the real protection. When a limit is hit the user sees a friendly "limit reached" message.
  - **Session storage on Cloud Run:** v1 runs with `max-instances=1` and session affinity, holding sessions and daily counters in process memory with the 60-minute idle expiry (§2). If the instance restarts, in-flight sessions are lost and the user sees "Your session expired; please start again." Scaling beyond one instance would need a shared in-memory store with a time-to-live (e.g., Memorystore), still with no persistence.
- **Config-driven rates:** Unit rates, labor shares, tier factors, regional multipliers, permit-level week ranges, and phase definitions live in versioned config files.

## 6. Acceptance Criteria (v1)
1. A user can complete intake on a phone for each of Types A, B, and C, or load a sample preset, **without** entering a street address.
2. Each run yields 3 options (2 when one doesn't fit, with the reason shown), each with a schema-valid design spec; the generated image (when produced) is derived from that spec.
3. For every option, the estimate total equals the sum of line items plus contingency, computed in Python, at low/likely/high.
4. Phase costs in the timeline table sum exactly to the estimate total; weekly outflows sum exactly to each phase's cost and to the total; cumulative spend matches the cash-flow chart; the peak week shown is the week with the largest likely outflow.
5. Changing permit complexity changes weeks; changing the permit checklist text never changes weeks or costs.
6. Dropping a line item or switching a phase's tier updates totals, category breakdown, contingency allocation, and cash flow consistently (weeks change only when a whole phase is dropped); phase costs still sum exactly to the total.
7. The Permit & Jurisdiction Checklist appears on every option with the advisory banner; Type C outputs include the structural notice.
8. The PDF downloads and is readable on a phone, includes all §3.8 sections, and is not stored server-side.
9. The app keeps no uploaded photos or user inputs after the session, and none appear in the repository.
10. Entering a non-U.S. or invalid ZIP code is rejected with a "U.S. properties only" message; all outputs show USD and sq. ft.
11. When a U.S. street address is entered, the wizard shows the satellite view (with Google Maps attribution) and the grounded property-records panel with its Search Suggestions. The lot size and zoning fields stay blank until the user types into them, and no value is taken from the grounded result.
12. Setbacks derived from an address appear only in the advisory Permit & Jurisdiction Checklist, never as computed constraints.
13. If geocoding or any lookup fails, the user can continue with manual entry.
14. The street address never appears in logs, persisted storage, or the repository, and is omitted from the PDF unless "Show address on PDF" is on (default off).
15. Every line item carries exactly one cost category; per-category subtotals (labor, materials, design & permits/fees, contingency) sum exactly to the option total at low/likely/high and are shown on screen and in the PDF.
16. A user can optionally attach a site or floor plan (image or PDF); intake works the same without one.
17. Each phase's contingency share equals the total contingency × (phase pre-contingency cost ÷ subtotal), within one cent, at low/likely/high.
18. The satellite image is never sent to Gemini and never appears in the PDF.
19. An uploaded photo with GPS EXIF data has no EXIF metadata by the time it reaches Gemini, the generated output, or the PDF, including when the browser re-encode step is bypassed.
20. Line items are displayed only as lump-sum amounts; no unit rates or quantities appear on screen or in the PDF.
21. When a per-session or project usage limit is hit, the app degrades gracefully (manual entry, or spec + original photo) instead of erroring.
22. Territory ZIPs (e.g., 00901), military ZIPs (e.g., 09001), and PO-box-only ZIPs are rejected; a valid 50-states/D.C. residential ZIP is accepted.
23. When the address's ZIP differs from the typed ZIP, the user is offered the address's ZIP, and it is used only if they accept.
24. Every quantity used in costing is computed in Python from the spec; a spec failing validation (footprint outside ±10% of target or over a user-entered lot size) is regenerated once, then the option is dropped with an explanation.
25. After any tradeoff, the image carries the "Concept shows the original design" label; no new image call is made.
26. Each line item's weekly amounts follow its own payment timing; with permit level *None*, permit and impact/connection fees are $0 and the Permitting and Final inspection phases are absent.
27. Type C cannot be set below *Standard review*; a suggested permit level changes nothing until the user selects it.
28. Must-have line items are present in every option and cannot be dropped.
29. A site-plan PDF reaches Gemini only as page images; no PDF metadata or embedded-image EXIF survives.
30. Without a valid access code, no Gemini or Maps call can be made; at the app-wide daily Gemini limit, calls are refused until reset.
31. No address, photo bytes, or prompt/response bodies appear in logs or error reports, including on Gemini SDK errors.
32. The photo and address consent lines state that Google may keep what is sent for a limited time; no screen or PDF claims otherwise.
33. No checklist call receives the street address or photos.
34. The on-screen grounded checklist is shown with its Google Search Suggestions; the PDF checklist is generated without grounding and contains no grounded text, source links, or values taken from them.
35. Gemini requests use no Files API, explicit context caching, or stored interaction state.
36. No grounded result (property records or on-screen checklist) is kept on the server after its response is sent; after a reload, showing it again makes a new call.
37. Each run makes one grounded and one ungrounded checklist call, whatever the number of options; the same checklist is shown on every option and appears once in the PDF.
38. The checklist's city/county comes from the bundled ZIP data; no geocoding result is ever sent to Gemini.
39. The bundled ZIP list is generated by a checked-in script from Census ZCTA files and covers only the 50 states and D.C.
40. Types B and C show the design professionals as separate line items; Type A shows a structural engineer only with a deck or pergola.
41. A spec for a room with no window, or one that fails any other common-sense limit in §3.4, is rejected.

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
| 2026-11-28 | ~~Address-derived values are pre-filled for user confirmation~~ (v1 pre-fill removed 2026-11-29; see below); setbacks are advisory only | Setbacks depend on local code text and surveyed lines and can't be reliably computed from an address |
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
| 2026-11-29 | Satellite view is wizard-only reference: not sent to Gemini, not in the PDF; footprint auto-fill moves to v1.1 parcel data; ~~lot size from grounded search only~~ (superseded below: the user types it) | Google Maps terms prohibit creating content from imagery (tracing/digitizing); avoids the PDF-inclusion question entirely |
| 2026-11-29 | "Show address on PDF" toggle controls the street address only | Satellite imagery is never in the PDF, so no separate toggle is needed |
| 2026-11-29 | Rate tables come from a one-time LLM-assisted research pass over public cost guides, with a cited source per number, a sanity-check script, human review, and yearly refresh; never live LLM pricing | Deterministic, auditable estimates without a licensed dataset |
| 2026-11-29 | Regional labor multipliers from BLS OEWS construction wages by metro, mapped to ZIP3 | Free, public-domain, nationally consistent |
| 2026-11-29 | Pinned stable Gemini models in config: `gemini-3.8-flash` (text/spec/checklist), `gemini-3.1-flash-image` (image edit), `gemini-3-pro-image` (fallback) | Stable labels; easy to swap; avoids deprecated 2.5 models |
| 2026-11-29 | Google Maps terms §3.2.3 and the Geocoding service terms read directly; attribution shown uncropped; no non-Google map; v1.1 parcel lookup uses the typed address, not Google coordinates | Closes the "verify before launch" item |
| 2026-11-29 | PDF: comparison table with one column per option, then one section per option; U.S. Letter | Quick comparison first, details after |
| 2026-11-29 | Line items shown as lump sums; internally per-unit, fixed, or percent of subtotal | Simple to read while price still tracks the design spec |
| 2026-11-29 | Week-by-week cash flow from payment-timing spreads; phases sequential; peak cash outflow = biggest likely week | Users plan cash by week ("week 5 of 16: about $16k") |
| 2026-11-29 | Strip EXIF/GPS from photos in the browser and again on the server (P0) | Phone photos embed home location; cheap to remove |
| 2026-11-29 | v1.1 parcel provider: Regrid API. Not Imagery Atlas (its terms forbid automated access and reuse without written permission) and not USGS (it has no national parcel dataset or API) | National coverage via one API with published terms |
| 2026-11-29 | Usage caps: Maps 300/day per API (inside the free usage), per-session limits on Gemini calls, $25/month billing budget with alerts | Casual-use app; overruns fail closed |
| 2026-11-29 | Location is ZIP only (state/region picker removed), validated against a ZIP list; territory, military, and non-residential ZIPs rejected; address ZIP wins on mismatch | Regional multipliers need a ZIP; 50 states + D.C. scope |
| 2026-11-29 | 3 options (2 if one doesn't fit) at ~0.8×, 1.0×, 1.25× target sq. ft., all at the user's tier | Options differ by scope and size; tier is a tradeoff control |
| 2026-11-29 | Spec gives dimensions and choices; Python derives and validates quantities | Costs never depend on LLM arithmetic |
| 2026-11-29 | No image regeneration after tradeoffs; image labeled instead | Saves cost and time; stays honest about the mismatch |
| 2026-11-29 | Payment timing per line item; no separate retainage rule; weeks change only when a whole phase is dropped | Removes overlapping rules; phases can mix fee and construction payments |
| 2026-11-29 | Permit & plan-check fees and design fees are % of construction subtotal with minimums; impact/connection fees a wide-range fixed item for B/C | Matches how U.S. jurisdictions charge; impact fees can be large |
| 2026-11-29 | Contingency 10% / 10% / 15% for A / B / C, not editable in v1 | Attached additions carry more unknowns |
| 2026-11-29 | Permit level suggested by the checklist, applied only by the user; Type C minimum *Standard review* enforced; *None* removes permit phases and fees | Users rarely know the level; costs stay deterministic |
| 2026-11-29 | Session = one tab, 60-minute idle expiry, memory only; Cloud Run `max-instances=1` with session affinity | Session-only promise must hold on a stateless platform |
| 2026-11-29 | App-wide daily Gemini limits (200 text, 100 image) enforced in code; shared access code | Billing budgets don't stop spending; the app is for friends |
| 2026-11-29 | Paid Gemini API tier only; consent covers photos as well as the address | Unpaid tier may use data to improve Google products |
| 2026-11-29 | Upload limits (1–5 photos, ≤ 20 MB, ≤ 5 PDF pages); PDFs rasterized; off-topic photos rejected | Removes hidden metadata; prevents use as a general image editor |
| 2026-11-29 | Privacy wording separates app retention (session-only) from Google retention (limited-time abuse logs; 30 days for Search grounding) | The earlier "not kept after the session" wording was not true of Google |
| 2026-11-29 | Grounded checklist on screen only; the PDF gets a separately generated ungrounded checklist; checklist calls never receive the street address | Grounding terms restrict storing results and require Search Suggestions; keeps the address out of the checklist |
| 2026-11-29 | No Files API, explicit context caching, or stored interaction state | Avoids Google-side storage the app can control |
| 2026-11-29 | FastAPI is the web framework | The session, cookie, and browser re-encode requirements fit it better than Streamlit |
| 2026-11-29 | Deferral stays out of scope (reconfirmed) | Tradeoffs remain drop and per-phase tier |
| 2026-11-29 | No v1 auto-fill of lot size or zoning; the user reads a grounded property-records panel and types the values in. Parcel-API auto-fill stays in v1.1 | Gemini grounding terms forbid analyzing, modifying, or "learning from" grounded results; they allow end users to copy results shown to them |
| 2026-11-29 | Grounded results are never stored server-side; a reload makes a new call | The terms' storage allowances don't clearly cover a session buffer |
| 2026-11-29 | The checklist's city/county comes from bundled Census ZIP data, never from geocoding; ZIP mismatch is offered to the user, not applied | Sidesteps whether Maps terms allow passing geocoding results to Gemini or using them in calculations |
| 2026-11-29 | ZIP list built from Census 2020 ZCTA files (50 states + D.C.) plus a config deny-list | Public domain; excludes military and most PO-box ZIPs; carries county and place |
| 2026-11-29 | One Permit & Jurisdiction Checklist per run (Target size, with the options' size range), shown on every option and once in the PDF | Permit guidance rarely changes across 0.8×–1.25× size; cuts checklist calls from 6 to 2 per run |
| 2026-11-29 | Suggested permit level comes from the ungrounded checklist call | The app never extracts a value from a grounded result |
| 2026-11-29 | Repo owner reviews the rate tables; sanity-check regions ZIP3 941, 100, 606, 770, 392 | Closes the open question; spans high- to low-cost labor markets |
| 2026-11-29 | Weekly chart shows likely amounts; week list shows likely and low–high | Closes the UX open question; already specified in §3.6 |
| 2026-11-29 | Implementation defaults: Jinja2 + plain JS, server-side SVG charts, WeasyPrint PDF, Pydantic-validated YAML config | Smallest stack that meets the mobile, PDF, and determinism requirements |
| 2026-11-29 | Design professionals are separate line items; common-sense spec limits live in config | Users need to see what hiring each professional costs; model-generated specs can be implausible |

## 8. Open Questions (none block v1 implementation)
- Regrid pricing and attribution requirements, to confirm when v1.1 starts.
- Before launch: re-read the Gemini API Additional Terms and the Google Maps Platform terms (§2, §3.2.1). Terms quoted here were read 2026-11-29.
