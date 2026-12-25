from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AttendanceRecapWizard(models.TransientModel):
    """Filter wizard to print a per-employee monthly working-hours recap PDF."""

    _name = 'attendance.recap.wizard'
    _description = 'Employee Attendance Recap Wizard'

    date_from = fields.Date(
        string='Date From',
        required=True,
        default=lambda self: fields.Date.today().replace(day=1),
    )
    date_to = fields.Date(
        string='Date To',
        required=True,
        default=fields.Date.today,
    )
    department_id = fields.Many2one('hr.department', string='Department (Optional)')
    employee_ids = fields.Many2many('hr.employee', string='Employees (Optional)')
    only_approved = fields.Boolean(
        string='Include Only Approved Records',
        default=False,
        help='Check this to count only HR/Manager-approved attendance records.',
    )

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_to < rec.date_from:
                raise ValidationError('Date To cannot be earlier than Date From.')

    def action_print_recap(self):
        self.ensure_one()
        return self.env.ref('employee_attendance.action_report_attendance_recap').report_action(self)
