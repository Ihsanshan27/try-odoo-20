import hmac
import json

from odoo import fields, http
from odoo.http import Response, request

from ..models.biometric_log import parse_punch_timestamp


def _json_response(payload, status=200):
    return Response(
        json.dumps(payload, default=str),
        status=status,
        content_type='application/json',
    )


def _ok(data, status=200):
    return _json_response({'ok': True, 'data': data}, status=status)


def _err(message, status=400):
    return _json_response({'ok': False, 'error': message}, status=status)


class FingerprintAttendanceAPI(http.Controller):
    """REST/JSON HTTP API receiving pushes from fingerprint machines or simulators."""

    def _authenticate_device(self, device_sn):
        api_key = (request.httprequest.headers.get('X-Device-Key') or '').strip()
        sn = (device_sn or '').strip()
        if not api_key or not sn:
            return None
        device = request.env['attendance.device'].sudo().search([
            ('serial_number', '=', sn),
            ('active', '=', True),
        ], limit=1)
        if not device or not device.api_key:
            return None
        if not hmac.compare_digest(device.api_key, api_key):
            return None
        return device

    def _read_json_body(self):
        raw = request.httprequest.get_data(as_text=True) or ''
        if not raw.strip():
            return {}
        return json.loads(raw)

    def _serialize_log(self, log):
        return {
            'log_id': log.id,
            'status': log.status,
            'action': log.detected_action,
            'biometric_id': log.biometric_id,
            'employee_name': log.employee_id.name if log.employee_id else None,
            'record_name': log.record_id.name if log.record_id else None,
            'message': log.error_message or 'OK',
        }

    @http.route('/api/v1/attendance/fingerprint/health', type='http', auth='public', methods=['GET'], csrf=False)
    def health(self, device_sn=''):
        device = self._authenticate_device(device_sn)
        if not device:
            return _err('Invalid or inactive device credentials.', status=401)
        return _ok({
            'device_name': device.name,
            'serial_number': device.serial_number,
            'server_time_utc': fields.Datetime.to_string(fields.Datetime.now()),
            'active': device.active,
        })

    @http.route('/api/v1/attendance/fingerprint/push', type='http', auth='public', methods=['POST'], csrf=False)
    def push_single(self):
        try:
            body = self._read_json_body()
        except ValueError:
            return _err('Invalid JSON body.', status=400)

        device = self._authenticate_device(body.get('device_sn'))
        if not device:
            return _err('Invalid or inactive device credentials.', status=401)

        try:
            punch_time = parse_punch_timestamp(body.get('timestamp'))
            log = request.env['attendance.biometric.log'].sudo().ingest_punch(
                device=device,
                biometric_id=body.get('biometric_id'),
                punch_time=punch_time,
                punch_type=body.get('punch_type', 'auto'),
                raw_payload=body,
            )
        except ValueError as exc:
            return _err(str(exc), status=400)

        return _ok(self._serialize_log(log))

    @http.route('/api/v1/attendance/fingerprint/batch', type='http', auth='public', methods=['POST'], csrf=False)
    def push_batch(self):
        try:
            body = self._read_json_body()
        except ValueError:
            return _err('Invalid JSON body.', status=400)

        device = self._authenticate_device(body.get('device_sn'))
        if not device:
            return _err('Invalid or inactive device credentials.', status=401)

        logs_payload = body.get('logs')
        if not isinstance(logs_payload, list) or not logs_payload:
            return _err('"logs" must be a non-empty JSON list.', status=400)

        counts = {'processed': 0, 'duplicate': 0, 'unmatched': 0, 'error': 0}
        results = []
        log_model = request.env['attendance.biometric.log'].sudo()

        for item in logs_payload:
            try:
                punch_time = parse_punch_timestamp(item.get('timestamp'))
                log = log_model.ingest_punch(
                    device=device,
                    biometric_id=item.get('biometric_id'),
                    punch_time=punch_time,
                    punch_type=item.get('punch_type', 'auto'),
                    raw_payload=item,
                )
                serialized = self._serialize_log(log)
                counts[log.status] = counts.get(log.status, 0) + 1
                results.append(serialized)
            except Exception as exc:
                counts['error'] += 1
                results.append({
                    'log_id': None,
                    'status': 'error',
                    'action': 'none',
                    'biometric_id': item.get('biometric_id'),
                    'message': str(exc),
                })

        return _ok({
            'total': len(logs_payload),
            **counts,
            'results': results,
        })
