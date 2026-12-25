from datetime import datetime, time
from zoneinfo import ZoneInfo

from odoo import api, fields, models


class ReportAttendanceRecap(models.AbstractModel):
    """QWeb PDF report parser generating 1 summary row per employee."""

    _name = 'report.employee_attendance.report_attendance_recap_template'
    _description = 'Monthly Employee Attendance Recap Parser'

    @api.model
    def _get_report_values(self, docids, data=None):
        wizard = self.env['attendance.recap.wizard'].browse(docids).exists()
        if wizard:
            wizard = wizard[0]
            date_from = wizard.date_from
            date_to = wizard.date_to
            department_id = wizard.department_id
            employee_ids = wizard.employee_ids
            only_approved = wizard.only_approved
        else:
            data = data or {}
            date_from = fields.Date.to_date(data.get('date_from')) or fields.Date.today().replace(day=1)
            date_to = fields.Date.to_date(data.get('date_to')) or fields.Date.today()
            department_id = False
            employee_ids = self.env['hr.employee']
            only_approved = False

        tz_name = 'Asia/Jakarta'
        tz = ZoneInfo(tz_name)
        dt_from_utc = datetime.combine(date_from, time.min, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
        dt_to_utc = datetime.combine(date_to, time.max, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)

        user = self.env.user
        is_hr_or_admin = user.has_group('employee_attendance.group_attendance_manager')

        emp_domain = [('active', '=', True)]
        if not is_hr_or_admin:
            emp_domain.append(('department_id.manager_id.user_id', '=', user.id))
        if department_id:
            emp_domain.append(('department_id', '=', department_id.id))
        if employee_ids:
            emp_domain.append(('id', 'in', employee_ids.ids))

        employees = self.env['hr.employee'].sudo().search(emp_domain, order='department_id, name')

        rec_domain = [
            ('employee_id', 'in', employees.ids),
            ('check_in', '>=', fields.Datetime.to_string(dt_from_utc)),
            ('check_in', '<=', fields.Datetime.to_string(dt_to_utc)),
        ]
        if only_approved:
            rec_domain.append(('state', '=', 'approved'))
        else:
            rec_domain.append(('state', '!=', 'draft'))

        records = self.env['attendance.record'].sudo().search(rec_domain, order='check_in asc')
        grouped = {emp.id: [] for emp in employees}
        for rec in records:
            grouped.setdefault(rec.employee_id.id, []).append(rec)

        rows = []
        for emp in employees:
            emp_recs = grouped.get(emp.id, [])
            present_dates = set()
            total_hours = 0.0
            overtime_hours = 0.0
            late_count = 0
            total_late_minutes = 0
            missing_out = 0

            for rec in emp_recs:
                if rec.check_in:
                    local_date = rec.check_in.replace(tzinfo=ZoneInfo('UTC')).astimezone(tz).date()
                    present_dates.add(local_date)
                total_hours += rec.worked_hours or 0.0
                overtime_hours += rec.overtime_hours or 0.0
                if rec.is_late:
                    late_count += 1
                    total_late_minutes += rec.late_minutes or 0
                if rec.state == 'checked_in':
                    missing_out += 1

            rows.append({
                'employee_code': emp.barcode or '-',
                'biometric_id': emp.biometric_id or '-',
                'employee_name': emp.name,
                'department': emp.department_id.name if emp.department_id else '-',
                'shift': emp.shift_id.name if emp.shift_id else '-',
                'present_days': len(present_dates),
                'worked_hours': round(total_hours, 2),
                'overtime_hours': round(overtime_hours, 2),
                'late_count': late_count,
                'late_minutes': total_late_minutes,
                'missing_out': missing_out,
            })

        return {
            'doc_ids': docids,
            'doc_model': 'attendance.recap.wizard',
            'docs': wizard,
            'date_from': str(date_from),
            'date_to': str(date_to),
            'department': department_id.name if department_id else 'All Departments',
            'only_approved': only_approved,
            'rows': rows,
            'grand_present_days': sum(r['present_days'] for r in rows),
            'grand_worked_hours': round(sum(r['worked_hours'] for r in rows), 2),
            'grand_overtime_hours': round(sum(r['overtime_hours'] for r in rows), 2),
            'grand_late_count': sum(r['late_count'] for r in rows),
            'grand_missing_out': sum(r['missing_out'] for r in rows),
        }
