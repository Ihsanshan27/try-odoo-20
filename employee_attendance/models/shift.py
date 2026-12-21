from odoo import models, fields, api
from odoo.exceptions import ValidationError


class AttendanceShift(models.Model):
    """Master work shift schedule with late tolerance and standard working hours."""

    _name = 'attendance.shift'
    _description = 'Work Shift'
    _order = 'start_hour, name'

    name = fields.Char(string='Shift Name', required=True)
    code = fields.Char(string='Shift Code')
    start_hour = fields.Float(string='Start Hour', required=True, default=8.0)
    end_hour = fields.Float(string='End Hour', required=True, default=17.0)
    grace_minutes = fields.Integer(
        string='Late Tolerance (Minutes)',
        required=True,
        default=15,
        help='Grace period in minutes before check-in is marked as late.',
    )
    standard_hours = fields.Float(
        string='Standard Hours',
        required=True,
        default=8.0,
        help='Hours threshold before worked hours count as overtime.',
    )
    is_default = fields.Boolean(string='Default Shift', default=False)
    active = fields.Boolean(default=True)

    @api.constrains('start_hour', 'end_hour', 'grace_minutes', 'standard_hours')
    def _check_shift_values(self):
        for rec in self:
            if not (0.0 <= rec.start_hour < 24.0):
                raise ValidationError('Start hour must be between 00:00 and 23:59.')
            if not (0.0 < rec.end_hour <= 24.0):
                raise ValidationError('End hour must be between 00:01 and 24:00.')
            if rec.grace_minutes < 0:
                raise ValidationError('Late tolerance cannot be negative.')
            if rec.standard_hours <= 0:
                raise ValidationError('Standard hours must be greater than zero.')
