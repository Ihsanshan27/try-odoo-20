---
name: odoo-new-module
description: >-
  Use this skill when creating a new standalone Odoo 20 module from scratch
  inside e:\Odoo\custom_addons (new _name models, security/ir.access.csv,
  views, sequences, menus, and application: True).
---

# Creating a New Standalone Odoo 20 Module

## Checklist & Steps

1. **Plan Module Structure**
   ```text
   <module_name>/
   ├── __init__.py
   ├── __manifest__.py
   ├── data/
   │   └── ir_sequence_data.xml    # Optional
   ├── models/
   │   ├── __init__.py
   │   └── <model>.py
   ├── security/
   │   ├── <module>_security.xml   # res.groups.privilege + res.groups
   │   └── ir.access.csv           # Odoo 20 unified access & record rules
   └── views/
       ├── <model>_views.xml
       └── menu_views.xml
   ```

2. **Manifest (`__manifest__.py`)**
   - Set `'application': True`, `'installable': True`, `'auto_install': False`.
   - Load order in `'data'`:
     1. `security/<module>_security.xml` (groups first!)
     2. `security/ir.access.csv`
     3. `data/*.xml`
     4. `views/*_views.xml`
     5. `wizard/*.xml` & `report/*.xml`
     6. `views/menu_views.xml` (menus last so all actions exist!)

3. **Models (`models/*.py`)**
   - Define `_name`, `_description`, `_rec_name`, `_order`.
   - Use `models.Constraint(...)` instead of `_sql_constraints`.
   - Use `@api.constrains(...)` for business validation and `@api.model_create_multi` for sequence generation.

4. **Security (`security/`)**
   - In Odoo 20, use `res.groups.privilege` linked to a `base.module_category_*` ID verified in `base/data/ir_module_category_data.xml`.
   - Use `security/ir.access.csv` with exact header:
     `id,name,model_id,group_id/id,operation,domain`
     Example operations: `r`, `cru`, `crud`.

5. **Views (`views/*.xml`)**
   - Use `<list>` (never `<tree>`).
   - Never use `decoration-secondary`; use `decoration-muted`.
   - Never filter non-stored computed fields in `<search>` without a `search=` method.
   - Lock sensitive fields for regular users using `groups="..."` pairs (`readonly="1"` for non-managers).

6. **Validate & Handover**
   - Run `py_compile`, XML parse, RNG checks, and check all `manifest['data']` paths exist.
   - Instruct the user to: restart Odoo service → **Apps → Update Apps List** → search `<module_name>` → **Activate**.
