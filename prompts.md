# Session Prompts

**Session:** 2026-06-23  
**Project:** ImmConnect Workload Management Module  
**Environment:** https://ccenter.crm.dynamics.com/  
**Solution:** ImmigrationScenario  

---

## Setup Prompts

1. connect to 'https://ccenter.crm.dynamics.com/'
2. store all my prompts
3. connect to 'https://ccenter.crm.dynamics.com/'
4. use solution 'Immigration Scenario'

---

## Build Prompts

5. `/init` *(run 4 times)*

6. `please read the brd.md document in this repo and produce a structured summary covering:`
   - `1. the core business problem being solved`
   - `2. all business objectives and kpi targets`
   - `3. all business requirements grouped by category`
   - `4. all business rules - these are non-negotiable constraints`
   - `5. the deliverables expected at the end`
   - `6. the core business entities mentioned in the BRD (make sure to reuse OOB entities)`
   - `7. the business acceptance criterias`
   - `8. what is explicitly out of scope`

7. `execute plan.md`

8. `add to the instructions to use awesome-copilot and ai-team-orchestration whenever possible`

9. `now proceed executing the plan`

10. `please, store the latest prompts in this session`

11. `store the prompts in prompts.md`

12. `store all prompts in prompts.md file`

---

## Session 2 Prompts (2026-06-23 → 2026-06-24)

**Environment:** https://ccenter.crm.dynamics.com/ → migrated to https://org1b64fa35.crm.dynamics.com/

13. `add fleet mode use to the instructions`

14. `please, read the fdd.md and tdd.md files and create a model driven app. Before creating the app, create the form for the tables in this solution. Use agents necessary in the process. Show me the plan before proceeding.`

15. `yes` *(approved plan — proceeded with fleet mode: 4 parallel agents for forms + views, then 2 parallel agents for app + dashboards)*

16. `save this delivery information summary`

17. `please proceed creating all 4 queues + routing rules (per FDD spec) and/or also configure Unified Routing workstreams if necessary`

18. `use classic routing rules`

19. `from now on I'm going to use the environment https://org1b64fa35.crm.dynamics.com/. 1. Update any reference you need and point to this environment. 2. create profiles connecting to this environment 3. Create 'Immigration Solution' in this environment. Create a 'immigration' publisher having 'imi' as prefix 4. Export all components from solution 'Immigration Scenario' at https://ccenter.crm.dynamics.com/ to the 'Immigration Scenario' solution in https://org1b64fa35.crm.dynamics.com/ 5. Save this prompt`

---

## Outcomes

| # | Prompt | Outcome |
|---|---|---|
| 1–4 | Setup / connect | Dataverse connection established, solution identified |
| 5 | `/init` | Session initialised, context loaded |
| 6 | BRD Analysis | `plan.md` produced with 8-section structured summary |
| 7 | `execute plan.md` | Full Dataverse schema, security roles, and sample data deployed |
| 8 | Update Instructions | `.github/copilot-instructions.md` updated; user memory stored |
| 9 | Continue Execution | Solution exported; `docs/FDD.md`, `docs/TDD.md`, `docs/DataModel.md`, `docs/Demo.md` written |
| 10 | Store Memories | 1 new memory stored; 2 existing upvoted |
| 11 | Save Prompts | prompts.md created/updated with full session log |
| 12 | Store all prompts in prompts.md | This file updated with prompt #12 |
| 13 | Fleet mode instructions | `.github/copilot-instructions.md` updated with Fleet Mode section |
| 14 | Model-driven app plan | Plan presented: 3 forms + 7 views + app + 2 dashboards |
| 15 | Execute MDA plan | Fleet mode: 4 agents (forms+views) then 2 agents (app+dashboards). All 8 todos done. |
| 16 | Save delivery summary | Saved to session files: `ImmConnect-Delivery-Summary.md` |
| 17 | Create queues + routing | 4 queues created. Routing rules blocked (CS Hub feature not enabled). |
| 18 | Use classic routing rules | Routing rule set `IMI - Case Intake Routing` created and activated (API: `/routingrules` not `/routingrulesets`). |
| 19 | Migrate to org1b64fa35 | .env updated; auth profiles created; publisher + solution created in new env; solution exported from ccenter and imported to org1b64fa35. |
