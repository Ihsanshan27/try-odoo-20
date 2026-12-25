from odoo import api, fields, models
from odoo.exceptions import UserError


class AttendanceFingerprintSimulator(models.TransientModel):
    """IT Admin wizard to simulate fingerprint machine scans without physical hardware."""

    _name = 'attendance.fingerprint.simulator'
    _description = 'Fingerprint Scan Simulator'

    device_id = fields.Many2one(
        'attendance.device',
        string='Simulated Device',
        required=True,
        default=lambda self: self.env['attendance.device'].search([('active', '=', True)], limit=1),
    )
    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee (Optional)',
        help='Select an employee to auto-fill their Fingerprint ID, or leave blank to test an unknown ID.',
    )
    biometric_id = fields.Char(
        string='Fingerprint / Machine ID',
        required=True,
        help='ID sent by the simulated fingerprint scanner.',
    )
    punch_time = fields.Datetime(
        string='Scan Time',
        required=True,
        default=fields.Datetime.now,
    )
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

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        if self.employee_id:
            if not self.employee_id.biometric_id:
                self.biometric_id = False
                return {
                    'warning': {
                        'title': 'Biometric ID Not Set',
                        'message': (
                            f'{self.employee_id.name} does not have a Fingerprint / Machine ID yet. '
                            'You can set it on the Employee form or type a test ID below.'
                        ),
                    }
                }
            self.biometric_id = self.employee_id.biometric_id

    def action_send_tap(self):
        self.ensure_one()
        if not self.device_id.active:
            raise UserError('Selected device is inactive.')

        log = self.env['attendance.biometric.log'].sudo().ingest_punch(
            device=self.device_id,
            biometric_id=self.biometric_id,
            punch_time=self.punch_time,
            punch_type=self.punch_type,
            raw_payload={
                'source': 'odoo_ui_simulator',
                'device_sn': self.device_id.serial_number,
                'biometric_id': self.biometric_id,
                'timestamp': fields.Datetime.to_string(self.punch_time),
                'punch_type': self.punch_type,
            },
        )
        return {
            'type': 'ir.actions.act_window',
            'name': 'Simulation Result',
            'res_model': 'attendance.biometric.log',
            'res_id': log.id,
            'view_mode': 'form',
            'target': 'current',
        }
