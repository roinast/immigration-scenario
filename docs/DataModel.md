# ImmConnect Workload Management Module — Data Model

| Field              | Value                                            |
|--------------------|--------------------------------------------------|
| **Document Title** | Data Model — ImmConnect Workload Management Module |
| **Version**        | 1.0                                              |
| **Date**           | 23 June 2026                                     |
| **Status**         | Draft — Pending Technical Review                 |
| **Author**         | Solution Architect                               |
| **Reviewed By**    | IT Technical Lead, Business Analyst              |
| **Project**        | ImmConnect — Immigration Bureau (IB)             |
| **Platform**       | Microsoft Dynamics 365 CE / Power Platform / Dataverse |
| **Solution**       | `ImmigrationScenario` · Publisher prefix: `imi`  |
| **Classification** | Internal — Confidential                          |

---

## Table of Contents

1. [Overview](#1-overview)
2. [Entity Relationship Diagram](#2-entity-relationship-diagram)
3. [Table Definitions](#3-table-definitions)
   - 3.1 [imi\_delegation (Delegation)](#31-imi_delegation--delegation)
   - 3.2 [imi\_escalationlog (Escalation Log)](#32-imi_escalationlog--escalation-log)
   - 3.3 [incident (Case) — Extended](#33-incident--case--extended)
   - 3.4 [systemuser (System User) — Extended](#34-systemuser--system-user--extended)
   - 3.5 [contact (Contact) — OOB](#35-contact--contact--oob)
   - 3.6 [queue (Queue) — OOB](#36-queue--queue--oob)
   - 3.7 [queueitem (Queue Item) — OOB](#37-queueitem--queue-item--oob)
   - 3.8 [sla (SLA) — OOB](#38-sla--sla--oob)
   - 3.9 [slaitem (SLA Item) — OOB](#39-slaitem--sla-item--oob)
   - 3.10 [slakpiinstance (SLA KPI Instance) — OOB](#310-slakpiinstance--sla-kpi-instance--oob)
   - 3.11 [team (Team) — OOB](#311-team--team--oob)
4. [Global Option Sets](#4-global-option-sets)
5. [Relationship Matrix](#5-relationship-matrix)
6. [Design Decisions](#6-design-decisions)

---

## 1. Overview

### 1.1 Purpose

This document defines the complete data model for the **ImmConnect Workload Management Module** — the first module delivered under the IB digital transformation programme. It is intended to serve as the authoritative reference for:

- Dataverse table and column definitions, including all custom extensions to out-of-the-box (OOB) tables
- Entity relationships, cardinality, and referential integrity behaviour
- Design rationale for schema choices made during the solution build

This document should be read alongside the **Business Requirements Document (BRD)** (Scenario 7) and the **Technical Design Document (TDD)**.

### 1.2 Scope

The data model covers all Dataverse tables used by or extended for the Workload Management Module within the `ImmigrationScenario` solution. Tables are categorised as:

| Category | Description |
|---|---|
| **Custom — new table** | Tables created specifically for this solution; carry the `imi_` prefix |
| **OOB — extended** | Standard Dynamics 365 CE tables with custom columns added under the `imi_` prefix |
| **OOB — used as-is** | Standard tables consumed without modification |

### 1.3 Design Principles

| Principle | Application |
|---|---|
| **Prefer OOB over custom** | Core case (`incident`), user (`systemuser`), queue, SLA, and contact entities are Dynamics 365 CE standards. Custom tables are only introduced when no OOB entity can carry the required semantics. |
| **Consistent naming** | All custom columns and tables use the `imi_` publisher prefix. Column display names use plain business language; logical names mirror display names in snake_case. |
| **Minimal extension of OOB** | Custom columns are added to OOB tables only where the business requirement cannot be met by existing OOB fields (e.g., `imi_region` added to both `incident` and `systemuser` to support regional matching logic in BR-05). |
| **Immutable audit trail** | Delegation and escalation events are stored as child records (not overwritten fields) to satisfy BRule-08 — case history must be immutable and non-deletable. |
| **SLA via platform-native capability** | D365 CE natively supports SLA definitions (`sla`), SLA items (`slaitem`), and per-case SLA timers (`slakpiinstance`). These OOB mechanisms are used directly rather than re-implementing timer logic in custom tables. |
| **Queue-based self-assignment** | The OOB `queue`/`queueitem` mechanism is used to fulfil BR-06 (officer self-assignment), avoiding the need for a custom assignment table. |

---

## 2. Entity Relationship Diagram

The diagram below shows all tables involved in the Workload Management Module, their key columns, and the relationships between them. Custom tables and custom columns on OOB tables are annotated.

```mermaid
erDiagram
    incident {
        guid incidentid PK
        string title
        int statecode
        int prioritycode
        choice imi_casetype
        string imi_region
        bool imi_isescalated
        text imi_resolutionnote
        int imi_assignmentthresholdhr
        guid customerid FK
        guid ownerid FK
    }

    imi_delegation {
        guid imi_delegationid PK
        string imi_name
        text imi_reason
        datetime imi_delegatedat
        bool imi_isactive
        guid imi_caseid FK
        guid imi_delegatedfromuserid FK
        guid imi_delegatedtouserid FK
    }

    imi_escalationlog {
        guid imi_escalationlogid PK
        string imi_name
        datetime imi_escalatedat
        text imi_resolutionnote
        bool imi_issupervisoracknowledged
        datetime imi_acknowledgedat
        guid imi_caseid FK
        guid imi_escalatedtouserid FK
    }

    systemuser {
        guid systemuserid PK
        string fullname
        string internalemailaddress
        string imi_region
        string imi_languageskills
        string imi_casetypespecialisation
        int imi_maxcaseload
    }

    contact {
        guid contactid PK
        string fullname
        string emailaddress1
        string telephone1
    }

    queue {
        guid queueid PK
        string name
        string description
        int queuetypecode
    }

    queueitem {
        guid queueitemid PK
        guid queueid FK
        guid objectid FK
        string objecttypecode
        guid workerid FK
    }

    sla {
        guid slaid PK
        string name
        int slastatus
        bool isdefault
    }

    slaitem {
        guid slaitemid PK
        guid slaid FK
        string name
        int failuretime
        int warntime
    }

    slakpiinstance {
        guid slakpiinstanceid PK
        guid regarding FK
        string name
        int status
        datetime failuretime
        datetime warningtime
        datetime succeededon
    }

    team {
        guid teamid PK
        string name
        string description
        int teamtype
    }

    incident ||--o{ imi_delegation : "delegated via"
    incident ||--o{ imi_escalationlog : "escalated via"
    incident }o--|| contact : "applicant is"
    incident ||--o{ queueitem : "queued as"
    incident ||--o{ slakpiinstance : "measured by"
    systemuser ||--o{ imi_delegation : "delegates from"
    systemuser ||--o{ imi_delegation : "delegates to"
    systemuser ||--o{ imi_escalationlog : "escalated to"
    systemuser }o--o{ team : "member of"
    queue ||--o{ queueitem : "contains"
    sla ||--o{ slaitem : "defines rules in"
```

> **Diagram notes**
> - Columns prefixed `imi_` on `incident` and `systemuser` are custom extensions; all others are OOB.
> - `queueitem.objectid` is a polymorphic lookup; in this solution it always points to `incident`.
> - `slakpiinstance.regarding` is a polymorphic lookup pointing to `incident`.
> - The `systemuser ↔ team` relationship is the OOB `teammembership_association` N:N.
> - `sla` and `slaitem` are defined at the platform level; there is no direct FK column on `incident` — association is handled internally by the SLA engine via the `slakpiinstance` records it creates.

---

## 3. Table Definitions

---

### 3.1 `imi_delegation` — Delegation

| Attribute        | Value |
|---|---|
| **Display Name** | Delegation |
| **Logical Name** | `imi_delegation` |
| **Schema Name**  | `imi_delegation` |
| **Category**     | Custom — new table |
| **Description**  | Records a formal transfer of ownership of a case from one officer to another. Each delegation event is a discrete, immutable record satisfying BRule-08 and the auditing requirement of BR-16. One case may have multiple delegation records over its lifetime. |
| **Primary Key**  | `imi_delegationid` (GUID, auto-generated) |
| **Primary Field**| `imi_name` |

#### 3.1.1 Columns

| Display Name | Logical Name | Type | Required | Default | Notes |
|---|---|---|---|---|---|
| Name | `imi_name` | Single Line Text (100 chars) | **Yes** | — | Primary field; intended to contain a descriptive label such as `"DEL-00042 – Smith → Jones"`. |
| Reason | `imi_reason` | Multiline Text | No | — | Free-text narrative explaining why the case is being delegated (e.g., sick leave, annual leave, specialist handoff). |
| Delegated At | `imi_delegatedat` | Date & Time | No | — | UTC timestamp of when the delegation was formally recorded. Set by automation on record creation. |
| Is Active | `imi_isactive` | Boolean (Yes/No) | No | **No** | Indicates whether this delegation is currently active. Only one delegation per case should be active at a time; enforced by the calling Power Automate flow. |
| Case | `imi_caseid` | Lookup → `incident` | No | — | The case being delegated. FK to `incident.incidentid`. |
| Delegated From (User) | `imi_delegatedfromuserid` | Lookup → `systemuser` | No | — | The officer who is handing the case over. FK to `systemuser.systemuserid`. |
| Delegated To (User) | `imi_delegatedtouserid` | Lookup → `systemuser` | No | — | The officer receiving the case. FK to `systemuser.systemuserid`. Must satisfy eligibility checks (BRule-05). |

#### 3.1.2 Relationships

| Direction | Relationship Name | Related Table | Column | Cardinality | Notes |
|---|---|---|---|---|---|
| Outbound (N:1) | `imi_imi_delegation_incident_imi_caseid` | `incident` | `imi_caseid` | Many delegations → one case | Cascade Delete: **Restrict** (delegation records must be preserved for audit) |
| Outbound (N:1) | `imi_imi_delegation_su_from` | `systemuser` | `imi_delegatedfromuserid` | Many delegations from one user | Cascade Delete: **Remove Link** |
| Outbound (N:1) | `imi_imi_delegation_su_to` | `systemuser` | `imi_delegatedtouserid` | Many delegations to one user | Cascade Delete: **Remove Link** |

---

### 3.2 `imi_escalationlog` — Escalation Log

| Attribute        | Value |
|---|---|
| **Display Name** | Escalation Log |
| **Logical Name** | `imi_escalationlog` |
| **Schema Name**  | `imi_escalationlog` |
| **Category**     | Custom — new table |
| **Description**  | Records each escalation event raised against a case. An escalation is triggered automatically when a case passes its SLA threshold without resolution (BR-17). Each escalation record captures the time of escalation, the supervisor notified, and the acknowledgement state. De-escalation requires supervisor acknowledgement and a resolution note (BRule-06). |
| **Primary Key**  | `imi_escalationlogid` (GUID, auto-generated) |
| **Primary Field**| `imi_name` |

#### 3.2.1 Columns

| Display Name | Logical Name | Type | Required | Default | Notes |
|---|---|---|---|---|---|
| Name | `imi_name` | Single Line Text (100 chars) | **Yes** | — | Primary field; suggested format: `"ESC-00017 – Case #INC-00482 – 2026-06-23"`. |
| Escalated At | `imi_escalatedat` | Date & Time | No | — | UTC timestamp set automatically when the escalation flow creates the record. |
| Resolution Note | `imi_resolutionnote` | Multiline Text | No | — | Supervisor's written explanation of the resolution or next action. Required before `imi_issupervisoracknowledged` can be set to **Yes** (BRule-06). |
| Supervisor Acknowledged | `imi_issupervisoracknowledged` | Boolean (Yes/No) | No | **No** | Set to **Yes** by the supervisor to confirm they have reviewed the escalation. Triggers de-escalation logic on the parent `incident` record. |
| Acknowledged At | `imi_acknowledgedat` | Date & Time | No | — | UTC timestamp automatically recorded when `imi_issupervisoracknowledged` is set to **Yes**. |
| Case | `imi_caseid` | Lookup → `incident` | No | — | The case that was escalated. FK to `incident.incidentid`. |
| Escalated To (User) | `imi_escalatedtouserid` | Lookup → `systemuser` | No | — | The supervisor who received the escalation notification. FK to `systemuser.systemuserid`. |

#### 3.2.2 Relationships

| Direction | Relationship Name | Related Table | Column | Cardinality | Notes |
|---|---|---|---|---|---|
| Outbound (N:1) | `imi_imi_escalationlog_incident_imi_caseid` | `incident` | `imi_caseid` | Many escalation logs → one case | Cascade Delete: **Restrict** (escalation records are part of the audit trail) |
| Outbound (N:1) | `imi_imi_escalationlog_su_to` | `systemuser` | `imi_escalatedtouserid` | Many escalation logs to one user | Cascade Delete: **Remove Link** |

---

### 3.3 `incident` (Case) — Extended

| Attribute        | Value |
|---|---|
| **Display Name** | Case |
| **Logical Name** | `incident` |
| **Schema Name**  | `Incident` |
| **Category**     | OOB — extended |
| **Description**  | The core case record. In Dynamics 365 CE, `incident` is the standard Case entity. It represents a single immigration application or related task being managed by IB. All workload, assignment, SLA, delegation, and escalation logic relates to an `incident` record. Custom columns have been added under the `imi_` prefix to carry immigration-specific attributes. |
| **Primary Key**  | `incidentid` (GUID) |
| **Primary Field**| `title` |

#### 3.3.1 Columns — OOB (selected, relevant to this module)

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Case Number | `ticketnumber` | Auto-number | System-generated unique reference |
| Title | `title` | Single Line Text | Required; primary display name of the case |
| Status | `statecode` | State (OOB) | Active / Resolved / Cancelled |
| Status Reason | `statuscode` | Status Reason (OOB) | Granular status (In Progress, On Hold, Resolved, etc.) |
| Priority | `prioritycode` | Choice | High / Normal / Low; Urgent cases set via `imi_casetype = Urgent` (BRule-04) |
| Owner | `ownerid` | Owner (User or Team) | The currently assigned officer or team |
| Customer | `customerid` | Lookup → `contact` or `account` | In this solution, always linked to a `contact` (the applicant) |
| Created On | `createdon` | Date & Time | SLA timers start from this value (BRule-03) |
| Modified On | `modifiedon` | Date & Time | System-maintained |
| Resolved On | `resolvedon` | Date & Time | Set when case is closed |
| Description | `description` | Multiline Text | Case narrative |
| SLA | `slainvokedid` | Lookup → `sla` | OOB SLA association |

#### 3.3.2 Columns — Custom (`imi_` prefix)

| Display Name | Logical Name | Type | Required | Default | Notes |
|---|---|---|---|---|---|
| Case Type | `imi_casetype` | Choice (Global OptionSet) | No | — | Categorises the immigration application type. See [Section 4](#4-global-option-sets) for all values. Used in assignment matching (BR-05) and SLA selection. |
| Region | `imi_region` | Single Line Text | No | — | Geographic region of the case (e.g., `"North East"`, `"London"`). Matched against `systemuser.imi_region` for regional assignment (BR-05). |
| Is Escalated | `imi_isescalated` | Boolean (Yes/No) | No | **No** | Flag set to **Yes** when an escalation flow raises an `imi_escalationlog` record. Cleared to **No** only after supervisor acknowledgement (BRule-06). Drives visual flagging in dashboards (BR-18). |
| Resolution Note | `imi_resolutionnote` | Multiline Text | No | — | Officer's closing note. Required before a case can be resolved (BRule-07). Enforced via a Business Rule on the Case form. |
| Assignment Threshold (hrs) | `imi_assignmentthresholdhr` | Whole Number (Integer) | No | **2** | Number of hours after case creation within which the case must be assigned. Defaults to 2 (BRule-01). Configurable per case to support BR-08 without a system deployment. |

#### 3.3.3 Relationships

| Direction | Relationship Name | Related Table | Column | Cardinality | Notes |
|---|---|---|---|---|---|
| Inbound (1:N) | `imi_imi_delegation_incident_imi_caseid` | `imi_delegation` | `imi_caseid` | One case → many delegation records | |
| Inbound (1:N) | `imi_imi_escalationlog_incident_imi_caseid` | `imi_escalationlog` | `imi_caseid` | One case → many escalation log records | |
| Outbound (N:1) | `Incident.customerid` | `contact` | `customerid` | Many cases → one contact (applicant) | OOB polymorphic lookup; constrained to `contact` in this solution |
| Inbound (N:N via junction) | `incident_queue_items` | `queue` (via `queueitem`) | `queueitem.objectid` | One case → many queue entries | OOB; supports self-assignment queue (BR-06) |
| Inbound (1:N) | `incident_sla_kpi_instances` | `slakpiinstance` | `regardingobjectid` | One case → many SLA KPI instances | OOB; one instance per SLA item applied to the case |

---

### 3.4 `systemuser` (System User) — Extended

| Attribute        | Value |
|---|---|
| **Display Name** | User |
| **Logical Name** | `systemuser` |
| **Schema Name**  | `SystemUser` |
| **Category**     | OOB — extended |
| **Description**  | Represents an ImmConnect platform user — typically an immigration officer, supervisor, or administrator. Used by the assignment engine to match eligible officers to cases. Custom columns carry officer-specific attributes that are not covered by OOB `systemuser` fields. |
| **Primary Key**  | `systemuserid` (GUID) |
| **Primary Field**| `fullname` |

#### 3.4.1 Columns — OOB (selected)

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Full Name | `fullname` | Single Line Text | Computed from first/last name |
| Email | `internalemailaddress` | Email | Used for notification routing |
| Business Unit | `businessunitid` | Lookup → `businessunit` | Controls data visibility scope |
| Is Disabled | `isdisabled` | Boolean | Used to exclude inactive users from assignment |

#### 3.4.2 Columns — Custom (`imi_` prefix)

| Display Name | Logical Name | Type | Required | Default | Notes |
|---|---|---|---|---|---|
| Region | `imi_region` | Single Line Text | No | — | Geographic region the officer covers. Matched against `incident.imi_region` during assignment rule evaluation (BR-05). |
| Language Skills | `imi_languageskills` | Single Line Text | No | — | Comma-separated list of languages the officer is proficient in (e.g., `"English, French, Arabic"`). Consumed by the assignment engine for language-based matching (BR-05). |
| Case Type Specialisation | `imi_casetypespecialisation` | Single Line Text | No | — | Comma-separated list of `imi_casetype` labels the officer is qualified to handle (e.g., `"Asylum, Urgent"`). Used by the assignment engine and eligibility check for delegation (BRule-05). |
| Max Caseload | `imi_maxcaseload` | Whole Number (Integer) | No | — | Maximum number of active cases this officer may hold simultaneously. Enforced by the assignment engine to prevent over-allocation (BRule-02). Configurable per officer by an administrator (BR-08). |

#### 3.4.3 Relationships

| Direction | Relationship Name | Related Table | Column | Cardinality | Notes |
|---|---|---|---|---|---|
| Inbound (1:N) | `imi_imi_delegation_su_from` | `imi_delegation` | `imi_delegatedfromuserid` | One user → many outbound delegations | |
| Inbound (1:N) | `imi_imi_delegation_su_to` | `imi_delegation` | `imi_delegatedtouserid` | One user → many inbound delegations | |
| Inbound (1:N) | `imi_imi_escalationlog_su_to` | `imi_escalationlog` | `imi_escalatedtouserid` | One user → many escalations received | |
| Inbound/Outbound (N:N) | `teammembership_association` | `team` | OOB association | Many users ↔ many teams | OOB relationship; used for regional/programme officer groupings |

---

### 3.5 `contact` (Contact) — OOB

| Attribute        | Value |
|---|---|
| **Display Name** | Contact |
| **Logical Name** | `contact` |
| **Schema Name**  | `Contact` |
| **Category**     | OOB — used as-is |
| **Description**  | Represents the immigration applicant or client associated with a case. A contact record is linked to one or more `incident` records as the customer. No custom columns are added to `contact` in Phase 1; the standard OOB fields (name, email, phone, address) are sufficient for applicant identity. |
| **Primary Key**  | `contactid` (GUID) |

#### 3.5.1 Key OOB Columns (used in this solution)

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Full Name | `fullname` | Computed | Display name for applicant lookup |
| First Name | `firstname` | Single Line Text | |
| Last Name | `lastname` | Single Line Text | Required |
| Email | `emailaddress1` | Email | |
| Phone | `telephone1` | Phone | |

#### 3.5.2 Relationships

| Direction | Relationship Name | Related Table | Cardinality | Notes |
|---|---|---|---|---|
| Inbound (1:N) | `incident_customer_contacts` | `incident` | One contact → many cases | OOB; contact is the `customerid` on the case |

---

### 3.6 `queue` (Queue) — OOB

| Attribute        | Value |
|---|---|
| **Display Name** | Queue |
| **Logical Name** | `queue` |
| **Schema Name**  | `Queue` |
| **Category**     | OOB — used as-is |
| **Description**  | Represents a named work queue into which case records are placed for officer self-assignment (BR-06). Queues are configured per region or per case type by an administrator. No custom columns required. |
| **Primary Key**  | `queueid` (GUID) |

#### 3.6.1 Key OOB Columns

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Name | `name` | Single Line Text | Queue display name (e.g., `"London — Asylum Queue"`) |
| Description | `description` | Multiline Text | |
| Queue Type | `queuetypecode` | Choice | Public / Private |

#### 3.6.2 Relationships

| Direction | Relationship Name | Related Table | Cardinality | Notes |
|---|---|---|---|---|
| Inbound (1:N) | `queue_entries` | `queueitem` | One queue → many queue items | OOB |

---

### 3.7 `queueitem` (Queue Item) — OOB

| Attribute        | Value |
|---|---|
| **Display Name** | Queue Item |
| **Logical Name** | `queueitem` |
| **Schema Name**  | `QueueItem` |
| **Category**     | OOB — used as-is |
| **Description**  | A junction record representing a single case's presence in a queue. When an officer self-assigns from the queue (BR-06), Dynamics 365 sets the `workerid` on the queue item and updates the `ownerid` on the associated `incident`. No custom columns required. |
| **Primary Key**  | `queueitemid` (GUID) |

#### 3.7.1 Key OOB Columns

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Queue | `queueid` | Lookup → `queue` | The queue this item belongs to |
| Object (Case) | `objectid` | Lookup (polymorphic) | In this solution, always `incident` |
| Object Type | `objecttypecode` | String | Entity logical name (`"incident"`) |
| Worker | `workerid` | Lookup → `systemuser` or `team` | Set when an officer picks up the item (self-assignment) |
| Entered Queue | `enteredon` | Date & Time | When the case was added to the queue |

#### 3.7.2 Relationships

| Direction | Relationship Name | Related Table | Cardinality | Notes |
|---|---|---|---|---|
| Outbound (N:1) | — | `queue` | Many items → one queue | OOB |
| Outbound (N:1) | — | `incident` | Many items → one case | OOB polymorphic |

---

### 3.8 `sla` (SLA) — OOB

| Attribute        | Value |
|---|---|
| **Display Name** | SLA |
| **Logical Name** | `sla` |
| **Schema Name**  | `SLA` |
| **Category**     | OOB — used as-is |
| **Description**  | Defines a Service Level Agreement that can be applied to cases. One SLA record groups multiple `slaitem` rules. In this solution, SLA records are configured per case type to enforce the response and resolution timeframes required by the business (BRule-03). No custom columns required. |
| **Primary Key**  | `slaid` (GUID) |

#### 3.8.1 Key OOB Columns

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Name | `name` | Single Line Text | E.g., `"Asylum — Standard SLA"` |
| SLA Status | `slastatus` | Choice | Active / Draft |
| Is Default | `isdefault` | Boolean | Whether this SLA is applied to cases automatically |

#### 3.8.2 Relationships

| Direction | Relationship Name | Related Table | Cardinality | Notes |
|---|---|---|---|---|
| Inbound (1:N) | — | `slaitem` | One SLA → many SLA items | OOB |

---

### 3.9 `slaitem` (SLA Item) — OOB

| Attribute        | Value |
|---|---|
| **Display Name** | SLA Item |
| **Logical Name** | `slaitem` |
| **Schema Name**  | `SLAItem` |
| **Category**     | OOB — used as-is |
| **Description**  | Defines an individual threshold rule within an SLA — for example, "Warning at 20 hours, Failure at 48 hours". Each SLA item corresponds to a specific KPI (e.g., First Response, Case Resolution). When a case is active, `slakpiinstance` records are created from these rules. |
| **Primary Key**  | `slaitemid` (GUID) |

#### 3.9.1 Key OOB Columns

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| SLA | `slaid` | Lookup → `sla` | Parent SLA |
| Name | `name` | Single Line Text | Name of this KPI rule |
| Failure Time (minutes) | `failuretime` | Integer | Duration in minutes before SLA is breached |
| Warning Time (minutes) | `warntime` | Integer | Duration in minutes before warning is raised |

---

### 3.10 `slakpiinstance` (SLA KPI Instance) — OOB

| Attribute        | Value |
|---|---|
| **Display Name** | SLA KPI Instance |
| **Logical Name** | `slakpiinstance` |
| **Schema Name**  | `SLAKPIInstance` |
| **Category**     | OOB — used as-is |
| **Description**  | A per-case timer record created automatically by the Dynamics 365 SLA engine when an SLA is applied to a case. Tracks the live status of each SLA KPI — including warning and failure timestamps — and is updated in real time as the case progresses. The SLA KPI instance is the mechanism through which automated escalation is triggered (BR-17): a Power Automate flow monitors `slakpiinstance.status` for the `Nearing Noncompliance` and `Noncompliant` values. |
| **Primary Key**  | `slakpiinstanceid` (GUID) |

#### 3.10.1 Key OOB Columns

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Name | `name` | Single Line Text | Display label for the KPI |
| Regarding | `regardingobjectid` | Lookup → `incident` | The case this timer belongs to |
| Status | `status` | Choice | In Progress / Nearing Noncompliance / Succeeded / Noncompliant / Paused / Cancelled |
| Failure Time | `failuretime` | Date & Time | When the SLA will be / was breached |
| Warning Time | `warningtime` | Date & Time | When the warning threshold will be / was crossed |
| Succeeded On | `succeededon` | Date & Time | When the KPI was met (if applicable) |

#### 3.10.2 Relationships

| Direction | Relationship Name | Related Table | Cardinality | Notes |
|---|---|---|---|---|
| Outbound (N:1) | `incident_sla_kpi_instances` | `incident` | Many KPI instances → one case | OOB |

---

### 3.11 `team` (Team) — OOB

| Attribute        | Value |
|---|---|
| **Display Name** | Team |
| **Logical Name** | `team` |
| **Schema Name**  | `Team` |
| **Category**     | OOB — used as-is |
| **Description**  | Represents a group of users — in this solution, a regional or programme-level officer group. Teams are used to scope security roles (C-02: officers must only see cases within their region) and to support manager-level dashboard views (BR-12) across a defined group of officers. No custom columns required. |
| **Primary Key**  | `teamid` (GUID) |

#### 3.11.1 Key OOB Columns

| Display Name | Logical Name | Type | Notes |
|---|---|---|---|
| Team Name | `name` | Single Line Text | E.g., `"London — Asylum Team"` |
| Team Type | `teamtype` | Choice | Owner / Access |
| Description | `description` | Multiline Text | |
| Administrator | `administratorid` | Lookup → `systemuser` | The supervisor responsible for the team |

#### 3.11.2 Relationships

| Direction | Relationship Name | Related Table | Cardinality | Notes |
|---|---|---|---|---|
| Inbound/Outbound (N:N) | `teammembership_association` | `systemuser` | Many teams ↔ many users | OOB |

---

## 4. Global Option Sets

### 4.1 `imi_casetype` — Case Type

| Integer Value | Label | Notes |
|---|---|---|
| `100000000` | Visa Application | Standard visa processing case |
| `100000001` | Work Permit | Employment authorisation application |
| `100000002` | Asylum | Asylum seeker application — subject to highest SLA sensitivity |
| `100000003` | Residency | Permanent or temporary residency application |
| `100000004` | Citizenship | Naturalisation and citizenship application |
| `100000005` | Family Reunion | Family reunification application |
| `100000006` | Urgent | Cross-cutting urgency flag; must be prioritised above all other types in the assignment queue (BRule-04) |

> **Usage:** `imi_casetype` is a Global Option Set defined at the environment level. It is surfaced on the `incident` table via the `imi_casetype` column. The same option set values are referenced as text in `systemuser.imi_casetypespecialisation` (comma-separated) for assignment matching.

---

## 5. Relationship Matrix

The table below summarises all relationships involving custom tables or custom columns, plus the key OOB relationships used by this module.

| # | Relationship Schema Name | Type | From Table | To Table | From Column | On Delete Behaviour | Notes |
|---|---|---|---|---|---|---|---|
| R-01 | `imi_imi_delegation_incident_imi_caseid` | N:1 | `imi_delegation` | `incident` | `imi_caseid` | **Restrict** | Delegation records must be retained for audit even if case is closed. Deletion of a parent case is blocked if active delegation records exist. |
| R-02 | `imi_imi_delegation_su_from` | N:1 | `imi_delegation` | `systemuser` | `imi_delegatedfromuserid` | **Remove Link** | Delegation records are preserved; FK nullified if the user is deleted. |
| R-03 | `imi_imi_delegation_su_to` | N:1 | `imi_delegation` | `systemuser` | `imi_delegatedtouserid` | **Remove Link** | Delegation records are preserved; FK nullified if the user is deleted. |
| R-04 | `imi_imi_escalationlog_incident_imi_caseid` | N:1 | `imi_escalationlog` | `incident` | `imi_caseid` | **Restrict** | Escalation log is part of the immutable audit trail (BRule-08). |
| R-05 | `imi_imi_escalationlog_su_to` | N:1 | `imi_escalationlog` | `systemuser` | `imi_escalatedtouserid` | **Remove Link** | Escalation records are preserved; FK nullified if the user is deleted. |
| R-06 | `incident_customer_contacts` *(OOB)* | N:1 | `incident` | `contact` | `customerid` | **Remove Link** | OOB polymorphic lookup; constrained to `contact` in this solution. |
| R-07 | `incident_queue_items` *(OOB)* | 1:N (via `queueitem`) | `incident` | `queue` | `queueitem.objectid` | **Cascade Delete** | OOB; `queueitem` records are removed when the case is deleted. |
| R-08 | `incident_sla_kpi_instances` *(OOB)* | 1:N | `incident` | `slakpiinstance` | `regardingobjectid` | **Cascade Delete** | OOB SLA engine; instances are removed when the case is deleted. |
| R-09 | `sla_slaitem` *(OOB)* | 1:N | `sla` | `slaitem` | `slaid` | **Cascade Delete** | OOB; SLA items are removed with their parent SLA. |
| R-10 | `teammembership_association` *(OOB)* | N:N | `systemuser` | `team` | — | **Remove Link** | OOB many-to-many; managed via the team membership association table. |

### 5.1 Cardinality Summary

| Relationship | Cardinality |
|---|---|
| Case → Delegation records | 1 : 0..* |
| Case → Escalation log records | 1 : 0..* |
| Case → Contact (applicant) | * : 1 |
| Case → Queue Items | 1 : 0..* |
| Case → SLA KPI Instances | 1 : 0..* |
| User → Outbound delegation records | 1 : 0..* |
| User → Inbound delegation records | 1 : 0..* |
| User → Escalation log (as supervisor) | 1 : 0..* |
| User ↔ Team | * : * |
| Queue → Queue Items | 1 : 0..* |
| SLA → SLA Items | 1 : 1..* |

---

## 6. Design Decisions

### 6.1 Use of OOB `incident` for Case Records

**Decision:** The core case entity is the OOB `incident` table rather than a new custom table.

**Rationale:**

- `incident` is Dynamics 365 CE's purpose-built case management entity. It includes OOB support for SLA management, queue assignment, status reason transitions, timeline/audit trail, activity feeds, and case closure workflows — all of which are required by this module.
- Using `incident` activates the D365 SLA engine natively, enabling `slakpiinstance` records and breach monitoring without any custom timer logic.
- Routing cases through OOB `queue`/`queueitem` infrastructure supports the self-assignment requirement (BR-06) without additional development.
- Building a parallel custom "Case" table would require re-implementing all of this infrastructure and would exclude the solution from future Dynamics 365 feature upgrades to the Case entity.

**Trade-off acknowledged:** The `incident` table carries many OOB columns not used in this solution. These are hidden from forms and views but remain in the schema. This is acceptable given the significant platform benefits gained.

---

### 6.2 Use of OOB `systemuser` for Officer Records

**Decision:** Officer profiles are stored by extending the OOB `systemuser` table with four custom columns (`imi_region`, `imi_languageskills`, `imi_casetypespecialisation`, `imi_maxcaseload`), rather than creating a separate custom Officer table.

**Rationale:**

- Every officer is already a licensed Dynamics 365 user. The `systemuser` record is the authoritative identity record used by Dataverse for ownership, security roles, queue membership, and notifications.
- Storing officer attributes on `systemuser` means the assignment engine can evaluate eligibility by querying a single record, without requiring a join to a separate profile table.
- A separate Officer table would require maintaining a 1:1 synchronisation with `systemuser`, creating a data consistency risk.
- The four custom fields added are narrow and well-scoped; they do not risk polluting the `systemuser` schema.

---

### 6.3 Custom Table Required: `imi_delegation`

**Decision:** A dedicated custom table is used to store delegation events rather than a field or note on `incident`.

**Rationale:**

- BR-16 requires that each delegation is formally recorded with who delegated, to whom, when, and why. This is a discrete event record, not a single-valued attribute on the case.
- A case may be delegated multiple times over its lifetime (e.g., officer on leave, then specialist handoff). Only a child table supports this 1:N structure.
- BRule-08 requires that case history is immutable. Storing delegation as a separate child record (rather than overwriting fields on `incident`) ensures that every delegation event is permanently preserved.
- The `imi_isactive` flag allows the system to identify the current active delegation without deleting historical records.
- OOB alternatives considered: using the Activity table (too generic, wrong semantic), Notes (unstructured, not queryable), or a field on `incident` (would only capture the most recent delegation, losing history).

---

### 6.4 Custom Table Required: `imi_escalationlog`

**Decision:** A dedicated custom table is used to store escalation events rather than a flag or note on `incident`.

**Rationale:**

- A single boolean flag (`imi_isescalated` on `incident`) is used for real-time UI flagging (BR-18), but it cannot capture the full audit context of each escalation event — specifically: when it was escalated, to which supervisor, whether and when the supervisor acknowledged it, and what resolution note was recorded.
- BRule-06 requires that de-escalation requires supervisor acknowledgement and a recorded resolution note. These attributes belong to the escalation event, not to the case itself.
- BRule-08 (immutable history) requires that escalation records are never overwritten. Child records satisfy this; a single-field approach on `incident` does not.
- A case may, in edge cases, have multiple escalation events over its lifetime. The child table supports this correctly.
- OOB alternatives considered: using Case Resolution (wrong lifecycle), Task/Activity (insufficient schema), or Timeline Notes (unstructured, not reportable against specific fields).

---

### 6.5 SLA via OOB Engine, Not Custom Timer Logic

**Decision:** The D365 CE SLA engine (`sla`, `slaitem`, `slakpiinstance`) is used for all SLA tracking rather than custom countdown fields or a custom timer table.

**Rationale:**

- The OOB SLA engine creates `slakpiinstance` records per case automatically, tracks warning and failure times in real time, and can trigger Power Automate flows on status transitions — covering BRule-03 (timers start at case creation) and BR-17 (automatic escalation on breach).
- Custom timer logic would require a scheduled flow polling cases, creating latency and maintenance overhead.
- The OOB engine respects business hours calendars (relevant for SLA fairness across regions) without additional development.
- `imi_assignmentthresholdhr` on `incident` is retained as a separate, lightweight field specifically to govern the assignment notification threshold (BRule-01), which is distinct from the case resolution SLA and needs to be configurable per case without modifying SLA records.

---

### 6.6 Queue/QueueItem for Self-Assignment

**Decision:** The OOB `queue`/`queueitem` mechanism is used for officer self-assignment rather than a custom assignment table.

**Rationale:**

- D365 CE's Queue entity is purpose-built for exactly this scenario: a pool of work items that users can pick up from. It includes built-in support for routing rules, queue views, and "pick" operations.
- BR-06 requires officers to self-assign from a queue when eligible. OOB queue routing rules can enforce eligibility criteria without custom code.
- Using OOB queues means queue management is configurable by an administrator via the UI (BR-08) without a system deployment.

---

*End of Data Model Document*

*This document reflects the schema as deployed in the `ImmigrationScenario` Dataverse solution. Any schema changes after the date of this document must be reflected in a version increment and reviewed by the Solution Architect and IT Technical Lead.*
