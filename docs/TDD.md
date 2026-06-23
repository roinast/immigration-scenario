# Technical Design Document
## ImmConnect Workload Management Module
### Immigration Bureau (IB) — Microsoft Dynamics 365 / Power Platform

---

| Field        | Value                                                          |
|--------------|----------------------------------------------------------------|
| **Document Title** | ImmConnect Workload Management Module — Technical Design Document |
| **Version**  | 1.0.0                                                          |
| **Date**     | 2026-06-23                                                     |
| **Authors**  | ImmConnect Dev Team                                            |
| **Reviewers**| Immigration Bureau IT Governance, Power Platform CoE          |
| **Status**   | Draft — Under Review                                           |
| **Environment** | https://ccenter.crm.dynamics.com/                         |
| **Solution** | `ImmigrationScenario`                                         |
| **Publisher Prefix** | `imi`                                                |

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Solution & Publisher](#2-solution--publisher)
3. [Data Model](#3-data-model)
4. [Power Automate Flows](#4-power-automate-flows)
5. [Security Architecture](#5-security-architecture)
6. [Views & Dashboards](#6-views--dashboards)
7. [Integration Points](#7-integration-points)
8. [Non-Functional Requirements](#8-non-functional-requirements)
9. [Deployment Guide](#9-deployment-guide)
10. [Known Issues & Decisions](#10-known-issues--decisions)

---

## 1. Architecture Overview

### 1.1 Purpose

The ImmConnect Workload Management Module automates case intake, officer assignment, delegation, escalation, and SLA enforcement for the Immigration Bureau. It is built entirely on the Microsoft Power Platform (Dataverse, Power Automate, model-driven apps) with no external infrastructure dependencies.

### 1.2 High-Level Architecture Diagram

```mermaid
graph TB
    subgraph Intake["Case Intake"]
        A[New Case Created<br/>Incident record] --> B[Auto-Assignment Flow]
    end

    subgraph Assignment["Assignment Engine"]
        B --> C{Eligible Officer<br/>Found?}
        C -- Yes --> D[Assign Case to Officer<br/>Set ownerid]
        C -- No --> E[Notify Team Lead<br/>Flag Unassigned]
    end

    subgraph Monitoring["SLA & Monitoring"]
        F[Scheduled Alert Flow<br/>Every 30 min] --> G{Unassigned Cases<br/>> Threshold?}
        G -- Yes --> H[Alert Team Lead]
        I[SLA Breach Flow<br/>SLAKPIInstance trigger] --> J[Create EscalationLog<br/>Set imi_isescalated]
        J --> K[Notify Supervisor]
    end

    subgraph Delegation["Delegation"]
        L[Delegation Record Created<br/>imi_delegation] --> M[Validation Flow]
        M --> N{Valid?<br/>Caseload + Skills}
        N -- Yes --> O[Delegation Active]
        N -- No --> P[Set Inactive<br/>Notify Officer]
    end

    subgraph Security["Security Layer"]
        Q[Immigration Officer Role<br/>User-scoped]
        R[Team Lead / Supervisor Role<br/>BU-scoped]
    end

    subgraph Dataverse["Dataverse — ImmigrationScenario Solution"]
        S[(incident)]
        T[(imi_delegation)]
        U[(imi_escalationlog)]
        V[(systemuser)]
    end

    D --> S
    J --> U
    O --> T
    B --> V
```

### 1.3 Component List

| Component | Type | Purpose |
|---|---|---|
| `ImmigrationScenario` solution | Dataverse Solution | Container for all customisations |
| `imi_delegation` table | Custom Table | Tracks case delegation records |
| `imi_escalationlog` table | Custom Table | Audit trail for case escalations |
| `incident` extensions | OOB Table Extension | Immigration-specific fields on the Case entity |
| `systemuser` extensions | OOB Table Extension | Officer capacity and skill metadata |
| Auto-Assignment Engine | Power Automate (Automated) | Assigns new cases to eligible officers |
| SLA Breach & Escalation | Power Automate (Automated) | Detects SLA breach and escalates cases |
| Unassigned Case Alert | Power Automate (Scheduled) | Periodic sweep for unassigned cases |
| Delegation Validation | Power Automate (Automated) | Validates delegation on record creation |
| Immigration Officer Role | Security Role | User-scoped role for front-line officers |
| Team Lead / Supervisor Role | Security Role | BU-scoped role for supervisors |
| Officer Dashboard | Model-Driven App Dashboard | Personal KPIs and workload view |
| Manager Team Dashboard | Model-Driven App Dashboard | Team-wide workload and SLA metrics |
| Case Queue View | System View | Unassigned cases visible to supervisors |
| Escalated Cases View | System View | All currently escalated cases |

---

## 2. Solution & Publisher

### 2.1 Solution Details

| Property | Value |
|---|---|
| **Solution Display Name** | Immigration Scenario |
| **Solution Unique Name** | `ImmigrationScenario` |
| **Publisher Display Name** | Immigration Bureau |
| **Publisher Unique Name** | `immigrationbureau` |
| **Publisher Prefix** | `imi` |
| **Option Value Prefix** | `82613` |
| **Version** | `1.0.0.0` |
| **Solution Type** | Unmanaged (development); Managed (deployment to UAT/Production) |

### 2.2 Versioning Strategy

Semantic versioning is applied at the solution level: `MAJOR.MINOR.PATCH.BUILD`.

| Segment | Increment Trigger |
|---|---|
| MAJOR | Breaking schema changes or major platform upgrades |
| MINOR | New features, new tables, new flows |
| PATCH | Bug fixes, configuration changes, security role adjustments |
| BUILD | CI/CD automated build counter |

### 2.3 Managed vs. Unmanaged

- **Development environment** (`ccenter.crm.dynamics.com`): Unmanaged solution. Direct editing permitted.
- **UAT / Production environments**: Managed solution only. All changes must come through solution import. Direct editing is blocked by managed properties.
- All custom tables, columns, and flows have `IsCustomizable = true` retained to allow hotfix overrides in managed environments when required.

### 2.4 Naming Conventions

| Artefact | Convention | Example |
|---|---|---|
| Table logical name | `imi_<noun>` | `imi_delegation` |
| Column logical name | `imi_<descriptivename>` | `imi_casetype` |
| Relationship schema name | `imi_<referenced>_<referencing>_<lookup>` | `imi_imi_delegation_incident_imi_caseid` |
| Flow name | `IMI - <Description>` | `IMI - Auto-Assignment Engine` |
| Security Role name | Plain English, no prefix | `Immigration Officer` |

---

## 3. Data Model

### 3.1 Entity Relationship Diagram

```mermaid
erDiagram
    incident {
        uniqueidentifier incidentid PK
        string title
        int statecode
        int statuscode
        uniqueidentifier ownerid FK
        int imi_casetype
        string imi_region
        bool imi_isescalated
        string imi_resolutionnote
        int imi_assignmentthresholdhr
    }

    systemuser {
        uniqueidentifier systemuserid PK
        string fullname
        string imi_region
        string imi_languageskills
        string imi_casetypespecialisation
        int imi_maxcaseload
    }

    imi_delegation {
        uniqueidentifier imi_delegationid PK
        string imi_name
        string imi_reason
        datetime imi_delegatedat
        bool imi_isactive
        uniqueidentifier imi_caseid FK
        uniqueidentifier imi_delegatedfromuserid FK
        uniqueidentifier imi_delegatedtouserid FK
    }

    imi_escalationlog {
        uniqueidentifier imi_escalationlogid PK
        string imi_name
        datetime imi_escalatedat
        string imi_resolutionnote
        bool imi_issupervisoracknowledged
        datetime imi_acknowledgedat
        uniqueidentifier imi_caseid FK
        uniqueidentifier imi_escalatedtouserid FK
    }

    incident ||--o{ imi_delegation : "imi_caseid"
    incident ||--o{ imi_escalationlog : "imi_caseid"
    systemuser ||--o{ imi_delegation : "imi_delegatedfromuserid (from)"
    systemuser ||--o{ imi_delegation : "imi_delegatedtouserid (to)"
    systemuser ||--o{ imi_escalationlog : "imi_escalatedtouserid"
    systemuser ||--o{ incident : "ownerid"
```

---

### 3.2 Table: `imi_delegation`

**Display Name:** Delegation  
**Plural:** Delegations  
**Primary Column:** `imi_name`  
**Ownership:** User/Team  
**Audit Enabled:** Yes  
**Notes:** Records an instance of a case being transferred from one officer to another. The `imi_isactive` flag determines whether the delegation is currently in effect. Inactive delegations are retained for audit purposes (BRule-08).

| Display Name | Logical Name | Type | Required | Description |
|---|---|---|---|---|
| Name | `imi_name` | Single Line Text (255) | Yes (Primary) | Auto-generated identifier, e.g. `DEL-00001` |
| Reason | `imi_reason` | Multiline Text (2000) | No | Explanation for why the case is being delegated |
| Delegated At | `imi_delegatedat` | Date & Time (User Local) | No | Timestamp when delegation was initiated |
| Is Active | `imi_isactive` | Boolean (Yes/No) | No | Whether this delegation is currently active; default: Yes |
| Case | `imi_caseid` | Lookup → `incident` | No | The case being delegated |
| Delegated From | `imi_delegatedfromuserid` | Lookup → `systemuser` | No | The officer handing off the case |
| Delegated To | `imi_delegatedtouserid` | Lookup → `systemuser` | No | The officer receiving the case |

**Constraints:**
- `imi_isactive` defaults to `true` on creation; set to `false` by Delegation Validation flow if validation fails.
- `imi_caseid` should reference a case in an active (non-closed) state. Enforced in flow logic.
- Deletion is prohibited at the role level (no Delete privilege granted on this table).

---

### 3.3 Table: `imi_escalationlog`

**Display Name:** Escalation Log  
**Plural:** Escalation Logs  
**Primary Column:** `imi_name`  
**Ownership:** User/Team  
**Audit Enabled:** Yes  
**Notes:** Immutable audit trail of escalation events. Created automatically by the SLA Breach flow. Supervisors acknowledge via `imi_issupervisoracknowledged`. De-escalation (clearing `imi_isescalated` on incident) requires this field to be `true` and `imi_resolutionnote` to be populated (BRule-06).

| Display Name | Logical Name | Type | Required | Description |
|---|---|---|---|---|
| Name | `imi_name` | Single Line Text (255) | Yes (Primary) | Auto-generated, e.g. `ESC-00001` |
| Escalated At | `imi_escalatedat` | Date & Time (User Local) | No | Timestamp when escalation was triggered |
| Resolution Note | `imi_resolutionnote` | Multiline Text (4000) | No | Supervisor's resolution narrative (required before de-escalation) |
| Supervisor Acknowledged | `imi_issupervisoracknowledged` | Boolean (Yes/No) | No | Set by supervisor to acknowledge they have reviewed; default: No |
| Acknowledged At | `imi_acknowledgedat` | Date & Time (User Local) | No | Timestamp supervisor acknowledged the escalation |
| Case | `imi_caseid` | Lookup → `incident` | No | The case that was escalated |
| Escalated To | `imi_escalatedtouserid` | Lookup → `systemuser` | No | The supervisor notified/assigned |

**Constraints:**
- Deletion is prohibited at the role level.
- `imi_acknowledgedat` should be set automatically when `imi_issupervisoracknowledged` is toggled to `true` (Business Rule or Flow).

---

### 3.4 Table: `incident` (OOB Extension)

**Notes:** Standard Dynamics 365 Case (Incident) table extended with immigration-specific columns. All custom columns carry the `imi_` prefix. No OOB columns are removed or renamed.

#### 3.4.1 Custom Columns Added

| Display Name | Logical Name | Type | Required | Description |
|---|---|---|---|---|
| Case Type | `imi_casetype` | Choice (Global OptionSet) | No | Immigration category of the case |
| Region | `imi_region` | Single Line Text (100) | No | Geographic region associated with the case |
| Is Escalated | `imi_isescalated` | Boolean (Yes/No) | No | Whether the case has been escalated; default: No |
| Resolution Note | `imi_resolutionnote` | Multiline Text (4000) | No | Mandatory before case closure (BRule-07) |
| Assignment Threshold (hrs) | `imi_assignmentthresholdhr` | Whole Number | No | Max hours allowed before unassigned alert fires; overrides global default |

#### 3.4.2 `imi_casetype` Choice Values

| Label | Value |
|---|---|
| Visa Application | `100000000` |
| Work Permit | `100000001` |
| Asylum | `100000002` |
| Residency | `100000003` |
| Citizenship | `100000004` |
| Family Reunion | `100000005` |
| Urgent | `100000006` |

> **Note:** The option value prefix `82613` applies to options defined in the publisher scope. The values listed above were deployed with this prefix context. Urgent (`100000006`) triggers BRule-04 (highest scheduling priority).

#### 3.4.3 OOB Columns Referenced (Not Modified)

| Column | Logical Name | Notes |
|---|---|---|
| Case Title | `title` | Display name for the case |
| Owner | `ownerid` | Assignment target; set by Auto-Assignment flow |
| Status | `statecode` | 0 = Active, 1 = Resolved, 2 = Cancelled |
| Status Reason | `statuscode` | Sub-status of the case |
| Customer | `customerid` | Required by Incident entity; must be populated on creation |
| Created On | `createdon` | Used by Unassigned Case Alert flow for threshold calculation |

---

### 3.5 Table: `systemuser` (OOB Extension)

**Notes:** System User table extended to carry officer capacity and skill metadata used by the assignment and delegation engines.

#### 3.5.1 Custom Columns Added

| Display Name | Logical Name | Type | Required | Description |
|---|---|---|---|---|
| Region | `imi_region` | Single Line Text (100) | No | The geographic region the officer covers |
| Language Skills | `imi_languageskills` | Single Line Text (255) | No | Comma-separated language codes, e.g. `EN,FR,AR` |
| Case Type Specialisation | `imi_casetypespecialisation` | Single Line Text (255) | No | Comma-separated case type labels the officer is qualified to handle |
| Max Caseload | `imi_maxcaseload` | Whole Number | No | Maximum concurrent active cases for this officer (admin-configurable, BRule-02) |

---

### 3.6 Relationships

| Relationship Schema Name | Type | Parent Table | Child Table | Lookup Column | Cascade Behaviour |
|---|---|---|---|---|---|
| `imi_imi_delegation_incident_imi_caseid` | N:1 | `incident` | `imi_delegation` | `imi_caseid` | Restrict Delete on Parent |
| `imi_imi_delegation_su_from` | N:1 | `systemuser` | `imi_delegation` | `imi_delegatedfromuserid` | Restrict Delete on Parent |
| `imi_imi_delegation_su_to` | N:1 | `systemuser` | `imi_delegation` | `imi_delegatedtouserid` | Restrict Delete on Parent |
| `imi_imi_escalationlog_incident_imi_caseid` | N:1 | `incident` | `imi_escalationlog` | `imi_caseid` | Restrict Delete on Parent |
| `imi_imi_escalationlog_su_to` | N:1 | `systemuser` | `imi_escalationlog` | `imi_escalatedtouserid` | Restrict Delete on Parent |

> **Important:** Relationship schema names must carry the `imi_` publisher prefix. When using the Dataverse SDK `create_lookup_field()`, the auto-generated name follows the pattern `{referenced}_{referencing}_{lookup}` (e.g., `systemuser_imi_delegation_...`) which violates the prefix requirement. Use the Web API `POST /RelationshipDefinitions` with an explicit schema name instead. See [Section 10.3](#103-sdk-lookup-relationship-prefix-error).

---

## 4. Power Automate Flows

> All flows are solution-aware (created inside `ImmigrationScenario`), use the **Dataverse connector** (not legacy CDS connector), and run under the **Immigration Bureau Service Account** connection to ensure proper BU-scoped operations.

### 4.1 Flow 1 — Auto-Assignment Engine

**Flow Name:** `IMI - Auto-Assignment Engine`  
**Type:** Automated Cloud Flow  
**Trigger:** When a row is added (`incident`) — Dataverse connector  
**Business Rules Enforced:** BRule-01, BRule-02, BRule-04

#### 4.1.1 Trigger Configuration

```
Table:       incident
Trigger:     When a row is added
Scope:       Organization
Filter:      None (all new incidents)
```

#### 4.1.2 Flow Logic (Step-by-Step)

```
STEP 1 — Extract Case Attributes
  - Get imi_casetype from trigger output
  - Get imi_region from trigger output
  - Get incidentid from trigger output
  - Get imi_assignmentthresholdhr (default: 2 if null) → variable: thresholdHours

STEP 2 — Determine Priority Flag
  - Condition: imi_casetype == 100000006 (Urgent)
    - Yes: Set variable isUrgent = true
    - No:  Set variable isUrgent = false

STEP 3 — Query Eligible Officers
  - List rows: systemuser
  - Filter:
      imi_region eq '<case region>'
      AND imi_casetypespecialisation contains '<case type label>'
      AND imi_maxcaseload ne null
  - (Caseload check performed in next step via per-officer current count)

STEP 4 — For Each Candidate Officer
  - Apply to each (systemuser result set):
    a. Count active cases owned by this officer:
         List rows: incident
         Filter: ownerid eq '<officer systemuserid>'
                 AND statecode eq 0
         Select: Count of results → variable: currentCaseload
    b. Condition: currentCaseload < imi_maxcaseload
       - Yes: Add officer to eligibleOfficers array variable
              Include: { systemuserid, fullname, currentCaseload }
       - No:  Skip

STEP 5 — Select Assignee
  - Condition: length(eligibleOfficers) > 0
    - Yes:
        If isUrgent = true:
          Sort eligibleOfficers by currentCaseload ASC → pick first (lowest load)
        Else:
          Round-robin: use incidentid mod length(eligibleOfficers) as index
          → variable: selectedOfficer
    - No: Go to STEP 7 (no eligible officer)

STEP 6 — Assign Case
  - Update row: incident (incidentid)
      ownerid = selectedOfficer.systemuserid
      owneridtype = systemuser
  - (SLA timer starts automatically at creation per BRule-03 — no action needed here)
  - Terminate: Succeeded

STEP 7 — Fallback: Notify Team Lead
  - List rows: systemuser
    Filter: roles/any(r: r/roleid eq '89782058-1e6f-f111-ab0c-000d3a3827c9')
            AND imi_region eq '<case region>'
  - Send an email (V2):
      To:      Team Lead email(s) from above query
      Subject: [ACTION REQUIRED] Case Unassigned — No Eligible Officer Found
      Body:    Case ID: <incidentid>
               Title: <title>
               Type: <imi_casetype label>
               Region: <imi_region>
               Created: <createdon>
               Threshold: <thresholdHours> hours
               Please assign manually or adjust officer caseload limits.
  - Terminate: Succeeded
```

#### 4.1.3 Error Handling

- Each Dataverse action is wrapped in a `Configure run after` block set to handle `Failed` and `Timed out` states.
- On unhandled exception: send alert email to `ImmConnect-Ops@immigration.gov` with flow run URL.
- Flow run history retention: 28 days.

---

### 4.2 Flow 2 — SLA Breach & Escalation

**Flow Name:** `IMI - SLA Breach and Escalation`  
**Type:** Automated Cloud Flow  
**Trigger:** When a row is modified (`slakpiinstance`) — Dataverse connector  
**Business Rules Enforced:** BRule-03, BRule-04, BRule-06

#### 4.2.1 Trigger Configuration

```
Table:       slakpiinstance
Trigger:     When a row is modified
Scope:       Organization
Filter Columns: status
```

#### 4.2.2 Flow Logic (Step-by-Step)

```
STEP 1 — Check SLA Status
  - Condition: triggerOutputs status == 3 (Warning) OR status == 4 (Breached)
    - No:  Terminate (Succeeded) — no action needed

STEP 2 — Get Related Case
  - Get row: incident
    Row ID: triggerOutputs['regardingobjectid'] (from SLAKPIInstance)

STEP 3 — Check Not Already Escalated (BRule-06 guard)
  - Condition: incident.imi_isescalated == true
    - Yes: Terminate (Succeeded) — already handled

STEP 4 — Set Escalation Flag on Case
  - Update row: incident (incidentid)
      imi_isescalated = true

STEP 5 — Resolve Supervisor
  - Get row: systemuser (incident.ownerid = assigned officer)
  - List rows: systemuser
    Filter: roles/any(r: r/roleid eq '89782058-1e6f-f111-ab0c-000d3a3827c9')
            AND imi_region eq '<incident.imi_region>'
  - Pick first result → variable: supervisorUser

STEP 6 — Create Escalation Log Record
  - Add row: imi_escalationlog
      imi_name:               'ESC-' + formatDateTime(utcNow(), 'yyyyMMddHHmmss')
      imi_escalatedat:        utcNow()
      imi_caseid:             incidentid (lookup)
      imi_escalatedtouserid:  supervisorUser.systemuserid (lookup)
      imi_issupervisoracknowledged: false

STEP 7 — Notify Supervisor
  - Send an email (V2):
      To:      supervisorUser.internalemailaddress
      Subject: [ESCALATION] Case SLA <Warning|Breached> — Immediate Review Required
      Body:    Case: <title> (<incidentid>)
               SLA Status: <Warning / Breached>
               Assigned Officer: <officer fullname>
               Case Type: <imi_casetype label>
               Region: <imi_region>
               Escalation Log ID: <imi_escalationlogid>
               Please acknowledge in Dynamics 365 and add a resolution note.
               Link: https://ccenter.crm.dynamics.com/main.aspx?...

STEP 8 — Conditional: Urgent Cases
  - If imi_casetype == 100000006 (Urgent):
      Also send SMS or high-priority channel notification (placeholder —
      integrate with org notification service)
```

#### 4.2.3 De-escalation Guard (BRule-06)

De-escalation is NOT performed by this flow. A separate **Business Rule** (or Power Automate update flow) on the `incident` table enforces:

```
IF imi_isescalated is being set to false
  THEN validate:
    - Related imi_escalationlog.imi_issupervisoracknowledged == true
    - Related imi_escalationlog.imi_resolutionnote is not blank
  ELSE block the update and show error:
    "Cannot de-escalate: supervisor acknowledgement and resolution note required."
```

---

### 4.3 Flow 3 — Unassigned Case Alert

**Flow Name:** `IMI - Unassigned Case Alert`  
**Type:** Scheduled Cloud Flow  
**Schedule:** Every 30 minutes  
**Business Rules Enforced:** BRule-01

#### 4.3.1 Trigger Configuration

```
Recurrence:
  Interval:   30
  Frequency:  Minute
  Start time: 2026-01-01T00:00:00Z
  Time zone:  UTC
```

#### 4.3.2 Flow Logic (Step-by-Step)

```
STEP 1 — Compute Cutoff Timestamp
  - variable: cutoffTime = addHours(utcNow(), -2)
    (Uses global default of 2 hours; per-case threshold logic below)

STEP 2 — Query Unassigned Active Cases
  - List rows: incident
    Filter: statecode eq 0
            AND ownerid eq null
            AND createdon lt '<cutoffTime>'
    Select: incidentid, title, imi_casetype, imi_region,
            createdon, imi_assignmentthresholdhr
    Order by: createdon ASC
    Page size: 100

STEP 3 — Per-Case Threshold Refinement
  - Apply to each (incident result):
    a. Determine effective threshold:
         If imi_assignmentthresholdhr is not null:
           effectiveThreshold = imi_assignmentthresholdhr
         Else:
           effectiveThreshold = 2 (global default)
    b. Compute case-specific cutoff:
         caseCutoff = addHours(createdon, effectiveThreshold)
    c. Condition: utcNow() > caseCutoff
       - Yes: Append to alertCases array
       - No:  Skip

STEP 4 — Build Grouped Alert per Region
  - Condition: length(alertCases) > 0
    - No:  Terminate (Succeeded) — no alerts needed
    - Yes:
        Group alertCases by imi_region
        For each region group:
          List rows: systemuser
            Filter: roles/any(r: r/roleid eq '89782058-1e6f-f111-ab0c-000d3a3827c9')
                    AND imi_region eq '<region>'
          Send an email (V2):
            To:      Team Lead(s) for that region
            Subject: [ALERT] <count> Unassigned Case(s) Exceeding Threshold — <region>
            Body:    The following cases have no assigned officer and have
                     exceeded their assignment threshold:

                     | Case ID | Title | Type | Created | Threshold (hrs) |
                     |---------|-------|------|---------|-----------------|
                     <table rows from alertCases>

                     Please assign immediately or adjust officer caseloads.
```

#### 4.3.3 Concurrency & Performance

- Flow concurrency control: **Single instance** (prevent overlapping runs).
- Apply to each concurrency: **Sequential** (prevents Dataverse throttling on write-heavy steps).
- Pagination enabled on all `List rows` actions (page size 100, loop through all pages).

---

### 4.4 Flow 4 — Delegation Validation

**Flow Name:** `IMI - Delegation Validation`  
**Type:** Automated Cloud Flow  
**Trigger:** When a row is added (`imi_delegation`) — Dataverse connector  
**Business Rules Enforced:** BRule-02, BRule-05

#### 4.4.1 Trigger Configuration

```
Table:       imi_delegation
Trigger:     When a row is added
Scope:       Organization
```

#### 4.4.2 Flow Logic (Step-by-Step)

```
STEP 1 — Extract Delegation Details
  - Get imi_delegatedtouserid (receiver)
  - Get imi_delegatedfromuserid (sender)
  - Get imi_caseid (the case being delegated)

STEP 2 — Get Receiver Officer Profile
  - Get row: systemuser (imi_delegatedtouserid)
    Columns: imi_maxcaseload, imi_casetypespecialisation,
             imi_languageskills, imi_region, internalemailaddress

STEP 3 — Get Case Details
  - Get row: incident (imi_caseid)
    Columns: imi_casetype, imi_region, title

STEP 4 — Count Receiver's Current Active Caseload (BRule-02)
  - List rows: incident
    Filter: ownerid eq '<receiver systemuserid>'
            AND statecode eq 0
  - variable: receiverCaseload = count of results

STEP 5 — Validation Checks
  - Initialize variable: validationPassed = true
  - Initialize variable: failureReasons = []

  CHECK A — Caseload Limit (BRule-02)
    Condition: receiverCaseload >= imi_maxcaseload
      - True: Append 'Receiver has reached maximum caseload
               (<receiverCaseload>/<imi_maxcaseload>)' to failureReasons
               Set validationPassed = false

  CHECK B — Case Type Specialisation (BRule-05)
    Condition: imi_casetypespecialisation does NOT contain <case type label>
      - True: Append 'Receiver is not specialised in <case type>' to failureReasons
              Set validationPassed = false

  CHECK C — Region Match (BRule-05)
    Condition: receiver.imi_region != incident.imi_region
      - True: Append 'Receiver region (<receiver region>) does not match
               case region (<case region>)' to failureReasons
              (Advisory only — set a warning flag, do not fail)

STEP 6 — Branch on Validation Result
  - Condition: validationPassed == true
    - Yes:
        Update row: imi_delegation (imi_delegationid)
          imi_isactive = true
        Terminate: Succeeded

    - No:
        Update row: imi_delegation (imi_delegationid)
          imi_isactive = false

        Get row: systemuser (imi_delegatedfromuserid)
          Columns: internalemailaddress, fullname

        Send an email (V2):
          To:      sender officer email
          Subject: [DELEGATION REJECTED] Case <title> — Validation Failed
          Body:    Your request to delegate case '<title>' to
                   <receiver fullname> could not be completed.

                   Reasons:
                   <failureReasons list>

                   The delegation record has been marked inactive.
                   Please select a different officer or adjust caseloads.
        Terminate: Succeeded
```

---

## 5. Security Architecture

### 5.1 Security Model Overview

The module uses **Dataverse role-based access control (RBAC)** with **Business Unit (BU) hierarchy** for row-level isolation. All users belong to the Root Business Unit (`91634a81-6a55-f111-bec6-6045bd0a4d9d`) unless explicitly placed in child BUs representing regional branches.

```
Root BU (Immigration Bureau)
├── Region: North
│   ├── Immigration Officers (User scope)
│   └── Team Lead (BU scope — sees all North records)
├── Region: South
│   ├── Immigration Officers (User scope)
│   └── Team Lead (BU scope — sees all South records)
└── (additional regions as needed)
```

### 5.2 Role: Immigration Officer

| Property | Value |
|---|---|
| **Display Name** | Immigration Officer |
| **Role GUID** | `f659a3fb-1d6f-f111-ab0c-000d3a3827c9` |
| **Scope Depth** | User (officers see only records they own or are shared with them) |

#### 5.2.1 Privilege Matrix

| Table | Create | Read | Write | Delete | Append | AppendTo | Assign | Share |
|---|---|---|---|---|---|---|---|---|
| `incident` | User | User | User | — | User | User | — | — |
| `imi_delegation` | User | User | User | — | User | User | — | — |
| `imi_escalationlog` | User | User | User | — | User | User | — | — |
| `contact` | — | User | — | — | — | — | — | — |
| `systemuser` | — | User | — | — | — | — | — | — |
| `queue` | — | User | — | — | — | — | — | — |
| `queueitem` | — | User | — | — | — | — | — | Share |
| `slakpiinstance` | — | User | — | — | — | — | — | — |

> **Note:** No Delete privilege is granted on `incident`, `imi_delegation`, or `imi_escalationlog` for any role, enforcing BRule-08 (immutable history). Deletions must go through an admin process with full audit trail.

---

### 5.3 Role: Team Lead / Supervisor

| Property | Value |
|---|---|
| **Display Name** | Team Lead / Supervisor |
| **Role GUID** | `89782058-1e6f-f111-ab0c-000d3a3827c9` |
| **Scope Depth** | Business Unit (supervisors see all records owned by users in their BU) |

#### 5.3.1 Privilege Matrix

| Table | Create | Read | Write | Delete | Append | AppendTo | Assign | Share |
|---|---|---|---|---|---|---|---|---|
| `incident` | BU | BU | BU | — | BU | BU | BU | BU |
| `imi_delegation` | BU | BU | BU | — | BU | BU | BU | BU |
| `imi_escalationlog` | BU | BU | BU | — | BU | BU | BU | BU |
| `systemuser` | — | BU | BU | — | — | — | BU | — |
| `queue` | BU | BU | BU | BU | BU | BU | BU | BU |
| `queueitem` | BU | BU | BU | BU | BU | BU | BU | BU |
| `slakpiinstance` | BU | BU | BU | BU | BU | BU | BU | BU |

> **Privilege name note:** The correct privilege name for reading the `systemuser` table is `prvReadUser`, **not** `prvReadSystemUser`. This is a known SDK inconsistency; see [Section 10.5](#105-privilege-names).

---

### 5.4 Field-Level Security (FLS)

Field-level security profiles restrict visibility of sensitive officer attributes:

| Field | Profile | Who Can Read | Who Can Update |
|---|---|---|---|
| `systemuser.imi_maxcaseload` | `IMI - Officer Capacity Profile` | Team Lead+, Service Account | Team Lead+, Admin |
| `systemuser.imi_languageskills` | `IMI - Officer Skills Profile` | Self, Team Lead+, Service Account | Self, Team Lead+, Admin |
| `systemuser.imi_casetypespecialisation` | `IMI - Officer Skills Profile` | Self, Team Lead+, Service Account | Self, Team Lead+, Admin |
| `incident.imi_resolutionnote` | `IMI - Resolution Note Profile` | All authenticated users | Assigned Officer, Team Lead+ |

> FLS profiles are additive with role-based access — a user needs both the role privilege AND the FLS profile to access restricted fields. FLS profiles must be added to the `ImmigrationScenario` solution.

---

### 5.5 Row-Level Security via Business Unit Hierarchy

- Officers are placed in regional BUs. Their `ownerid`-scoped read means they see only their own records.
- Team Leads are placed in the same regional BU with BU-scope depth, giving them visibility over all records in their region.
- The **Root BU** MOD Administrator (`cd6a4a81-6a55-f111-bec6-6045bd0a4d9d`) has global visibility for operational support.

### 5.6 Service Account

All Power Automate flows run under a dedicated **non-interactive service account** (separate from MOD Administrator) with the **Team Lead / Supervisor** role, ensuring flows can read officer profiles and write escalation logs across the BU. Credentials are stored in an Azure Key Vault reference within the Power Platform environment connection.

---

## 6. Views & Dashboards

### 6.1 Officer Personal Dashboard

**Name:** `IMI - My Workload Dashboard`  
**Type:** System Dashboard (Model-Driven App)  
**Visible to:** Immigration Officer role  
**Layout:** 3-column, 2-row grid

#### 6.1.1 Component Specifications

| Component | Type | Configuration |
|---|---|---|
| **My Open Cases by Status** | Pie Chart | Table: `incident`; Group by: `statuscode`; Filter: `ownerid = [CurrentUser]`, `statecode = 0`; Colours: status-coded |
| **My SLA Warning Cases** | List (View) | Table: `incident`; Filter: `ownerid = [CurrentUser]`, `slakpiinstance.status IN (3,4)`; Columns: Title, Type, Region, SLA Status, Created On; Sort: SLA Status DESC |
| **My Case Type Breakdown** | Bar Chart | Table: `incident`; Group by: `imi_casetype`; Filter: `ownerid = [CurrentUser]`, `statecode = 0`; X-axis: Case Type; Y-axis: Count |
| **Active Delegations (Sent)** | List (View) | Table: `imi_delegation`; Filter: `imi_delegatedfromuserid = [CurrentUser]`, `imi_isactive = true`; Columns: Name, Case, Delegated To, Delegated At |
| **My Resolution Rate (30 days)** | KPI Card | Metric: closed cases / total cases in last 30 days owned by current user; Displayed as percentage |
| **Recent Escalations (My Cases)** | List (View) | Table: `imi_escalationlog`; Filter: `imi_caseid.ownerid = [CurrentUser]`; Sort: `imi_escalatedat DESC`; Limit: 5 |

---

### 6.2 Manager Team Dashboard

**Name:** `IMI - Team Workload Dashboard`  
**Type:** System Dashboard (Model-Driven App)  
**Visible to:** Team Lead / Supervisor role  
**Layout:** 3-column, 3-row grid

#### 6.2.1 Component Specifications

| Component | Type | Configuration |
|---|---|---|
| **Team Caseload by Officer** | Bar Chart | Table: `incident`; Group by: `ownerid`; Filter: `statecode = 0`, `ownerid.imi_region = [CurrentUser.imi_region]`; X-axis: Officer; Y-axis: Open Case Count; Reference line: max caseload |
| **Overdue Cases (Threshold Exceeded)** | List (View) | Table: `incident`; Filter: `statecode = 0`, `createdon < [Now - threshold]`; Columns: Title, Owner, Type, Region, Created On, Hours Overdue; Sort: Created On ASC |
| **SLA Breach Rate Trend (30 days)** | Line Chart | Source: `slakpiinstance`; Group by: Day; Filter: `status = 4` (Breached); X-axis: Date; Y-axis: Breach Count |
| **Unacknowledged Escalations** | List (View) | Table: `imi_escalationlog`; Filter: `imi_issupervisoracknowledged = false`; Columns: Name, Case, Escalated At, Escalated To; Sort: Escalated At ASC |
| **Team Closure Rate (30 days)** | Funnel Chart | Stages: Assigned → In Progress → Resolved; Filter: BU-scoped, last 30 days |
| **Case Type Distribution (Team)** | Donut Chart | Table: `incident`; Group by: `imi_casetype`; Filter: BU-scoped, `statecode = 0` |
| **Officers at Capacity** | KPI Card | Metric: count of officers where active caseload >= `imi_maxcaseload`; Alert colour when > 0 |
| **Pending Delegations** | List (View) | Table: `imi_delegation`; Filter: `imi_isactive = true`, case owner in BU; Columns: Name, Case, From, To, Delegated At |

---

### 6.3 Manager Case Queue View

**Name:** `IMI - Unassigned Cases`  
**Table:** `incident`  
**Type:** System View  
**Visible to:** Team Lead / Supervisor role  

**Filter:** `statecode eq 0 AND ownerid eq null`  
**Columns:**

| Column | Width |
|---|---|
| Title | 300 |
| Case Type (`imi_casetype`) | 150 |
| Region (`imi_region`) | 120 |
| Created On | 150 |
| Assignment Threshold (hrs) | 100 |
| Hours Since Creation (calculated) | 100 |

**Sort:** `createdon ASC` (oldest first)  
**Refresh:** Every 5 minutes (dashboard auto-refresh)

---

### 6.4 Escalated Cases View

**Name:** `IMI - Escalated Cases`  
**Table:** `incident`  
**Type:** System View  
**Visible to:** Team Lead / Supervisor role, Immigration Officer role (read-only)

**Filter:** `imi_isescalated eq true AND statecode eq 0`  
**Columns:**

| Column | Width |
|---|---|
| Title | 300 |
| Owner | 150 |
| Case Type (`imi_casetype`) | 150 |
| Region (`imi_region`) | 120 |
| Escalated (checkbox) | 80 |
| Resolution Note (indicator) | 100 |
| Modified On | 150 |

**Sort:** `modifiedon DESC`

---

## 7. Integration Points

### 7.1 Queue Routing

Cases ingested via email (Email-to-Case) or the self-service portal are routed through a **Dataverse Queue** before the Auto-Assignment Engine picks them up.

| Queue Name | Purpose | Monitored by |
|---|---|---|
| `IMI - New Cases` | Intake queue for all newly received cases | Auto-Assignment Engine (reads QueueItems) |
| `IMI - Urgent Cases` | Fast-track queue for Urgent case type | Auto-Assignment Engine (priority processing) |
| `IMI - Escalated Cases` | Escalated cases awaiting supervisor action | Team Lead / Supervisor |
| `IMI - Unassigned Cases` | Overflow queue for cases that failed auto-assignment | Team Lead manual assignment |

**Queue Integration Flow:**
1. New case created → automatically added to `IMI - New Cases` queue via OOB routing rule.
2. If `imi_casetype = Urgent (100000006)` → routing rule also adds to `IMI - Urgent Cases`.
3. Auto-Assignment Engine processes QueueItems in priority order (Urgent first).
4. On successful assignment: QueueItem is removed from `IMI - New Cases`.
5. On assignment failure: QueueItem is moved to `IMI - Unassigned Cases`.

### 7.2 SLA Engine Integration

The module relies on the Dynamics 365 **SLA (Service Level Agreement)** engine built into the Incident entity.

| SLA Element | Configuration |
|---|---|
| SLA Record | `IMI - Standard Case SLA` |
| SLA Type | Enhanced SLA (supports pause/resume) |
| Applicable When | `statecode eq 0` (Active cases) |
| KPI: First Response | Warning: 1 hr; Failure: 2 hrs |
| KPI: Case Resolution | Warning: 24 hrs; Failure: 48 hrs (Urgent: 4 hrs warning / 8 hrs failure) |
| Pause Conditions | `statuscode = On Hold` |
| Resume Conditions | On status change back to In Progress |
| SLAKPIInstance Status Codes | 1=In Progress, 2=Succeeded, 3=Warning, 4=Failed/Breached, 5=Canceled, 6=Paused |

The **SLA Breach & Escalation** flow (Section 4.2) subscribes to `slakpiinstance` row modification and triggers on status `3` (Warning) and `4` (Breached).

> **BRule-03:** SLA timer starts automatically at case creation via the SLA engine — no manual flow action is required to start the timer.

### 7.3 Notification Emails

All outbound notifications use the **Send an email (V2)** action via the Dataverse connector. No external SMTP configuration is required — emails are routed through the Dynamics 365 Email Router / Exchange Online integration.

| Notification Event | Recipient | Priority |
|---|---|---|
| No eligible officer at assignment | Team Lead (regional) | High |
| SLA Warning on case | Assigned Supervisor | High |
| SLA Breach on case | Assigned Supervisor | High (Urgent: Critical) |
| Unassigned case alert (30 min sweep) | Team Lead (regional) | Normal |
| Delegation rejected | Delegating Officer | Normal |
| Delegation accepted | Delegating Officer | Low |

**Email sender:** Configured as the service account `immconnect-service@immigration.gov` to avoid personal email attribution.

---

## 8. Non-Functional Requirements

### 8.1 Performance

| Requirement | Target |
|---|---|
| Auto-Assignment flow execution time | < 30 seconds per case (P95) |
| Delegation Validation flow execution time | < 20 seconds per delegation (P95) |
| Dashboard load time | < 5 seconds on standard connectivity |
| List view query response | < 3 seconds for up to 5,000 active cases |
| Scheduled alert flow execution | Complete within 25-minute window (before next 30-min trigger) |
| Dataverse API throttling compliance | All flows respect 100,000 API calls/24hrs per tenant limits; pagination used on all list operations |

**Optimisation Strategies:**
- Use `$select` on all Dataverse `List rows` actions to retrieve only required columns.
- Avoid nested loops where possible; use `Filter array` on in-memory collections before looping.
- Index `incident.imi_region`, `incident.imi_casetype`, `systemuser.imi_region` via Dataverse indexing (auto-managed for lookup/choice columns).

### 8.2 Availability

| Requirement | Target |
|---|---|
| Platform availability (Power Platform SLA) | 99.9% monthly uptime |
| Flow failure alerting | Ops team notified within 15 minutes of flow failure |
| Flow retry policy | Exponential backoff; max 3 retries on transient errors |
| Scheduled flow missed run recovery | If a scheduled run is missed, next run processes cumulative backlog |

### 8.3 Data Retention

| Data | Retention Period | Action at Expiry |
|---|---|---|
| `incident` (closed/resolved) | 7 years | Archive to Dataverse Long Term Retention |
| `imi_escalationlog` | 7 years | Archive; no deletion (BRule-08) |
| `imi_delegation` | 7 years | Archive; no deletion (BRule-08) |
| Power Automate run history | 28 days | Auto-purged by platform |
| Email notifications sent | 90 days (Exchange retention) | Auto-purged per Exchange policy |

> **BRule-08 Enforcement:** Delete privileges are not assigned to any security role on the three core tables. Only system administrators can perform bulk deletes via the Advanced Find delete tool, subject to governance approval.

### 8.4 Audit & Compliance

| Requirement | Implementation |
|---|---|
| Field-level audit on `incident` | Enable audit on: `ownerid`, `imi_isescalated`, `imi_casetype`, `imi_resolutionnote`, `statecode`, `statuscode` |
| Full row audit on `imi_delegation` | Enable table-level auditing |
| Full row audit on `imi_escalationlog` | Enable table-level auditing |
| Audit log retention | Minimum 2 years in Dataverse Audit Log (configurable in System Settings) |
| GDPR considerations | Contact data on cases is held under `contact.customerid`; data subject access requests fulfilled via Dynamics 365 Compliance Manager |

### 8.5 Accessibility & Localisation

- Model-Driven App meets WCAG 2.1 AA (enforced by platform).
- All custom labels use the Dataverse translation framework; English (en-US) is the baseline language.
- Date/time fields use **User Local** timezone display; UTC stored in Dataverse.

---

## 9. Deployment Guide

### 9.1 Prerequisites

| Tool | Version | Purpose |
|---|---|---|
| PAC CLI (`pac`) | 1.33+ | Solution export/import, environment management |
| Power Platform Environment | Production-ready Dataverse environment | Import target |
| Service Account | Non-interactive user with System Administrator (initial import) | Run import commands |
| Azure CLI (`az`) | Latest | Key Vault credential retrieval (optional) |

### 9.2 Export from Development (Unmanaged → Managed)

```bash
# Step 1: Authenticate to the development environment
pac auth create --url https://ccenter.crm.dynamics.com/ --name ImmConnect-Dev

# Step 2: Export as unmanaged (source control backup)
pac solution export \
  --name ImmigrationScenario \
  --path ./releases/ImmigrationScenario_unmanaged.zip \
  --managed false \
  --overwrite

# Step 3: Export as managed (deployment artifact)
pac solution export \
  --name ImmigrationScenario \
  --path ./releases/ImmigrationScenario_managed.zip \
  --managed true \
  --overwrite
```

> Store both zip files in source control under `/releases/`. Tag the release in git with the solution version (e.g., `v1.0.0.0`).

### 9.3 Import to Target Environment

```bash
# Step 1: Authenticate to the target environment
pac auth create --url https://<target-env>.crm.dynamics.com/ --name ImmConnect-Prod

# Step 2: Import the managed solution
pac solution import \
  --path ./releases/ImmigrationScenario_managed.zip \
  --activate-plugins true \
  --force-overwrite true \
  --publish-changes true

# Step 3: Verify import status
pac solution list
```

> If the import fails, inspect the error log:
> ```bash
> pac solution import --path ... --log-to-file ./import-log.txt
> ```

### 9.4 Add Security Role to Solution (Component Type 20)

When adding Security Roles to the solution via PAC CLI, use component type `20`:

```bash
pac solution add-reference \
  --component-id f659a3fb-1d6f-f111-ab0c-000d3a3827c9 \
  --component-type 20 \
  --solution-name ImmigrationScenario

pac solution add-reference \
  --component-id 89782058-1e6f-f111-ab0c-000d3a3827c9 \
  --component-type 20 \
  --solution-name ImmigrationScenario
```

> **Note:** Component type for Security Role is `20`. Using type `9` (OptionSet) will fail silently or produce incorrect results. See [Section 10.4](#104-security-role-component-type).

### 9.5 Post-Import Validation Checklist

Run these checks immediately after import to a new environment:

```
SCHEMA VALIDATION
[ ] imi_delegation table is present with all 7 columns
[ ] imi_escalationlog table is present with all 7 columns
[ ] incident.imi_casetype choice column has 7 values
[ ] incident.imi_region, imi_isescalated, imi_resolutionnote, imi_assignmentthresholdhr present
[ ] systemuser.imi_region, imi_languageskills, imi_casetypespecialisation, imi_maxcaseload present
[ ] All 5 relationships present with imi_-prefixed schema names

SECURITY VALIDATION
[ ] Immigration Officer role (f659a3fb-...) exists in target environment
[ ] Team Lead / Supervisor role (89782058-...) exists in target environment
[ ] Roles have correct privilege depths (User vs BU)
[ ] No Delete privilege on incident, imi_delegation, imi_escalationlog

FLOW VALIDATION
[ ] IMI - Auto-Assignment Engine: Status = On, trigger connection authenticated
[ ] IMI - SLA Breach and Escalation: Status = On
[ ] IMI - Unassigned Case Alert: Status = On, schedule confirmed
[ ] IMI - Delegation Validation: Status = On
[ ] All flows use the service account connection (not personal accounts)

FUNCTIONAL SMOKE TEST
[ ] Create test Incident with imi_region and imi_casetype set
    → Auto-Assignment Engine fires within 60 seconds
    → Case is assigned to an eligible officer OR team lead notified
[ ] Create test imi_delegation record
    → Delegation Validation flow fires within 60 seconds
    → Record is set active (valid) or inactive (invalid) as expected
[ ] Manually trigger SLA breach (advance SLA timer in test)
    → imi_escalationlog record created
    → incident.imi_isescalated = true
    → Supervisor receives email notification

VIEW & DASHBOARD VALIDATION
[ ] "IMI - Unassigned Cases" view returns expected records
[ ] "IMI - Escalated Cases" view returns expected records
[ ] Officer dashboard visible to Immigration Officer test user
[ ] Manager dashboard visible to Team Lead test user
```

### 9.6 Environment Variable Configuration (Post-Import)

After import, update the following environment variables to match the target environment:

| Variable Name | Description | Example Value |
|---|---|---|
| `imi_GlobalAssignmentThresholdHrs` | Default hours before unassigned alert | `2` |
| `imi_ServiceAccountEmail` | Email for flow notifications sender | `immconnect-service@immigration.gov` |
| `imi_OpsAlertEmail` | Ops team alert address for flow failures | `imi-ops@immigration.gov` |
| `imi_SLAId` | GUID of the deployed SLA record | *(set after SLA creation in target env)* |

> Environment variables are configured in **Power Apps Maker Portal → Solutions → ImmigrationScenario → Environment Variables**.

---

## 10. Known Issues & Decisions

### 10.1 Lock-Contention Retry False Positive

**Issue:** When deploying schema using Python automation scripts, a lock-contention scenario caused the script to wait and then retry a column creation. The first attempt had already succeeded during the wait period, so the retry received an error: `NavigationPropertyName not unique`.

**Root Cause:** The retry logic did not verify whether the resource already existed before re-attempting creation. The "not unique" error was misinterpreted as an independent failure rather than a symptom of the first attempt's success.

**Resolution:** After receiving any "not unique" or "already exists" class of error, the script now calls `column_exists()` to check whether the resource was actually created. If it exists, the error is treated as a no-op success. The retry is only re-executed if the resource genuinely does not exist.

**Pattern:**
```python
try:
    create_column(...)
except NavigationPropertyNotUniqueError:
    if column_exists(table, column_name):
        pass  # Already created — treat as success
    else:
        raise  # Genuine failure — re-raise
```

---

### 10.2 Incident Requires `customerid`

**Issue:** Creating `incident` records via the Dataverse Web API without a `customerid` field causes a validation error. The `customerid` field is required by the OOB Incident entity even when creating test records.

**Resolution:** Always include `customerid_contact@odata.bind` (or `customerid_account@odata.bind`) when creating Incident records via the API.

```python
payload = {
    "title": "Test Case",
    "imi_casetype": 100000000,
    "imi_region": "North",
    "customerid_contact@odata.bind": f"/contacts({contact_id})"
}
```

**Impact:** All scripts, flows, and test harnesses that create Incident records must reference a valid Contact or Account record. A shared test Contact should be provisioned in each environment for automation purposes.

---

### 10.3 SDK Lookup Relationship Prefix Error

**Issue:** When using the Dataverse Python SDK method `create_lookup_field()`, the automatically generated relationship schema name follows the pattern `{referenced_table}_{referencing_table}_{lookup_column}` (e.g., `systemuser_imi_delegation_imi_delegatedtouserid`). This name does not carry the `imi_` publisher prefix and fails the publisher prefix validation check.

**Resolution:** Do **not** use `create_lookup_field()` for creating relationships that require an `imi_`-prefixed schema name. Instead, use a direct Web API call:

```python
POST /api/data/v9.2/RelationshipDefinitions

{
  "@odata.type": "Microsoft.Dynamics.CRM.OneToManyRelationshipMetadata",
  "SchemaName": "imi_imi_delegation_su_to",
  "ReferencedEntity": "systemuser",
  "ReferencingEntity": "imi_delegation",
  "ReferencingAttribute": "imi_delegatedtouserid",
  ...
}
```

This approach gives full control over the schema name and ensures compliance with the `imi_` prefix requirement.

---

### 10.4 Security Role Component Type

**Issue:** When adding Security Role components to a solution via PAC CLI `add-reference`, using component type `9` (OptionSet) was incorrectly attempted based on documentation ambiguity.

**Resolution:** The correct PAC CLI component type for Security Roles is **`20`**, not `9`.

| Component | Type ID |
|---|---|
| Entity (Table) | 1 |
| Attribute (Column) | 2 |
| OptionSet (Choice) | 9 |
| **Security Role** | **20** |
| Workflow / Flow | 29 |
| System Form | 24 |
| Dashboard | 26 |

---

### 10.5 Privilege Names

**Issue:** When adding privileges to a Security Role via the Web API, specifying `prvReadSystemUser` for the `systemuser` table results in a privilege not found error.

**Resolution:** The correct privilege name is `prvReadUser`. The `systemuser` entity uses non-standard privilege naming — the privilege name is derived from the entity's OTC (Object Type Code) name, not the logical name.

**Corollary:** When using the `AddPrivilegesRole` API action, it must be called as a **bound action** on the role entity:

```
POST /api/data/v9.2/roles({roleid})/Microsoft.Dynamics.CRM.AddPrivilegesRole
```

**Not** as an unbound action:
```
POST /api/data/v9.2/AddPrivilegesRole  ← INCORRECT
```

---

### 10.6 URL Encoding for OData Filters

**Issue:** OData `$filter` strings containing spaces (e.g., column display names, string comparisons) caused HTTP 400 errors when passed unencoded in Python `requests` calls.

**Resolution:** All OData filter strings must be URL-encoded using `urllib.parse.quote(filter_string, safe=safe_chars)` before being included in request URLs. The `safe` parameter should preserve OData operators (`=`, `&`, `(`, `)`, `'`) to avoid double-encoding valid OData syntax.

```python
import urllib.parse

filter_str = "imi_region eq 'North Region' and statecode eq 0"
encoded = urllib.parse.quote(filter_str, safe="=&()'")
url = f"/api/data/v9.2/incidents?$filter={encoded}"
```

---

### 10.7 Unicode on Windows (cp1252)

**Issue:** Python deployment scripts using arrow characters (`→`, `←`) and emoji in print statements raised `UnicodeEncodeError` when run on Windows with the default `cp1252` console encoding.

**Resolution:** All Python scripts targeting Windows CI/CD runners or developer Windows machines must use **ASCII-only** output characters. Replace arrow glyphs and emoji with ASCII equivalents:

| Replace | With |
|---|---|
| `→` | `->` |
| `←` | `<-` |
| `✓` | `[OK]` |
| `✗` | `[FAIL]` |
| `⚠` | `[WARN]` |

Alternatively, set `PYTHONIOENCODING=utf-8` in the environment before running scripts, but the ASCII fallback is preferred for maximum portability.

---

### 10.8 SDK Deprecation: `client.records.get()`

**Issue:** In Dataverse Python SDK version 1.0.0+, the method `client.records.get()` is deprecated and emits a deprecation warning. In strict CI/CD pipelines configured to treat warnings as errors, this causes script failures.

**Resolution:** Replace all usages of `client.records.get()` with `client.records.list()`:

```python
# Deprecated
result = client.records.get("incidents", filter="...")

# Current
result = client.records.list("incidents", filter="...")
```

Review all automation scripts for this pattern before running in environments with SDK 1.0.0+.

---

*End of Technical Design Document*

---

**Document Control**

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0.0 | 2026-06-23 | ImmConnect Dev Team | Initial draft — full schema, flows, security, deployment guide |

> This document is a controlled artefact. Changes must go through the IB IT Change Advisory Board (CAB) process. The document version must be incremented on any substantive change to schema, flow logic, or security model.
