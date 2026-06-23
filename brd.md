# Business Requirements Document
## Scenario 7: Immigration Case Workload Management

| Field | Value |
|---|---|
| **Document Version** | 1.0 — Draft |
| **Date** | June 2026 |
| **Document Owner** | Business Analyst — Workload Management Programme |
| **Reviewed By** | Product Owner, Operations Director, IT Technical Lead |
| **Status** | Draft — Pending Stakeholder Sign-Off |
| **Classification** | Internal — Confidential |

---

## 1. Executive Summary

The Immigration Bureau (IB) is a federal agency responsible for managing immigration applications, issuing credentials, and supporting newcomers. IB is undertaking a digital transformation initiative through a new platform called **ImmConnect**, built on Microsoft Dynamics 365 and Power Platform.

Historically, IB operated with fragmented systems and fully manual processes. Workload distribution was managed through spreadsheets, emails, and shared drives. Officers printed forms, entered data across multiple disconnected systems, and relied on managers to manually monitor backlogs every week. This approach has produced significant operational inefficiencies that directly affect service delivery quality and staff wellbeing.

This document captures the **business requirements** for the **Workload Management Module** — the first module to be delivered under the ImmConnect programme. The module covers case assignment, task management, officer and manager dashboards, notification and escalation automation, and performance KPI visibility.

**Expected business benefit:** Eliminate manual workload coordination, reduce case overdue rates by 70%, provide real-time visibility to managers and officers, and measurably improve SLA compliance within 12 months of go-live.

---

## 2. Business Problem & Opportunity

### 2.1 Current State

IB currently manages its entire case workload using the following manual processes:

- Applications are received via mail, email, or uploaded PDFs and manually logged into tracking spreadsheets
- Managers review backlog spreadsheets weekly to manually assign cases based on availability or perceived urgency
- Officers handle physical files or PDF forms stored in shared drives
- Updates are tracked across multiple systems — one for notes, another for case status, and a third for document storage
- Officers manage personal workloads using individual to-do lists or shared folders
- Communication happens via email; delegation of tasks is informal and undocumented
- When an officer is absent, colleagues must be notified manually to cover pending items
- SLA tracking is done by individual officers in their own Excel sheets, with no central monitoring or automated alerts
- Managers generate KPI reports by compiling data from multiple Excel files; no real-time insight is available

### 2.2 Pain Points & Business Impact

| Pain Point | Business Impact |
|---|---|
| Manual case assignment via spreadsheet review | Assignments delayed by 2–5 days; managers spend 6–10 hours per week on distribution |
| No real-time workload visibility | Officers and managers cannot identify overburdened staff; reactive rather than proactive management |
| Informal delegation when officers are absent | Pending cases fall through the cracks; no audit trail of who picked up work |
| Manual SLA tracking in Excel | Overdue cases detected only after the fact; SLA breaches avoidable with automated alerts |
| Multiple disconnected systems for notes, status, and documents | Officers duplicate data entry; risk of conflicting versions; high error rate |
| No self-assignment or task queue for officers | Officers cannot take initiative on available tasks; managers are a bottleneck |
| Retrospective KPI reporting from Excel | Leadership decisions made on stale data; weekly meetings driven by anecdote rather than data |
| No escalation automation | Escalations are reactive — only triggered when a stakeholder contacts a manager about a delay |

### 2.3 Opportunity

By implementing a centralised digital workload management solution, IB has the opportunity to:

- Replace all spreadsheet-based assignment and SLA tracking with a rules-based automation engine
- Give officers a single unified case view, eliminating data duplication across systems
- Provide real-time dashboards to both officers (personal KPIs) and managers (team performance and workload distribution)
- Automate escalation of overdue or unassigned cases, shifting from reactive to proactive operations
- Enable formal, auditable task delegation and absence coverage workflows
- Deliver accurate, real-time KPI reporting that replaces ad hoc Excel compilation

### 2.4 Cost of Inaction

Continuing with the current approach carries the following risks:

- Ongoing staff burnout and high turnover driven by uneven and unpredictable workload distribution
- Inconsistent service levels across regional offices with no systemic mechanism for correction
- Regulatory and legal risk from SLA breaches on high-priority immigration cases
- Inability to accurately report on performance, creating accountability gaps for leadership
- Escalating operational cost as manual coordination hours continue to grow with application volume

---

## 3. Business Objectives & Success Metrics

### 3.1 Business Objectives

| # | Objective | Priority |
|---|---|---|
| BO-01 | Eliminate manual case assignment; all cases are assigned via a rules-based engine within 2 hours of intake | Must Have |
| BO-02 | Reduce case SLA breach rate by at least 70% within 12 months of go-live | Must Have |
| BO-03 | Provide officers with a real-time view of their personal workload and KPIs without relying on a manager | Must Have |
| BO-04 | Provide managers with a real-time team performance dashboard eliminating the weekly Excel KPI compilation | Must Have |
| BO-05 | Ensure all task delegation events are formally recorded and auditable | Must Have |
| BO-06 | Reduce manager time spent on manual workload coordination by at least 60% | Should Have |
| BO-07 | Improve officer satisfaction scores related to workload fairness by at least 25% within 12 months | Should Have |

### 3.2 Key Performance Indicators

| KPI | Baseline (Current) | Target (12 months post go-live) |
|---|---|---|
| Case assignment lead time | 2–5 days (manual) | ≤ 2 hours (automated) |
| SLA breach rate | Not measured centrally | ≤ 10% of cases breach SLA |
| Manager hours spent on workload coordination | 6–10 hrs/week | ≤ 2 hrs/week |
| KPI report generation time | 4–6 hrs/week (manual) | Real-time / 0 hrs manual effort |
| Percentage of delegations formally recorded | ~0% | 100% |
| Escalation detection time | Days (reactive) | Same-day (automated) |
| Officer visibility into own KPIs | None | 100% real-time access |

---

## 4. Stakeholder Analysis

| Stakeholder | Role | Interest | Influence | Key Needs |
|---|---|---|---|---|
| **Product Owner (IB)** | Owns product vision, prioritises features | High | High | Delivery of committed features; alignment to business goals |
| **Immigration Officers** | End users; manage cases daily | High | Medium | Simple case view, self-assignment capability, personal KPI visibility |
| **Intake Team** | Handles application intake and data entry | Medium | Low | Reliable case creation flow; clear data entry rules |
| **Supervisors / Team Leads** | Assign tasks, monitor team performance | High | High | Manager dashboard, workload balancing, escalation alerts |
| **IT / Technical Leads** | Oversee infrastructure and integration | Medium | High | Architecture alignment, data security, integration readiness |
| **Project Sponsor (IB Executive)** | Funds project; accountable for outcomes | High | High | KPI improvement, service delivery quality, programme ROI |
| **Avanade Developers** | Configure Dynamics 365 CE based on requirements | High | Medium | Detailed functional requirements; clear acceptance criteria |
| **Avanade Business Analysts** | Elicit requirements, write stories, test cases | High | Medium | Access to stakeholders; clear BRD and FDD to work from |
| **Applicants / Newcomers** | End beneficiaries of faster service | Low | Low | Faster processing times; consistent service across regions |

---

## 5. High-Level Business Requirements

Business requirements are stated in business terms. Technical implementation details are to be determined during functional and technical design.

### 5.1 Case Management

| ID | Business Requirement |
|---|---|
| BR-01 | The business requires the ability to create and manage a case record for each application, capturing case type, received date, priority, assigned officer, and current status. |
| BR-02 | The business requires that officers can view all details of a case — including notes, history, documents, and activity log — in a single unified view. |
| BR-03 | The business requires the ability to search for cases by client name, case ID, case type, or status. |
| BR-04 | The business requires that case status transitions (e.g., Pending → In Review → Completed) are tracked with a date-stamped audit trail. |

### 5.2 Assignment Automation

| ID | Business Requirement |
|---|---|
| BR-05 | The business requires that newly created cases are automatically assigned to an available officer based on defined rules including: geography/region, language requirement, case type specialisation, current caseload, and case urgency. |
| BR-06 | The business requires that officers can self-assign cases from a queue when they are available and eligible based on the same assignment rules. |
| BR-07 | The business requires that unassigned cases trigger a notification to the relevant team lead after a configurable threshold period. |
| BR-08 | The business requires that the assignment rules are maintainable by an administrator without requiring a system deployment. |

### 5.3 Officer Dashboard & Self-Service

| ID | Business Requirement |
|---|---|
| BR-09 | The business requires that each officer has access to a personal dashboard showing their current workload, task queue, and personal KPIs (cases assigned, completed, and overdue). |
| BR-10 | The business requires that officers can view daily, weekly, and monthly performance summaries from their dashboard. |
| BR-11 | The business requires that officers receive real-time notifications for new case assignments, SLA warnings, and supervisor messages. |

### 5.4 Manager Dashboard

| ID | Business Requirement |
|---|---|
| BR-12 | The business requires that team leads and supervisors can view a team-level performance dashboard, showing each officer's assigned, completed, and overdue case counts. |
| BR-13 | The business requires that managers can reassign cases between officers directly from the dashboard. |
| BR-14 | The business requires that managers can view a workload volume summary showing open, completed, and overdue task counts by officer and by team, including basic trends over time (e.g., weekly task volume). |
| BR-15 | The business requires that managers can see which cases are approaching or have exceeded their SLA threshold. |

### 5.5 Delegation & Escalation

| ID | Business Requirement |
|---|---|
| BR-16 | The business requires that officers can formally delegate their assigned cases to a colleague when unavailable (e.g., sick leave, vacation), with a documented record of who delegated, to whom, and when. |
| BR-17 | The business requires that cases remaining unaddressed past their SLA threshold are automatically escalated to the officer's supervisor, with a notification generated at the time of escalation. |
| BR-18 | The business requires that escalated cases are flagged visually in both the officer and manager dashboards until resolved. |

### 5.6 KPI Reporting

| ID | Business Requirement |
|---|---|
| BR-19 | The business requires visual KPI dashboards that display, at minimum: cases assigned per officer per period, completed cases per officer per period, average processing time per case type, and overdue case count. |
| BR-20 | The business requires that KPI data is available in real time, not as a retrospective weekly report. |
| BR-21 | The business requires that managers can export KPI summaries for weekly operational reviews without requiring any manual data compilation. |

---

## 6. Business Rules

| ID | Business Rule |
|---|---|
| BRule-01 | Every case must be assigned to an officer within 2 hours of creation; if no officer is auto-assigned, the case must be flagged to the team lead immediately. |
| BRule-02 | An officer's case load must not exceed the maximum threshold defined per officer type (configurable by an administrator). |
| BRule-03 | SLA timers begin at the moment a case is created in the system, not at the point of assignment. |
| BRule-04 | Cases of type "Urgent" must be prioritised above all other cases in the assignment queue. |
| BRule-05 | Task delegation is only valid if the receiving officer is eligible (available, within caseload limits, and meets the skill requirements of the case). |
| BRule-06 | An escalated case cannot be de-escalated without supervisor acknowledgement and a recorded resolution note. |
| BRule-07 | Officers cannot close or complete a case without adding a mandatory resolution note. |
| BRule-08 | Case history records (status changes, notes, assignments) must be immutable; no deletion is permitted. |

---

## 7. Assumptions, Constraints & Dependencies

### 7.1 Assumptions

| # | Assumption |
|---|---|
| A-01 | All officers and managers have standard corporate devices capable of accessing a web-based platform. |
| A-02 | Assignment rules (skill mappings, language requirements, regional assignments) will be agreed and documented before system configuration begins. |
| A-03 | Officer availability and leave schedules will be maintained in the system to support accurate assignment logic. |
| A-04 | Case types, SLA thresholds, and priority levels will be defined and approved by the Product Owner before go-live. |
| A-05 | The ImmConnect platform will integrate with the existing case intake portal in a future phase; in Phase 1, cases can be created manually or via data import. |

### 7.2 Constraints

| # | Constraint |
|---|---|
| C-01 | The solution must comply with all applicable data privacy regulations governing handling of personal immigration information. |
| C-02 | The platform must support role-based data visibility — officers must only see cases within their assigned region and programme. |
| C-03 | The Workload Management Module must go-live within 12 months of the programme start date. |
| C-04 | No specialist hardware may be required; the solution must run on standard corporate devices via a browser. |

### 7.3 Dependencies

| # | Dependency |
|---|---|
| D-01 | Officer roster, regional assignments, and skill profiles must be available and validated before configuration begins. |
| D-02 | SLA definitions and case type taxonomy must be approved by operations leadership before development. |
| D-03 | Assignment rule configuration must be completed and tested before the automated assignment engine can go live. |

---

## 8. Out of Scope

The following items are explicitly excluded from this initiative (Phase 1):

- Online applicant self-service portal and application intake automation
- Integration with external identity or immigration data systems
- Automated document parsing or AI-based application assessment
- Payroll, HR, or rostering system integration
- Mobile application development
- Reporting beyond the embedded dashboards (e.g., Power BI workspace deployment)

---

## 9. Business Acceptance Criteria

The business will consider this solution successfully delivered when all of the following criteria are met:

| # | Acceptance Criterion |
|---|---|
| BAC-01 | A newly created case is automatically assigned to an eligible officer within 2 hours without manager intervention. |
| BAC-02 | An officer can log in and see all their assigned cases, current KPIs, and any SLA warnings from a single dashboard. |
| BAC-03 | A manager can view the full team workload, reassign a case, and see a workload volume trend — all from one screen. |
| BAC-04 | A case that passes its SLA threshold without resolution is automatically escalated to the supervisor with a notification. |
| BAC-05 | An officer can formally delegate their cases to a colleague; the delegation is recorded and visible in the audit trail. |
| BAC-06 | A manager can export a weekly KPI summary without compiling any data manually. |
| BAC-07 | Officers in Region A cannot view or access cases assigned to Region B without explicit supervisor override. |

---

## 10. Glossary

| Term | Definition |
|---|---|
| **Case** | A record representing a single immigration application or related task being managed by IB |
| **SLA (Service Level Agreement)** | A defined timeframe within which a case must be reviewed, assigned, or resolved |
| **Assignment Automation Engine** | The rules-based component that assigns cases to officers automatically based on configured criteria |
| **Workload Volume Summary** | A view showing the number of open, completed, and overdue tasks per officer and team, with trend data |
| **Delegation** | The formal transfer of a case from one officer to another, with a recorded reason and audit trail |
| **Escalation** | Automatic promotion of an overdue or unassigned case to the officer's supervisor with a system notification |
| **KPI** | Key Performance Indicator — a measurable value tracking operational performance (e.g., cases completed per week) |
| **Officer Dashboard** | A personalised view for immigration officers showing their case queue, workload, and personal KPIs |
| **Manager Dashboard** | A team-level view for supervisors showing officer performance, team workload, and escalation flags |
| **ImmConnect** | The name of IB's new digital platform built on Microsoft Dynamics 365 and Power Platform |

---

## 11. Dataverse / MCP Context

This section provides directional hints for the Dataverse Skills tasks to be executed during the workshop. These are implementation-level activities that flow from the business requirements defined above.

| Skill | Task |
|---|---|
| `dv-connect` | Authenticate and register the MCP server for the ImmConnect Dataverse environment |
| `dv-metadata` | Create tables: Case, Officer, Team, Assignment, SLA Rule, Delegation, Escalation Log |
| `dv-data` | Generate 20 sample case records across multiple types, regions, and officers |
| `dv-query` | Query: *"Which cases are overdue? Which officers have the highest caseload?"* |
| `dv-security` | Create security roles: Immigration Officer, Team Lead / Supervisor, System Administrator |
| `dv-admin` | Configure assignment rule logic and SLA timer settings |

---

## 12. Workshop Deliverables

Participants are expected to use this BRD as the foundation to produce the following artefacts during the workshop:

| # | Deliverable | Owner Role |
|---|---|---|
| 1 | **Complete FDD** — detailed functional requirements, field definitions, business rules, UI/form descriptions | Functional Lead + BA |
| 2 | **Technical Design Document (TDD)** — Dataverse schema, relationships, Power Automate flows, security model | Solution Architect + Developer |
| 3 | **Data Model** — entity diagram with field types, required/optional, relationships and cardinality | Solution Architect |
| 4 | **Working Solution** — tables, views, dashboards, assignment automation, security roles deployed in Dataverse | Developer |
| 5 | **Sample Data Set** — 20 case records with realistic officer assignments, SLA states, and escalation examples | Developer |
| 6 | **Demo & Validation** — end-to-end walkthrough: case created → auto-assigned → SLA triggered → escalated | QA/Presenter |

---

*This document represents the business view of requirements. It does not prescribe a technical solution. The Functional Design Document (FDD) and Technical Design Document (TDD) will be derived from this BRD during the design phase.*
