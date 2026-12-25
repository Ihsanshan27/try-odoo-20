RPC_ERROR

Odoo Server Error

Occurred on localhost:8069 on model attendance.record on 25/Dec/2026 09:11:57

Traceback (most recent call last):
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\http\router.py", line 456, in serve_db
    return retrying(serve_func, env=request.env)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\http\retrying.py", line 56, in retrying
    result = func()
             ^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\http\router.py", line 603, in serve_ir_http
    response = request.dispatcher.dispatch(rule.endpoint, args)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\http\dispatcher.py", line 371, in dispatch
    result = self.request.registry['ir.http']._dispatch(endpoint)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\addons\base\models\ir_http.py", line 483, in _dispatch
    result = endpoint(**request.params)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\http\routing_map.py", line 218, in route_wrapper
    result = endpoint(self, *args, **params_ok)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\addons\web\controllers\dataset.py", line 32, in call_kw
    return call_kw(request.env[model], method, args, kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\service\model.py", line 37, in call_kw
    method = get_public_method(model, name)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Program Files\Odoo 20.0.20261210\server\odoo\orm\models.py", line 214, in get_public_method
    raise AttributeError(f"The method '{model._name}.{name}' does not exist")  # noqa: TRY004
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: The method 'attendance.record.get_unusual_days' does not exist

The above server error caused the following client error:
RPC_ERROR: Odoo Server Error
    RPC_ERROR
        at makeErrorFromResponse (http://localhost:8069/web/assets/1331d02/web.assets_web.min.js:3360:165)
        at XMLHttpRequest.<anonymous> (http://localhost:8069/web/assets/1331d02/web.assets_web.min.js:3367:13)