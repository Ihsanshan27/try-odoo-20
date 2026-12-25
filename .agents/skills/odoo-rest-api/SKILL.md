---
name: odoo-rest-api
description: >-
  Use this skill when building or modifying external REST/JSON HTTP API
  endpoints in Odoo 20 for mobile apps (Flutter, React Native), web storefronts,
  webhooks, or Postman testing (Bearer token auth, Portal Users, JSON responses).
---

# Odoo 20 REST / JSON API for Mobile & External Clients

## When to Use This vs Internal JSON-RPC
- Internal Odoo OWL frontend -> use `type='jsonrpc'`, `auth='user'` (see `odoo-owl-report`).
- External mobile apps (Play Store / App Store), web storefronts, and payment webhooks -> use `type='http'`, `auth='public'`, `csrf=False` with explicit HTTP status codes and standard JSON payloads.

## Standards & Checklist

1. **Consistent JSON Response Envelope**
   - Always return `Content-Type: application/json` via `request.make_json_response(...)` or `Response(json.dumps(...), status=..., content_type='application/json')`.
   - Success: `{"ok": true, "data": ...}` with HTTP `200` (read/update) or `201` (created).
   - Error: `{"ok": false, "error": "<clear message>"}` with appropriate status (`400`, `401`, `403`, `404`, `500`).

2. **Authentication & Security**
   - End-customers must use **Portal User (`base.group_portal`)**, never Internal User (`base.group_user`).
   - Prefer **opaque Bearer tokens** (`secrets.token_urlsafe(32)`) stored as **SHA-256 hash** in a dedicated model (e.g., `mobile.api.token`) with `expires_at` and `is_active` so tokens can be revoked instantly without extra pip dependencies.
   - Never expose raw passwords, raw tokens (except once on login/register), or internal stack traces in API responses.
   - Always validate record ownership (e.g., `order.partner_id == user.partner_id`) before returning or modifying customer data.
   - Use `sudo()` minimally and only **after** verifying the token and ownership.
   - Verify webhook signatures or shared secret headers before confirming orders/payments.

3. **Versioning & Route Design**
   - Prefix routes with `/api/v1/...`.
   - Use standard HTTP verbs (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`).
   - Include pagination (`page`, `limit`) on list endpoints such as product catalogs and order history.
   - For Play Store compliance on apps with login, include an authenticated account deletion/deactivation endpoint (`DELETE /api/v1/auth/account`) that revokes all tokens.

4. **Odoo 20 Rules & Validation**
   - Use `models.Constraint(...)` (not `_sql_constraints`) on token/API models.
   - Add `security/ir.access.csv` with header `id,name,model_id,group_id/id,operation,domain` restricting admin inspection of token models to `base.group_system`.
   - Verify target model fields (`product.template`, `product.product`, `sale.order`, `res.users`) in `C:\Program Files\Odoo 20.0.20261210\server\odoo\addons` before coding.
   - Run the workspace validator after editing:
     ```powershell
     & "C:\Program Files\Odoo 20.0.20261210\python\python.exe" e:\Odoo\custom_addons\.agents\scripts\check_module.py <module_name>
     ```

5. **Testing Handover**
   - Provide copy-pasteable `curl` / Postman test steps covering auth, happy path, validation error (`400`), unauthorized (`401`), and ownership/not-found (`404`).
   - Clearly distinguish static validation from runtime HTTP testing.
   - Remind the user to restart Odoo service and **Install/Upgrade** the module.
