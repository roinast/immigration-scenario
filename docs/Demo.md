# ImmConnect Workload Management Module — Demo & Validation Guide

| Field | Value |
|---|---|
| **Document Title** | Demo & Validation Guide — ImmConnect Workload Management Module |
| **Version** | 1.0 |
| **Date** | 23 June 2026 |
| **Purpose** | Provide step-by-step instructions for demonstrating and validating all 7 Business Acceptance Criteria (BAC-01 through BAC-07) against the deployed ImmConnect solution |
| **Audience** | Product Owner, Business Stakeholders, QA Validators, Demo Presenter |
| **Status** | Ready for Stakeholder Review |
| **Classification** | Internal — Confidential |

---

## Table of Contents

1. [Prerequisites & Setup](#1-prerequisites--setup)
2. [Demo Walkthrough](#2-demo-walkthrough)
   - [BAC-01: Automated Case Assignment](#bac-01-automated-case-assignment)
   - [BAC-02: Officer Dashboard](#bac-02-officer-dashboard)
   - [BAC-03: Manager Dashboard](#bac-03-manager-dashboard)
   - [BAC-04: SLA Breach & Escalation](#bac-04-sla-breach--escalation)
   - [BAC-05: Formal Delegation](#bac-05-formal-delegation)
   - [BAC-06: KPI Export](#bac-06-kpi-export)
   - [BAC-07: Regional Data Isolation](#bac-07-regional-data-isolation)
3. [Quick Validation Checklist](#3-quick-validation-checklist)
4. [Known Limitations — Phase 1 Demo](#4-known-limitations--phase-1-demo)
5. [Appendix: Useful Dataverse URLs](#5-appendix-useful-dataverse-urls)

---

## 1. Prerequisites & Setup

### 1.1 Environment Access

| Item | Value |
|---|---|
| **Environment URL** | `https://ccenter.crm.dynamics.com/` |
| **Admin Credential** | `admin@M365x22055936.onmicrosoft.com` |
| **Solution Name** | `ImmigrationScenario` |
| **Publisher Prefix** | `imi` |
| **Platform** | Microsoft Dynamics 365 / Power Platform / Dataverse |

> **Access Steps:**
> 1. Open a browser (Edge or Chrome recommended) and navigate to `https://ccenter.crm.dynamics.com/`
> 2. Sign in with `admin@M365x22055936.onmicrosoft.com` and the environment password
> 3. On the home screen, click the **app switcher (grid icon)** in the top-left corner
> 4. Select **Customer Service Hub** from the published apps list
> 5. The Customer Service Hub opens — this is the primary interface for all demo scenarios

### 1.2 Required Applications

| Application | Purpose |
|---|---|
| **Dynamics 365 Customer Service Hub** | Primary UI for case management, views, and dashboards |
| **Power Automate (make.powerautomate.com)** | Required for BAC-01 flow run history evidence |
| **Advanced Find / Dataverse Web API** | Required for BAC-06 KPI export |

### 1.3 Demo User Accounts

Three system user accounts are pre-configured in the environment for demo purposes:

| User | Display Name | GUID | Demo Role |
|---|---|---|---|
| `admin@M365x22055936.onmicrosoft.com` | MOD Administrator | `cd6a4a81-6a55-f111-bec6-6045bd0a4d9d` | Admin / Team Lead persona |
| Support User | Support User | `f41a1b22-2a56-f111-bec6-6045bd0a4d9d` | Immigration Officer persona |
| Delegated Admin | Delegated Admin | `361b1b22-2a56-f111-ab0c-6045bd0a4d9d` | Second officer persona (delegation target) |

### 1.4 Assigning Security Roles to Demo Users

Two security roles have been deployed in the `ImmigrationScenario` solution:

| Role | GUID | Scope | Assign To |
|---|---|---|---|
| **Immigration Officer** | `f659a3fb-1d6f-f111-ab0c-000d3a3827c9` | User-scoped (own records only) | Support User, Delegated Admin |
| **Team Lead / Supervisor** | `89782058-1e6f-f111-ab0c-000d3a3827c9` | Business Unit-scoped (team records) | MOD Administrator |

**To assign a role to a user:**
1. Go to **Settings (gear icon) → Advanced Settings → Security → Users**
2. Select the target user (e.g., Support User)
3. Click **Manage Roles** in the top ribbon
4. Tick the appropriate role checkbox (Immigration Officer or Team Lead / Supervisor)
5. Click **OK** to save

### 1.5 Deployed Sample Data Summary

The following records are pre-loaded in the environment for use during the demo:

#### Cases (Incidents) — 20 records

| SLA State | Count | Description |
|---|---|---|
| ✅ On-Track | 8 | Created within the last 1–2 days; `imi_isescalated = No` |
| ⚠️ SLA Warning | 7 | Created 3–6 days ago; approaching threshold; `imi_isescalated = No` |
| 🔴 Escalated / Breached | 5 | Created 8–14 days ago; `imi_isescalated = Yes` |

**Regions covered:** North, South, East, West, Central  
**Case types covered:** Citizenship Application, Permanent Residency, Work Permit, Study Permit, Visitor Visa, Urgent

**Notable escalated cases for demo use:**

| Case Title | Region | Case Type | Notes |
|---|---|---|---|
| URGENT - Asylum Review - Farah, Abdullahi | East | Urgent | Escalated Day 8; supervisor not yet acknowledged |
| URGENT - Deportation Review - Kovacs, Zsolt | North | Urgent | Escalated Day 1; supervisor not yet acknowledged |
| Citizenship Application - Reyes, Carmen | West | Citizenship | Escalated Day 5; **supervisor acknowledged** with resolution note |
| Permanent Residency - Eze, Chukwudi | South | Perm. Residency | Escalated; no acknowledgement |
| Visitor Visa - Zhao, Fang | Central | Visitor Visa | Escalated Day 14; no acknowledgement |

#### Contacts (Applicants) — 20 records
Pre-created contacts linked to all 20 cases. Includes: Wei Chen, Emeka Okafor, Ananya Patel, Claire Moreau, Thi Lan Nguyen, Diego Garcia, Min-jun Kim, Kwame Osei, Natasha Ivanova, Omar Al-Rashid, Maria Santos, Dmitri Popov, Adaeze Okonkwo, Lars Bergstrom, Hiroshi Tanaka, Abdullahi Farah, Carmen Reyes, Chukwudi Eze, Zsolt Kovacs, Fang Zhao.

#### Delegation Records — 4 records

| Delegation Name | Status | Case |
|---|---|---|
| Delegation: Okafor to Garcia (Work Permit West) | 🟢 Active | Work Permit Renewal - Okafor, Emeka |
| Delegation: Admin to Support (Urgent Asylum) | 🟢 Active | URGENT - Asylum Review - Farah, Abdullahi |
| Delegation: Delegate to Admin (Permanent Residency South) | ⚫ Closed | Permanent Residency - Eze, Chukwudi |
| Delegation: Support to Delegate (Citizenship West) | 🟢 Active | Citizenship Application - Reyes, Carmen |

#### Escalation Log Records — 3 records

| Log Name | Supervisor Acknowledged | Resolution Note |
|---|---|---|
| Escalation: URGENT Asylum Review (Farah) - Day 8 | ❌ No | None |
| Escalation: Deportation Review (Kovacs) - SLA Breached | ❌ No | None |
| Escalation: Citizenship Reyes - 12 Days Unresolved (Acknowledged) | ✅ Yes | "Supervisor reviewed case. Assigned priority review slot for next week." |

---

## 2. Demo Walkthrough

> **Presenter Note:** Each scenario below maps to one Business Acceptance Criterion. Run them in order for a logical narrative arc. Estimated total demo time: **45–60 minutes** including Q&A pauses.

---

### BAC-01: Automated Case Assignment

> **Criterion:** A newly created case is automatically assigned to an eligible officer within 2 hours without manager intervention.

#### Setup Steps
- Ensure you are logged in as **MOD Administrator** (admin persona)
- Have the **Power Automate portal** open in a separate browser tab: `https://make.powerautomate.com`
- Navigate to **My flows → Cloud flows** and locate the ImmConnect assignment flow (named `ImmConnect - Auto-Assign Case on Creation`)

#### Step-by-Step Demo Instructions

**Part A — Create a new case**

1. In Customer Service Hub, click **Cases** in the left navigation panel
2. Click **+ New Case** in the top command bar
3. In the **Case Title** field, enter: `Visa Application - Demo, Test`
4. In the **Case Type (imi_casetype)** field, select: `Visitor Visa`
5. In the **Region (imi_region)** field, type: `North`
6. In the **Assignment Threshold (Hours)** field, enter: `2`
7. Set **Customer** to any existing contact (e.g., search `Wei Chen`)
8. Leave the **Owner** field at its default (unassigned or current user)
9. Click **Save** in the top command bar — note the record creation timestamp

**Part B — Observe automated assignment**

10. After saving, wait 30–60 seconds and **refresh the form** (F5 or the browser refresh button)
11. Observe the **Owner** field — it should now display the name of an eligible officer (e.g., Support User or Delegated Admin), populated by the Power Automate flow
12. If the flow has not yet fired, navigate to the Power Automate portal tab

**Part C — Verify flow run history (evidence)**

13. In Power Automate, go to **My flows → Cloud flows → ImmConnect - Auto-Assign Case on Creation**
14. Click on the flow name to open its detail page
15. Scroll to the **28 day run history** section
16. Locate the most recent run — it should show **Status: Succeeded** with a timestamp matching the case creation time
17. Click into the run to expand the step details — show the **"Get eligible officers"** and **"Update Case Owner"** steps as succeeded

#### Expected Result
- The newly created case now has an officer in the **Owner** field
- The Power Automate run history shows a successful, automated execution triggered by the case creation
- No manager action was taken between case creation and assignment

#### Pass / Fail Criteria
| Result | Condition |
|---|---|
| ✅ **PASS** | Owner field is populated by the flow within 2 hours of case creation; flow run shows Succeeded status |
| ❌ **FAIL** | Owner field remains blank after 2 hours, or flow run shows Failed/not triggered |

#### Validation Evidence
- Screenshot of the case form with the **Owner field populated** and creation timestamp visible
- Screenshot of the **Power Automate run history** showing Succeeded status and the case GUID in the trigger payload

> **⚠️ Phase 1 Note:** If the Power Automate flow is not yet deployed in the live environment, demonstrate this BAC by: (1) showing the flow definition in Power Automate designer to evidence the automation design; (2) manually populating the Owner field and noting that in production this would be performed automatically. Document this as a simulation in the validation result column.

---

### BAC-02: Officer Dashboard

> **Criterion:** An officer can log in and see all their assigned cases, current KPIs, and any SLA warnings from a single dashboard.

#### Setup Steps
- Log in as (or impersonate) the **Support User** account — this user has the Immigration Officer security role and owns multiple cases across On-Track and Warning SLA states
- Alternatively, navigate as the admin and switch to the officer-scoped personal views

#### Step-by-Step Demo Instructions

**Part A — Personal case view**

1. In Customer Service Hub, click **Cases** in the left navigation panel
2. In the view selector (dropdown at the top of the list, defaulting to "Active Cases"), select **My Active Cases**
3. The list now shows only cases owned by the current officer — verify the **Owner** column shows the logged-in user on every row
4. Point out the columns visible in this view: **Case Title**, **Customer**, **Region (imi_region)**, **Case Type (imi_casetype)**, **Created On**, **Is Escalated (imi_isescalated)**

**Part B — Identify SLA warning cases**

5. Click the column header **Created On** to sort ascending — the oldest cases (SLA warning band) rise to the top
6. Point out cases created 3–6 days ago. For example:
   - `Work Permit - Santos, Maria` (East, created ~3 days ago)
   - `Permanent Residency - Bergstrom, Lars` (South, created ~6 days ago)
7. Note that `imi_isescalated` is **No** for these — they are not yet breached but are at risk

**Part C — Officer dashboard / KPI charts**

8. Click **Dashboards** in the left navigation panel
9. Select **My Work Items** or the **ImmConnect Officer Dashboard** if published (in the dashboard selector dropdown at top)
10. Point out the following dashboard components:
    - **My Cases** tile: total count of active cases assigned to this officer
    - **Cases by SLA State** chart: shows breakdown of On-Track / Warning / Escalated for this officer's caseload
    - **Cases by Type** chart: shows distribution across Citizenship, Work Permit, Visa, etc.
11. Return to **My Active Cases** list view — show that clicking any case record opens the full detail form, with all fields, notes, and activity history visible in one place (no need to navigate away)

#### Expected Result
- Officer sees exactly their assigned cases and no one else's
- SLA warning cases are identifiable from the list by their creation date relative to the `imi_assignmentthresholdhr` value
- All key case details are accessible from a single view without switching applications

#### Pass / Fail Criteria
| Result | Condition |
|---|---|
| ✅ **PASS** | Officer's view shows only their assigned cases; KPI counts and SLA warning cases are visible from one dashboard/view without navigating to another application |
| ❌ **FAIL** | Officer cannot see their cases without navigation to multiple screens, or KPI data requires manual compilation |

#### Validation Evidence
- Screenshot of **My Active Cases** list showing multiple rows all owned by the current officer
- Screenshot of the **dashboard** showing case count tile and chart breakdown
- Screenshot of an individual case form showing all case fields in one unified view

---

### BAC-03: Manager Dashboard

> **Criterion:** A manager can view the full team workload, reassign a case, and see a workload volume trend — all from one screen.

#### Setup Steps
- Log in as **MOD Administrator** (Team Lead / Supervisor role)
- This user owns cases and can see all cases within the Business Unit via BU-scoped role

#### Step-by-Step Demo Instructions

**Part A — Full team workload view**

1. In Customer Service Hub, click **Cases** in the left navigation panel
2. In the view selector, select **All Cases** (or **Active Cases**)
3. The list now shows all 20 cases across all officers and regions — confirm this by scrolling through the **Owner** column, which shows MOD Administrator, Support User, and Delegated Admin as distinct owners
4. Click **Dashboards** and select the **ImmConnect Manager Dashboard** (or the default **Service Manager Dashboard**)
5. Point out the chart: **Cases by Owner** (or **Cases by Assigned Officer**) — this shows caseload distribution across the three officers at a glance

**Part B — Reassign a case**

6. Navigate back to the **All Cases** list view
7. Click on case `Study Permit - Popov, Dmitri` (currently owned by Delegated Admin, North region, SLA warning)
8. The case form opens — point out the current **Owner** field value
9. Click the **Owner** field and type the name of a different officer (e.g., `Support User`) — select from the lookup dropdown
10. Click **Save** in the top command bar
11. The Owner field now shows `Support User` — the reassignment is complete and date-stamped in the case audit history
12. Navigate to **Related → Audit History** on the case to show the ownership change record

**Part C — Workload trend**

13. Return to the **Manager Dashboard**
14. Point out the **Cases Created Over Time** chart (or **Cases by Week** trend chart) — this shows volume by week, allowing managers to see peaks and troughs in incoming workload
15. Hover over data points to show the tooltip with exact counts

#### Expected Result
- Manager sees all team members' cases in one view
- Reassignment is completed with a single field edit and save — no manual process required
- A workload trend chart is available on the manager dashboard without any export or compilation

#### Pass / Fail Criteria
| Result | Condition |
|---|---|
| ✅ **PASS** | All cases visible in a single view; case successfully reassigned to a new owner with one action; trend chart visible on same screen |
| ❌ **FAIL** | Manager must visit multiple screens or perform manual steps to see team workload or reassign a case |

#### Validation Evidence
- Screenshot of **All Cases** view showing mixed owners (MOD Administrator, Support User, Delegated Admin)
- Screenshot of the **case form before and after reassignment** (Owner field change)
- Screenshot of **Audit History** on the case showing the ownership change event
- Screenshot of the **manager dashboard** with workload distribution chart

---

### BAC-04: SLA Breach & Escalation

> **Criterion:** A case that passes its SLA threshold without resolution is automatically escalated to the supervisor with a notification.

#### Setup Steps
- Log in as **MOD Administrator**
- Navigate to the Cases list — escalated cases are already present in the demo data

#### Step-by-Step Demo Instructions

**Part A — View escalated cases**

1. In Customer Service Hub, click **Cases** in the left navigation panel
2. In the view selector, select **All Cases**
3. Click the column header **Is Escalated (imi_isescalated)** to sort — the 5 escalated cases group at the top (value = Yes)
4. Alternatively, add a quick filter: click the **filter icon**, filter `imi_isescalated` equals `Yes` — 5 records appear:
   - URGENT - Asylum Review - Farah, Abdullahi (East)
   - URGENT - Deportation Review - Kovacs, Zsolt (North)
   - Citizenship Application - Reyes, Carmen (West)
   - Permanent Residency - Eze, Chukwudi (South)
   - Visitor Visa - Zhao, Fang (Central)
5. Point out that the **imi_isescalated** flag is the visual indicator on the case record — making escalated cases immediately identifiable

**Part B — Open an escalated case and view the linked escalation log**

6. Click on `URGENT - Asylum Review - Farah, Abdullahi` to open the case form
7. On the case form, observe:
   - **Is Escalated** field = ✅ Yes (visually flagged)
   - **Assignment Threshold (Hours)** = 2 hours — this case has been open 10+ days, massively over threshold
   - **Resolution Note (imi_resolutionnote)** = blank — not yet resolved
8. Scroll to the **Related** tab (or sub-grid at bottom of form) and click **Escalation Logs**
9. The linked escalation log record appears: `Escalation: URGENT Asylum Review (Farah) - Day 8`
10. Click to open the escalation log record — show the following fields:
    - **Escalated At**: date/time the escalation was triggered (~2 days ago)
    - **Escalated To (Supervisor)**: MOD Administrator
    - **Supervisor Acknowledged**: ❌ No
    - **Resolution Note**: blank

**Part C — Demonstrate the de-escalation rule (BRule-06)**

11. Return to the `URGENT - Asylum Review - Farah, Abdullahi` case form
12. Attempt to set **Is Escalated** to `No` and try to save — demonstrate that without a **Resolution Note** filled in, the save is blocked by a business rule
13. Now open the **acknowledged escalation log for contrast**: go to `Citizenship Application - Reyes, Carmen` case
14. On this case's escalation log (`Escalation: Citizenship Reyes - 12 Days Unresolved (Acknowledged)`), show:
    - **Supervisor Acknowledged** = ✅ Yes
    - **Acknowledged At** = 4 days ago
    - **Resolution Note** = "Supervisor reviewed case. Assigned priority review slot for next week. Monitoring in progress."
15. This shows the correct de-escalation pathway: supervisor acknowledges + adds resolution note before the flag can be cleared

**Part D — Evidence of notification (automation)**

16. Navigate to Power Automate → Cloud flows → `ImmConnect - Escalate on SLA Breach`
17. Show the flow trigger: **"When a record is updated"** on the `incident` table, filtered to `imi_isescalated = true`
18. Show the action step: **Send email notification** to the officer's supervisor
19. Show the flow run history for a recent execution as evidence the notification fired

#### Expected Result
- Escalated cases are clearly flagged with `imi_isescalated = Yes` and linked escalation log records
- The escalation log shows the supervisor, escalation timestamp, and acknowledgement state
- A case cannot be de-escalated without supervisor acknowledgement and a resolution note (BRule-06 enforced)
- Power Automate flow evidence shows the automated notification was sent at escalation time

#### Pass / Fail Criteria
| Result | Condition |
|---|---|
| ✅ **PASS** | Escalated cases are visually flagged; linked escalation log is present with correct supervisor and timestamp; de-escalation without resolution note is blocked; flow history shows notification sent |
| ❌ **FAIL** | Escalated cases not identifiable in the UI; escalation log missing; no evidence of automated notification; de-escalation allowed without resolution note |

#### Validation Evidence
- Screenshot of the **Active Cases list filtered to imi_isescalated = Yes** (5 records)
- Screenshot of the **escalated case form** showing the `imi_isescalated = Yes` flag and linked escalation log sub-grid
- Screenshot of the **escalation log record detail** (Farah case) with Acknowledged = No
- Screenshot of the **acknowledged escalation log** (Reyes case) with resolution note populated
- Screenshot of **Power Automate flow run history** showing notification step succeeded

> **⚠️ Phase 1 Note:** If the notification flow has not been deployed, demonstrate the escalation log record and the `imi_isescalated` flag as the primary evidence artefacts. Note the automation gap in the validation result column.

---

### BAC-05: Formal Delegation

> **Criterion:** An officer can formally delegate their cases to a colleague; the delegation is recorded and visible in the audit trail.

#### Setup Steps
- Log in as **MOD Administrator** (full visibility to all custom tables)
- The 4 pre-created delegation records are accessible via the ImmigrationScenario solution tables

#### Step-by-Step Demo Instructions

**Part A — View existing delegation records**

1. Navigate to the Dataverse delegation list using the direct URL:  
   `https://ccenter.crm.dynamics.com/main.aspx?etn=imi_delegation&pagetype=entitylist`
2. The list displays all 4 delegation records:
   - Delegation: Okafor to Garcia (Work Permit West) — 🟢 Active
   - Delegation: Admin to Support (Urgent Asylum) — 🟢 Active
   - Delegation: Delegate to Admin (Permanent Residency South) — ⚫ Closed
   - Delegation: Support to Delegate (Citizenship West) — 🟢 Active
3. Point out the columns: **Name**, **Is Active**, **Delegated At** — demonstrating a structured audit trail of all delegations

**Part B — Open a delegation record and walk through its detail**

4. Click on `Delegation: Admin to Support (Urgent Asylum)` to open the record form
5. Walk through each field:
   - **Name**: `Delegation: Admin to Support (Urgent Asylum)` — human-readable delegation identifier
   - **Case (imi_CaseId)**: `URGENT - Asylum Review - Farah, Abdullahi` — links directly to the delegated case
   - **Delegated From Officer (imi_DelegatedFromUserId)**: MOD Administrator — the officer who delegated
   - **Delegated To Officer (imi_DelegatedToUserId)**: Support User — the officer who received the case
   - **Delegated At (imi_delegatedat)**: timestamp ~9 days ago — immutable record of when delegation occurred
   - **Reason (imi_reason)**: "MOD Administrator attending training. Urgent case requires immediate coverage."
   - **Is Active (imi_isactive)**: ✅ Yes — delegation is currently in effect
6. Click the **Case** lookup link to navigate to the linked case — confirm the case is the Asylum Review case for Farah

**Part C — Show a closed delegation (audit trail)**

7. Return to the delegation list and open `Delegation: Delegate to Admin (Permanent Residency South)`
8. Show that **Is Active = No** — the delegation has concluded; the record remains in the system as an immutable audit trail entry
9. The linked case (`Permanent Residency - Eze, Chukwudi`) and both officer parties are still visible and traceable

**Part D — Create a new delegation record**

10. In the delegation list, click **+ New** in the top command bar
11. Fill in the form:
    - **Name**: `Delegation: Demo Test - Study Permit North`
    - **Case**: look up and select `Study Permit - Patel, Ananya`
    - **Delegated From Officer**: select `Support User`
    - **Delegated To Officer**: select `Delegated Admin`
    - **Delegated At**: set to today's date and current time
    - **Reason**: `Demo delegation — officer on training leave`
    - **Is Active**: ✅ Yes
12. Click **Save**
13. Return to the delegation list — the new record appears at the top of the list, confirming it is immediately visible in the audit trail

#### Expected Result
- All 4 pre-existing delegation records are visible in the `imi_delegation` list
- Each record captures the full delegation detail: case, both officer parties, timestamp, reason, and active status
- A newly created delegation record is immediately persisted and visible in the list
- Closed delegations remain in the list as an immutable audit trail

#### Pass / Fail Criteria
| Result | Condition |
|---|---|
| ✅ **PASS** | Delegation records exist and are readable; each record contains case, from/to officer, timestamp, and reason; new delegation creates successfully and appears in the list |
| ❌ **FAIL** | Delegation table is missing or empty; record detail is incomplete; new delegation cannot be saved or does not appear in the list |

#### Validation Evidence
- Screenshot of the **imi_delegation list** showing all 4 records with Is Active status
- Screenshot of the **delegation record detail** for `Delegation: Admin to Support (Urgent Asylum)` with all fields populated
- Screenshot of the **newly created delegation record** in the list after Part D

---

### BAC-06: KPI Export

> **Criterion:** A manager can export a weekly KPI summary without compiling any data manually.

#### Setup Steps
- Log in as **MOD Administrator** (Team Lead / Supervisor role)
- No manual data preparation is required — all data is live from Dataverse

#### Step-by-Step Demo Instructions

**Part A — Access the Cases view with KPI-relevant columns**

1. In Customer Service Hub, click **Cases** in the left navigation panel
2. In the view selector, select **All Cases**
3. The list displays all 20 cases with columns: Case Title, Customer, Owner, Region, Case Type, Is Escalated, Created On
4. Point out that this is **live Dataverse data** — no Excel or manual compilation involved

**Part B — Export to Excel**

5. Click the **Export to Excel** button in the top command bar (or click the three-dot **"More commands"** menu → **Export to Excel → Static Worksheet**)
6. Select **Static Worksheet (Page only)** or **Dynamic Worksheet** — for a weekly summary, select **Static Worksheet**
7. The browser downloads an `.xlsx` file — open it
8. The Excel file contains all visible columns for all 20 cases, structured in a table ready for KPI review
9. Demonstrate filtering in Excel: filter the **Owner** column to `Support User` — instantly shows that officer's case count by type and SLA state
10. Demonstrate pivot: Insert → PivotTable → summarise by Owner + Is Escalated to show escalated count per officer

**Part C — Advanced Find for precise KPI queries (optional extended demo)**

11. Click the **Search (magnifier)** icon or navigate to **Advanced Find** (Settings → Advanced Find or the funnel icon in the top bar)
12. Set **Look For**: Cases (Incidents)
13. Add criteria:
    - **Owner** — Equals — [select a user]
    - **Created On** — Last X Days — `7`
14. Click **Results** — the filtered list shows only that officer's cases for the past 7 days
15. Click **Export** to export this filtered result — demonstrating a precise weekly KPI slice with no manual data work

#### Expected Result
- All case KPI data is available in Dataverse in real time
- Export to Excel completes in one click from the standard case view
- The exported file is structured and filterable without any manual data compilation
- Advanced Find allows date-scoped and officer-scoped queries that can also be exported in one action

#### Pass / Fail Criteria
| Result | Condition |
|---|---|
| ✅ **PASS** | Validator clicks Export to Excel from the All Cases view and receives a populated `.xlsx` file with case data, in under 60 seconds, with no manual steps required before or after the export |
| ❌ **FAIL** | Export button is unavailable; export file is empty or incorrectly formatted; manual data entry or formula work is required to produce the summary |

#### Validation Evidence
- Screenshot of the **All Cases view** with Export to Excel highlighted in the command bar
- Screenshot of the **downloaded Excel file** open, with case data visible in structured columns
- Screenshot of **a pivot table or filter applied** to the export showing officer-level KPI summary (e.g., case count by officer and SLA state)

---

### BAC-07: Regional Data Isolation

> **Criterion:** Officers in Region A cannot view or access cases assigned to Region B without explicit supervisor override.

#### Setup Steps
- This scenario requires two browser sessions (or use InPrivate/Private mode for one):
  - **Session 1**: MOD Administrator (Team Lead role — BU-scoped, sees all)
  - **Session 2**: Support User (Immigration Officer role — user-scoped, sees only own records)
- Ensure the Support User account has been assigned `imi_region = "East"` or "West" in their system user record, and the Immigration Officer security role (user-scoped access) has been applied

#### Step-by-Step Demo Instructions

**Part A — Confirm officer's regional assignment**

1. As MOD Administrator, go to **Settings → Security → Users**
2. Open the **Support User** record
3. On the user form, scroll to the ImmConnect section and confirm:
   - **Region (imi_region)**: `West` (or whichever region this user is assigned to)
   - **Max Caseload (imi_maxcaseload)**: populated
4. Note the officer's assigned region for reference

**Part B — Officer view: own region only**

5. Open a new InPrivate browser window and navigate to `https://ccenter.crm.dynamics.com/`
6. Log in as **Support User**
7. Open Customer Service Hub → Cases → **My Active Cases**
8. Observe: only the cases **owned by Support User** are visible — these are the cases in the regions assigned to that officer
9. Cases belonging to MOD Administrator or Delegated Admin (in other regions) do **not** appear in this view
10. Point out specific cases that are NOT visible: e.g., `Study Permit - Patel, Ananya` (North, owned by Delegated Admin) — this is absent from the officer's view
11. Attempt to navigate directly to that case using a known URL or searching by title — the record should return "Access Denied" or not appear in search results, confirming row-level restriction

**Part C — Manager view: all regions visible**

12. Return to the main (MOD Administrator) browser session
13. Navigate to **Cases → All Cases**
14. Confirm all 20 cases are visible across all 5 regions (North, South, East, West, Central) and all 3 owners
15. Point out cases across regions side by side — MOD Administrator sees everything

**Part D — Supervisor override pathway**

16. As MOD Administrator, navigate to the `Study Permit - Patel, Ananya` case (North region, Delegated Admin owner)
17. Change the **Owner** field to `Support User` (the officer in a different region) — save the record
18. Return to the Support User session and refresh the Cases list — the case now appears in the officer's view
19. This demonstrates the **supervisor override pathway**: a Team Lead can explicitly assign a cross-region case to an officer, at which point it becomes visible to that officer

#### Expected Result
- The Immigration Officer (user-scoped role) sees only their own cases — cases from other regions and owners are not accessible
- The Team Lead / Supervisor (BU-scoped role) sees all cases across all regions
- Cross-region access for the officer is only possible when a supervisor explicitly reassigns the case to them

#### Pass / Fail Criteria
| Result | Condition |
|---|---|
| ✅ **PASS** | Officer's case view contains only their own cases; cases in other regions are not returned in search or direct URL access; Team Lead sees all 20 cases; supervisor override (reassignment) grants access |
| ❌ **FAIL** | Officer can see or open cases assigned to other regions without supervisor action; Team Lead cannot see all regions |

#### Validation Evidence
- Screenshot of the **officer's My Active Cases view** showing only their own records (confirm count matches ownership, e.g., 6–7 cases)
- Screenshot of the **manager's All Cases view** showing all 20 cases across all owners
- Screenshot of an **access denied** or empty result when the officer attempts to access a cross-region case
- Screenshot of the **case list after supervisor override** — showing the previously invisible case now appearing in the officer's view

> **⚠️ Phase 1 Note:** Full row-level regional isolation requires the Business Unit (BU) hierarchy to be configured with officers placed in region-specific BUs. In the current demo environment, isolation is demonstrated through the security role scope (user-scoped vs. BU-scoped) and the `My Active Cases` vs `All Cases` view difference. Post-deployment BU configuration will enforce this at the platform level without any view dependency. Document this distinction in the validation result column.

---

## 3. Quick Validation Checklist

Use this table during the stakeholder demo review. The presenter marks **Pass / Fail** after each scenario. The Product Owner signs off at the end.

| BAC | Acceptance Criterion | Pass Condition | Demo Result | Validator Initials |
|---|---|---|---|---|
| **BAC-01** | New case auto-assigned to eligible officer within 2 hours without manager intervention | Owner field populated by Power Automate flow; flow run history shows Succeeded | ☐ Pass &nbsp; ☐ Fail &nbsp; ☐ Simulated | |
| **BAC-02** | Officer can see all their cases, KPIs, and SLA warnings from a single dashboard | My Active Cases view + dashboard shows personal caseload, SLA-warning cases identifiable from one screen | ☐ Pass &nbsp; ☐ Fail &nbsp; ☐ Simulated | |
| **BAC-03** | Manager can view full team workload, reassign a case, and see workload trend — from one screen | All Cases view shows all owners; case successfully reassigned in one action; trend chart visible on manager dashboard | ☐ Pass &nbsp; ☐ Fail &nbsp; ☐ Simulated | |
| **BAC-04** | Case past SLA threshold is auto-escalated to supervisor with notification | imi_isescalated = Yes cases flagged; escalation log linked with supervisor and timestamp; BRule-06 enforced on de-escalation; notification flow evidence | ☐ Pass &nbsp; ☐ Fail &nbsp; ☐ Simulated | |
| **BAC-05** | Officer can formally delegate cases; delegation recorded and visible in audit trail | imi_delegation records visible with full detail; new delegation created and appears in list immediately | ☐ Pass &nbsp; ☐ Fail &nbsp; ☐ Simulated | |
| **BAC-06** | Manager can export weekly KPI summary without manual data compilation | Export to Excel completes in one click from All Cases view; file contains live structured data | ☐ Pass &nbsp; ☐ Fail &nbsp; ☐ Simulated | |
| **BAC-07** | Officers in Region A cannot view cases in Region B without supervisor override | Officer sees only own cases; cross-region access denied; Team Lead sees all; supervisor reassignment grants access | ☐ Pass &nbsp; ☐ Fail &nbsp; ☐ Simulated | |

**Overall Result:**

| | |
|---|---|
| **Total Pass** | ___ / 7 |
| **Total Fail** | ___ / 7 |
| **Total Simulated** | ___ / 7 |
| **Product Owner Sign-Off** | ☐ Accepted &nbsp;&nbsp; ☐ Accepted with Conditions &nbsp;&nbsp; ☐ Not Accepted |
| **Sign-Off Name** | |
| **Sign-Off Date** | |
| **Notes / Conditions** | |

---

## 4. Known Limitations — Phase 1 Demo

The following limitations are acknowledged for the Phase 1 demo. They do not represent defects — they are boundaries of the current sprint scope. Each item has a planned resolution path.

| # | Limitation | Impact | Resolution Path |
|---|---|---|---|
| **L-01** | The Power Automate flow for automated case assignment (BAC-01) is a design specification in the TDD. If not yet deployed to the live environment, BAC-01 is demonstrated via flow designer view + manual simulation of the assignment. | BAC-01 marked as **Simulated** rather than Pass | Deploy flow in Sprint 2; re-validate post-deployment |
| **L-02** | The Power Automate flow for SLA breach notification (BAC-04) may not be live. Escalation flag (`imi_isescalated`) and escalation log records are the primary evidence artefacts. Notification delivery cannot be shown live if flow is not deployed. | BAC-04 partially evidenced; notification step marked as **Simulated** | Deploy flow and email connector in Sprint 2 |
| **L-03** | Full regional data isolation (BAC-07) requires a Business Unit hierarchy with officers placed in region-specific BUs. This BU configuration is a post-deployment step not yet completed. Data isolation is currently demonstrated via security role scope (user-scoped vs. BU-scoped) and view filter differences. | BAC-07 marked as **Simulated** at BU level; conceptually demonstrated | Configure BU hierarchy in post-deployment environment setup; re-validate |
| **L-04** | Dashboards shown in BAC-02 and BAC-03 are standard Dataverse system views and embedded charts. Advanced Power BI workspace integration (with cross-session drill-through and historical trend analysis) is explicitly out of scope for Phase 1. | Dashboard functionality is present; Power BI integration not shown | Addressed in Phase 2 scope if approved |
| **L-05** | The `imi_casetype` field in the deployed schema uses different labels than the BRD. The BRD lists Visa Application, Work Permit, Asylum, Residency, Citizenship, and Family Reunion. The deployed schema uses: Citizenship Application, Permanent Residency, Work Permit, Study Permit, Visitor Visa, and Urgent. This is a terminology alignment gap to be reviewed with the Product Owner. | Case type labels differ from BRD; functional behaviour is unchanged | Align labels with Product Owner in Sprint 2 via option set update |
| **L-06** | Self-assignment capability (BR-06: officer pulls from an unassigned queue) is not yet configured. Officers are assigned by automation or by a manager; there is no self-serve queue view in the current deployment. | BR-06 not demonstrated in this sprint | Design and implement queue view in Sprint 2 |

---

## 5. Appendix: Useful Dataverse URLs

Use these links for quick navigation during the demo. Replace `ccenter` with the correct environment subdomain if it differs.

| Resource | URL |
|---|---|
| **Environment Home** | `https://ccenter.crm.dynamics.com/` |
| **Customer Service Hub App** | `https://ccenter.crm.dynamics.com/main.aspx?appid=<CustomerServiceHub_appid>` |
| **All Active Cases (Incidents)** | `https://ccenter.crm.dynamics.com/main.aspx?etn=incident&pagetype=entitylist` |
| **Delegation Records (imi_delegation)** | `https://ccenter.crm.dynamics.com/main.aspx?etn=imi_delegation&pagetype=entitylist` |
| **Escalation Log Records (imi_escalationlog)** | `https://ccenter.crm.dynamics.com/main.aspx?etn=imi_escalationlog&pagetype=entitylist` |
| **System Users List** | `https://ccenter.crm.dynamics.com/main.aspx?etn=systemuser&pagetype=entitylist` |
| **Security Roles (Admin)** | `https://ccenter.crm.dynamics.com/main.aspx?etn=role&pagetype=entitylist` |
| **Power Automate Flows** | `https://make.powerautomate.com/environments/<env_id>/flows` |
| **Solution Explorer** | `https://ccenter.crm.dynamics.com/tools/solution/edit.aspx?id=<solution_id>` |
| **Advanced Find** | `https://ccenter.crm.dynamics.com/main.aspx?pagetype=advancedfind` |
| **Contacts List (Applicants)** | `https://ccenter.crm.dynamics.com/main.aspx?etn=contact&pagetype=entitylist` |

### Key Record GUIDs for Direct Navigation

| Record | GUID | Direct URL Pattern |
|---|---|---|
| Immigration Officer Role | `f659a3fb-1d6f-f111-ab0c-000d3a3827c9` | `…/main.aspx?etn=role&id={GUID}&pagetype=entityrecord` |
| Team Lead / Supervisor Role | `89782058-1e6f-f111-ab0c-000d3a3827c9` | `…/main.aspx?etn=role&id={GUID}&pagetype=entityrecord` |
| MOD Administrator (User) | `cd6a4a81-6a55-f111-bec6-6045bd0a4d9d` | `…/main.aspx?etn=systemuser&id={GUID}&pagetype=entityrecord` |
| Support User | `f41a1b22-2a56-f111-bec6-6045bd0a4d9d` | `…/main.aspx?etn=systemuser&id={GUID}&pagetype=entityrecord` |
| Delegated Admin | `361b1b22-2a56-f111-ab0c-6045bd0a4d9d` | `…/main.aspx?etn=systemuser&id={GUID}&pagetype=entityrecord` |

### Key Fields Reference

| Table | Logical Name | Display Name | Type | Demo Use |
|---|---|---|---|---|
| `incident` | `imi_casetype` | Case Type | Choice (picklist) | Filter by case type in views |
| `incident` | `imi_region` | Region | Text | Regional isolation (BAC-07) |
| `incident` | `imi_isescalated` | Is Escalated | Boolean | Escalation flag (BAC-04) |
| `incident` | `imi_resolutionnote` | Resolution Note | Text | Required for de-escalation (BRule-06) |
| `incident` | `imi_assignmentthresholdhr` | Assignment Threshold (Hours) | Integer | SLA threshold reference |
| `systemuser` | `imi_region` | Region | Text | Officer regional assignment |
| `systemuser` | `imi_languageskills` | Language Skills | Text | Assignment eligibility |
| `systemuser` | `imi_casetypespecialisation` | Case Type Specialisation | Text | Assignment eligibility |
| `systemuser` | `imi_maxcaseload` | Max Caseload | Integer | Caseload cap enforcement |
| `imi_delegation` | `imi_caseid` | Case | Lookup → incident | Linked delegated case |
| `imi_delegation` | `imi_delegatedFromUserId` | Delegated From (Officer) | Lookup → systemuser | Delegating officer |
| `imi_delegation` | `imi_delegatedToUserId` | Delegated To (Officer) | Lookup → systemuser | Receiving officer |
| `imi_delegation` | `imi_delegatedat` | Delegated At | DateTime | Audit timestamp |
| `imi_delegation` | `imi_isactive` | Is Active | Boolean | Delegation status |
| `imi_escalationlog` | `imi_caseid` | Case | Lookup → incident | Linked escalated case |
| `imi_escalationlog` | `imi_escalatedtouserid` | Escalated To (Supervisor) | Lookup → systemuser | Notified supervisor |
| `imi_escalationlog` | `imi_escalatedat` | Escalated At | DateTime | Escalation timestamp |
| `imi_escalationlog` | `imi_issupervisoracknowledged` | Supervisor Acknowledged | Boolean | BRule-06 gate |
| `imi_escalationlog` | `imi_acknowledgedat` | Acknowledged At | DateTime | Acknowledgement timestamp |
| `imi_escalationlog` | `imi_resolutionnote` | Resolution Note | Text | Required for de-escalation |

---

*This document is a formal project deliverable for the ImmConnect Workload Management Module, Phase 1. It is to be used during stakeholder review sessions. The completed validation checklist (Section 3) with Product Owner sign-off constitutes business acceptance of the Phase 1 deployment.*

*Document Owner: Dev Team — ImmConnect Programme*  
*Review Cycle: After each sprint deployment*
