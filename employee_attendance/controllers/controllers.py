from odoo import http
from odoo.http import request


class EmployeeAttendanceController(http.Controller):
    """JSON-RPC endpoints powering the OWL Attendance Dashboard and mobile clients."""

    @http.route('/api/attendance/dashboard', type='jsonrpc', auth='user')
    def get_dashboard(self):
        return request.env['attendance.record'].get_dashboard_data()

    @http.route('/api/attendance/check_in', type='jsonrpc', auth='user')
    def check_in(self, work_mode='wfo', notes='', latitude=0.0, longitude=0.0, location_note=''):
        request.env['attendance.record'].dashboard_check_in(
            work_mode=work_mode,
            notes=notes,
            latitude=latitude,
            longitude=longitude,
            location_note=location_note,
        )
        return request.env['attendance.record'].get_dashboard_data()

    @http.route('/api/attendance/check_out', type='jsonrpc', auth='user')
    def check_out(self, notes=''):
        request.env['attendance.record'].dashboard_check_out(notes=notes)
        return request.env['attendance.record'].get_dashboard_data()

    @http.route('/api/attendance/kiosk/employees', type='jsonrpc', auth='user')
    def kiosk_employees(self):
        return request.env['attendance.record'].get_kiosk_employees()

    @http.route('/api/attendance/kiosk/toggle', type='jsonrpc', auth='user')
    def kiosk_toggle(self, employee_id, pin=''):
        return request.env['attendance.record'].kiosk_toggle_attendance(
            employee_id=employee_id,
            pin=pin,
        )
