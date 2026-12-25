import secrets
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AttendanceDevice(models.Model):
    """Registered fingerprint / biometric attendance machine (real or simulated)."""

    _name = 'attendance.device'
    _description = 'Fingerprint Attendance Device'
    _order = 'name asc'

    _serial_uniq = models.Constraint(
        'unique (serial_number)',
        'Device Serial Number must be unique.',
    )

    name = fields.Char(string='Device Name', required=True)
    serial_number = fields.Char(
        string='Serial Number',
        required=True,
        help='Unique identifier sent by the machine or simulator (e.g. FP-LOBBY-01).',
    )
    location = fields.Char(string='Location', help='Physical placement (e.g. Main Lobby, Warehouse Gate).')
    api_key = fields.Char(
        string='API Key',
        readonly=True,
        copy=False,
        default=lambda self: secrets.token_urlsafe(24),
        groups='employee_attendance.group_attendance_admin',
        help='Secret key sent in X-Device-Key header by the fingerprint machine or simulator.',
    )
    duplicate_window_minutes = fields.Integer(
        string='Double-Tap Cooldown (min)',
        default=2,
        help='Ignore repeated scans from the same employee within this many minutes.',
    )
    last_sync_at = fields.Datetime(string='Last Sync', readonly=True)
    active = fields.Boolean(default=True)
    log_ids = fields.One2many('attendance.biometric.log', 'device_id', string='Biometric Logs')
    log_count = fields.Integer(string='Total Logs', compute='_compute_log_count')

    @api.constrains('duplicate_window_minutes')
    def _check_duplicate_window(self):
        for rec in self:
            if rec.duplicate_window_minutes < 0 or rec.duplicate_window_minutes > 60:
                raise ValidationError('Double-Tap Cooldown must be between 0 and 60 minutes.')

    @api.depends('log_ids')
    def _compute_log_count(self):
        for rec in self:
            rec.log_count = len(rec.log_ids)

    def action_regenerate_api_key(self):
        """Generate a fresh secret API key for this device (IT Admin only)."""
        for rec in self:
            rec.api_key = secrets.token_urlsafe(24)

    def action_view_logs(self):
        """Open biometric logs recorded by this device."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name} Logs',
            'res_model': 'attendance.biometric.log',
            'view_mode': 'list,form',
            'domain': [('device_id', '=', self.id)],
            'context': {'default_device_id': self.id},
        }
