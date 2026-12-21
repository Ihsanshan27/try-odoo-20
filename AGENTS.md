---
description: Odoo 20 workspace rules to enforce consistency and prevent hallucinations
---

# Odoo 20 Development Rules (`custom_addons`)

## 1. Environment & Paths
- **Odoo Version**: Odoo 20
- **Core Addons**: `C:\Program Files\Odoo 20.0.20261210\server\odoo\addons`
- **Python Interpreter**: `C:\Program Files\Odoo 20.0.20261210\python\python.exe`
- **Custom Addons**: `e:\Odoo\custom_addons`
- **Shell**: Windows PowerShell 5.1 (do not use `&&`, `||`, or `rg` — use `;` and PowerShell cmdlets like `Select-String`).
- **Never edit core Odoo addons.** All customizations must live in modules inside `e:\Odoo\custom_addons`.

## 2. Verify-First Rule (Anti-Hallucination)
- **Before writing `inherit_id`, `<xpath>`, `ref=`, field names, or method overrides**, always inspect the real XML/Python source inside `C:\Program Files\Odoo 20.0.20261210\server\odoo\addons` (using `Select-String` or `read_file`). Never guess XML IDs, anchor nodes, or Odoo 20 APIs from older Odoo 14–18 memory.
- **Ignore OdooLS false positives** like `modelsModel not found` if Python `py_compile` passes.

## 3. Odoo 20 Breaking Changes (MUST Follow)
- **Security**: `ir.model.access` and `ir.rule` are unified into **`ir.access`**. Use `security/ir.access.csv` with header:
  `id,name,model_id,group_id/id,operation,domain`
- **SQL Constraints**: Use `models.Constraint('unique (...)', '...')`, **not** `_sql_constraints`.
- **Views**:
  - Use `<list>`, **not** `<tree>`.
  - Allowed decoration values in list/kanban: `bf`, `it`, `danger`, `info`, `muted`, `primary`, `success`, `warning`. **Never** use `decoration-secondary` (use `decoration-muted`).
  - Do **not** filter on non-stored computed fields in `<search>` views unless they define a `search=` method.
- **QWeb & PDF Reports**:
  - Always use **`t-out`**, **never** `t-esc`.
  - `ir.actions.report` has **no `report_file` field** — omit it.
  - For wizard reports without `company_id`, use `web.basic_layout` with `<t t-set="company" t-value="env.company"/>` and an `AbstractModel` parser (`_name = 'report.<module>.<template_id>'`).
- **HTTP JSON-RPC Controllers**: Use **`type='jsonrpc'`**, **not** `type='json'`.
- **OWL 3 Frontend Components**:
  - Use `proxy({...})` from `@odoo/owl` (not `useState`) and `props = useProps(standardActionServiceProps)` from `@web/webclient/actions/action_plugin`.
  - In XML templates, **always prefix state/methods with `this.`** (e.g. `this.state.loading`), use **`t-out`** (not `t-esc`), and use **`t-model.proxy="this.state.foo"`** for reactive proxy inputs.
- **Timezones**: Database datetimes are UTC. Always format with `fields.Datetime.context_timestamp(...)` using `self.env.user.tz or 'Asia/Jakarta'`.

## 4. Mandatory Validation Before Finishing
Before reporting work as complete, run the workspace validator on every created/modified module:
```powershell
& "C:\Program Files\Odoo 20.0.20261210\python\python.exe" e:\Odoo\custom_addons\.agents\scripts\check_module.py <module_name>
```
This script verifies:
1. `py_compile` + legacy Python anti-patterns (`_sql_constraints`, `type='json'`).
2. XML parse + Odoo 20 RNG schema validation (`list`, `search`, `calendar`, `graph`, `pivot`) + legacy XML/QWeb/OWL 3 checks (`<tree>`, `decoration-secondary`, `t-esc`, `report_file`, `ir.rule`, bare `state.`, `t-model=`).
3. Manifest `data` and `assets` paths exist on disk.
4. `security/ir.access.csv` header and 6-column format.

Also:
- Clearly distinguish **static validation** from **runtime browser verification** — never claim a module was tested in Odoo UI unless observed.
- Always remind the user when a **service restart** or **module Upgrade / Update Apps List** is required (e.g., after adding fields, controllers, or XML views).
