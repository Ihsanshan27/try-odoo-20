---
name: product-prd-spec
description: >-
  Use this skill when the user asks to create a PRD, Functional Requirements
  (FR) per feature, user flows, MVP scoping, or Odoo status mapping before
  implementing a new Odoo module or Odoo-backed mobile/web application.
---

# Lean PRD & Functional Requirements (FR) Spec

## Purpose
Produce a concise, actionable product specification before coding so backend models, APIs, and frontend/mobile screens stay aligned without over-documentation.

## Output Structure

1. **Product Overview**
   - Problem statement & goal (1–3 sentences).
   - Target users / roles (e.g., Customer/Portal User, Internal Staff, Manager, Admin).
   - **Scope**: explicitly separate **MVP (v1.0)** vs **Out of Scope / v2.0**.

2. **User Flow & Odoo Status Mapping**
   - Short end-to-end flow (mermaid `sequenceDiagram` or `flowchart LR` when helpful).
   - Map user-facing business statuses directly to Odoo model states (e.g., `sale.order`: `draft` / `sale` / `cancel`; `stock.picking`: `assigned` / `done`).

3. **Functional Requirements (FR) per Feature**
   - Group requirements by feature heading (`### Feature: <Name>`).
   - Number IDs hierarchically: `FR-01.1`, `FR-01.2`, etc.
   - For each FR include:
     - **Statement**: clear, testable behavior.
     - **Acceptance Criteria**: validation rules, error cases, and expected outcomes.
     - **Odoo Mapping**: target model/fields/methods involved.

4. **API Contract Summary (when mobile/web client exists)**
   - Table with Method & Endpoint, Auth type, Request summary, and Response/Error summary.

5. **Platform & Compliance Checklist (when targeting Play Store / App Store)**
   - HTTPS required in production.
   - Privacy Policy URL.
   - In-app **Account Deletion** flow for apps with login/registration.
   - Push notification / payment webhook verification requirements if applicable.

## File Organization Rule
- Small to medium MVP: put everything in **one** markdown file (e.g., `PRD_<PROJECT>.md`).
- Large multi-module system: split into `docs/prd.md` and `docs/fr/<feature>.md`.

## Handover
- Stop for user review/approval of the PRD & FRs before writing module code.
- Keep everything grounded in Odoo 20 APIs verified against `C:\Program Files\Odoo 20.0.20261210\server\odoo\addons`.
