# PICA — Anomaly Detection & Remediation Console

## Business Document: Product, Process, Current State and Recommendations

| | |
|---|---|
| **Product** | PICA — Industrial Asset Anomaly Monitoring & Remediation (front-end application) |
| **Repository** | `front-end` (package name `anomaly-detection`, version 0.1.0) |
| **Document type** | Business document — product description, business rules, current-state assessment, risks and roadmap |
| **Basis** | Full review of the source code (44 tracked files), the git history (38 commits, 3 Jun 2026 – 28 Nov 2026) and a hands-on walkthrough of the running application in mock-data mode |
| **Date** | 3 December 2026 |
| **Status** | Draft for stakeholder review |
| **Intended readers** | Product owners, operations and maintenance leadership, safety and compliance, programme management, engineering leads |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Business Context and Problem Statement](#2-business-context-and-problem-statement)
3. [Product Overview](#3-product-overview)
4. [Users, Roles and Stakeholders](#4-users-roles-and-stakeholders)
5. [End-to-End Business Process](#5-end-to-end-business-process)
6. [Feature Walkthrough](#6-feature-walkthrough)
7. [Business Rules](#7-business-rules)
8. [Business Data Dictionary](#8-business-data-dictionary)
9. [Integrations and Operating Modes](#9-integrations-and-operating-modes)
10. [Solution Architecture (Business View)](#10-solution-architecture-business-view)
11. [Current-State Assessment](#11-current-state-assessment)
12. [Findings: Defects and Gaps](#12-findings-defects-and-gaps)
13. [Risk Register](#13-risk-register)
14. [Recommendations and Roadmap](#14-recommendations-and-roadmap)
15. [Success Measures (KPIs)](#15-success-measures-kpis)
16. [Assumptions, Dependencies and Open Questions](#16-assumptions-dependencies-and-open-questions)
17. [Appendix A — Glossary](#appendix-a--glossary)
18. [Appendix B — Interface Contracts](#appendix-b--interface-contracts)
19. [Appendix C — Configuration Reference](#appendix-c--configuration-reference)
20. [Appendix D — Codebase Inventory](#appendix-d--codebase-inventory)
21. [Appendix E — Development History](#appendix-e--development-history)
22. [Appendix F — Sample Scenarios from the Reference Data](#appendix-f--sample-scenarios-from-the-reference-data)

---

## 1. Executive Summary

### 1.1 What PICA is

PICA is a web console that lets operations staff **see sensor anomalies on industrial assets, read an AI-generated recommendation for each one, and record a human Accept or Reject decision**. The reference data in the codebase is rail rolling stock: wheel-impact load (WILD), force, vibration and pressure sensors on train vehicles and wheelsets, with responses tied to standard operating procedures (SOPs) such as speed restrictions and routing a train to a maintenance depot.

The application is the **human-in-the-loop layer** of a larger system. Detection, statistical analysis and AI reasoning all happen in a backend service (expected at `http://127.0.0.1:8000`). PICA displays that output and captures the human decision.

### 1.2 What it does today

| Capability | Status |
|---|---|
| List historical anomalies with priority, reason, AI verdict and final verdict | Working |
| Receive new anomalies in real time and add them to the top of the list | Working (verified with simulated feed) |
| Receive AI reasoning in real time and attach it to live anomalies | Working (verified with simulated feed) |
| Show statistical evidence (z-score, delta, 24h rolling average, rate of change, confidence) on hover | Working |
| Show AI recommendation: actions, justification, step-by-step instructions, SOP references, escalation flag, estimated resolution time | Working |
| Record Accept / Reject decision to the backend | Working, **with defects** (see §12) |
| Show already-decided anomalies as read-only | Working |
| Trigger backend file processing from the header | Working, no user feedback |
| Run fully on built-in sample data without a backend (demo mode) | Working, and **on by default** |

### 1.3 Headline findings

The product idea is sound and the core screens work. Before PICA is used for real safety-relevant decisions, though, several gaps must close. The most important were **confirmed by running the application**, not only by reading code:

1. **Reviewer comments are discarded.** The decision screen asks for a comment, but only the session ID and verdict are sent to the backend. No record of the reviewer's reasoning is kept.
2. **Decisions on live anomalies can be submitted with an empty session ID.** In the walkthrough, accepting a live critical anomaly sent `{ sessionId: "", verdict: "accepted" }`. The backend cannot tie that decision to an event.
3. **Live anomalies disappear after a decision or a page reload.** Only historical anomalies are reloaded, so a live event and its decision leave no visible trace on the dashboard.
4. **There is no user identity or audit trail.** The application has no login, and decisions carry no user name or timestamp, which matters for any safety-critical approval.
5. **Demo mode is the default.** If the configuration is missing, the application silently shows built-in sample anomalies. Nothing on screen tells an operator the data is not real.
6. **Operators cannot tell when the live feed is down.** Real-time connections reconnect in the background, but nothing on screen shows whether the feed is connected.

### 1.4 Recommendation in one paragraph

Treat the current build as a **working pilot / proof of concept**. Before any operational use, complete a short **"decision integrity" release**: send comments, guarantee a valid session ID, add user identity and an audit trail, show connection and data-source status, and make demo mode opt-in. Then invest in **operational scale** (filtering, sorting, persistence of live events, notifications) and **assurance** (automated tests, security review, accessibility). §14 sets out a phased roadmap.

---

## 2. Business Context and Problem Statement

### 2.1 Operating context

Asset-intensive operations such as rail fleets, plant and utilities run large numbers of sensors that produce continuous measurements. Most readings are normal. A small number are anomalous, and some of those are safety-critical. In the reference data:

- A **WILD (Wheel Impact Load Detector)** reading of **450.3 kN** against a **350 kN condemning threshold** triggers a P1 Critical anomaly. The recommended response is to impose a **30 km/h speed restriction** and **route the train to the nearest maintenance depot** (SOP-WILD-001).
- A **vibration** trend on another vehicle is statistically elevated (z-score 2.71) but judged by the AI to be within tolerance. The recommendation is to **continue monitoring for 24 hours** and escalate if the z-score exceeds 3.0 (SOP-VIB-014).
- A **pressure** threshold breach has already been reviewed and **accepted with "schedule inspection"**.

### 2.2 The problem PICA addresses

| Problem | Business consequence | How PICA responds |
|---|---|---|
| High volume of raw sensor alerts | Alert fatigue; critical events missed among noise | Backend pre-classifies severity (P1–P4); console shows prioritised list with colour coding |
| Statistical evidence is hard to interpret quickly | Slow, inconsistent triage | Evidence summarised in a single hover card (delta %, z-score, 24h average, rate of change, confidence) |
| Responders must locate the right SOP and steps | Delay; procedural non-compliance | AI recommendation lists the SOP references and step-by-step instructions alongside the event |
| Automated decisions on safety-critical assets are not acceptable without oversight | Regulatory and safety exposure | Human must explicitly **Accept** or **Reject** the AI recommendation |
| Decisions are scattered across email, phone and spreadsheets | Weak traceability | Verdict is submitted to the backend and shown as "Final Verdict" |

### 2.3 Value hypothesis

PICA's value depends on three measurable outcomes:

1. **Faster time-to-decision** on critical anomalies, because evidence and recommended actions are presented together.
2. **Higher procedural compliance**, because each recommendation cites the governing SOP.
3. **Better traceability**, with every AI recommendation tied to a recorded human decision. This outcome is **not yet fully delivered** (see §12).

§15 proposes KPIs to test these hypotheses.

---

## 3. Product Overview

### 3.1 Product scope

PICA is a **single-page web application with two screens**:

| Screen | URL | Purpose |
|---|---|---|
| **Anomaly Dashboard** | `/` | Prioritised list of all known anomalies, historical and live, with the entry point to review each one |
| **Anomaly Solution (Review) workspace** | `/anomaly/{id}/solution` | Anomaly details, AI reasoning and the Accept / Reject decision form, or a read-only view of a past verdict |

A shared header on both screens shows the product name (PICA), the context ("Industrial Monitoring"), a **Process file** action and either a status indicator (dashboard) or a **Back to anomalies** button (review screen).

### 3.2 In scope vs. out of scope (for this codebase)

| In scope (this front-end) | Out of scope (provided by backend / other systems) |
|---|---|
| Displaying anomalies, statistics and AI reasoning | Sensor data ingestion |
| Real-time updates via WebSocket | Statistical anomaly detection (z-scores, thresholds, rolling averages) |
| Human accept / reject decision capture | AI / LLM reasoning, SOP retrieval and action selection |
| Read-only display of past verdicts | Persistence of anomalies and verdicts |
| Triggering file processing | The file processing pipeline itself |
| Demo mode with sample data | Work-order creation, field dispatch, notifications (no integration exists today) |
| | User authentication and authorisation (not implemented anywhere in this codebase) |

### 3.3 Key concepts

- **Anomaly**: an event where a sensor reading on an asset deviates from expected behaviour.
- **Historical anomaly**: loaded from the backend's anomaly history when the dashboard opens. It may already carry a final verdict.
- **Live anomaly**: pushed to the console in real time while it is open. It always starts without a verdict and usually without AI reasoning.
- **AI reasoning event**: the AI's recommendation for an anomaly: selected actions, justification, steps, SOP references, escalation flag and estimated resolution time.
- **AI Verdict**: whether the detection model flagged the reading as a true anomaly (`anomaly_detected` true/false).
- **Final Verdict**: the recorded human decision. Once present, the anomaly is read-only.

---

## 4. Users, Roles and Stakeholders

### 4.1 Personas (inferred from product design)

The application has no user roles or login. These personas are inferred from the screens and the reference data, and should be validated with the business.

| Persona | Goals | How PICA serves them | Gaps today |
|---|---|---|---|
| **Control-room / operations analyst** | Spot critical events fast; decide on the right response | Prioritised list, colour-coded severity, real-time arrivals with row highlight, AI recommendation with SOP | No filtering, sorting or search; no audible/visual alert for new P1; no connection status |
| **Maintenance planner** | Schedule inspections and depot visits | Recommended actions and estimated resolution time | No integration to work-order or scheduling systems; recommended solution catalogue is computed but not shown |
| **Field engineer / field team lead** | Know what to do on site | Step-by-step instructions and SOP references | Not designed for mobile/tablet (table needs ≥1050 px width) |
| **Safety / compliance officer** | Evidence that safety-critical decisions were made by an accountable person under the right SOP | Final verdict visible; SOP references shown | No user identity, timestamp or comment captured; no export; no audit log |
| **Data / AI team** | Measure AI recommendation quality | Accept / Reject verdicts are sent to backend | Rejections carry no reason (comment is dropped), which limits learning from overrides |
| **Programme / product owner** | Demonstrate value; plan roadmap | Demo mode allows stakeholder demonstrations without a backend | Demo mode is on by default and not labelled, which carries risk in production |

### 4.2 Stakeholder map

| Stakeholder | Interest | Influence | Engagement need |
|---|---|---|---|
| Operations leadership | Safety, availability, response time | High | Sign-off on decision workflow and escalation rules |
| Safety & compliance | Auditability, SOP adherence | High | Requirements for audit trail and identity (§14 Phase 1) |
| Maintenance | Workload, depot capacity | Medium | Integration requirements for work orders |
| IT security | Access control, data protection | High | Authentication, network exposure, logging policy |
| AI / data science | Model performance, feedback loop | Medium | Structured rejection reasons |
| End users (analysts) | Usability, speed | Medium | Usability testing, filtering, notifications |

---

## 5. End-to-End Business Process

### 5.1 Process overview

```
 ┌───────────────┐    ┌────────────────────┐    ┌──────────────────────┐
 │ Sensor data   │───▶│ Backend detection  │───▶│ Anomaly event        │
 │ (WILD, force, │    │ (thresholds,       │    │ (severity, type,     │
 │ vibration...) │    │ z-score, trend)    │    │ statistics)          │
 └───────────────┘    └────────────────────┘    └──────────┬───────────┘
                                                           │
                   ┌───────────────────────────────────────┤
                   ▼                                       ▼
        ┌────────────────────┐                ┌──────────────────────────┐
        │ Anomaly history    │                │ Live anomaly WebSocket   │
        │ (REST: on load)    │                │ (/ws/anomaly)            │
        └─────────┬──────────┘                └────────────┬─────────────┘
                  │                                        │
                  ▼                                        ▼
        ┌──────────────────────────────────────────────────────────────┐
        │                 PICA DASHBOARD (prioritised list)            │
        └─────────────────────────────┬────────────────────────────────┘
                                      │
         AI reasoning WebSocket ──────┤  (/reasoning/events, matched by asset)
                                      ▼
        ┌──────────────────────────────────────────────────────────────┐
        │  REVIEW WORKSPACE: details + AI recommendation + SOP          │
        └─────────────────────────────┬────────────────────────────────┘
                                      │  Human decision
                          ┌───────────┴───────────┐
                          ▼                       ▼
                     [ ACCEPT ]              [ REJECT ]
                          │                       │
                          └───────────┬───────────┘
                                      ▼
                 POST /anomaly/event/update { sessionId, verdict }
                                      │
                                      ▼
                 Final Verdict stored by backend → shown read-only
```

### 5.2 Step-by-step process

| # | Step | Actor | System behaviour | Output |
|---|---|---|---|---|
| 1 | Operator opens PICA | Analyst | Loads anomaly history from backend | Prioritised list of historical anomalies |
| 2 | New anomaly detected | Backend | Pushes event over the live anomaly channel; PICA adds it to the top of the list and highlights the row for 2 seconds | Live row (no verdict, usually no reasoning yet) |
| 3 | AI analyses the anomaly | Backend AI | Pushes reasoning over the reasoning channel; PICA attaches it to live anomalies **with the same asset ID** | Row becomes reviewable if not already |
| 4 | Operator inspects evidence | Analyst | Hover/focus on the priority badge shows statistical analytics | Understanding of severity |
| 5 | Operator opens review | Analyst | Click **Review**; workspace shows details, AI reasoning (collapsible), decision form | Ready to decide |
| 6 | Operator decides | Analyst | Optional comment, then **Accept** or **Reject**; submitted to backend; operator returned to dashboard | Verdict recorded by backend (comment currently not sent) |
| 7 | Decision visible | System | On next history load, anomaly shows Final Verdict and a **View** (read-only) button | Closed anomaly |
| 8 | Off-system action | Field / maintenance | Carry out SOP actions (e.g. speed restriction, depot routing) | **Not tracked in PICA today** |

### 5.3 Anomaly lifecycle (state model)

```
                   live event arrives
                          │
                          ▼
   ┌─────────────────────────────────────────┐
   │ NEW (live)                              │
   │  anomaly_detected = true  → reviewable  │
   │  anomaly_detected = false → locked      │
   └───────────────┬─────────────────────────┘
                   │ AI reasoning with justification arrives
                   ▼
   ┌─────────────────────────────────────────┐
   │ READY FOR REVIEW                        │
   │  AI recommendation available            │
   └───────────────┬─────────────────────────┘
                   │ Accept / Reject submitted
                   ▼
   ┌─────────────────────────────────────────┐
   │ DECIDED (Final Verdict recorded)        │
   │  Read-only "View"                       │
   └─────────────────────────────────────────┘
```

**Business observation:** the lifecycle ends at "Decided". There is no "Actioned", "In progress" or "Resolved" state, and the system does not track whether the accepted action (for example, a depot visit) was carried out. See roadmap item R-12.

---

## 6. Feature Walkthrough

All screenshots below were taken from the running application in **demo (mock) mode** on 3 December 2026 at 1440×900 resolution.

### 6.1 Anomaly Dashboard

![Anomaly dashboard showing historical and live anomalies](images/01-dashboard.png)

*Figure 1. The dashboard. The two `live-…` rows at the top arrived in real time after the page loaded; rows 1–4 came from anomaly history.*

**What the user sees**

| Column | Meaning | Source |
|---|---|---|
| **Anomaly ID** | Numeric ID for historical anomalies; `live-{asset}-{timestamp}` for live ones | Backend ID or generated in browser |
| **Asset ID** | The monitored asset, e.g. `TRAIN_1-VEH_001-W1` (train 1, vehicle 001, wheel/wheelset 1) | Backend |
| **Priority** | Colour-coded severity chip (`P1_CRITICAL` red, `P2_HIGH` orange, `P3_MEDIUM` amber, `P4_LOW` green). Hover/focus shows statistical analytics | Backend severity, or derived for live events |
| **Reason** | Human-readable anomaly type, e.g. "Critical Threshold Breach And Trend Escalation And Critical Statistical Anomaly" | Backend `anomaly_type`, reformatted |
| **AI Verdict** | `true` / `false`: whether the detector flagged a true anomaly | Backend `anomaly_detected` |
| **Final Verdict** | The recorded human decision text, blank if undecided | Backend `verdict` |
| **Action** | **Review** (green, decision pending), **View** (outlined, already decided), or a greyed-out disabled **Review** (awaiting AI reasoning) | Business rules §7.3 |

**Header information**

- The count, "*N* active events requiring review", shows the total number of rows. (It currently also counts decided rows; see finding F-07.)
- The legend shows Critical and High colours only.
- The **Process file** button (circular arrows icon) asks the backend to process an input file.
- The **status indicator** pill shows animated dots. Its message list is currently empty (finding F-15).

**Real-time behaviour**

- New live anomalies appear **at the top** of the list.
- The affected row is **highlighted in blue with a left border for 2 seconds** whenever a live anomaly or AI reasoning arrives for that asset.
- Live events with `anomaly_detected = false` are **ignored** and not added to the list.

### 6.2 Statistical evidence on hover

![Statistical analytics tooltip](images/02-analytics-tooltip.png)

*Figure 2. Hovering or keyboard-focusing a priority chip reveals the statistical analytics card. Note that both `AST1234` rows are highlighted at once, because highlighting is keyed by asset, not by anomaly (finding F-05).*

| Metric | Business meaning |
|---|---|
| **Previous value** | Last reading before the anomaly |
| **Delta** | Percentage change from the previous value (highlighted) |
| **Rolling avg (24h)** | Normal baseline over the last day |
| **Z-score** | How many standard deviations from normal the reading is (highlighted). Above ~3 is typically considered a strong outlier |
| **Status** | Detector's classification, e.g. *Critical Outlier*, *High Outlier*, *Moderate Outlier* |
| **Rate of change** | How fast the value is moving per minute, a trend-escalation indicator |
| **Confidence** | Detector's confidence in the anomaly, as a percentage |

### 6.3 Review workspace: anomaly details and AI reasoning

![Review workspace with AI reasoning collapsed](images/03-review-collapsed.png)

*Figure 3. Review workspace for anomaly 1 with the AI Reasoning panel collapsed. The collapsed panel previews the recommended action.*

![Review workspace with AI reasoning expanded](images/04-review-expanded.png)

*Figure 4. AI Reasoning expanded: recommended actions, justification, step-by-step instructions, estimated resolution, escalation flag and SOP references.*

The workspace contains:

1. **Details card**: Anomaly ID, Asset ID, Priority (with the analytics hover), Sensor and Detected Reason.
2. **AI Reasoning** (collapsed by default, click to expand):
   - **Recommended Actions** as chips, e.g. *Deploy Field Team*
   - **Justification**: the AI's explanation, e.g. *"Force reading of 450.3 kN exceeds WILD condemning threshold of 350 kN per SOP-WILD-001."*
   - **Step-by-step Instructions**: numbered operational steps
   - **Est. Resolution**: e.g. *2–4 hours*, or "—" if not provided
   - **Escalation Required**: *Yes* (orange) / *No* (green)
   - **SOP References**: list of governing procedures and sections
3. **Your Decision** (see 6.4) or **Final Verdict** (see 6.5).

**Design consideration:** collapsing the AI reasoning by default means an operator can Accept a P1 recommendation **without ever expanding the justification or steps**. For safety-critical decisions, the business should consider requiring the reasoning to be viewed, or expanding it by default for P1/P2 (roadmap R-09).

### 6.4 Decision form

![Decision form with Accept and Reject](images/05-decision-form.png)

*Figure 5. The decision form: optional comment, Reject and Accept.*

- **Your Comment**: free-text notes. *Currently not sent to the backend (finding F-01).*
- **Reject / Accept** submit the decision. While submitting, both buttons and the comment box are disabled.
- **On success** the user goes back to the dashboard. No confirmation message is shown.
- **On failure** an error message appears in red above the buttons and the user can retry.
- There is **no confirmation dialog**, even for critical anomalies.

If no AI reasoning exists for a historical anomaly that is still undecided, the screen shows "No reasoning details available for this anomaly" with the same decision form.

### 6.5 Read-only verdict

![Read-only final verdict](images/06-readonly-verdict.png)

*Figure 6. Anomaly 4 has a recorded verdict ("Accepted — schedule inspection"). The decision form is replaced by a read-only Final Verdict card.*

### 6.6 Live anomaly awaiting AI reasoning

![Live anomaly awaiting AI reasoning](images/07-live-awaiting.png)

*Figure 7. Opening a live anomaly before the AI has responded shows a waiting state: "Awaiting AI reasoning — PICA is analyzing anomaly …". The sensor shows the placeholder `LIVE_SENSOR`, because live events do not include a sensor name.*

![Live anomaly after AI reasoning arrived](images/08-live-reasoning-arrived.png)

*Figure 8. Seconds later the reasoning arrives over the real-time channel and the screen updates automatically to show the AI recommendation and decision form. No refresh is needed.*

### 6.7 Process file

The header button calls the backend's `process-file` endpoint, which appears to start a batch analysis of an input file. From a business perspective:

- There is **no confirmation, progress indicator, success or failure message** for the user. Failures only appear in the browser's developer console.
- The anomaly list **is not refreshed** afterwards. Results appear only if the backend pushes them live or the page is reloaded.
- The action is available on every screen, including while reviewing a single anomaly.

### 6.8 Error and empty states

| Situation | What the user sees |
|---|---|
| Backend unreachable on load | Red banner: "Unable to reach the anomaly API at …/anomaly_hist. Ensure the backend server is running." and an empty-state message |
| Backend returns an error status | Red banner with the status code, e.g. "Failed to fetch anomaly history (500 Internal Server Error)" |
| No anomalies | "No anomalies detected. All assets operating within normal parameters." |
| Unknown anomaly ID in URL | "Anomaly not found." |
| Real-time connection lost | **Nothing is shown.** The application retries every 3 seconds silently |

---

## 7. Business Rules

This section records every business rule found in the code. The product owner should confirm or change these rules, because several have safety implications.

### 7.1 Severity → priority mapping

| Backend severity | Display priority | Colour |
|---|---|---|
| `P1_CRITICAL` | Critical | Red `#f44336` |
| `P2_HIGH` | High | Orange `#ff9800` |
| `P3_MEDIUM` | Medium | Amber `#ffc107` |
| `P4_LOW` | Low | Green `#4caf50` |
| *any other value or missing* | **Medium** (default) | Amber |

> **Rule BR-01 (risk):** an unrecognised severity value is shown as **Medium**. If the backend ever introduces a new label such as `P0_EMERGENCY`, or misspells `P1_CRITICAL`, a critical event would appear as Medium. A safer default is "Critical, needs triage" (finding F-06).

### 7.2 Severity for live anomalies

Live anomaly messages carry no severity field. PICA derives one from the sensor status text:

| Sensor status contains | Derived severity |
|---|---|
| `CRITICAL` | P1_CRITICAL |
| `HIGH` | P2_HIGH |
| `MODERATE` | P3_MEDIUM |
| *anything else (including missing)* | **P2_HIGH** (default) |

> **Rule BR-02 (inconsistency):** unknown severity defaults to **High** for live events but to **Medium** for historical events. The same anomaly can therefore show different priorities depending on how it reached the console.

### 7.3 Review eligibility (Action column)

| Condition (checked in order) | Action shown | Clickable |
|---|---|---|
| Historical anomaly **with** a final verdict | **View** | Yes (read-only) |
| `anomaly_detected = true` | **Review** | Yes |
| `anomaly_detected = false` **and** AI justification present | **Review** | Yes |
| `anomaly_detected = false` **and** no AI justification | Review (greyed) — tooltip "Awaiting AI reasoning justification" | No |

> **Rule BR-03:** a confirmed anomaly is reviewable **immediately**, even before AI reasoning arrives. The reviewer then sees "Awaiting AI reasoning" for live events. For historical events with no reasoning they see the decision form with "No reasoning details available", which means **a decision can be recorded with no AI recommendation shown**.

> **Rule BR-04:** AI reasoning only counts as present when it contains a non-empty **justification**. Reasoning that has actions but no justification is discarded entirely.

### 7.4 Matching AI reasoning to anomalies

> **Rule BR-05:** AI reasoning events are matched to **live** anomalies by **asset ID only**. Consequences:
> - If an asset has two live anomalies (for example, a force and a vibration alert), **both receive the same reasoning**, and the latest reasoning overwrites earlier reasoning on both.
> - Reasoning is **never** applied to historical anomalies in real time. Historical reasoning comes only from the history load.
> - The browser also stores the latest reasoning per asset for the session.

### 7.5 Recommended solution catalogue (defined but not displayed)

The code assigns each anomaly a list of recommended solution actions by priority:

| Priority | Solution actions |
|---|---|
| Critical | Deploy Field Agent; Run Remote Diagnostics |
| High | Deploy Field Agent; Schedule Inspection |
| Medium | Schedule Inspection; Adjust Setpoint |
| Low | Continue Monitoring |

> **Rule BR-06 (dormant):** these actions are calculated for every anomaly but **are not shown anywhere in the current interface**. The project README still describes a "Deploy Field Agent" solution button, which suggests an earlier design. The AI's own recommended actions (e.g. "Deploy Field Team") are what users actually see, and they use different wording. The business should decide whether this fixed catalogue is still wanted (finding F-10).

### 7.6 Decision rules

| Rule | Description |
|---|---|
| BR-07 | Only two verdicts exist: **accepted** and **rejected**. There is no "defer", "escalate", "needs more info" or "partially accept" |
| BR-08 | The decision is linked to the anomaly by **session ID**, taken from the AI reasoning if present, otherwise from the anomaly |
| BR-09 | A comment is **optional** and currently **not transmitted** |
| BR-10 | A historical anomaly with any non-blank verdict text is locked and read-only |
| BR-11 | No confirmation step and no second approver are required, regardless of priority or escalation flag |
| BR-12 | The "Escalation Required" flag is **informational only**. It does not change the workflow, notify anyone or require a different approver |

### 7.7 Real-time rules

| Rule | Description |
|---|---|
| BR-13 | Live messages where `anomaly_detected` is false are dropped and never shown |
| BR-14 | Live anomalies are held in the browser only. They are lost from the dashboard when the user navigates away and back, reloads, or submits a decision |
| BR-15 | Row highlight after an update lasts **2 seconds** and is keyed by **asset ID** |
| BR-16 | Lost connections are retried every **3 seconds**, indefinitely, with no user notification |

---

## 8. Business Data Dictionary

### 8.1 Anomaly

| Field (business name) | Technical field | Example | Notes |
|---|---|---|---|
| Anomaly ID | `id` | `1`, `live-AST1234-1796288562773` | Live IDs are generated in the browser and are not known to the backend |
| Asset ID | `asset_id` | `TRAIN_1-VEH_001-W1` | Naming convention appears to be Train–Vehicle–Wheel(set) |
| Sensor | `sensor_name` | `WILD`, `FORCE`, `VIBRATION`, `PRESSURE` | Live events show `LIVE_SENSOR` placeholder |
| Severity | `severity` | `P1_CRITICAL` | See §7.1 |
| Anomaly type / Reason | `anomaly_type` | `CRITICAL_THRESHOLD_BREACH_AND_TREND_ESCALATION_AND_CRITICAL_STATISTICAL_ANOMALY` | Displayed in title case; `NONE` displays as "None" |
| Confidence | `confidence` | `1.0`, `0.87` | 0–1, shown as % |
| AI Verdict | `anomaly_detected` | `true` | Detector's classification |
| Sensor status | `sensor_status` | `CRITICAL_OUTLIER`, `HIGH_OUTLIER`, `MODERATE_OUTLIER`, `NORMAL` | Drives live severity |
| Session ID | `session_id` | `3fb60c65-54f3-4d20-9c0a-e788a7ec69a5` | Key for submitting a decision |
| Final Verdict | `verdict` | `Accepted — schedule inspection` | Free text from backend |
| Statistical analytics | `statistical_analytics` | see 8.2 | |

### 8.2 Statistical analytics

| Field | Example | Business meaning |
|---|---|---|
| `previous_value` | 73.83 | Prior reading |
| `delta_percent` | `+441.98%` | Change vs previous reading |
| `rolling_avg_24h` | 83.08 | 24-hour baseline |
| `z_score` | 5.01 | Standard deviations from normal |
| `status` | `CRITICAL_OUTLIER` | Classification |
| `rate_of_change_per_min` | 4.48 | Trend speed |
| `anomaly_type` | as above | |
| `confidence_score` | 1.0 | Detector confidence |

When a value is missing, PICA shows 0 or "—". **A missing value shown as "0.00" can be mistaken for a genuine zero reading** (finding F-17).

### 8.3 AI reasoning event

| Field | Example | Business meaning |
|---|---|---|
| `selected_actions` | `["Deploy Field Team"]` | AI-recommended response |
| `justification` | "Force reading of 450.3 kN exceeds…" | Why. **Mandatory** for reasoning to be shown |
| `step_by_step_instructions` | "Impose 30 kmph speed restriction now" | Operational steps |
| `sop_references` | "SOP-WILD-001: … Section 2 Safety Classification" | Governing procedure |
| `severity_escalation_required` | `true` | Whether escalation beyond the reviewer is advised |
| `estimated_resolution_time` | "2-4 hours" | Expected time to resolve |
| `session_id` | UUID | Links reasoning and decision |
| `asset_id` | `AST1234` | Used to match reasoning to anomalies |

### 8.4 Decision

| Field | Example | Notes |
|---|---|---|
| `sessionId` | UUID or **empty** | See finding F-02 |
| `verdict` | `accepted` / `rejected` | |
| *comment* | — | **Not sent** (finding F-01) |
| *user / timestamp* | — | **Not captured** (finding F-04) |

---

## 9. Integrations and Operating Modes

### 9.1 Backend interfaces

| Interface | Type | Direction | Purpose |
|---|---|---|---|
| `GET /anomaly_hist` | REST | Backend → PICA | Load historical anomalies, with reasoning fields and verdicts |
| `POST /anomaly/event/update` | REST | PICA → Backend | Submit Accept / Reject |
| `GET /process-file` | REST | PICA → Backend | Trigger file processing |
| `/ws/anomaly` | WebSocket | Backend → PICA | Live anomaly detections |
| `/reasoning/events` | WebSocket | Backend → PICA | Live AI reasoning |

All calls go **directly from the user's browser** to the backend. No server-side proxy, API gateway or authentication layer exists in this codebase. Message formats are in Appendix B.

### 9.2 Operating modes

Each of the three data channels can independently run against the **real backend** or **built-in sample data**:

| Channel | Sample-data behaviour | Switch |
|---|---|---|
| Anomaly history and decisions | Returns 4 sample anomalies; decisions and process-file "succeed" without calling anything | `NEXT_PUBLIC_USE_MOCK_API` |
| Live anomalies | Sends a sample live anomaly 2 s after load, then every 8 s, alternating between two sample assets | `NEXT_PUBLIC_USE_MOCK_WEBSOCKET` |
| AI reasoning | Sends sample reasoning 5 s after load, then every 10 s | `NEXT_PUBLIC_USE_MOCK_REASONING_WEBSOCKET` |

> **Important:** every channel uses **sample data unless explicitly set to `false`**. A deployment with missing configuration shows realistic-looking but **fictitious** anomalies, and decisions appear to succeed while being discarded. Nothing on screen indicates demo mode (finding F-03).

### 9.3 Integrations not present

These integrations would normally be expected for an operational remediation workflow. None exist today:

- Identity provider (SSO / Active Directory / OAuth)
- Work-order / maintenance management system (e.g. creating an inspection job on Accept)
- Notification channels (email, SMS, paging, Teams/Slack) for P1 or escalation-required events
- Document management, for opening the referenced SOP
- Reporting / BI export

---

## 10. Solution Architecture (Business View)

### 10.1 Technology summary

| Layer | Choice | Business implication |
|---|---|---|
| Framework | Next.js 15 (React 19), TypeScript | Mainstream, well-supported stack; large talent pool |
| Styling | Tailwind CSS with a Material-style light theme overlay | Consistent look; theme partly achieved by overriding dark-theme classes, which adds maintenance cost |
| Fonts | Roboto / Roboto Mono, loaded from Google Fonts | Requires internet access; may be blocked on restricted industrial networks |
| Data fetching | Entirely in the browser | Backend must be reachable from every user's machine and allow cross-origin requests |
| State | In-memory plus browser session storage | Live events are not shared between users and are lost on reload |
| Tests | None | Changes cannot be verified automatically (see §11) |

### 10.2 Component view

```
                       ┌─────────────────────────────┐
                       │         AppShell            │
                       │ header · Process file ·     │
                       │ status / back button        │
                       └──────────────┬──────────────┘
              ┌───────────────────────┴───────────────────────┐
              ▼                                               ▼
   ┌──────────────────────┐                      ┌─────────────────────────┐
   │ AnomalyDashboard     │                      │ AnomalySolutionView     │
   │  · history load      │                      │  · lookup (live→history)│
   │  · 2 WebSockets      │                      │  · reasoning WebSocket  │
   │  · row highlight     │                      │  · details card         │
   └──────────┬───────────┘                      └────────────┬────────────┘
              ▼                                               ▼
   ┌──────────────────────┐                      ┌─────────────────────────┐
   │ AnomalyList (table)  │                      │ AnomalySolution         │
   │  · PriorityBadge     │                      │  · AI reasoning panel   │
   │    + analytics card  │                      │  · decision form        │
   └──────────────────────┘                      │  · read-only verdict    │
                                                 └─────────────────────────┘

   Shared: API clients · WebSocket clients · data mappers · browser stores · sample data
```

### 10.3 Data flow responsibilities

| Concern | Where handled | Comment |
|---|---|---|
| Translating backend data into screen data | Mapper modules | Good separation; tolerant of missing fields |
| Default values for missing data | `safeDefaults` | Prevents crashes, but shows zeros for unknown values |
| Live state shared between screens | Browser session storage | Survives navigation in one tab only |
| Logging | Browser console | Logs **full payloads**, including session IDs and AI text, to the developer console. The code labels this "temporary until server migration" |

---

## 11. Current-State Assessment

### 11.1 Maturity scorecard

Scale: 1 = absent, 2 = initial, 3 = functional, 4 = robust, 5 = optimised.

| Dimension | Score | Rationale |
|---|---|---|
| Core functionality | **3** | Both screens and all integrations work end to end in demo mode |
| Decision integrity & auditability | **1–2** | Comments dropped; empty session ID possible; no identity, timestamp or audit trail |
| Real-time reliability | **2** | Auto-reconnect exists; no status shown; live events not persisted; reasoning matched by asset only |
| Usability | **3** | Clear layout, colour coding, hover evidence; lacks filter, sort, search and confirmation |
| Accessibility | **2–3** | Keyboard focus on badges, ARIA on alerts and accordion; colour-dependent meaning; uppercase styling; desktop-only width |
| Security | **1** | No authentication or authorisation; payloads logged to console; direct browser-to-backend calls |
| Quality assurance | **1** | No automated tests; no CI pipeline in repo; lint only |
| Configuration safety | **2** | Environment-driven, but unsafe default (demo mode on) |
| Documentation | **2** | README exists but is out of date (refers to files and buttons that no longer exist) |
| Maintainability | **3** | Small, readable, typed codebase (~2,400 lines of TypeScript); some duplication (solution catalogue defined twice; two near-identical WebSocket clients) |

### 11.2 Strengths

1. **Clear human-in-the-loop design.** AI recommends, a person decides, and the decision is sent back to the system.
2. **Evidence-led review.** Statistical evidence and SOP references sit beside the recommendation.
3. **Real-time capable.** Live detections and reasoning appear without refresh, and the review screen updates in place when reasoning arrives (Figures 7–8).
4. **Resilient to incomplete data.** Missing fields do not crash the application.
5. **Demo-ready.** Stakeholders can be shown the full flow without a backend.
6. **Small, typed, modern codebase** that is inexpensive to extend.

### 11.3 Weaknesses

1. Decision data is incomplete and not attributable (F-01, F-02, F-04).
2. Live events are ephemeral (F-08).
3. Unsafe defaults (F-03, F-06).
4. Silent failure modes in real time and file processing (F-09, F-12).
5. No automated testing or delivery pipeline (F-19).

---

## 12. Findings: Defects and Gaps

Findings are ranked by **business impact**. "Verified" means the behaviour was reproduced in the running application during this review; "Code review" means it was identified by reading the source.

| ID | Finding | Impact | Severity | Evidence |
|---|---|---|---|---|
| **F-01** | **Reviewer comment is collected but never sent.** The decision payload contains only `sessionId` and `verdict`. | Loss of reviewer rationale; weak audit; AI team cannot learn from rejections | **High** | Verified: typed a comment, clicked Accept; logged payload had no comment |
| **F-02** | **Decisions on live anomalies can be sent with an empty session ID.** Live anomalies have no session ID of their own, so the code relies on the reasoning event having one. The sample reasoning does not. | Backend cannot link the decision to the event; decision effectively lost | **High** | Verified: payload `{ sessionId: "", verdict: "accepted" }` |
| **F-03** | **Demo (sample-data) mode is the default and unlabelled.** Missing configuration means fictitious anomalies are shown and decisions are discarded. | Operators could act on, or ignore, fake data; decisions silently lost | **High** | Code review: `config.ts` — any value other than `"false"` means mock |
| **F-04** | **No user identity, authentication or audit trail.** Anyone who can reach the URL can record verdicts; verdicts carry no user or time. | Non-compliance for safety-critical approvals; no accountability | **High** | Code review: no auth code anywhere |
| **F-05** | **AI reasoning and row highlights are matched by asset, not by anomaly.** Two live anomalies on one asset show identical reasoning. | Reviewer may accept a recommendation written for a different anomaly | **High** | Verified visually (Figure 2: both AST1234 rows highlighted); code review of `reasoningMapper.ts` |
| **F-06** | **Unknown severity defaults to Medium (history) or High (live).** | A critical event with an unexpected label may be under-prioritised; inconsistent display | **Medium–High** | Code review: `anomalyMapper.ts`, `websocketMapper.ts` |
| **F-07** | **Header count includes already-decided anomalies.** "6 active events requiring review" while one is already decided. | Misleading workload indicator | **Medium** | Verified (Figure 1) |
| **F-08** | **Live anomalies are lost from the dashboard** after reload, navigation back, or submitting a decision. Each browser tab sees only events received while it was open. | Events missed by operators who were not watching; no shared view across the team | **Medium–High** | Verified: after accepting a live anomaly the dashboard showed only the 4 historical rows |
| **F-09** | **No real-time connection status.** Disconnects are retried silently every 3 s. | Operators may believe "no new anomalies" when the feed is down | **Medium–High** | Code review: `anomalySocket.ts`, `reasoningSocket.ts` |
| **F-10** | **Recommended solution catalogue is computed but not shown**; wording differs from AI actions ("Deploy Field Agent" vs "Deploy Field Team"); README describes it as a feature. | Confusion over intended scope; dead code | **Low–Medium** | Code review |
| **F-11** | **AI Verdict column shows raw `true`/`false`, coloured green for true and red for false.** Green normally means "OK", but here it means "anomaly confirmed". | Misinterpretation risk | **Medium** | Verified (Figure 1) |
| **F-12** | **Process file gives no feedback** and does not refresh the list; uses GET for an action that changes state. | Repeated clicks, duplicate processing, uncertainty | **Medium** | Code review: `processFileClient.ts` |
| **F-13** | **No confirmation or escalation gate on critical decisions.** The escalation flag is informational only; AI reasoning can stay collapsed when accepting. | Unconsidered approvals of safety-critical actions | **Medium** | Verified flow; code review |
| **F-14** | **No filter, sort, search or pagination.** The live list grows without bound. | Usability degrades at operational volumes | **Medium** | Verified: list grew from 4 to 7 rows in ~20 s in demo mode |
| **F-15** | **Status indicator has an empty message list** and only shows animated dots, re-rendering every 0.5 s. | Unclear purpose; minor waste | **Low** | Verified (header pill) |
| **F-16** | **Connection error message always names the history endpoint**, even when another call failed. | Misleading troubleshooting | **Low** | Code review: `errors.ts` |
| **F-17** | **Missing statistics are shown as 0.00** rather than "not available" in several fields. | A missing reading can look like a real zero | **Low–Medium** | Code review: `safeDefaults.ts` |
| **F-18** | **Full data payloads are logged to the browser console.** | Data exposure on shared workstations; noise | **Medium** (security) | Verified in console log |
| **F-19** | **No automated tests or CI in the repository**; commit messages are non-descriptive ("test change", "defect fix"). | Regressions undetected; hard to audit change history | **Medium** | Repository review |
| **F-20** | **README is out of date** (references `lib/api/anomalies.ts` and "Deploy Field Agent" button). | Onboarding friction | **Low** | Repository review |
| **F-21** | **Desktop-only layout** (table needs ≥1,050 px). | Not usable on tablets by field staff | **Low–Medium** | Code review |
| **F-22** | **External font dependency** (Google Fonts). | Degraded look, or a privacy concern, on restricted networks | **Low** | Code review |
| **F-23** | **No success confirmation** after a decision; the user is returned to the list without feedback. | Uncertainty whether the decision was saved | **Low–Medium** | Verified |
| **F-24** | **No favicon** (404) and a framework warning about smooth scrolling. | Cosmetic | **Low** | Verified in console |

---

## 13. Risk Register

Likelihood and impact are rated 1 (low) to 5 (high). Score = L × I.

| ID | Risk | Cause (finding) | L | I | Score | Mitigation | Owner (proposed) |
|---|---|---|---|---|---|---|---|
| R-1 | A safety-critical decision cannot be traced to an accountable person | F-04, F-01 | 5 | 5 | **25** | SSO, user and timestamp on every decision, mandatory comment on reject and on P1 | Product + Security |
| R-2 | Decisions for live events are not recorded against the correct event | F-02, F-05 | 4 | 5 | **20** | Require session ID / anomaly ID in all live messages; block submit when missing; match reasoning by anomaly | Backend + Front-end |
| R-3 | Production shows sample data | F-03 | 3 | 5 | **15** | Default to live; visible "DEMO DATA" banner; build-time check | DevOps |
| R-4 | Operators miss new critical anomalies | F-08, F-09, F-14 | 4 | 4 | **16** | Persist live events in backend; connection indicator; P1 alerting; filters | Product |
| R-5 | Critical events under-prioritised by unexpected severity labels | F-06 | 2 | 5 | **10** | Fail safe to Critical/"Needs triage"; contract validation | Backend + Front-end |
| R-6 | Misreading of AI Verdict or missing statistics | F-11, F-17 | 3 | 3 | **9** | Relabel and recolour; show "n/a" | UX |
| R-7 | Unauthorised access to operational data | F-04, F-18 | 4 | 4 | **16** | Authentication; remove payload logging; network controls | Security |
| R-8 | Regressions introduced by changes | F-19 | 4 | 3 | **12** | Unit and end-to-end tests; CI gate | Engineering |
| R-9 | Duplicate or accidental file processing runs | F-12 | 3 | 2 | **6** | Confirmation, progress, POST semantics, idempotency | Backend + Front-end |
| R-10 | Over-reliance on AI (automation bias) | F-13 | 3 | 4 | **12** | Expand reasoning by default for P1/P2; confirmation dialog; second approver when escalation required | Safety |

---

## 14. Recommendations and Roadmap

### 14.1 Guiding principles

1. **Decision integrity before features.** Every human decision must be complete, attributable and linked to the right event.
2. **Fail safe, never silent.** Unknowns default to the more cautious state, and failures are visible.
3. **The AI recommends and a person is accountable.** The UI should actively support informed human judgement.

### 14.2 Phase 1: Decision integrity (pre-operational gate)

| Ref | Recommendation | Addresses | Effort* |
|---|---|---|---|
| R-01 | Send the reviewer comment with the decision; make it mandatory for **Reject** and for **P1** | F-01 | S |
| R-02 | Block submission when no session ID is available and show why; agree with the backend that every live anomaly carries a session ID / anomaly ID | F-02 | S–M |
| R-03 | Match AI reasoning to anomalies by session / anomaly ID rather than asset ID | F-05 | M (needs backend contract) |
| R-04 | Add authentication (SSO) and send user identity with each decision; backend records timestamp | F-04 | M–L |
| R-05 | Make demo mode opt-in, and show a persistent "DEMO DATA" banner when any channel is on sample data | F-03 | S |
| R-06 | Show real-time connection status (connected / reconnecting / offline) in the header | F-09 | S |
| R-07 | Unknown severity → "Critical — needs triage", consistent for live and historical events | F-06 | S |
| R-08 | Remove or gate payload logging in production builds | F-18 | S |

### 14.3 Phase 2: Operational usability

| Ref | Recommendation | Addresses | Effort* |
|---|---|---|---|
| R-09 | Expand AI reasoning by default for P1/P2; confirmation dialog on Accept for P1 or when escalation is required | F-13 | S |
| R-10 | Filters (priority, status, asset, sensor), sort, search, and "Pending / Decided / All" tabs; fix the header count | F-07, F-14 | M |
| R-11 | Persist live anomalies in the backend so all users see the same list, and live events survive reload | F-08 | M (backend) |
| R-12 | Extend the lifecycle beyond "Decided": *Actioned → Resolved*, with work-order reference | §5.3 | M–L |
| R-13 | Process file: confirmation, progress, success/failure messages, auto-refresh, POST method | F-12 | S–M |
| R-14 | Relabel "AI Verdict" to "Anomaly Confirmed: Yes/No" with neutral colours; show "n/a" for missing statistics | F-11, F-17 | S |
| R-15 | Success toast after a decision | F-23 | S |
| R-16 | Alerts for new P1 / escalation-required events (in-app sound or banner, plus external notification) | R-4 | M |

### 14.4 Phase 3: Assurance and scale

| Ref | Recommendation | Addresses | Effort* |
|---|---|---|---|
| R-17 | Automated tests: unit tests for business rules (§7), end-to-end tests for the review flow; CI pipeline | F-19 | M |
| R-18 | Accessibility review against WCAG 2.2 AA (colour independence, focus order, screen reader labels) | §11.1 | M |
| R-19 | Responsive layout for tablets used by field teams | F-21 | M |
| R-20 | Self-host fonts; add favicon; fix framework warnings | F-22, F-24 | S |
| R-21 | Decide on the fixed solution catalogue (show it or delete it); refresh README; descriptive commit conventions | F-10, F-20 | S |
| R-22 | Reporting: decision history export, AI acceptance rate, time-to-decision | §15 | M |
| R-23 | Integrations: work-order system, SOP document links, notification channels | §9.3 | L |

\*Effort: S = days, M = 1–3 weeks, L = more than 3 weeks. These are indicative for one experienced engineer and should be validated in planning.

### 14.5 Indicative timeline

```
Month:        1            2            3            4            5            6
Phase 1  ██████████████
Phase 2               ██████████████████████████
Phase 3                            ██████████████████████████████████████████
Pilot go-live gate:  ▲ end of Phase 1 (plus backend contract changes)
```

---

## 15. Success Measures (KPIs)

| KPI | Definition | Why it matters | Data available today? |
|---|---|---|---|
| **Time to decision (P1)** | Time from detection to recorded verdict for critical anomalies | Core value proposition | No: needs timestamps (R-04) |
| **Backlog of pending reviews** | Count of undecided anomalies by priority | Workload and risk exposure | Partially: count shown, but includes decided items (F-07) |
| **AI acceptance rate** | Accepted ÷ (Accepted + Rejected), by anomaly type and SOP | AI quality and trust | Yes, at the backend, if session IDs are valid (F-02) |
| **Rejection reasons** | Categorised comments on rejections | Model improvement | No: comment not sent (F-01) |
| **SOP coverage** | % of recommendations with at least one SOP reference | Procedural compliance | Yes (backend data) |
| **Escalation handling** | % of escalation-required events handled per escalation policy | Safety governance | No: escalation not enforced (BR-12) |
| **Feed availability** | % of time real-time feeds are connected | Reliability | No: not surfaced (F-09) |
| **Decision completeness** | % of decisions with user, timestamp, comment and valid session | Audit readiness | No today; target 100% after Phase 1 |

---

## 16. Assumptions, Dependencies and Open Questions

### 16.1 Assumptions made in this document

1. The rail domain (WILD sensors, trains, vehicles, wheelsets, depots) is inferred from the **sample data** in the codebase. The production domain may be broader ("Industrial Monitoring" in the header suggests a general platform).
2. "PICA" is the product name. Its expansion is not defined in the code.
3. The backend persists verdicts and returns them through anomaly history. The front-end assumes this but cannot prove it.
4. The backend at port 8000 is a separate service maintained elsewhere.

### 16.2 Dependencies

| Dependency | Needed for |
|---|---|
| Backend detection and AI service | All live data |
| Backend contract changes (session/anomaly ID on live messages; comment and user fields on update) | Phase 1 items R-01 to R-04 |
| Identity provider | R-04 |
| Maintenance / work-order system | R-12, R-23 |

### 16.3 Open questions for the business

1. Who is authorised to accept a **P1** recommendation? Is a second approver needed when "Escalation Required" = Yes?
2. Should a reviewer be able to **defer** or **request more information**, beyond Accept and Reject?
3. Must a comment be mandatory for rejections, for all decisions, or for P1 only?
4. Should live anomalies with `anomaly_detected = false` be shown at all (currently dropped)?
5. What is the expected anomaly volume per shift? This drives filtering, pagination and alerting needs.
6. Is the fixed "solution catalogue" (Deploy Field Agent, Schedule Inspection, etc.) still part of the product vision?
7. What retention and audit requirements apply to decisions (regulator, internal safety management system)?
8. Will field teams use PICA on tablets or phones?
9. What does **Process file** process (which file, how often, who may trigger it)?
10. What should the header status pill communicate (system health, AI activity, feed status)?

---

## Appendix A — Glossary

| Term | Definition |
|---|---|
| **Anomaly** | A sensor reading or pattern that deviates significantly from expected behaviour |
| **Asset** | A monitored physical item, e.g. a wheelset on a rail vehicle |
| **WILD** | Wheel Impact Load Detector: trackside equipment measuring the force of wheels on rail; high readings indicate wheel defects such as flats |
| **kN** | Kilonewton, the unit of force |
| **Condemning threshold** | A limit above which a component must be withdrawn from service |
| **Z-score** | Number of standard deviations a value lies from the mean; higher means more unusual |
| **Rolling average (24h)** | Mean value over the preceding 24 hours |
| **Delta %** | Percentage change from the previous value |
| **Outlier** | A value well outside the normal range (classified Critical / High / Moderate) |
| **Threshold breach** | A reading exceeds a fixed limit |
| **Trend escalation** | Readings are moving in a worsening direction at a notable rate |
| **SOP** | Standard Operating Procedure |
| **P1–P4** | Priority levels: Critical, High, Medium, Low |
| **AI reasoning** | The AI-generated recommendation for an anomaly |
| **Session ID** | Unique identifier tying an anomaly, its AI reasoning and the human decision together |
| **Verdict** | The human decision on an AI recommendation (accepted / rejected) |
| **Live anomaly** | Anomaly received in real time during the current browser session |
| **Historical anomaly** | Anomaly loaded from the backend history on page load |
| **Mock / demo mode** | Operating with built-in sample data instead of the real backend |
| **WebSocket** | A persistent connection over which the backend pushes real-time messages |
| **Human-in-the-loop** | A design where automated recommendations require human approval |

---

## Appendix B — Interface Contracts

### B.1 `GET /anomaly_hist` — response

```json
{
  "anomalies": [
    {
      "id": 1,
      "sensor_name": "WILD",
      "verdict": null,
      "severity": "P1_CRITICAL",
      "anomaly_type": "CRITICAL_THRESHOLD_BREACH_AND_TREND_ESCALATION_AND_CRITICAL_STATISTICAL_ANOMALY",
      "session_id": "3fb60c65-54f3-4d20-9c0a-e788a7ec69a5",
      "asset_id": "TRAIN_1-VEH_001-W1",
      "confidence": 1.0,
      "anomaly_detected": true,
      "sensor_status": "CRITICAL_OUTLIER",
      "selected_actions": ["Deploy Field Team"],
      "justification": "Force reading of 450.3 kN exceeds WILD condemning threshold of 350 kN per SOP-WILD-001.",
      "step_by_step_instructions": [
        "Step 1: Impose 30 kmph speed restriction now",
        "Step 2: Route TRN-6612 to nearest maintenance depot"
      ],
      "sop_references": ["SOP-WILD-001: WILD Sensor Anomaly Response, Section 2 Safety Classification"],
      "severity_escalation_required": true,
      "estimated_resolution_time": null,
      "statistical_analytics": {
        "previous_value": 73.83,
        "delta_percent": "+441.98%",
        "rolling_avg_24h": 83.08,
        "z_score": 5.01,
        "status": "CRITICAL_OUTLIER",
        "rate_of_change_per_min": 4.48,
        "anomaly_type": "CRITICAL_THRESHOLD_BREACH_AND_TREND_ESCALATION_AND_CRITICAL_STATISTICAL_ANOMALY",
        "confidence_score": 1.0
      }
    }
  ]
}
```

All fields are optional. The front-end substitutes defaults for missing values.

### B.2 `POST /anomaly/event/update` — request (current)

```json
{ "sessionId": "3fb60c65-54f3-4d20-9c0a-e788a7ec69a5", "verdict": "accepted" }
```

**Proposed (Phase 1):**

```json
{
  "sessionId": "3fb60c65-54f3-4d20-9c0a-e788a7ec69a5",
  "anomalyId": "1",
  "verdict": "accepted",
  "comment": "Verified on site, wheel flat confirmed",
  "reviewer": "<from identity provider>",
  "reasoningViewed": true
}
```

The backend should record the server-side timestamp.

### B.3 `GET /process-file`

No request body. A success status is expected; the response body is ignored.

### B.4 Live anomaly WebSocket message (`/ws/anomaly`)

```json
{
  "asset_id": "AST1234",
  "statistical_analytics": {
    "previous_value": 151.0,
    "delta_percent": "+18.40%",
    "rolling_avg_24h": 177.63,
    "z_score": 4.0
  },
  "sensor_status": "CRITICAL_OUTLIER",
  "rate_of_change_per_min": 0.36,
  "anomaly_detected": true,
  "anomaly_type": "CRITICAL_THRESHOLD_BREACH",
  "confidence": 0.9
}
```

**Gap:** no `id`, `session_id`, `severity` or `sensor_name`. Phase 1 proposes adding at least `session_id` and `severity`.

### B.5 AI reasoning WebSocket message (`/reasoning/events`)

```json
{
  "asset_id": "AST1234",
  "session_id": "<should always be present>",
  "selected_actions": ["Deploy Field Agent"],
  "justification": "Temperature spike on AST1234 exceeds SOP threshold. Field verification required before remediation.",
  "step_by_step_instructions": [
    "Dispatch field agent to AST1234 sensor location",
    "Collect temperature readings and compare to rolling 24h average",
    "Document findings and update maintenance log"
  ],
  "sop_references": [
    "SOP-TEMP-014 §3.1 — Critical Temperature Response",
    "Manual AST1234 — Section 5: Field Inspection"
  ],
  "severity_escalation_required": true,
  "estimated_resolution_time": "2-4 hours"
}
```

---

## Appendix C — Configuration Reference

| Setting | Default | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `http://127.0.0.1:8000` | Backend address for REST calls |
| `NEXT_PUBLIC_USE_MOCK_API` | **sample data** (unless `false`) | History, decisions and process-file use sample data |
| `NEXT_PUBLIC_USE_MOCK_WEBSOCKET` | **sample data** (unless `false`) | Live anomaly feed uses sample data |
| `NEXT_PUBLIC_ANOMALY_WS_URL` | derived: `ws://…/ws/anomaly` | Live anomaly feed address |
| `NEXT_PUBLIC_USE_MOCK_REASONING_WEBSOCKET` | **sample data** (unless `false`) | AI reasoning feed uses sample data |
| `NEXT_PUBLIC_REASONING_WS_URL` | derived: `ws://…/reasoning/events` | AI reasoning feed address |

The `NEXT_PUBLIC_` prefix means these values are embedded into the browser bundle at build time and are visible to users. They must never contain secrets. Today they hold only addresses and switches, which is acceptable.

**Run commands:** `npm install`, `npm run dev` (development), `npm run build` + `npm start` (production), `npm run lint`.

---

## Appendix D — Codebase Inventory

| Area | Files | Responsibility |
|---|---|---|
| Pages | `src/app/page.tsx`, `src/app/anomaly/[id]/solution/page.tsx`, `src/app/layout.tsx` | Routes and page titles |
| Screens / components | `AnomalyDashboard`, `AnomalyList`, `AnomalySolutionView`, `AnomalySolution`, `PriorityBadge`, `AppShell`, `ApiStatusBanner`, `PicaStatusIndicator`, `ProcessFileRefreshButton` | User interface |
| API clients | `lib/api/anomalyClient.ts`, `processFileClient.ts`, `config.ts`, `errors.ts` | REST calls, configuration, error messages |
| Real-time clients | `lib/ws/anomalySocket.ts`, `reasoningSocket.ts` | WebSocket connections, auto-reconnect, sample feeds |
| Business mapping | `lib/mappers/anomalyMapper.ts`, `websocketMapper.ts`, `reasoningMapper.ts`, `safeDefaults.ts` | Severity/priority rules, solution catalogue, reasoning matching, defaults |
| Browser stores | `lib/store/anomalyStore.ts`, `reasoningEventStore.ts` | Live anomalies and reasoning kept for the session |
| Sample data | `lib/mock/*.ts` | 4 historical anomalies, 2 live anomalies, 2 reasoning events |
| Types | `src/types/*.ts` | Data definitions and review-eligibility rules |
| Hooks | `src/hooks/useReasoningEvent.ts` | Reasoning subscription by asset (currently unused by any screen) |
| Styling / config | `globals.css`, `tailwind.config.ts`, `next.config.ts`, `tsconfig.json`, `.eslintrc.json`, `postcss.config.mjs` | Theme and build |

**Size:** 44 tracked files, about 2,400 lines of TypeScript application code (plus ~500 lines of CSS). **Runtime dependencies:** 3 (Next.js, React, React DOM).

---

## Appendix E — Development History

| Period | Commits | Themes (from commit messages and diffs) |
|---|---|---|
| 3 Jun 2026 | 2 | Initial Next.js application |
| 11–12 Jun 2026 | 5 | UI update; API calls moved to the browser; GET integration; POST (decision) integration |
| 29 Jul 2026 | 3 | Styling; tooltip fixes |
| 27–30 Sep 2026 | 10 | Text updates; defect fixes; "regression analyzer" changes |
| 3–14 Oct 2026 | 10 | Repeated "test change" and text updates |
| 19 Nov 2026 | 4 | Template and content updates |
| 23–28 Nov 2026 | 5 | Test changes, a revert, a defect fix |

**Observation:** 38 commits over six months, from a single contributor identity, with largely non-descriptive messages. The history therefore says little about *why* changes were made. Adopting a commit convention (e.g. "fix(review): send comment with verdict") and linking commits to tickets would improve traceability (R-21).

---

## Appendix F — Sample Scenarios from the Reference Data

These scenarios come from the built-in sample data and illustrate how the product is meant to be used.

### F.1 Critical wheel impact (Anomaly 1)

- **Asset:** TRAIN_1-VEH_001-W1. **Sensor:** WILD
- **Evidence:** value up **+441.98%** vs previous; z-score **5.01**; rate of change 4.48/min; confidence 100%
- **AI recommendation:** *Deploy Field Team*. Impose a **30 km/h speed restriction now**; route **TRN-6612** to the nearest maintenance depot
- **Justification:** 450.3 kN exceeds the 350 kN condemning threshold (SOP-WILD-001, §2 Safety Classification)
- **Escalation required:** Yes
- **Business note:** this is exactly the kind of decision that needs an accountable approver, a mandatory comment and possibly a second approver (R-01, R-04, R-09).

### F.2 Critical force reading, same asset (Anomaly 2)

- **Asset:** TRAIN_1-VEH_001-W1 (same as F.1). **Sensor:** FORCE
- **Evidence:** +336.28%, z-score 4.86
- **AI reasoning:** none provided. The reviewer can still decide, but only on the evidence
- **Business note:** two simultaneous critical anomalies on one asset show why reasoning must be matched by anomaly and not by asset (F-05).

### F.3 Elevated vibration judged acceptable (Anomaly 3)

- **Asset:** TRAIN_2-VEH_014-W3. **Sensor:** VIBRATION
- **Detector:** anomaly_detected = **false** (shown red "false" in AI Verdict, which is confusing; see F-11)
- **AI recommendation:** Continue Monitoring for 24 hours; escalate if z-score > 3.0 (SOP-VIB-014 §1.3)
- **Business note:** reviewable because AI justification exists (BR-03). A good example of the AI *de-escalating*.

### F.4 Pressure breach already decided (Anomaly 4)

- **Asset:** TRAIN_1-VEH_008-W2. **Sensor:** PRESSURE
- **Final verdict:** "Accepted — schedule inspection"
- **Business note:** read-only. Shows the closed state of the lifecycle. Note there is no record of who accepted it, when, or whether the inspection took place.

### F.5 Live detections (AST1234, AST5678)

- Arrive every 8 seconds in demo mode. Reasoning follows every 10 seconds.
- **AST1234:** critical threshold breach, z-score 4.0. AI recommends deploying a field agent, escalation required, 2–4 h resolution.
- **AST5678:** trend escalation, z-score 3.2. AI recommends scheduling an inspection, 4–6 h resolution.
- **Business note:** accepting one of these in the walkthrough sent an **empty session ID** (F-02), and the row then disappeared from the dashboard (F-08).

---

*End of document.*
