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
