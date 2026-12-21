from datetime import timedelta
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class AttendanceRecord(models.Model):
    """Daily employee check-in / check-out attendance record with shift & approval logic."""

    _name = 'attendance.record'
    _description = 'Attendance Record'
    _inherit = ['mail.thread']
    _order = 'check_in desc, id desc'

    def _default_employee_id(self):
        return self.env['attendance.employee'].search([('user_id', '=', self.env.uid)], limit=1)

    def _default_shift_id(self):
        employee = self._default_employee_id()
        if employee and employee.shift_id:
            return employee.shift_id
        return self.env['attendance.shift'].search([('is_default', '=', True)], limit=1)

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
    shift_id = fields.Many2one(
        'attendance.shift',
        string='Work Shift',
        tracking=True,
        default=_default_shift_id,
    )
    work_mode = fields.Selection(
        [
            ('wfo', 'WFO (Office)'),
            ('wfh', 'WFH (Remote)'),
            ('onsite', 'On-Site / Duty'),
        ],
        string='Work Mode',
        default='wfo',
        required=True,
        tracking=True,
    )
    check_in = fields.Datetime(string='Check In', tracking=True)
    check_out = fields.Datetime(string='Check Out', tracking=True)
    worked_hours = fields.Float(
        string='Worked Hours',
        compute='_compute_worked_hours',
        store=True,
    )
    is_late = fields.Boolean(
        string='Late',
        compute='_compute_attendance_metrics',
        store=True,
    )
    late_minutes = fields.Integer(
        string='Late (Minutes)',
        compute='_compute_attendance_metrics',
        store=True,
    )
    overtime_hours = fields.Float(
        string='Overtime (Hours)',
        compute='_compute_attendance_metrics',
        store=True,
    )
    color = fields.Integer(string='Calendar Color', compute='_compute_color')
    latitude = fields.Float(string='Latitude', digits=(10, 7))
    longitude = fields.Float(string='Longitude', digits=(10, 7))
    location_note = fields.Char(string='Location')
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('checked_in', 'Checked In'),
            ('checked_out', 'Checked Out'),
            ('approved', 'Approved'),
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True,
    )
    notes = fields.Text(string='Notes')

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        for rec in self:
            if rec.employee_id and rec.employee_id.shift_id:
                rec.shift_id = rec.employee_id.shift_id

    @api.depends('check_in', 'check_out')
    def _compute_worked_hours(self):
        for rec in self:
            if rec.check_in and rec.check_out:
                delta = rec.check_out - rec.check_in
                rec.worked_hours = max(0.0, delta.total_seconds() / 3600.0)
            else:
                rec.worked_hours = 0.0

    @api.depends(
        'check_in',
        'worked_hours',
        'shift_id',
        'shift_id.start_hour',
        'shift_id.grace_minutes',
        'shift_id.standard_hours',
        'employee_id.shift_id',
    )
    def _compute_attendance_metrics(self):
        default_shift = self.env['attendance.shift'].search([('is_default', '=', True)], limit=1)
        for rec in self:
            shift = rec.shift_id or rec.employee_id.shift_id or default_shift
            is_late = False
            late_minutes = 0
            overtime_hours = 0.0

            if rec.check_in and shift:
                tz_name = rec.env.user.tz or 'Asia/Jakarta'
                local_in = fields.Datetime.context_timestamp(rec.with_context(tz=tz_name), rec.check_in)
                start_h = int(shift.start_hour)
                start_m = int(round((shift.start_hour - start_h) * 60))
                if start_m == 60:
                    start_h += 1
                    start_m = 0
                shift_start_dt = local_in.replace(hour=start_h, minute=start_m, second=0, microsecond=0)
                grace_limit = shift_start_dt + timedelta(minutes=shift.grace_minutes)

                if local_in > grace_limit:
                    is_late = True
                    late_minutes = int((local_in - shift_start_dt).total_seconds() // 60)

            standard_hours = shift.standard_hours if shift else 8.0
            if rec.worked_hours > standard_hours:
                overtime_hours = rec.worked_hours - standard_hours

            rec.is_late = is_late
            rec.late_minutes = late_minutes
            rec.overtime_hours = overtime_hours

    @api.depends('state', 'is_late')
    def _compute_color(self):
        for rec in self:
            if rec.is_late:
                rec.color = 1  # Red for late arrival
            elif rec.state == 'approved':
                rec.color = 10  # Green for approved on-time
            elif rec.state == 'checked_in':
                rec.color = 3  # Yellow for active session
            else:
                rec.color = 4  # Blue for checked_out / draft

    @api.constrains('check_in', 'check_out')
    def _check_valid_times(self):
        for rec in self:
            if rec.check_in and rec.check_out and rec.check_out < rec.check_in:
                raise ValidationError('Check-out time cannot be earlier than check-in time.')

    @api.constrains('employee_id', 'state')
    def _check_single_active_session(self):
        for rec in self:
            if rec.state == 'checked_in' and rec.employee_id:
                duplicate = self.search_count([
                    ('employee_id', '=', rec.employee_id.id),
                    ('state', '=', 'checked_in'),
                    ('id', '!=', rec.id),
                ])
                if duplicate:
                    raise ValidationError(
                        f'{rec.employee_id.name} is already checked in. Please check out first.'
                    )

    @api.model_create_multi
    def create(self, vals_list):
        default_shift = self.env['attendance.shift'].search([('is_default', '=', True)], limit=1)
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('attendance.record') or 'New'
            if not vals.get('shift_id'):
                emp_id = vals.get('employee_id')
                emp = self.env['attendance.employee'].browse(emp_id) if emp_id else False
                if emp and emp.shift_id:
                    vals['shift_id'] = emp.shift_id.id
                elif default_shift:
                    vals['shift_id'] = default_shift.id
        return super().create(vals_list)

    def action_check_in(self):
        """Mark attendance as checked in and stamp current time if empty."""
        for rec in self:
            vals = {'state': 'checked_in'}
            if not rec.check_in:
                vals['check_in'] = fields.Datetime.now()
            rec.write(vals)

    def action_check_out(self):
        """Mark attendance as checked out and stamp current time if empty."""
        for rec in self:
            vals = {'state': 'checked_out'}
            if not rec.check_out:
                vals['check_out'] = fields.Datetime.now()
            rec.write(vals)

    def action_approve(self):
        """Approve completed attendance record."""
        self.write({'state': 'approved'})

    def action_reset_draft(self):
        """Reset attendance record back to draft."""
        self.write({'state': 'draft'})

    @api.model
    def _format_hour_float(self, hour_float):
        hours = int(hour_float)
        minutes = int(round((hour_float - hours) * 60))
        if minutes == 60:
            hours += 1
            minutes = 0
        return f'{hours:02d}:{minutes:02d}'

    @api.model
    def get_dashboard_data(self):
        """Return current user's employee profile, active session, monthly KPIs, and recent logs."""
        employee = self.env['attendance.employee'].search([('user_id', '=', self.env.uid)], limit=1)
        is_hr = self.env.user.has_group('employee_attendance.group_attendance_manager')
        is_dept_mgr = self.env.user.has_group('employee_attendance.group_attendance_dept_manager')

        if not employee:
            return {
                'has_employee': False,
                'user_name': self.env.user.name,
                'is_hr': is_hr,
                'is_dept_manager': is_dept_mgr,
            }

        shift = employee.shift_id or self.env['attendance.shift'].search([('is_default', '=', True)], limit=1)
        active_record = self.search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'checked_in'),
        ], limit=1)

        tz_name = self.env.user.tz or 'Asia/Jakarta'
        now_local = fields.Datetime.context_timestamp(self.with_context(tz=tz_name), fields.Datetime.now())
        month_start_local = now_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        import pytz
        month_start_utc = month_start_local.astimezone(pytz.UTC).replace(tzinfo=None)

        month_records = self.search([
            ('employee_id', '=', employee.id),
            ('check_in', '>=', fields.Datetime.to_string(month_start_utc)),
        ])

        present_dates = {
            fields.Datetime.context_timestamp(self.with_context(tz=tz_name), r.check_in).date()
            for r in month_records if r.check_in
        }
        total_hours = sum(month_records.mapped('worked_hours'))
        overtime_hours = sum(month_records.mapped('overtime_hours'))
        late_count = sum(1 for r in month_records if r.is_late)
        pending_corrections = self.env['attendance.correction'].search_count([
            ('employee_id', '=', employee.id),
            ('state', '=', 'submitted'),
        ])

        recent = self.search([('employee_id', '=', employee.id)], limit=5, order='check_in desc, id desc')
        recent_rows = []
        for rec in recent:
            in_local = (
                fields.Datetime.context_timestamp(self.with_context(tz=tz_name), rec.check_in).strftime('%d %b %Y %H:%M')
                if rec.check_in else '-'
            )
            out_local = (
                fields.Datetime.context_timestamp(self.with_context(tz=tz_name), rec.check_out).strftime('%H:%M')
                if rec.check_out else '-'
            )
            recent_rows.append({
                'id': rec.id,
                'name': rec.name,
                'check_in': in_local,
                'check_out': out_local,
                'worked_hours': round(rec.worked_hours, 2),
                'work_mode': dict(rec._fields['work_mode'].selection).get(rec.work_mode, rec.work_mode),
                'is_late': rec.is_late,
                'late_minutes': rec.late_minutes,
                'state': rec.state,
                'state_label': dict(rec._fields['state'].selection).get(rec.state, rec.state),
            })

        # Team stats for managers/HR
        team_working = 0
        team_pending_approvals = 0
        if is_hr or is_dept_mgr:
            team_domain = [] if is_hr else [('department_id.manager_id', '=', self.env.uid)]
            team_working = self.search_count(team_domain + [('state', '=', 'checked_in')])
            team_pending_approvals = (
                self.search_count(team_domain + [('state', '=', 'checked_out')])
                + self.env['attendance.correction'].search_count(team_domain + [('state', '=', 'submitted')])
            )

        active_payload = None
        if active_record:
            active_in_local = fields.Datetime.context_timestamp(
                self.with_context(tz=tz_name), active_record.check_in
            )
            active_payload = {
                'id': active_record.id,
                'name': active_record.name,
                'work_mode': active_record.work_mode,
                'check_in_display': active_in_local.strftime('%H:%M:%S'),
                'check_in_epoch_ms': int(active_in_local.timestamp() * 1000),
                'is_late': active_record.is_late,
                'late_minutes': active_record.late_minutes,
                'notes': active_record.notes or '',
            }

        return {
            'has_employee': True,
            'employee_id': employee.id,
            'employee_name': employee.name,
            'employee_code': employee.employee_code or '-',
            'job_title': employee.job_title or 'Staff',
            'department_name': employee.department_id.name if employee.department_id else 'Unassigned',
            'shift_name': shift.name if shift else 'No Shift',
            'shift_window': (
                f"{self._format_hour_float(shift.start_hour)} - {self._format_hour_float(shift.end_hour)} "
                f"(+{shift.grace_minutes}m grace)"
                if shift else '-'
            ),
            'is_hr': is_hr,
            'is_dept_manager': is_dept_mgr,
            'team_working': team_working,
            'team_pending_approvals': team_pending_approvals,
            'active_session': active_payload,
            'kpis': {
                'present_days': len(present_dates),
                'total_hours': round(total_hours, 1),
                'overtime_hours': round(overtime_hours, 1),
                'late_count': late_count,
                'pending_corrections': pending_corrections,
            },
            'recent_records': recent_rows,
        }

    def _create_check_in_record(self, employee, work_mode='wfo', notes='', latitude=0.0, longitude=0.0, location_note=''):
        """Create and check-in an attendance record for the given employee."""
        return self.create({
            'employee_id': employee.id,
            'work_mode': work_mode or 'wfo',
            'notes': notes or False,
            'latitude': latitude or 0.0,
            'longitude': longitude or 0.0,
            'location_note': location_note or False,
            'check_in': fields.Datetime.now(),
            'state': 'checked_in',
        })

    def _close_active_session(self, employee, notes=''):
        """Check out the active session for the given employee."""
        active_record = self.search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'checked_in'),
        ], limit=1)
        if not active_record:
            raise UserError('No active check-in session found.')
        vals = {
            'check_out': fields.Datetime.now(),
            'state': 'checked_out',
        }
        if notes:
            existing_notes = active_record.notes or ''
            vals['notes'] = f'{existing_notes}\n[Check-out] {notes}'.strip()
        active_record.write(vals)
        return active_record

    @api.model
    def dashboard_check_in(self, work_mode='wfo', notes='', latitude=0.0, longitude=0.0, location_note=''):
        """Create and check-in an attendance record for the currently logged-in employee."""
        employee = self.env['attendance.employee'].search([('user_id', '=', self.env.uid)], limit=1)
        if not employee:
            raise UserError('Your user account is not linked to an Employee profile. Please contact HR.')
        record = self._create_check_in_record(
            employee,
            work_mode=work_mode,
            notes=notes,
            latitude=latitude,
            longitude=longitude,
            location_note=location_note,
        )
        return record.id

    @api.model
    def dashboard_check_out(self, notes=''):
        """Check out the active session for the currently logged-in employee."""
        employee = self.env['attendance.employee'].search([('user_id', '=', self.env.uid)], limit=1)
        if not employee:
            raise UserError('Your user account is not linked to an Employee profile. Please contact HR.')
        active_record = self._close_active_session(employee, notes=notes)
        return active_record.id

    def _check_kiosk_access(self):
        """Ensure only Department Managers or HR Managers can operate the lobby Kiosk."""
        if not self.env.user.has_group('employee_attendance.group_attendance_dept_manager'):
            raise UserError('Only Department Managers or HR Managers can access Kiosk Mode.')

    @api.model
    def get_kiosk_employees(self):
        """Return lightweight employee cards for the lobby Kiosk (never exposes raw PINs)."""
        self._check_kiosk_access()
        employees = self.env['attendance.employee'].sudo().search([('active', '=', True)], order='name asc')
        open_records = self.sudo().search([
            ('employee_id', 'in', employees.ids),
            ('state', '=', 'checked_in'),
        ])
        working_map = {rec.employee_id.id: rec for rec in open_records}
        tz_name = self.env.user.tz or 'Asia/Jakarta'

        result = []
        for emp in employees:
            active_rec = working_map.get(emp.id)
            check_in_display = ''
            if active_rec and active_rec.check_in:
                check_in_display = fields.Datetime.context_timestamp(
                    active_rec.with_context(tz=tz_name), active_rec.check_in
                ).strftime('%H:%M')
            result.append({
                'id': emp.id,
                'name': emp.name,
                'employee_code': emp.employee_code or '-',
                'department_name': emp.department_id.name if emp.department_id else 'Unassigned',
                'job_title': emp.job_title or 'Staff',
                'current_state': 'checked_in' if active_rec else 'checked_out',
                'check_in_display': check_in_display,
                'has_pin': bool(emp.kiosk_pin),
            })
        return {
            'company_name': self.env.company.name,
            'employees': result,
        }

    @api.model
    def kiosk_toggle_attendance(self, employee_id, pin=''):
        """Verify mandatory Kiosk PIN and toggle Check-In / Check-Out for the selected employee."""
        self._check_kiosk_access()
        employee = self.env['attendance.employee'].sudo().browse(int(employee_id)).exists()
        if not employee or not employee.active:
            raise UserError('Employee not found or inactive.')

        if not employee.kiosk_pin:
            raise UserError('PIN not configured. Please contact HR.')
        if (pin or '').strip() != employee.kiosk_pin:
            raise UserError('Invalid PIN. Please try again.')

        tz_name = self.env.user.tz or 'Asia/Jakarta'
        sudo_self = self.sudo()
        active_record = sudo_self.search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'checked_in'),
        ], limit=1)

        if active_record:
            rec = sudo_self._close_active_session(employee, notes='Lobby Kiosk check-out')
            out_display = fields.Datetime.context_timestamp(
                rec.with_context(tz=tz_name), rec.check_out
            ).strftime('%H:%M:%S')
            return {
                'action': 'check_out',
                'employee_name': employee.name,
                'department_name': employee.department_id.name if employee.department_id else 'Unassigned',
                'record_name': rec.name,
                'time_display': out_display,
                'worked_hours': round(rec.worked_hours, 2),
                'overtime_hours': round(rec.overtime_hours, 2),
                'is_late': rec.is_late,
                'late_minutes': rec.late_minutes,
            }

        rec = sudo_self._create_check_in_record(
            employee,
            work_mode='wfo',
            notes='Lobby Kiosk check-in',
            location_note='Lobby Kiosk',
        )
        in_display = fields.Datetime.context_timestamp(
            rec.with_context(tz=tz_name), rec.check_in
        ).strftime('%H:%M:%S')
        return {
            'action': 'check_in',
            'employee_name': employee.name,
            'department_name': employee.department_id.name if employee.department_id else 'Unassigned',
            'record_name': rec.name,
            'time_display': in_display,
            'worked_hours': 0.0,
            'overtime_hours': 0.0,
            'is_late': rec.is_late,
            'late_minutes': rec.late_minutes,
        }
