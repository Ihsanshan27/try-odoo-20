from odoo import models, fields


class AttendanceReportWizard(models.TransientModel):
    """Wizard to filter and print attendance summary PDF report."""

    _name = 'attendance.report.wizard'
    _description = 'Attendance Report Wizard'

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
    department_id = fields.Many2one(
        'attendance.department',
        string='Department',
        help='Leave empty to include all departments.',
    )

    def action_print_report(self):
        """Render the QWeb PDF report for the current wizard parameters."""
        self.ensure_one()
        return self.env.ref('employee_attendance.action_report_attendance_summary').report_action(self)
