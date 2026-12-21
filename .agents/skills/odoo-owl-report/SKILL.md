---
name: odoo-owl-report
description: >-
  Use this skill when building Odoo 20 OWL 3 client actions (dashboards,
  kiosks, interactive views), JSON-RPC API controllers, or QWeb PDF reports
  with wizards.
---

# Odoo 20 OWL 3 Components & QWeb PDF Reports

## Part A: OWL 3 Client Actions + JSON-RPC

1. **Controller (`controllers/controllers.py`)**
   - Always use `type='jsonrpc'` (not `type='json'`), `auth='user'`.
   - Keep business logic inside model methods; controllers only delegate.
   - Check group permissions inside model methods for restricted endpoints (`self.env.user.has_group(...)`).

2. **JavaScript Component (`static/src/components/<name>/<name>.js`)**
   - Import from Odoo 20 OWL 3:
     ```js
     import { Component, onWillStart, onWillUnmount, proxy, useProps } from "@odoo/owl";
     import { rpc } from "@web/core/network/rpc";
     import { registry } from "@web/core/registry";
     import { useService } from "@web/core/utils/hooks";
     import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
     ```
   - Use `props = useProps(standardActionServiceProps);` and `this.state = proxy({...});`.
   - Register via `registry.category("actions").add("<module>.<action_tag>", ComponentClass);`.

3. **XML Template (`static/src/components/<name>/<name>.xml`)**
   - Prefix **every** state/getter/method access with **`this.`** (e.g. `this.state.loading`).
   - Use **`t-out`** (never `t-esc`).
   - Use **`t-model.proxy="this.state.field"`** for inputs bound to `proxy(...)`.
   - Use optional chaining / defaults on nested objects before data loads (e.g. `this.state.data.kpis?.total ?? 0`).

4. **Assets & Action**
   - Register `.scss`, `.js`, and `.xml` under `assets['web.assets_backend']` in `__manifest__.py`.
   - Create an `ir.actions.client` record with matching `tag`. Use `target="fullscreen"` for kiosk-style UIs.

---

## Part B: QWeb PDF Report + Wizard

1. **Report Action (`report/<name>_report.xml`)**
   - Model `ir.actions.report` — **omit `report_file`** (removed in Odoo 20).
   - Provide `name`, `model`, `report_type` (`qweb-pdf`), `report_name` (`<module>.<template_id>`), and `print_report_name`.

2. **Parser (`report/<name>_parser.py`)**
   - Inherit `models.AbstractModel` with `_name = 'report.<module>.<template_id>'`.
   - Implement `@api.model def _get_report_values(self, docids, data=None):` returning `doc_ids`, `doc_model`, `docs`, and template context variables.

3. **Template (`report/<name>_templates.xml`)**
   - Use `web.basic_layout` + `<t t-set="company" t-value="env.company"/>` for wizard reports without a `company_id` field.
   - Always use **`t-out`**, **never** `t-esc`.

---

## Validation Check
- Run `py_compile` on controllers/models/parsers.
- Parse all XML templates and scan with:
  `Select-String -Path <template.xml> -Pattern "(?<!this\.)state\.|t-esc|t-model(?!=.proxy)"`
- Confirm all `assets['web.assets_backend']` and `data` paths exist on disk.
- Remind the user to **Upgrade** the module and hard-refresh (`Ctrl + Shift + R`).
