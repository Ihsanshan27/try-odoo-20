from datetime import datetime, time
from odoo import models, fields, api


class ReportAttendanceSummary(models.AbstractModel):
    """QWeb report parser for Employee Attendance Summary."""

    _name = 'report.employee_attendance.report_attendance_summary_template'
    _description = 'Attendance Summary Report Parser'

    @api.model
    def _get_report_values(self, docids, data=None):
        wizard = self.env['attendance.report.wizard'].browse(docids).exists()
        if wizard:
            wizard = wizard[0]
            date_from = wizard.date_from
            date_to = wizard.date_to
            department_id = wizard.department_id
        else:
            data = data or {}
            date_from = fields.Date.to_date(data.get('date_from')) or fields.Date.today().replace(day=1)
            date_to = fields.Date.to_date(data.get('date_to')) or fields.Date.today()
            dept_id = data.get('department_id')
            department_id = self.env['attendance.department'].browse(dept_id) if dept_id else False

        dt_from = datetime.combine(date_from, time.min)
        dt_to = datetime.combine(date_to, time.max)

        domain = [
            ('check_in', '>=', fields.Datetime.to_string(dt_from)),
            ('check_in', '<=', fields.Datetime.to_string(dt_to)),
        ]
        if department_id:
            domain.append(('department_id', '=', department_id.id))

        tz_name = self.env.user.tz or 'Asia/Jakarta'
        records = self.env['attendance.record'].search(domain, order='check_in asc')
        rows = []
        for rec in records:
            in_str = (
                fields.Datetime.context_timestamp(rec.with_context(tz=tz_name), rec.check_in).strftime('%d/%m/%Y %H:%M')
                if rec.check_in else '-'
            )
            out_str = (
                fields.Datetime.context_timestamp(rec.with_context(tz=tz_name), rec.check_out).strftime('%d/%m/%Y %H:%M')
                if rec.check_out else '-'
            )
            rows.append({
                'name': rec.name,
                'employee': rec.employee_id.name,
                'department': rec.department_id.name or '-',
                'work_mode': dict(rec._fields['work_mode'].selection).get(rec.work_mode, rec.work_mode),
                'check_in': in_str,
                'check_out': out_str,
                'worked_hours': round(rec.worked_hours, 2),
                'overtime_hours': round(rec.overtime_hours, 2),
                'is_late': rec.is_late,
                'late_minutes': rec.late_minutes,
                'state': dict(rec._fields['state'].selection).get(rec.state, rec.state),
            })

        return {
            'doc_ids': docids,
            'doc_model': 'attendance.report.wizard',
            'docs': wizard,
            'date_from': str(date_from),
            'date_to': str(date_to),
            'department': department_id.name if department_id else 'All Departments',
            'rows': rows,
            'total_records': len(rows),
            'total_hours': round(sum(r['worked_hours'] for r in rows), 2),
            'total_overtime': round(sum(r['overtime_hours'] for r in rows), 2),
            'late_count': sum(1 for r in rows if r['is_late']),
        }
