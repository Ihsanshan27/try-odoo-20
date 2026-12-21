---
name: odoo-inherit-module
description: >-
  Use this skill when extending or modifying an existing built-in Odoo 20 module
  (e.g., contacts/res.partner, hr/hr.employee, sale_management/sale.order) via
  _inherit, inherit_id + xpath, method overrides with super(), or QWeb report
  inheritance.
---

# Extending Existing Odoo 20 Modules (Inheritance)

## Golden Rule
**Never edit core Odoo files.** Create a separate extension module inside `e:\Odoo\custom_addons\<target>_extension\`.

## Steps

1. **Inspect Core Target First (Verify-First)**
   - Before writing any code, search `C:\Program Files\Odoo 20.0.20261210\server\odoo\addons\<module>\` using `Select-String` / `read_file` to verify:
     - Exact model name (`_name`).
     - Exact view XML ID (`id="..."`), e.g. `base.view_partner_form`, `hr.view_employee_form`, `sale.view_order_form`.
     - Exact `<xpath>` anchor node and confirm which tab/page contains it.
     - Exact method signature if overriding (e.g. `action_confirm(self)`).

2. **Manifest (`__manifest__.py`)**
   - Put the target module(s) in `'depends'` (e.g. `['base', 'contacts']`, `['hr']`, `['sale_management']`).
   - Set `'application': False`.
   - Do **not** add `ir.access.csv` unless you introduce a brand-new `_name` model or new groups.

3. **Model Inheritance (`models/*.py`)**
   - Use `_inherit = '<target.model>'` **without** `_name`.
   - Restrict sensitive fields with `groups='<module>.<group>'`.
   - When overriding business methods, always validate first and then return `super().<method>(...)`.

4. **View & Report Inheritance (`views/*.xml`, `report/*.xml`)**
   - Always set `<field name="inherit_id" ref="<module>.<view_xml_id>"/>`.
   - Use targeted `<xpath expr="..." position="after|before|inside|attributes">` based on the verified core XML.
   - For QWeb PDF report inheritance, use `<template id="..." inherit_id="<module>.<template_id>">` and **`t-out`** (never `t-esc`).

5. **Validate & Handover**
   - Run `py_compile`, XML parse, and confirm all `manifest['data']` paths exist.
   - Remind the user: restart Odoo service → **Apps → Update Apps List** → **remove the default `Apps` filter** in the search bar (because `'application': False`) → search technical name → **Activate**.
