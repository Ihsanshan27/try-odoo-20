import re
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class AttendanceEmployee(models.Model):
    _name = 'attendance.employee'
    _description = 'Attendance Employee'
    _rec_name = 'name'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    _user_uniq = models.Constraint(
        'unique (user_id)',
        'A user can only be linked to one employee profile.',
    )

    name = fields.Char(tracking=True, required=True)
    employee_code = fields.Char(string='Employee Code')
    photo = fields.Image(max_width=256, max_height=256)
    department_id = fields.Many2one('attendance.department', string='Department', tracking=True)
    shift_id = fields.Many2one(
        'attendance.shift',
        string='Work Shift',
        tracking=True,
        default=lambda self: self.env['attendance.shift'].search([('is_default', '=', True)], limit=1),
    )
    user_id = fields.Many2one('res.users', string='Related User', tracking=True)
    kiosk_pin = fields.Char(
        string='Kiosk PIN',
        size=6,
        groups='employee_attendance.group_attendance_dept_manager',
        help='4 to 6 digit numeric PIN used by the employee to check in/out on the lobby Kiosk tablet.',
    )
    job_title = fields.Char()
    email = fields.Char()
    phone = fields.Char()
    join_date = fields.Date()
    active = fields.Boolean(default=True)
    attendance_ids = fields.One2many('attendance.record', 'employee_id', string='Attendances')
    attendance_count = fields.Integer(string='Attendance Count', compute='_compute_attendance_count')
    current_state = fields.Selection(
        [('checked_out', 'Out'), ('checked_in', 'Working')],
        string='Current Status',
        compute='_compute_current_state',
    )

    @api.constrains('kiosk_pin')
    def _check_kiosk_pin(self):
        for rec in self:
            if rec.kiosk_pin and not re.fullmatch(r'\d{4,6}', rec.kiosk_pin):
                raise ValidationError('Kiosk PIN must be 4 to 6 digits (numbers only).')

    @api.depends('attendance_ids')
    def _compute_attendance_count(self):
        for rec in self:
            rec.attendance_count = len(rec.attendance_ids)

    @api.depends('attendance_ids.state')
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
