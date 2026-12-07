# DairyPro – Documentation Index

**Product:** DairyPro – Complete Dairy Management System  
**Tagline:** *Smart Dairy. Better Farming.*  
**Phase:** Phase 1 – Requirement Analysis & Architecture (Planning Complete; Awaiting Approval)

---

## Planning Documents

| # | Document | Summary |
|---|----------|---------|
| 01 | [01_requirements_and_tech_stack.md](./01_requirements_and_tech_stack.md) | Workspace/environment audit, functional & non-functional requirements analysis (Modules A–L, 26 screens, multilingual gu/hi/en), finalized technology stack, and missing SDK setup requirements |
| 02 | [02_system_architecture.md](./02_system_architecture.md) | High-level system architecture, data flows, multi-farm RBAC isolation, QR Digital ID Card privacy model, financial double-counting prevention, localization, and external service adapters |
| 03 | [03_database_schema_and_er_diagram.md](./03_database_schema_and_er_diagram.md) | Mermaid ER diagram and normalized PostgreSQL 17 schema for all 17 core tables + auth/session support tables, constraints, indexes, and cross-farm isolation |
| 04 | [04_project_structure_and_api_spec.md](./04_project_structure_and_api_spec.md) | Complete repository folder layout and RESTful `/api/v1` endpoint specification across all modules |
| 05 | [05_dependencies_credentials_roadmap_risks.md](./05_dependencies_credentials_roadmap_risks.md) | Package dependencies, external API credentials & `.env` blueprint, 12-phase development roadmap with QA gates, and technical risk register |
| 06 | [06_testing_guide.md](./06_testing_guide.md) | Complete unit, live PostgreSQL 17 integration, and frontend test documentation |
| 07 | [07_vercel_and_render_deployment.md](./07_vercel_and_render_deployment.md) | Step-by-step deployment guide for Vercel (Frontend) and Render (Backend + PostgreSQL) |
| API | [openapi.json](./openapi.json) | Exported OpenAPI 3.1 specification from FastAPI |

---

## Current Environment Snapshot

- **Workspace:** `c:\Users\Naitik Chavda\OneDrive\Desktop\dairypro` (clean/empty prior to planning)
- **Available Locally:** Python `3.14.7` (`pip`), Node.js `v26.13.0` (`npm 11.20.0`), PostgreSQL `17`, Docker `29.10.1`, Git `2.55.0`
- **Not Installed Locally:** Flutter SDK, Dart SDK, Java JDK / Android SDK
