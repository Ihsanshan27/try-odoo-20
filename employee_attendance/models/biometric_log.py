import json
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import api, fields, models
from odoo.exceptions import UserError

DEFAULT_TZ = 'Asia/Jakarta'


def _to_local_date(dt_utc, tz_name=DEFAULT_TZ):
    """Convert a naive UTC datetime to local date."""
    if not dt_utc:
        return None
    tz = ZoneInfo(tz_name)
    return dt_utc.replace(tzinfo=ZoneInfo('UTC')).astimezone(tz).date()


def parse_punch_timestamp(raw_ts, default_tz=DEFAULT_TZ):
    """Parse ISO-8601 or 'YYYY-MM-DD HH:MM:SS' timestamp into naive UTC datetime."""
    if isinstance(raw_ts, datetime):
        dt = raw_ts
        if dt.tzinfo is not None:
            return dt.astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
        return dt

    text = (str(raw_ts) if raw_ts else '').strip()
    if not text:
        return fields.Datetime.now()

    normalized = text.replace('Z', '+00:00')
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(
            f'Invalid timestamp format "{text}". Use ISO-8601 or YYYY-MM-DD HH:MM:SS.'
        ) from exc

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(default_tz))
    return dt.astimezone(ZoneInfo('UTC')).replace(tzinfo=None)


class AttendanceBiometricLog(models.Model):
    """Raw audit log of every fingerprint scan received from a device or simulator."""

    _name = 'attendance.biometric.log'
    _description = 'Biometric Attendance Log'
    _order = 'punch_time desc, id desc'

    device_id = fields.Many2one('attendance.device', string='Device', required=True, ondelete='restrict')
    biometric_id = fields.Char(string='Machine / Biometric ID', required=True, index=True)
    punch_time = fields.Datetime(string='Scan Time', required=True, index=True)
    punch_type = fields.Selection(
        [
            ('auto', 'Auto (In / Out)'),
            ('in', 'Check In Only'),
            ('out', 'Check Out Only'),
        ],
        string='Scan Mode',
        default='auto',
        required=True,
    )
    detected_action = fields.Selection(
        [
            ('none', 'None'),
            ('in', 'Check In'),
            ('out', 'Check Out'),
        ],
        string='Action Taken',
        default='none',
        readonly=True,
    )
    status = fields.Selection(
        [
            ('pending', 'Pending'),
            ('processed', 'Processed'),
            ('duplicate', 'Duplicate / Ignored'),
            ('unmatched', 'Unmatched ID'),
            ('error', 'Error'),
        ],
        string='Status',
        default='pending',
        required=True,
        readonly=True,
    )
    employee_id = fields.Many2one('hr.employee', string='Employee', readonly=True)
    department_id = fields.Many2one(
        'hr.department',
        string='Department',
        related='employee_id.department_id',
        store=True,
        readonly=True,
    )
    record_id = fields.Many2one('attendance.record', string='Attendance Record', readonly=True)
    error_message = fields.Char(string='Note / Error', readonly=True)
    raw_payload = fields.Text(
        string='Raw Payload',
        readonly=True,
        groups='employee_attendance.group_attendance_admin',
    )

    def _process_biometric_log(self):
        """Process this raw biometric log into attendance.record without creating duplicates."""
        self.ensure_one()
        sudo_self = self.sudo()
        device = sudo_self.device_id
        punch_time = sudo_self.punch_time
        tz_name = DEFAULT_TZ

        # 1. Resolve employee by biometric_id
        employee = self.env['hr.employee'].sudo().search([
            ('biometric_id', '=', sudo_self.biometric_id),
            ('active', '=', True),
        ], limit=1)
        if not employee:
            sudo_self.write({
                'status': 'unmatched',
                'detected_action': 'none',
                'employee_id': False,
                'error_message': f'No active employee linked to Biometric ID "{sudo_self.biometric_id}".',
            })
            return sudo_self

        # 2. Prevent accidental double-tap within cooldown window
        cooldown = device.duplicate_window_minutes or 0
        if cooldown > 0:
            window_start = punch_time - timedelta(minutes=cooldown)
            window_end = punch_time + timedelta(minutes=cooldown)
            recent_dup = sudo_self.search([
                ('id', '!=', sudo_self.id),
                ('biometric_id', '=', sudo_self.biometric_id),
                ('status', 'in', ('processed', 'duplicate')),
                ('punch_time', '>=', window_start),
                ('punch_time', '<=', window_end),
            ], limit=1)
            if recent_dup:
                sudo_self.write({
                    'status': 'duplicate',
                    'detected_action': 'none',
                    'employee_id': employee.id,
                    'error_message': f'Double-tap ignored (within {cooldown} min of previous scan).',
                })
                return sudo_self

        rec_model = self.env['attendance.record'].sudo()
        punch_local_date = _to_local_date(punch_time, tz_name)

        # 3. Check if employee currently has an open check-in session
        active_rec = rec_model.search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'checked_in'),
        ], limit=1)

        if active_rec:
            active_local_date = _to_local_date(active_rec.check_in, tz_name)
            if active_local_date and active_local_date < punch_local_date:
                sudo_self.write({
                    'status': 'error',
                    'detected_action': 'none',
                    'employee_id': employee.id,
                    'record_id': active_rec.id,
                    'error_message': (
                        f'Previous day session ({active_rec.name}) is still open. '
                        'Please submit a Correction Request first.'
                    ),
                })
                return sudo_self

            if sudo_self.punch_type == 'in':
                sudo_self.write({
                    'status': 'duplicate',
                    'detected_action': 'none',
                    'employee_id': employee.id,
                    'record_id': active_rec.id,
                    'error_message': f'Already checked in today ({active_rec.name}).',
                })
                return sudo_self

            if punch_time <= active_rec.check_in:
                sudo_self.write({
                    'status': 'error',
                    'detected_action': 'none',
                    'employee_id': employee.id,
                    'record_id': active_rec.id,
                    'error_message': 'Scan time cannot be earlier than or equal to check-in time.',
                })
                return sudo_self

            closed = rec_model._close_active_session(
                employee,
                notes=f'Fingerprint check-out ({device.name})',
                timestamp=punch_time,
            )
            sudo_self.write({
                'status': 'processed',
                'detected_action': 'out',
                'employee_id': employee.id,
                'record_id': closed.id,
                'error_message': False,
            })
            return sudo_self

        # 4. No open session -> validate before creating a Check-In record
        if sudo_self.punch_type == 'out':
            sudo_self.write({
                'status': 'error',
                'detected_action': 'none',
                'employee_id': employee.id,
                'error_message': 'No active check-in session found to check out.',
            })
            return sudo_self

        # Avoid duplicate daily record if employee already finished shift today (auto mode)
        tz = ZoneInfo(tz_name)
        day_start_utc = datetime.combine(punch_local_date, time.min, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
        day_end_utc = datetime.combine(punch_local_date, time.max, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
        completed_today = rec_model.search([
            ('employee_id', '=', employee.id),
            ('state', 'in', ('checked_out', 'approved')),
            ('check_in', '>=', day_start_utc),
            ('check_in', '<=', day_end_utc),
        ], limit=1)
        if completed_today and sudo_self.punch_type == 'auto':
            sudo_self.write({
                'status': 'duplicate',
                'detected_action': 'none',
                'employee_id': employee.id,
                'record_id': completed_today.id,
                'error_message': f'Already completed attendance today ({completed_today.name}).',
            })
            return sudo_self

        created = rec_model._create_check_in_record(
            employee,
            work_mode='wfo',
            notes=f'Fingerprint check-in ({device.name})',
            location_note=f'Fingerprint: {device.name}',
            timestamp=punch_time,
        )
        sudo_self.write({
            'status': 'processed',
            'detected_action': 'in',
            'employee_id': employee.id,
            'record_id': created.id,
            'error_message': False,
        })
        return sudo_self

    @api.model
    def ingest_punch(self, device, biometric_id, punch_time, punch_type='auto', raw_payload=None):
        """Create a raw log entry, update device heartbeat, and process it."""
        bio_id = (str(biometric_id) if biometric_id is not None else '').strip()
        if not bio_id:
            raise ValueError('biometric_id is required.')
        if punch_type not in ('auto', 'in', 'out'):
            punch_type = 'auto'

        payload_str = json.dumps(raw_payload, default=str) if raw_payload is not None else False
        log = self.sudo().create({
            'device_id': device.id,
            'biometric_id': bio_id,
            'punch_time': punch_time,
            'punch_type': punch_type,
            'raw_payload': payload_str,
            'status': 'pending',
        })
        device.sudo().write({'last_sync_at': fields.Datetime.now()})
        log._process_biometric_log()
        return log

    def action_reprocess(self):
        """Reprocess unmatched or error logs (e.g., after HR links biometric_id)."""
        for rec in self:
            if rec.status == 'processed':
                raise UserError('Processed logs cannot be reprocessed.')
            rec._process_biometric_log()
