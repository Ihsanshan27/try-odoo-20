from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class AttendanceCorrection(models.Model):
    """Employee request to correct missed check-in/out or adjust attendance timestamps."""

    _name = 'attendance.correction'
    _description = 'Attendance Correction Request'
    _inherit = ['mail.thread']
    _order = 'create_date desc, id desc'

    def _default_employee_id(self):
        return self.env['attendance.employee'].search([('user_id', '=', self.env.uid)], limit=1)

    name = fields.Char(
        string='Reference',
        readonly=True,
        copy=False,
        default='New',
    )
    employee_id = fields.Many2one(
        'attendance.employee',
        string='Employee',
        required=True,
        tracking=True,
        default=_default_employee_id,
    )
    department_id = fields.Many2one(
        'attendance.department',
        string='Department',
        related='employee_id.department_id',
        store=True,
        readonly=True,
    )
    attendance_id = fields.Many2one(
        'attendance.record',
        string='Attendance Record',
        domain="[('employee_id', '=', employee_id)]",
        tracking=True,
        help='Select an existing attendance record to update, or leave empty to create a new record.',
    )
    correction_type = fields.Selection(
        [
            ('missed_in', 'Missed Check-In'),
            ('missed_out', 'Missed Check-Out'),
            ('time_fix', 'Time Adjustment'),
            ('field_duty', 'Field Duty / Official Business'),
        ],
        string='Request Type',
        required=True,
        default='missed_out',
        tracking=True,
    )
    requested_check_in = fields.Datetime(string='Requested Check In', required=True, tracking=True)
    requested_check_out = fields.Datetime(string='Requested Check Out', required=True, tracking=True)
    reason = fields.Text(string='Reason', required=True)
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('submitted', 'Waiting Approval'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True,
    )
    reviewed_by = fields.Many2one('res.users', string='Reviewed By', readonly=True)
    reviewed_at = fields.Datetime(string='Reviewed At', readonly=True)
    rejection_reason = fields.Char(string='Rejection Note')

    @api.onchange('attendance_id')
    def _onchange_attendance_id(self):
        for rec in self:
            if rec.attendance_id:
                if rec.attendance_id.check_in and not rec.requested_check_in:
                    rec.requested_check_in = rec.attendance_id.check_in
                if rec.attendance_id.check_out and not rec.requested_check_out:
                    rec.requested_check_out = rec.attendance_id.check_out

    @api.constrains('requested_check_in', 'requested_check_out')
    def _check_requested_times(self):
        for rec in self:
            if rec.requested_check_out < rec.requested_check_in:
                raise ValidationError('Requested check-out cannot be earlier than check-in.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('attendance.correction') or 'New'
        return super().create(vals_list)

    def action_submit(self):
        self.write({'state': 'submitted'})

    def action_approve(self):
        """Approve correction and update or create the linked attendance record."""
        for rec in self:
            if rec.state != 'submitted':
                raise UserError('Only submitted requests can be approved.')
            # Use sudo after manager/HR group validation in view so attendance record updates cleanly
            record_vals = {
                'check_in': rec.requested_check_in,
                'check_out': rec.requested_check_out,
                'state': 'approved',
            }
            if rec.attendance_id:
                existing_note = rec.attendance_id.notes or ''
                record_vals['notes'] = f'{existing_note}\n[Correction {rec.name}] {rec.reason}'.strip()
                rec.attendance_id.sudo().write(record_vals)
            else:
                record_vals.update({
                    'employee_id': rec.employee_id.id,
                    'notes': f'[Correction {rec.name}] {rec.reason}',
                })
                created = self.env['attendance.record'].sudo().create(record_vals)
                rec.attendance_id = created.id

            rec.write({
                'state': 'approved',
                'reviewed_by': self.env.uid,
                'reviewed_at': fields.Datetime.now(),
            })

    def action_reject(self):
        self.write({
            'state': 'rejected',
            'reviewed_by': self.env.uid,
            'reviewed_at': fields.Datetime.now(),
        })

    def action_reset_draft(self):
        self.write({'state': 'draft'})
