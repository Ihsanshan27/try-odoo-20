import re
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    """Extend built-in hr.employee with shift, kiosk PIN, and fingerprint machine ID."""

    _inherit = 'hr.employee'

    _biometric_id_uniq = models.Constraint(
        'unique (biometric_id)',
        'A Biometric ID can only be linked to one employee profile.',
    )

    shift_id = fields.Many2one(
        'attendance.shift',
        string='Work Shift',
        tracking=True,
        default=lambda self: self.env['attendance.shift'].search([('is_default', '=', True)], limit=1),
    )
    kiosk_pin = fields.Char(
        string='Kiosk PIN',
        size=6,
        groups='employee_attendance.group_attendance_dept_manager',
        help='4 to 6 digit numeric PIN used by the employee to check in/out on the lobby Kiosk tablet.',
    )
    biometric_id = fields.Char(
        string='Fingerprint / Machine ID',
        size=32,
        tracking=True,
        help='Unique employee ID registered on the fingerprint machine (letters/numbers only, no spaces).',
    )
    emp_attendance_ids = fields.One2many('attendance.record', 'employee_id', string='Custom Attendances')
    attendance_count = fields.Integer(string='Attendance Count', compute='_compute_attendance_count')
    current_state = fields.Selection(
        [('checked_out', 'Out'), ('checked_in', 'Working')],
        string='Current Attendance Status',
        compute='_compute_current_state',
    )

    @api.constrains('kiosk_pin')
    def _check_kiosk_pin(self):
        for rec in self:
            if rec.kiosk_pin and not re.fullmatch(r'\d{4,6}', rec.kiosk_pin):
                raise ValidationError('Kiosk PIN must be 4 to 6 digits (numbers only).')

    @api.constrains('biometric_id')
    def _check_biometric_id(self):
        for rec in self:
            if rec.biometric_id and not re.fullmatch(r'[A-Za-z0-9_-]{1,32}', rec.biometric_id):
                raise ValidationError(
                    'Fingerprint / Machine ID may only contain letters, numbers, "-" or "_" (no spaces).'
                )

    @api.depends('emp_attendance_ids')
    def _compute_attendance_count(self):
        for rec in self:
            rec.attendance_count = len(rec.emp_attendance_ids)

    @api.depends('emp_attendance_ids.state')
    def _compute_current_state(self):
        open_records = self.env['attendance.record'].sudo().search([
            ('employee_id', 'in', self.ids),
            ('state', '=', 'checked_in'),
        ])
        working_emp_ids = set(open_records.mapped('employee_id').ids)
        for rec in self:
            rec.current_state = 'checked_in' if rec.id in working_emp_ids else 'checked_out'

    def action_view_attendances(self):
        """Smart button action opening this employee's attendance records."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name} Attendances',
            'res_model': 'attendance.record',
            'view_mode': 'list,calendar,graph,pivot,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id},
        }
