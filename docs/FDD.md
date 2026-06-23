# Functional Design Document
## ImmConnect — Workload Management Module
### Immigration Bureau (IB)

---

| Field               | Value                                                              |
|---------------------|--------------------------------------------------------------------|
| **Document Title**  | ImmConnect Workload Management Module — Functional Design Document |
| **Document Version**| 1.0 — Draft                                                        |
| **Date**            | June 2026                                                          |
| **Authors**         | Functional Lead, Business Analyst — Workload Management Programme  |
| **Reviewed By**     | Product Owner, Operations Director, IT Technical Lead              |
| **Status**          | Draft — Pending Stakeholder Review                                 |
| **Classification**  | Internal — Confidential                                            |
| **Platform**        | Microsoft Dynamics 365 / Power Platform / Dataverse                |
| **Solution**        | `ImmigrationScenario` — Publisher Prefix: `imi`                   |
| **Environment URL** | `https://ccenter.crm.dynamics.com/`                               |
| **Source BRD**      | ImmConnect BRD v1.0 — Scenario 7: Immigration Case Workload Management |

---

## Revision History

| Version | Date      | Author               | Changes                          |
|---------|-----------|----------------------|----------------------------------|
| 0.1     | June 2026 | Business Analyst     | Initial draft — structure only   |
| 1.0     | June 2026 | Functional Lead + BA | Full first draft — all sections  |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Scope](#2-scope)
3. [User Roles & Personas](#3-user-roles--personas)
4. [Functional Areas](#4-functional-areas)
   - 4.1 [Case Management](#41-case-management)
   - 4.2 [Assignment Automation](#42-assignment-automation)
   - 4.3 [Officer Dashboard & Self-Service](#43-officer-dashboard--self-service)
   - 4.4 [Manager Dashboard](#44-manager-dashboard)
   - 4.5 [Delegation & Escalation](#45-delegation--escalation)
   - 4.6 [KPI Reporting](#46-kpi-reporting)
5. [Business Rules Register](#5-business-rules-register)
6. [Status Transition Diagram](#6-status-transition-diagram)
7. [Notifications Catalogue](#7-notifications-catalogue)
8. [Business Acceptance Criteria Traceability](#8-business-acceptance-criteria-traceability)
9. [Out of Scope](#9-out-of-scope)
10. [Glossary](#10-glossary)
11. [Appendix A — Dataverse Entity Summary](#11-appendix-a--dataverse-entity-summary)

---

## 1. Executive Summary

### 1.1 Business Context

The Immigration Bureau (IB) is a federal agency responsible for processing immigration applications — including visas, work permits, asylum claims, residency, citizenship, and family reunification — and for supporting newcomers to the country. IB is undertaking a programme-wide digital transformation initiative under the platform name **ImmConnect**, built on Microsoft Dynamics 365 Customer Engagement and the Microsoft Power Platform, with Dataverse as the underlying data store.

The Workload Management Module is the **first module** to be delivered under the ImmConnect programme. It directly addresses the operational deficiencies of IB's current manual case coordination processes, which rely on spreadsheets, email chains, shared drives, and weekly manager-compiled Excel reports.

### 1.2 Module Purpose

This Functional Design Document (FDD) defines the precise functional behaviour of the ImmConnect Workload Management Module. It translates the business requirements captured in the BRD into detailed system specifications covering:

- How case records are created, managed, and tracked through their lifecycle
- How cases are automatically assigned to eligible officers using configurable rules
- What officers see on their personal dashboard and how they interact with their workload
- What managers see on the team dashboard and how they manage team performance
- How formal case delegation and SLA-triggered escalation are handled
- What KPI data is surfaced, when, and in what form

### 1.3 Expected Outcomes

Successful delivery of this module will:

- Eliminate 100% of manual case assignment coordination, replacing it with a rules-based automation engine that assigns cases within 2 hours of creation
- Reduce SLA breach rates by at least 70% through real-time monitoring, automated warnings, and proactive escalation
- Give every immigration officer real-time visibility into their own workload and performance KPIs
- Give every team lead and supervisor a live team dashboard, removing the need for weekly Excel report compilation
- Ensure 100% of delegation events are formally recorded and auditable
- Shift the operations team from reactive to proactive management

---

## 2. Scope

### 2.1 In Scope

The following functional areas are fully in scope for this FDD and the associated solution delivery:

| # | Area | Description |
|---|------|-------------|
| 1 | **Case Management** | Creation, update, search, and lifecycle management of case records in Dataverse (`Incident` table, extended) |
| 2 | **Assignment Automation** | Rules-based auto-assignment engine (Power Automate), configurable assignment rules, self-assignment queue, unassigned case alerting |
| 3 | **Officer Dashboard & Self-Service** | Personal model-driven app dashboard: case queue, personal KPIs, SLA warning indicators, period summaries |
| 4 | **Manager Dashboard** | Team-level model-driven app dashboard: officer workload grid, caseload trends, reassignment actions, SLA status view |
| 5 | **Delegation & Escalation** | Formal delegation workflow (custom table `imi_delegation`), SLA-triggered escalation automation, escalation log (`imi_escalationlog`), visual escalation flags |
| 6 | **KPI Reporting** | Embedded real-time dashboards (D365 charts + views), manager KPI export capability |
| 7 | **Security Model** | Dataverse security roles: Immigration Officer, Team Lead/Supervisor, System Administrator |
| 8 | **Notification Engine** | System-generated notifications (Power Automate + D365 notifications) for assignments, SLA alerts, escalations, supervisor messages |
| 9 | **Business Rules & Validation** | All 8 BRules enforced via client-side business rules, server-side plugins, or Power Automate as appropriate |
| 10 | **Audit Trail** | Immutable case history: status changes, assignment changes, notes, and delegation events tracked via D365 Audit + custom activity log |

### 2.2 Out of Scope

See [Section 9](#9-out-of-scope) for the full explicit list.

---

## 3. User Roles & Personas

### 3.1 Role Overview

| Role | Dataverse Security Role | Scope | Primary Touchpoint |
|------|------------------------|-------|--------------------|
| Immigration Officer | `Immigration Officer` | User-level (own records only) | Officer Dashboard, Case Form |
| Team Lead / Supervisor | `Team Lead / Supervisor` | BU-level (all team records) | Manager Dashboard, Case List, Reassignment Panel |
| System Administrator | `System Administrator` (standard D365) | Organisation-level | Admin configuration pages, assignment rule tables |
| Intake Operator *(future)* | To be defined in Phase 2 | User-level | Case creation form |

### 3.2 Persona: Immigration Officer

| Attribute | Detail |
|-----------|--------|
| **Name (illustrative)** | Alex Martins |
| **Role** | Immigration Case Officer |
| **Region** | Region A — Eastern District |
| **Language Skills** | English, French |
| **Specialisation** | Asylum, Family Reunion |
| **Daily Tasks** | Review assigned cases, update statuses, add resolution notes, delegate when on leave |
| **Pain Points (current)** | No visibility into own SLA position; learns about overdue cases from manager emails; must use three separate systems to update a single case |
| **Goals (future state)** | See all assigned cases in one place; receive proactive SLA warnings; formally delegate cases without ad hoc emails; view personal KPIs on demand |
| **Technical Literacy** | Moderate — comfortable with browser-based tools; no training in Power Platform or Dataverse |

**Key User Stories:**

- *"As an Immigration Officer, I want to see all of my assigned cases in one dashboard so that I don't need to check multiple systems."*
- *"As an Immigration Officer, I want to receive an alert when a case I'm working on is approaching its SLA deadline so that I can prioritise it."*
- *"As an Immigration Officer, I want to formally delegate my cases to a colleague when I go on leave so that nothing is missed and there is a record."*

### 3.3 Persona: Team Lead / Supervisor

| Attribute | Detail |
|-----------|--------|
| **Name (illustrative)** | Jordan Okafor |
| **Role** | Regional Team Lead — Eastern District |
| **Responsibilities** | Overseeing 12 officers; managing workload distribution; handling escalations; reporting KPIs to Operations Director |
| **Daily Tasks** | Review team dashboard; reassign overdue cases; review escalation alerts; export weekly KPI summary |
| **Pain Points (current)** | Spends 6–10 hours/week on manual workload coordination; KPI reports require 4–6 hours of Excel work; learns about SLA breaches after the fact |
| **Goals (future state)** | Live team workload view; click-to-reassign cases; receive automated escalation alerts; export KPI report in one click |
| **Technical Literacy** | Moderate to high — experienced with enterprise tools; uses Excel and email heavily |

**Key User Stories:**

- *"As a Team Lead, I want to see every officer's caseload side by side so that I can identify imbalances before they become a problem."*
- *"As a Team Lead, I want to receive an immediate notification when a case is escalated so that I can act on it the same day."*
- *"As a Team Lead, I want to export a KPI summary in a single action so that I can present it at the weekly ops meeting without manual work."*

### 3.4 Persona: System Administrator

| Attribute | Detail |
|-----------|--------|
| **Name (illustrative)** | Sam Chen |
| **Role** | ImmConnect System Administrator |
| **Responsibilities** | Configuring assignment rules; managing officer profiles and skill mappings; adjusting caseload thresholds; maintaining SLA definitions; user provisioning |
| **Key Tasks** | Update officer `imi_maxcaseload` values; amend assignment rule tables; adjust `imi_assignmentthresholdhr` on case types |
| **Technical Literacy** | High — Power Platform and Dynamics 365 administrator |

---

## 4. Functional Areas

---

### 4.1 Case Management

#### 4.1.1 User Story

> *As an Immigration Officer or Team Lead, I want to create, view, update, and search for case records in a single system, with full history and document access, so that I no longer need to coordinate across spreadsheets, email, and shared drives.*

#### 4.1.2 Functional Description

Case records are the central entity of the module. Each case represents one immigration application or matter in progress. Cases are created either manually by an Intake Operator/Officer or via future intake integration. Once created, the case enters the assignment queue and its SLA timer begins immediately (BRule-03).

The case form provides a unified view (BR-02) combining all case attributes, related notes, the activity timeline, document attachments, status history, and delegation/escalation indicators. Officers interact with a simplified view tailored to their permissions; Team Leads see the full form including reassignment controls.

Case searches (BR-03) are available via standard D365 views and Quick Find, configured to search across client name, case ID, case type, and status. Advanced Find remains available to Team Leads and above.

Every status change generates an immutable audit record (BR-04, BRule-08). Status changes are controlled via a Business Process Flow and status reason transitions enforced by client-side business rules and server-side validation.

#### 4.1.3 Field Definitions — `Incident` (Case) Table

| Field Name | Display Label | Type | Values / Constraints | Required | BR |
|---|---|---|---|---|---|
| `title` | Case Title | Single Line Text | Auto-generated: `[CaseType] — [ClientName] — [ReceivedDate]` | Yes | BR-01 |
| `ticketnumber` | Case ID | Auto Number | Format: `IB-{YYYY}-{SEQNUM}` | Yes (system) | BR-03 |
| `customerid` | Client Name | Lookup → Contact | Must reference a Contact record | Yes | BR-01, BR-03 |
| `imi_casetype` | Case Type | Choice | Visa Application, Work Permit, Asylum, Residency, Citizenship, Family Reunion, Urgent | Yes | BR-01, BRule-04 |
| `createdon` | Received Date | Date & Time | System-populated at record creation; read-only | Yes (system) | BR-01, BRule-03 |
| `prioritycode` | Priority | Choice | Low (1), Normal (2), High (3), Urgent (4) — mapped from `imi_casetype`; Urgent cases force Priority = Urgent | Yes | BR-01, BRule-04 |
| `ownerid` | Assigned Officer | Lookup → SystemUser | Updated by assignment engine or manual override | Yes (post-assignment) | BR-01, BR-05 |
| `statuscode` | Status | Status Reason | Active, In Progress, On Hold, Pending Supervisor Review, Resolved, Cancelled | Yes | BR-01, BR-04 |
| `imi_region` | Region | Single Line Text | Populated from creating officer's or client's region; validated against SystemUser `imi_region` | Yes | BR-05 |
| `imi_isescalated` | Is Escalated | Two Options (bool) | Default: No. Set to Yes by escalation flow. | Yes | BR-18 |
| `imi_resolutionnote` | Resolution Note | Multiple Lines Text | Mandatory before status can be set to Resolved (BRule-07) | Conditional | BRule-07 |
| `imi_assignmentthresholdhr` | Assignment Threshold (hrs) | Whole Number | Default: 2. Configurable per case type by Admin (BR-08). | Yes | BR-07, BRule-01 |
| `slainvokedid` | SLA | Lookup → SLA | Populated automatically from matching SLA record | System | BRule-03 |
| `description` | Case Description | Multiple Lines Text | Free text summary of the case | No | BR-02 |
| `casetypecode` | Origin | Choice | Web, Phone, Email, In Person — source of intake | No | BR-01 |

> **Note:** Standard `Incident` fields not listed above (e.g., `contractid`, `productid`) are hidden from IB forms as they are irrelevant to this solution.

#### 4.1.4 Business Rules Enforced

| BRule | Enforcement Point | Mechanism |
|-------|------------------|-----------|
| BRule-03 | Case creation | `createdon` is the SLA start time; SLA entity `slaitem` references `createdon`, not assignment date |
| BRule-04 | Case creation & priority update | Power Automate: if `imi_casetype` = Urgent, set `prioritycode` = Urgent (4) immediately on create/update |
| BRule-07 | Case status change to Resolved | Client-side Business Rule: lock Resolved status if `imi_resolutionnote` is null or empty |
| BRule-08 | All history records | D365 Audit enabled on `Incident`; audit records are system-managed and non-deletable by any role |

#### 4.1.5 UI / Form Description

**Case Main Form** (`Incident` — ImmConnect Case Form):

```
┌─────────────────────────────────────────────────────────────┐
│  CASE HEADER BAR                                            │
│  Case ID: IB-2026-00142  │  Client: Maria Souza            │
│  Type: Asylum            │  Priority: ● HIGH               │
│  Status: In Progress     │  ⚠ ESCALATED (visual flag)      │
├──────────────────────────┬──────────────────────────────────┤
│  CASE DETAILS (tab 1)    │  ACTIVITY TIMELINE (right panel)│
│  • Case Type             │  • Notes (chronological)        │
│  • Priority              │  • Status changes               │
│  • Region                │  • Assignment changes           │
│  • Received Date (RO)    │  • Emails / phone calls         │
│  • Assigned Officer      │  • Delegation events            │
│  • SLA Status indicator  │                                 │
│  • Resolution Note       │                                 │
├──────────────────────────┴──────────────────────────────────┤
│  DELEGATION & ESCALATION (tab 2)                            │
│  • Active delegation record (if any)                       │
│  • Escalation log entries                                   │
├─────────────────────────────────────────────────────────────┤
│  DOCUMENTS (tab 3)                                          │
│  • SharePoint document library integration                  │
│  • Upload / view attachments                                │
└─────────────────────────────────────────────────────────────┘
```

- The **SLA Status indicator** uses the native D365 KPI status control: green (on track), amber (warning — within configurable % of SLA deadline), red (breached).
- The **⚠ ESCALATED** flag is a visible banner (conditional visibility rule: shown when `imi_isescalated` = Yes). It cannot be removed by the Officer — only by a Supervisor following BRule-06.
- **Resolution Note** field becomes highlighted (required visual indicator) when status is moved toward Resolved.
- The **Activity Timeline** is read-only for status-change entries; officers can add new notes at any time.

**Case Views (Model-Driven App):**

| View Name | Columns | Default Filter |
|---|---|---|
| My Active Cases | Case ID, Client, Type, Priority, Received Date, SLA Status, Is Escalated | Owner = Current User; Status ≠ Resolved, Cancelled |
| All Team Cases *(Lead only)* | Case ID, Client, Type, Officer, Priority, Received Date, SLA Status, Is Escalated | Status ≠ Resolved, Cancelled |
| Unassigned Cases | Case ID, Client, Type, Priority, Received Date | Owner = Unassigned Queue |
| Escalated Cases | Case ID, Client, Officer, Escalated At, Is Supervisor Acknowledged | `imi_isescalated` = Yes |
| Cases Approaching SLA | Case ID, Client, Officer, SLA Warning, SLA Deadline | SLA Warning = Nearing Noncompliance or Noncompliant |

---

### 4.2 Assignment Automation

#### 4.2.1 User Story

> *As the system, I want to automatically assign every new case to the most eligible available officer within 2 hours of creation, and notify the team lead if no assignment can be made, so that cases never sit unassigned and officers are always working within fair and manageable limits.*

> *As an Immigration Officer, I want to be able to self-assign cases from the unassigned queue when I have capacity, so that I don't need to wait for a manager to distribute work.*

#### 4.2.2 Functional Description

**Auto-Assignment Engine (BR-05, BRule-01):**

A Power Automate cloud flow is triggered immediately when a new `Incident` record is created in Dataverse. The flow evaluates all active SystemUser records against a ranked set of eligibility criteria:

1. **Regional Match** — officer's `imi_region` must match the case's `imi_region`
2. **Language Requirement** — officer's `imi_languageskills` must include the required language (if specified on case)
3. **Specialisation Match** — officer's `imi_casetypespecialisation` must include the case type
4. **Caseload Capacity** — officer's current active case count must be below their `imi_maxcaseload` threshold (BRule-02)
5. **Urgency Priority** — if `imi_casetype` = Urgent, eligible officers with the lowest current caseload are ranked first (BRule-04)
6. **Availability** — officer must not have an active delegation record indicating they are unavailable

The flow selects the highest-ranked eligible officer and sets `ownerid` on the case. It then triggers an assignment notification to the officer (see Section 7).

If no eligible officer is found within the assignment threshold window (`imi_assignmentthresholdhr`, default: 2 hours), a second scheduled flow fires a team lead notification (BR-07, BRule-01) and adds the case to the unassigned `Queue`.

**Assignment Rules Maintainability (BR-08):**

Assignment rule weights and thresholds are stored in Dataverse configuration records, not hard-coded in flows. The System Administrator can update these via an admin-only model form without any code deployment:

- Officer skill mappings: managed on `SystemUser` via the admin user management area
- Case type priority rules: managed via a custom configuration entity (or environment variable where appropriate)
- Caseload thresholds: managed on `SystemUser.imi_maxcaseload` per officer
- Assignment threshold hours: managed on `Incident.imi_assignmentthresholdhr` default value and per-type configuration

**Self-Assignment Queue (BR-06):**

Officers can navigate to the **Unassigned Cases** view, which surfaces all cases currently in the assignment `Queue`. From this view, an officer can select a case and click **Accept Case** (a custom command bar button). The button triggers a Power Automate flow that:

1. Validates the officer meets the eligibility criteria for that case (same rules as auto-assignment)
2. If eligible: assigns `ownerid` to the officer, removes the case from the queue, and logs the self-assignment in the activity timeline
3. If not eligible: displays an error notification: *"You are not eligible to accept this case. Reason: [eligibility failure reason]."*

#### 4.2.3 Field Definitions — Assignment Configuration

**SystemUser Extended Fields:**

| Field Name | Display Label | Type | Description |
|---|---|---|---|
| `imi_region` | Region | Single Line Text | Officer's assigned region (e.g., "Region A") |
| `imi_languageskills` | Language Skills | Multiple Lines Text | Comma-delimited list (e.g., "English, French, Arabic") |
| `imi_casetypespecialisation` | Case Type Specialisation | Multiple Lines Text | Comma-delimited list of case types officer is qualified for |
| `imi_maxcaseload` | Maximum Caseload | Whole Number | Maximum concurrent active cases for this officer |

**Queue Usage:**

| Queue Name | Purpose | Membership |
|---|---|---|
| `IB Unassigned Cases` | Holds cases pending assignment or self-pick-up | All unassigned Incident records |
| Regional queues (e.g., `IB Region A`) | Optional regional sub-queues | Configured per region by Admin |

#### 4.2.4 Business Rules Enforced

| BRule | Enforcement Point | Mechanism |
|-------|------------------|-----------|
| BRule-01 | 2-hour assignment window | Scheduled Power Automate flow checks for unassigned cases older than `imi_assignmentthresholdhr`; notifies team lead and adds to unassigned queue |
| BRule-02 | Caseload limit check | Auto-assignment flow and self-assignment flow both check current active case count vs. `imi_maxcaseload` before assignment |
| BRule-04 | Urgent case prioritisation | Assignment flow sorts eligible officers by Urgent cases first; if no specialist is available, flow escalates immediately to team lead |
| BRule-05 | Delegation eligibility (see also 4.5) | Self-assignment button flow validates all three eligibility criteria before allowing assignment |

#### 4.2.5 UI / Form Description

**Assignment Admin Panel** (System Administrator only):

- Accessible via the **ImmConnect Admin** sitemap area
- Displays a grid of all `SystemUser` records with officer extended fields editable inline
- Provides a **Caseload Overview** subgrid: officer name, current active case count, max caseload, capacity remaining
- Includes an **Assignment Rule Summary** card showing which rules are active

**Unassigned Cases View** (Officer):

- Prominent "**Available to Claim**" badge per row
- **Accept Case** command bar button (enabled/disabled based on eligibility check)
- Columns: Case ID, Client, Type, Priority, In Queue Since, SLA Status

---

### 4.3 Officer Dashboard & Self-Service

#### 4.3.1 User Story

> *As an Immigration Officer, I want a personal dashboard that shows everything about my current workload — my cases, their SLA status, my performance KPIs — so that I always know where I stand without asking a manager.*

#### 4.3.2 Functional Description

Each Immigration Officer lands on their **personal dashboard** (BR-09) as the default home page of the ImmConnect model-driven app. The dashboard is composed of standard D365 dashboard components (charts, views, and tiles) filtered to the current user and rendered in real time.

**Dashboard Components:**

| Component | Type | Data Source | Description |
|---|---|---|---|
| My Active Cases | List (View) | `Incident` — My Active Cases view | All open cases assigned to the current officer |
| Cases Assigned | KPI Tile | Calculated `Incident` count | Count of all cases assigned to current user in current period |
| Cases Completed | KPI Tile | Calculated `Incident` count | Count of cases set to Resolved by current user in current period |
| Cases Overdue | KPI Tile | Calculated `Incident` count | Count of active cases where SLA status = Noncompliant |
| SLA Warning List | List (View) | `Incident` — Cases Approaching SLA | Cases approaching or past SLA, filtered to current officer |
| Escalated Cases | List (View) | `Incident` — Escalated Cases | `imi_isescalated` = Yes, filtered to current officer |
| Performance Summary | Chart | `Incident` aggregation | Bar chart: assigned vs. completed by week/month (toggle) |

**Period Summaries (BR-10):**

A **Performance Summary** tab on the dashboard allows the officer to toggle between daily, weekly, and monthly views. The underlying data is a D365 chart on the `Incident` entity with date grouping by `createdon`/`modifiedon`. No additional aggregation table is required.

**Notifications (BR-11):**

See [Section 7 — Notifications Catalogue](#7-notifications-catalogue) for full details. Officers receive in-app D365 notifications and (optionally) email notifications for:
- New case assignment
- SLA warning (configurable lead time, default: 24 hours before breach)
- SLA breach
- Supervisor message (manual notification via supervisor)
- Delegation received

#### 4.3.3 Business Rules Enforced

| BRule | Enforcement Point | Mechanism |
|-------|------------------|-----------|
| BRule-07 | Case resolution from dashboard | Resolving a case from the My Active Cases view launches the case form, which enforces the resolution note requirement |
| BRule-08 | Activity timeline on form | D365 Audit + immutable activity timeline; officers cannot delete timeline entries |

#### 4.3.4 UI Description — Officer Dashboard Layout

```
┌──────────────────────────────────────────────────────────────────┐
│  IMMCONNECT — OFFICER DASHBOARD            👤 Alex Martins       │
│  Region: A — Eastern District    |  Last refreshed: Just now    │
├────────────┬────────────┬────────────┬──────────────────────────┤
│ ASSIGNED   │ COMPLETED  │ OVERDUE    │  SLA WARNINGS            │
│    14      │     9      │  ⚠ 2       │  3 cases within 24 hrs   │
│  (this wk) │  (this wk) │  (active)  │  1 case BREACHED         │
├────────────┴────────────┴────────────┴──────────────────────────┤
│  MY ACTIVE CASES                                                  │
│  ┌────────────┬─────────────┬───────┬────────┬──────────────┐   │
│  │ Case ID    │ Client      │ Type  │ Priori.│ SLA Status   │   │
│  ├────────────┼─────────────┼───────┼────────┼──────────────┤   │
│  │ IB-26-0142 │ M. Souza    │ Asylum│ HIGH   │ 🔴 Breached  │   │
│  │ IB-26-0198 │ J. Tremblay │ Visa  │ NORMAL │ 🟡 Warning   │   │
│  │ IB-26-0201 │ A. Hassan   │ Urgnt │ URGENT │ 🟢 On Track  │   │
│  └────────────┴─────────────┴───────┴────────┴──────────────┘   │
├──────────────────────────────────────────────────────────────────┤
│  PERFORMANCE SUMMARY        [Daily] [Weekly ✓] [Monthly]        │
│  ████████░░  Assigned: 14  ██████░░░░  Completed: 9            │
│  (bar chart by week — last 4 weeks)                              │
└──────────────────────────────────────────────────────────────────┘
```

- Dashboard is **user-scoped**: officers see only their own data. The security role enforces record-level access.
- **Period toggle** (Daily/Weekly/Monthly) is a dashboard parameter that filters the chart date range.
- Escalated cases display a red banner label. Clicking opens the full case form.

---

### 4.4 Manager Dashboard

#### 4.4.1 User Story

> *As a Team Lead, I want a single screen that shows me the entire team's workload in real time — who has too many cases, which cases are approaching or past SLA, and where I need to act — so that I can manage proactively instead of reactively.*

#### 4.4.2 Functional Description

The **Manager Dashboard** is the default home page for Team Lead / Supervisor users. It is BU-scoped: the logged-in supervisor sees all cases and officer data within their Business Unit (their regional team). It does not display data from other BUs unless an explicit supervisor override is granted (BAC-07).

**Dashboard Components:**

| Component | Type | Data Source | Description |
|---|---|---|---|
| Team Workload Grid | List (View) | `Incident` — All Team Cases | All open cases with officer, type, priority, SLA status |
| Officer Caseload Summary | Chart | `Incident` aggregation by `ownerid` | Bar chart: active case count per officer; max caseload line overlay |
| Overdue Cases | List (View) | `Incident` — Cases Approaching SLA | Cases where SLA = Noncompliant, filtered to BU |
| Escalated Cases | List (View) | `Incident` — Escalated Cases | All `imi_isescalated` = Yes cases in BU |
| Workload Volume Trend | Chart | `Incident` aggregation by week | Open/Completed/Overdue by week — last 8 weeks |
| Unassigned Cases | List (View) | Queue — IB Unassigned Cases | Cases not yet assigned to any officer |

**Reassignment (BR-13):**

From the Team Workload Grid, the supervisor can select any case row and click **Reassign Case** (custom command bar button). A lookup dialog opens allowing the supervisor to select the new officer. On confirmation:

1. `ownerid` is updated on the case
2. A "Reassigned by [Supervisor Name] to [New Officer Name]" entry is appended to the case activity timeline (immutable — BRule-08)
3. The new officer receives a new-assignment notification
4. The original officer receives a "case reassigned" notification

**SLA Visibility (BR-15):**

The **Overdue Cases** view and the **Cases Approaching SLA** view are both surfaced on the Manager Dashboard. The SLA KPI status control on each row uses the native D365 SLA status colour coding (green/amber/red) for immediate visual recognition.

#### 4.4.3 Business Rules Enforced

| BRule | Enforcement Point | Mechanism |
|-------|------------------|-----------|
| BRule-02 | Reassignment caseload check | Reassignment flow checks new officer's caseload before confirming; warns supervisor if limit would be exceeded (allows override with confirmation) |
| BRule-06 | Escalation de-escalation | De-escalation of a case requires supervisor to enter a resolution note on the `imi_escalationlog` record and acknowledge; only then is `imi_isescalated` set to No |
| BRule-08 | Reassignment audit | Reassignment event appended to activity timeline; not deletable |

#### 4.4.4 UI Description — Manager Dashboard Layout

```
┌───────────────────────────────────────────────────────────────────┐
│  IMMCONNECT — MANAGER DASHBOARD           👤 Jordan Okafor, Lead  │
│  Team: Eastern District — Region A   |  Last refreshed: Live      │
├──────────────┬──────────────┬──────────────┬──────────────────────┤
│ TOTAL OPEN   │ COMPLETED    │ OVERDUE      │ ESCALATED            │
│     47       │     31       │   ⚠ 6        │  🔴 3                │
│   (team)     │  (this wk)   │   (active)   │  (unacknowledged)    │
├──────────────┴──────────────┴──────────────┴──────────────────────┤
│  OFFICER WORKLOAD                    [Reassign Case ▼]            │
│  ┌───────────────┬──────────┬───────────┬─────────┬───────────┐   │
│  │ Officer       │ Assigned │ Completed │ Overdue │ SLA Warn. │   │
│  ├───────────────┼──────────┼───────────┼─────────┼───────────┤   │
│  │ Alex Martins  │  14 / 15 │     9     │    2    │     1     │   │
│  │ Priya Nair    │  11 / 15 │    12     │    0    │     0     │   │
│  │ Tom Yılmaz    │  15 / 15 │     8     │ ⚠ 4    │     2     │   │  ← AT LIMIT
│  └───────────────┴──────────┴───────────┴─────────┴───────────┘   │
├───────────────────────────────────────────────────────────────────┤
│  WORKLOAD VOLUME TREND (last 8 weeks)                             │
│  ── Open  ── Completed  ── Overdue                                │
│  (line chart — all three series)                                   │
├───────────────────────────────────────────────────────────────────┤
│  ESCALATED / OVERDUE CASES                   [Export KPI ▼]       │
│  IB-26-0142 │ M. Souza │ Asylum │ Alex M. │ 🔴 Breached +2 days  │
│  IB-26-0155 │ K. Patel │ Asylum │ Tom Y.  │ 🔴 Breached +1 day   │
└───────────────────────────────────────────────────────────────────┘
```

- Officers at or near their `imi_maxcaseload` are highlighted in the grid with a warning indicator.
- The **Export KPI** button (see Section 4.6) is surfaced on the Manager Dashboard command bar.

---

### 4.5 Delegation & Escalation

#### 4.5.1 User Story

> *As an Immigration Officer going on leave, I want to formally delegate my cases to an eligible colleague so that the delegation is recorded, my manager can see it, and nothing falls through the cracks.*

> *As the system, I want to automatically escalate cases that pass their SLA threshold to the responsible supervisor with a notification, so that overdue cases are never silently missed.*

#### 4.5.2 Functional Description — Delegation

**Delegation Initiation (BR-16):**

From the case form or the My Active Cases view, an officer selects one or more cases and clicks **Delegate Case(s)**. A dialog form opens:

1. Officer selects the **Delegate To** (Lookup → SystemUser within same BU)
2. Officer enters a **Reason** (e.g., "Annual leave 24–30 June 2026")
3. System performs eligibility validation against BRule-05:
   - Receiving officer is not on leave (no active delegation out)
   - Receiving officer's active case count + delegated cases ≤ `imi_maxcaseload`
   - Receiving officer's `imi_casetypespecialisation` includes the case type
   - Receiving officer's `imi_region` matches the case's region
4. If all checks pass: an `imi_delegation` record is created, `ownerid` on each case is updated to the receiving officer, and notifications are sent.
5. If any check fails: a clear inline error message is shown per failed criterion. The delegation is blocked.

**Delegation Record (`imi_delegation`):**

| Field | Display Label | Type | Description |
|-------|---------------|------|-------------|
| `imi_name` | Delegation Name | Single Line Text | Auto-generated: `Delegation — [CaseID] — [Date]` |
| `imi_CaseId` | Case | Lookup → Incident | The delegated case |
| `imi_DelegatedFromUserId` | Delegated From | Lookup → SystemUser | The officer delegating |
| `imi_DelegatedToUserId` | Delegated To | Lookup → SystemUser | The officer receiving the case |
| `imi_reason` | Reason | Multiple Lines Text | Officer's stated reason for delegation |
| `imi_delegatedat` | Delegated At | Date & Time | Auto-populated at record creation |
| `imi_isactive` | Is Active | Two Options | Yes while delegation is active; set to No when officer returns and re-claims |

> **BRule-08 note:** `imi_delegation` records are immutable once created. They may be deactivated (via `imi_isactive` = No) but never deleted.

**Delegation Return:**

When the officer returns, the supervisor or officer can click **Return Cases** to set `imi_isactive` = No on the delegation records and optionally reassign cases back.

#### 4.5.3 Functional Description — Escalation

**Automatic SLA-Triggered Escalation (BR-17):**

A Power Automate cloud flow monitors `SLAKPIInstance` records. When a KPI instance transitions to **Noncompliant** (SLA breached):

1. The flow checks whether `imi_isescalated` on the associated `Incident` is already Yes (idempotency guard)
2. If not yet escalated:
   - Sets `imi_isescalated` = Yes on the `Incident`
   - Creates an `imi_escalationlog` record (see fields below)
   - Identifies the supervisor of the assigned officer (via `SystemUser.ParentSystemUserId` or `Team` membership)
   - Sends an escalation notification to the supervisor (in-app + email)
   - Updates the case status to `Pending Supervisor Review`

**Escalation Log Record (`imi_escalationlog`):**

| Field | Display Label | Type | Description |
|-------|---------------|------|-------------|
| `imi_name` | Escalation Name | Single Line Text | Auto-generated: `Escalation — [CaseID] — [Date]` |
| `imi_CaseId` | Case | Lookup → Incident | The escalated case |
| `imi_EscalatedToUserId` | Escalated To | Lookup → SystemUser | The supervisor receiving the escalation |
| `imi_escalatedat` | Escalated At | Date & Time | Auto-populated at escalation time |
| `imi_issupervisoracknowledged` | Supervisor Acknowledged | Two Options | Default: No; set to Yes by supervisor action |
| `imi_acknowledgedat` | Acknowledged At | Date & Time | Auto-populated when supervisor acknowledges |
| `imi_resolutionnote` | Resolution Note | Multiple Lines Text | Required before de-escalation (BRule-06) |

**De-escalation (BRule-06):**

From the case form (Delegation & Escalation tab), the supervisor sees a **Acknowledge & Resolve Escalation** button. Clicking it opens a dialog requiring:
1. A mandatory **Resolution Note** entry
2. Supervisor confirms acknowledgement

On confirmation:
- `imi_issupervisoracknowledged` = Yes
- `imi_acknowledgedat` = current datetime
- `imi_resolutionnote` is saved
- `imi_isescalated` on the `Incident` is set to No
- The escalated visual flag is removed from both officer and manager dashboards

> A supervisor **cannot** de-escalate without completing both the resolution note and the acknowledgement checkbox. This is enforced by both client-side Business Rule and server-side plugin validation.

#### 4.5.4 Business Rules Enforced

| BRule | Enforcement Point | Mechanism |
|-------|------------------|-----------|
| BRule-05 | Delegation initiation | Power Automate flow validates all three eligibility criteria before creating `imi_delegation` record; returns specific error if failed |
| BRule-06 | Escalation de-escalation | Client-side Business Rule + server-side validation: resolution note + acknowledgement required before `imi_isescalated` can be set to No |
| BRule-08 | Delegation + escalation records | `imi_delegation` and `imi_escalationlog` records are never deleted; only deactivated |

#### 4.5.5 UI / Form Description

**Delegate Case Dialog:**
- Triggered from command bar button on case form or My Active Cases view
- Fields: Delegate To (lookup, filtered to same BU), Reason (required multiline text)
- Inline eligibility validation error messages per criterion
- Confirm / Cancel buttons

**Escalation Flag (Visual — BR-18):**
- On the **Officer Dashboard**: escalated cases appear in a dedicated "Escalated" list view section with a red badge
- On the **Manager Dashboard**: escalated cases surface in the Escalated Cases view and are highlighted in red in the Team Workload Grid
- On the **Case Form**: a prominent amber/red banner: *"⚠ This case has been escalated. Supervisor acknowledgement required."*
- Flag persists until BRule-06 de-escalation conditions are met

---

### 4.6 KPI Reporting

#### 4.6.1 User Story

> *As a Team Lead, I want to view real-time KPI dashboards and export a formatted summary with a single click, so that I can present accurate operational data at the weekly review without spending hours compiling spreadsheets.*

#### 4.6.2 Functional Description

**Real-Time KPI Dashboard (BR-19, BR-20):**

KPI data is drawn directly from Dataverse in real time using D365 native charts and views. No intermediate aggregation table or nightly batch process is used. All charts auto-refresh on dashboard load and can be manually refreshed.

**KPI Dashboard Sections:**

| KPI | Visual | Dimensions | Period Support |
|-----|--------|-----------|----------------|
| Cases Assigned per Officer | Clustered bar chart | X: Officer Name; Y: Count | Daily / Weekly / Monthly toggle |
| Cases Completed per Officer | Clustered bar chart | X: Officer Name; Y: Count | Daily / Weekly / Monthly toggle |
| Average Processing Time per Case Type | Bar chart | X: Case Type; Y: Avg. days (createdon → resolvedon) | All time / by period |
| Overdue Case Count | KPI tile + list | Filtered count of SLA Noncompliant cases | Current |
| Cases by Status | Donut chart | Segments: Active, In Progress, On Hold, Pending Supervisor Review, Resolved, Cancelled | Current |
| Workload Volume Trend | Line chart | Series: Open, Completed, Overdue; X: Week number | Last 8 weeks |

**KPI Export (BR-21):**

The **Export KPI** button on the Manager Dashboard command bar triggers an **Advanced Find** export configured for the KPI Summary view. It produces an Excel (.xlsx) file containing the current team KPI data set:
- Officer name, cases assigned (period), cases completed (period), overdue count, average processing time
- The export respects the active period filter (default: current week)
- No manual data compilation is required — all data is live from Dataverse

> Implementation note: The export leverages D365's native **Export to Excel — Static Snapshot** feature configured against a pre-built KPI Summary view. The view is locked to Team Lead / Supervisor role access.

#### 4.6.3 Business Rules Enforced

| BRule | Notes |
|-------|-------|
| BRule-08 | KPI data is derived from immutable case history; since records cannot be deleted, KPI retrospective accuracy is guaranteed |

#### 4.6.4 UI Description — KPI Reporting Area

- Accessible via the **KPI Reports** sitemap area (Team Lead role and above)
- Top filter bar: Period selector (Daily / Weekly / Monthly) + Officer filter (default: All) + Date range picker
- Charts render inline on the dashboard page
- **Export KPI** button: top-right of dashboard header
- Export produces a formatted Excel workbook with a timestamp in the filename: `ImmConnect_KPI_[TeamName]_[YYYY-MM-DD].xlsx`

---

## 5. Business Rules Register

| ID | Business Rule | Description | Enforcement Point | Mechanism | Exception Handling |
|----|---------------|-------------|-------------------|-----------|-------------------|
| **BRule-01** | 2-Hour Assignment Window | Every case must be assigned to an officer within 2 hours of creation. If auto-assignment fails, flag to team lead immediately. | Post-case creation (scheduled flow) | Power Automate scheduled flow checks `createdon` + `imi_assignmentthresholdhr`; if unassigned after threshold → notify team lead + add to queue | If no eligible officer exists in the entire BU: case is flagged as **Critical Unassigned** and an urgent notification is sent to the BU supervisor. Administrator must either adjust officer capacity or manually override. |
| **BRule-02** | Officer Caseload Limit | An officer's active caseload must not exceed their configured maximum threshold (`imi_maxcaseload`). | Assignment (auto and self-assign flows), reassignment | Power Automate eligibility check before any assignment or reassignment action | Supervisor can override the limit during manual reassignment with a confirmation dialog. Override is logged in the case activity timeline. |
| **BRule-03** | SLA Timer Starts at Creation | SLA timers begin at `createdon` on the `Incident` record, not at the assignment date. | SLA entity configuration (Dataverse) | SLA `slaitem` is configured with applicable from = `createdon` (not `ownerid` set date) | No exception permitted. SLA timer is system-managed and cannot be manually reset. Only a System Administrator can deactivate an SLA instance (requires audit justification). |
| **BRule-04** | Urgent Case Priority | Cases of type "Urgent" must be prioritised above all others in the assignment queue. | Case creation / case type update | Power Automate: on create/update where `imi_casetype` = Urgent → set `prioritycode` = 4 (Urgent); assignment flow sorts by priority descending | If no officer is available for an Urgent case: team lead is notified immediately (not after the 2-hour threshold) and the case is placed at the top of the unassigned queue. |
| **BRule-05** | Delegation Eligibility | Delegation is only valid if the receiving officer is available, within caseload limits, and meets skill/region requirements. | Delegation initiation | Power Automate delegation flow validates: (1) no active outbound delegation, (2) caseload capacity, (3) specialisation match, (4) region match — all four must pass | If any check fails, delegation is blocked and a specific per-criterion error message is shown. Officer must select a different delegate or contact the supervisor to override. |
| **BRule-06** | Escalation De-escalation Requires Supervisor Action | An escalated case cannot be de-escalated without supervisor acknowledgement and a recorded resolution note. | `imi_isescalated` field update on `Incident` | Client-side Business Rule (locks `imi_isescalated` field from direct edit) + server-side plugin validates that `imi_escalationlog.imi_issupervisoracknowledged` = Yes and `imi_resolutionnote` is not null before allowing `imi_isescalated` = No | No exception. If a System Administrator needs to de-escalate for data correction purposes, this must be performed via a support process with a separate audit log entry. |
| **BRule-07** | Resolution Note Mandatory to Close | Officers cannot set a case status to Resolved without providing a mandatory resolution note in `imi_resolutionnote`. | Case status change to Resolved | Client-side Business Rule: if `statuscode` → Resolved and `imi_resolutionnote` is null/empty → show error and lock status save | If an officer needs to close a case without a note (e.g., duplicate case): a supervisor must add the resolution note or the case must be set to Cancelled (with a reason). Cancelled status also requires a one-line reason note. |
| **BRule-08** | Case History Records are Immutable | Case history records (status changes, notes, assignments, delegations, escalation logs) cannot be deleted. | All case history entity operations | D365 Audit enabled on `Incident`, `imi_delegation`, `imi_escalationlog`; no Delete privilege granted on any security role for these entities or audit records | Only a Global Administrator can purge audit logs (per system retention policy). Any purge must be documented separately as a data governance action, not a routine operation. |

---

## 6. Status Transition Diagram

### 6.1 Case Status Lifecycle

The following diagram shows all valid status transitions for a case (`Incident.statuscode`):

```mermaid
stateDiagram-v2
    [*] --> Active : Case created (auto or manual)

    Active --> InProgress : Officer accepts / begins work
    Active --> Cancelled : Intake error — case not valid

    InProgress --> OnHold : Awaiting applicant response\nor additional documents
    InProgress --> PendingSupervisorReview : SLA breached → auto-escalated
    InProgress --> Resolved : Officer completes case\n+ adds resolution note (BRule-07)
    InProgress --> Cancelled : Case withdrawn by applicant

    OnHold --> InProgress : Awaiting item received\nor hold period expired
    OnHold --> PendingSupervisorReview : SLA breached while On Hold

    PendingSupervisorReview --> InProgress : Supervisor acknowledges escalation\n+ records resolution note (BRule-06)
    PendingSupervisorReview --> Resolved : Supervisor directly resolves
    PendingSupervisorReview --> Cancelled : Supervisor cancels case

    Resolved --> [*]
    Cancelled --> [*]
```

### 6.2 Status Definitions

| Status | Status Reason | Description | Who Can Set |
|--------|--------------|-------------|-------------|
| **Active** | New | Case created, not yet picked up by an officer | System (on create) |
| **Active** | Assigned | Case auto-assigned or self-assigned to an officer | Assignment engine / Officer |
| **In Progress** | In Review | Officer is actively working on the case | Officer |
| **On Hold** | Awaiting Response | Case paused pending applicant action or documents | Officer |
| **On Hold** | Administrative Hold | Case paused for internal administrative reasons | Team Lead |
| **Pending Supervisor Review** | Escalated | SLA breached; case escalated to supervisor | System (escalation flow) |
| **Resolved** | Case Completed | Case fully resolved; resolution note mandatory | Officer / Team Lead |
| **Cancelled** | Duplicate | Duplicate case — closed without processing | Officer / Team Lead |
| **Cancelled** | Withdrawn | Applicant withdrew the case | Officer / Team Lead |
| **Cancelled** | Invalid | Case created in error | Team Lead |

### 6.3 Transition Rules

- **Active → In Progress**: Only when the `ownerid` is set (assigned to a specific user, not a queue)
- **Any → Resolved**: `imi_resolutionnote` must be non-empty (BRule-07)
- **Any → Cancelled**: A cancellation reason must be selected (required field on Cancelled status reason)
- **Pending Supervisor Review → In Progress**: Only possible after `imi_escalationlog.imi_issupervisoracknowledged` = Yes (BRule-06)
- **Resolved / Cancelled → Any**: Status cannot be re-opened once terminal. A new linked case must be created if re-opening is needed.

---

## 7. Notifications Catalogue

All notifications are delivered via **D365 in-app notifications** (the bell icon) as the primary channel. Email notifications are sent as a secondary channel for high-priority events. Power Automate flows handle all notification delivery.

| ID | Event Trigger | Recipient(s) | Channel | Message Summary | Priority | BR |
|----|--------------|--------------|---------|-----------------|----------|----|
| **N-01** | Case auto-assigned to officer | Assigned Officer | In-App + Email | "A new case has been assigned to you: [CaseID] — [CaseType] — [ClientName]. SLA deadline: [date]." | High | BR-05, BR-11 |
| **N-02** | Case self-assigned from queue | Self-assigning Officer | In-App | "You have accepted case [CaseID]. SLA is active. Deadline: [date]." | Normal | BR-06, BR-11 |
| **N-03** | Case reassigned by supervisor | New Assigned Officer | In-App + Email | "Case [CaseID] has been reassigned to you by [Supervisor Name]. Please review." | High | BR-13, BR-11 |
| **N-04** | Case reassigned away from officer | Previous Officer | In-App | "Case [CaseID] has been reassigned to [New Officer Name] by [Supervisor Name]." | Normal | BR-13 |
| **N-05** | SLA warning (approaching deadline) | Assigned Officer | In-App + Email | "⚠ SLA Warning: Case [CaseID] is approaching its deadline. Due: [date/time]. Please take action." | High | BR-11, BR-15 |
| **N-06** | SLA breached (noncompliant) | Assigned Officer + Team Lead | In-App + Email | "🔴 SLA Breached: Case [CaseID] has exceeded its SLA. Supervisor has been notified." | Urgent | BR-11, BR-15, BR-17 |
| **N-07** | Case unassigned past threshold | Team Lead | In-App + Email | "⚠ Unassigned Case Alert: Case [CaseID] has been unassigned for [X] hours. Immediate action required." | Urgent | BR-07, BRule-01 |
| **N-08** | Case escalated (SLA breach) | Supervisor / Team Lead | In-App + Email | "🔴 Escalation: Case [CaseID] — [ClientName] has been escalated due to SLA breach. Your review is required." | Urgent | BR-17, BR-18 |
| **N-09** | Delegation received | Receiving Officer | In-App + Email | "Case [CaseID] has been delegated to you by [Officer Name]. Reason: [reason]. Active from: [date]." | High | BR-16, BR-11 |
| **N-10** | Delegation completed / returned | Original Officer + Team Lead | In-App | "Delegation for case [CaseID] has ended. Case has been returned to [Officer Name]." | Normal | BR-16 |
| **N-11** | Escalation acknowledged by supervisor | Assigned Officer | In-App | "Escalation on case [CaseID] has been acknowledged by [Supervisor Name]. Resolution note: [excerpt]." | Normal | BR-17, BRule-06 |
| **N-12** | Supervisor message (manual) | Target Officer | In-App + Email | "[Supervisor Name]: [message text]" | Normal | BR-11 |
| **N-13** | Urgent case created (no eligible officer) | Team Lead | In-App + Email | "🚨 Urgent Unassigned: Urgent case [CaseID] could not be auto-assigned. Immediate intervention required." | Urgent | BRule-01, BRule-04 |

### 7.1 Notification Configuration Notes

- **SLA Warning lead time** (N-05): configurable by System Administrator. Default: 24 hours before SLA deadline. Stored as an environment variable: `imi_slawarningadvancehrs`.
- **Email opt-out**: In-app notifications (N-01 through N-13) are always delivered and cannot be disabled by the user. Email notifications can be toggled in the user's personal settings (except for Urgent-priority notifications N-06, N-07, N-08, N-13, which always send email regardless).
- **Notification deduplication**: Flows include a 1-hour deduplication guard to prevent notification storms (e.g., N-05 will not re-fire for the same case within a 1-hour window).

---

## 8. Business Acceptance Criteria Traceability

The following table maps each Business Acceptance Criterion (BAC) to the Business Requirements (BRs) it validates and the functional section(s) that deliver the behaviour.

| BAC ID | Acceptance Criterion | Validated By (BR IDs) | Business Rules | FDD Section(s) |
|--------|---------------------|----------------------|---------------|---------------|
| **BAC-01** | A newly created case is automatically assigned to an eligible officer within 2 hours without manager intervention | BR-05, BR-07 | BRule-01, BRule-02, BRule-03, BRule-04 | 4.2 Assignment Automation |
| **BAC-02** | An officer can log in and see all their assigned cases, current KPIs, and any SLA warnings from a single dashboard | BR-02, BR-09, BR-10, BR-11 | BRule-07, BRule-08 | 4.1 Case Management, 4.3 Officer Dashboard |
| **BAC-03** | A manager can view the full team workload, reassign a case, and see a workload volume trend — all from one screen | BR-12, BR-13, BR-14, BR-15 | BRule-02, BRule-08 | 4.4 Manager Dashboard |
| **BAC-04** | A case that passes its SLA threshold without resolution is automatically escalated to the supervisor with a notification | BR-17, BR-18 | BRule-03, BRule-06 | 4.5 Delegation & Escalation, Section 7 (N-06, N-08) |
| **BAC-05** | An officer can formally delegate cases to a colleague; the delegation is recorded and visible in the audit trail | BR-16 | BRule-05, BRule-08 | 4.5 Delegation & Escalation |
| **BAC-06** | A manager can export a weekly KPI summary without compiling any data manually | BR-19, BR-20, BR-21 | BRule-08 | 4.6 KPI Reporting |
| **BAC-07** | Officers in Region A cannot view or access cases assigned to Region B without explicit supervisor override | — (security model) | — | Section 3 (Security Roles), implicit throughout all functional areas |

### 8.1 Full BR Coverage Verification

The table below confirms every Business Requirement (BR-01 through BR-21) is addressed by at least one BAC:

| BR ID | Requirement Summary | BAC | FDD Section |
|-------|---------------------|-----|-------------|
| BR-01 | Create and manage case records | BAC-01, BAC-02 | 4.1 |
| BR-02 | Unified case view | BAC-02 | 4.1 |
| BR-03 | Case search | BAC-02 | 4.1 |
| BR-04 | Status audit trail | BAC-02, BAC-05 | 4.1 |
| BR-05 | Auto-assignment with eligibility rules | BAC-01 | 4.2 |
| BR-06 | Officer self-assignment from queue | BAC-01 | 4.2 |
| BR-07 | Unassigned case alert to team lead | BAC-01 | 4.2 |
| BR-08 | Admin-maintainable assignment rules | BAC-01 | 4.2 |
| BR-09 | Officer personal dashboard | BAC-02 | 4.3 |
| BR-10 | Period performance summaries | BAC-02 | 4.3 |
| BR-11 | Real-time officer notifications | BAC-02, BAC-04 | 4.3, Section 7 |
| BR-12 | Team-level manager dashboard | BAC-03 | 4.4 |
| BR-13 | Manager reassignment from dashboard | BAC-03 | 4.4 |
| BR-14 | Workload volume summary and trend | BAC-03 | 4.4 |
| BR-15 | SLA status visibility for managers | BAC-03, BAC-04 | 4.4 |
| BR-16 | Formal case delegation | BAC-05 | 4.5 |
| BR-17 | Automatic SLA escalation | BAC-04 | 4.5 |
| BR-18 | Visual escalation flag on dashboards | BAC-04 | 4.5 |
| BR-19 | Visual KPI dashboards | BAC-06 | 4.6 |
| BR-20 | Real-time KPI data | BAC-06 | 4.6 |
| BR-21 | KPI export for weekly review | BAC-06 | 4.6 |

---

## 9. Out of Scope

The following items are **explicitly excluded** from this module and this FDD. Inclusion in a future phase must be separately scoped and approved.

| # | Out-of-Scope Item | Notes |
|---|-------------------|-------|
| OS-01 | Applicant self-service portal and online application intake | Phase 2 — separate workstream |
| OS-02 | Integration with external identity or immigration databases (e.g., national identity registries) | Phase 2 — requires separate technical design and security review |
| OS-03 | Automated document parsing, OCR, or AI-based application assessment | Future phase — requires AI Builder or Azure Cognitive Services scoping |
| OS-04 | Payroll, HR, or rostering system integration | Not in ImmConnect scope |
| OS-05 | Native mobile application (iOS/Android) | The solution is browser-responsive only; no dedicated mobile app |
| OS-06 | Power BI workspace deployment or external BI reporting | Reporting is limited to embedded D365 dashboards and Excel export |
| OS-07 | Multi-tenant or multi-bureau deployment | This design covers one IB tenancy only |
| OS-08 | Automated SLA timer suspension during public holidays or office hours | SLA timers run continuously (24/7) in Phase 1; business-hours SLA is a Phase 2 consideration |
| OS-09 | Case intake from email (e.g., auto-case creation from incoming email) | Phase 2 — requires email router / advanced mailbox configuration |
| OS-10 | Video or chat integration for officer-applicant communication | Out of scope for this module |
| OS-11 | Officer leave management (approval, roster scheduling) | Leave status is manually updated on the officer profile in Phase 1 |
| OS-12 | Automated skill gap analysis or training recommendations | Out of scope |

---

## 10. Glossary

| Term | Definition |
|------|-----------|
| **ImmConnect** | The name of the Immigration Bureau's new digital platform built on Microsoft Dynamics 365 and Power Platform |
| **Case** | A Dataverse `Incident` record representing one immigration application or matter being managed by IB |
| **SLA (Service Level Agreement)** | A defined timeframe within which a case must reach a resolution; managed via the Dataverse SLA entity |
| **SLA Noncompliant** | The status of an `SLAKPIInstance` where the case has exceeded its defined SLA deadline without resolution |
| **Assignment Automation Engine** | The Power Automate cloud flow that assigns cases to eligible officers automatically upon case creation |
| **Delegation** | A formal, recorded transfer of case responsibility from one officer to another (`imi_delegation` record) |
| **Escalation** | The automatic promotion of an overdue case to the officer's supervisor, triggered by SLA breach (`imi_escalationlog` record) |
| **KPI (Key Performance Indicator)** | A measurable operational metric (e.g., cases completed per officer per week) surfaced on dashboards |
| **Officer Dashboard** | The personal model-driven app dashboard for Immigration Officers showing their case queue and personal KPIs |
| **Manager Dashboard** | The team-level model-driven app dashboard for Team Leads showing officer workload and team KPIs |
| **BU (Business Unit)** | A Dataverse organisational unit representing a team or regional group; security role access is scoped to the BU |
| **Queue** | A Dataverse Queue entity used to hold unassigned cases for the self-assignment workflow |
| **Urgency / Urgent** | A specific value of `imi_casetype` that triggers priority treatment in assignment and notifications |
| **Business Rule** | A configurable client-side or server-side validation enforcing a specific constraint on data entry or status transitions |
| **Power Automate** | Microsoft's cloud workflow automation platform used to implement all background automation in this solution |
| **imi_** | Publisher prefix for all custom fields and tables in the `ImmigrationScenario` Dataverse solution |

---

## 11. Appendix A — Dataverse Entity Summary

This appendix summarises all Dataverse entities used in the solution, their type, and primary purpose.

| Entity (Logical Name) | Display Name | Type | Primary Use in This Module |
|-----------------------|-------------|------|---------------------------|
| `incident` | Case | OOB — Extended | Core case record; case lifecycle management |
| `systemuser` | User / Officer | OOB — Extended | Officer profile; assignment eligibility data |
| `queue` | Queue | OOB | Unassigned case holding area |
| `queueitem` | Queue Item | OOB | Links case record to queue |
| `sla` | SLA | OOB | SLA definition per case type |
| `slaitem` | SLA Item | OOB | Individual KPI rule within an SLA |
| `slakpiinstance` | SLA KPI Instance | OOB | Per-case SLA timer and status tracker |
| `team` | Team | OOB | Regional/programme grouping of officers |
| `imi_delegation` | Delegation | **Custom** | Delegation event record |
| `imi_escalationlog` | Escalation Log | **Custom** | Escalation event record |

### A.1 Key Relationships

```
Incident (Case)
  ├── ownerid ──────────────→ SystemUser (Assigned Officer)
  ├── customerid ───────────→ Contact (Applicant / Client)
  ├── slainvokedid ─────────→ SLA
  ├── [1:N] SLAKPIInstance ─→ per-case SLA timers
  ├── [1:N] imi_delegation ─→ delegation records for this case
  └── [1:N] imi_escalationlog → escalation records for this case

imi_delegation
  ├── imi_CaseId ───────────→ Incident
  ├── imi_DelegatedFromUserId → SystemUser
  └── imi_DelegatedToUserId ─→ SystemUser

imi_escalationlog
  ├── imi_CaseId ───────────→ Incident
  └── imi_EscalatedToUserId ─→ SystemUser (Supervisor)

SystemUser
  └── ParentSystemUserId ───→ SystemUser (Supervisor — for escalation routing)
```

### A.2 Security Role Access Matrix

| Entity | Immigration Officer | Team Lead / Supervisor | System Administrator |
|--------|--------------------|-----------------------|---------------------|
| `incident` | Read/Write (User scope — own cases) | Read/Write (BU scope — team cases) | Read/Write (Org scope) |
| `systemuser` | Read (limited — own profile) | Read (BU scope) | Read/Write (Org scope) |
| `queue` / `queueitem` | Read/Write (participate in queue) | Read/Write (BU scope) | Full |
| `sla` / `slaitem` / `slakpiinstance` | Read | Read/Write | Full |
| `imi_delegation` | Create/Read (own) | Read/Write (BU scope) | Full |
| `imi_escalationlog` | Read (own cases) | Read/Write (BU scope) | Full |
| `team` | Read | Read/Write | Full |

> **BAC-07 enforcement:** The Immigration Officer security role is scoped to **User** level on `incident`, meaning an officer in Region A cannot read or modify cases owned by users in a different BU (Region B). Supervisor override is granted by a Team Lead temporarily elevating a user's access via a manual team membership addition, which is logged.

---

*This document is a living deliverable. All future changes must be versioned, dated, and reviewed by the Product Owner before implementation. Do not modify this document without updating the Revision History table at the top.*

*ImmConnect FDD v1.0 — Immigration Bureau — June 2026*
