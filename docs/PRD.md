# Product Requirements Document (PRD): Backyard Studio (`backyard-studio`)

## 1. Overview & Goal
`backyard-studio` is a web application for homeowners and friends exploring backyard remodels and room additions. Users upload photos of their current yard/structure (and optional floor/site plans) and enter property and project parameters in the UI to compare remodeling options across:
1. **Visual simulation** (how the yard or room addition could look),
2. **Cost estimation** (transparent cost breakdown and ranges), and
3. **Timeline & permitting path** (estimated build duration, phases, and general permit/check considerations).

## 2. Multi-User & Privacy Design (No Hardcoded Personal Data)
- **Zero hardcoded homeowner data:** Property attributes (lot sq. ft., existing structure sq. ft., remodel/addition sq. ft., jurisdiction/zoning notes, budget tier) are entered dynamically by each user in the UI or loaded from generic, anonymized sample presets.
- **Friend-ready usability:** Any friend opening the app can test their own scenario or click a generic sample preset without seeing personal addresses or private details.
- **Session-scoped handling:** Uploaded photos and inputs are processed per session without committing user uploads into source control.

## 3. Core User Workflows (P0)
1. **Project & Property Intake:** User uploads one or more backyard/home photos (or sample photos) and enters project parameters (goal type: backyard remodel vs. room/studio addition; target added/remodeled sq. ft.; jurisdiction/zoning context; style/finish level).
2. **Option Generation & Simulation:** System generates 2–3 distinct remodeling/addition options (e.g., *Budget Refresh*, *Balanced Functional*, *Expanded / Architectural*) and produces for each option:
   - **Visual look:** Simulated visual concept/render or structured visual layout description paired with the source photo.
   - **Cost estimate:** Itemized cost range (materials, labor, design/permits, contingency) computed deterministically from user inputs and configurable unit-rate tables.
   - **Timeline estimate:** Phase-by-phase duration (planning/permitting, site prep/demo, construction, final inspection) and critical-path sequence.
3. **Side-by-Side Comparison:** User compares options side by side on visual look, total estimated cost, and total estimated weeks/months.

## 4. Non-Goals (Out of Scope for v1)
- Binding architectural engineering stamps, licensed structural calculations, or official municipal permit approval.
- Multi-user accounts, billing/payments, or native mobile app packaging.
- Local LLM/image model hosting inside the browser or small cloud container.

## 5. Technical & Architectural Principles
- **Cloud-first development:** Built and run in GitHub Codespaces (`uv` + Python 3.12) and deployed to Google Cloud Run.
- **Current Gemini API & SDK:** Use the `google-genai` SDK with current Gemini models for multimodal analysis, structured planning, and visual simulations.
- **Deterministic math separation:** Cost totals, ranges, contingencies, and timeline rollups are calculated in deterministic Python functions—never left to unverified LLM mental arithmetic.

## 6. Open Questions for PRD Refinement
- Which remodel/addition archetypes matter most first (e.g., patio/deck/pergola/landscaping, detached studio/ADU-style space, or attached room/bath addition)?
- How detailed should the cost model be in v1 (regional/city multipliers, material tiers, labor vs. permit share)?
- Do you want visual simulation to generate actual edited images from the uploaded photo, structured visual design specs, or both?