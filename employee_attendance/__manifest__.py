{
    'name': "Employee Attendance",

    'summary': "Multi-Role Employee Attendance, Shifts, Corrections & OWL Dashboard",

    'description': """
Employee Attendance Management System featuring:
- Interactive OWL Check-In/Out Dashboard for Employees
- Work Shifts, 15-minute Late Tolerance, and Overtime Calculation
- Attendance Correction Requests with Manager/HR Approval
- Multi-role Access Control (Employee, Department Manager, HR Manager)
- Calendar, Graph, Pivot Views & QWeb PDF Summary Report
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    'category': 'Human Resources',
    'version': '0.4',
    'application': True,
    'installable': True,
    'auto_install': False,

    'depends': ['hr', 'mail'],

    'data': [
        'security/attendance_security.xml',
        'security/ir.access.csv',
        'data/ir_sequence_data.xml',
        'data/shift_data.xml',
        'views/shift_views.xml',
        'views/employee_views.xml',
        'views/attendance_record_views.xml',
        'views/correction_views.xml',
        'views/device_views.xml',
        'views/biometric_log_views.xml',
        'wizard/attendance_report_wizard_views.xml',
        'wizard/attendance_recap_wizard_views.xml',
        'wizard/fingerprint_simulator_views.xml',
        'report/attendance_report.xml',
        'report/attendance_report_templates.xml',
        'report/attendance_recap_report.xml',
        'report/attendance_recap_templates.xml',
        'views/menu_views.xml',
    ],

    'assets': {
        'web.assets_backend': [
            'employee_attendance/static/src/components/attendance_dashboard/attendance_dashboard.scss',
            'employee_attendance/static/src/components/attendance_dashboard/attendance_dashboard.js',
            'employee_attendance/static/src/components/attendance_dashboard/attendance_dashboard.xml',
            'employee_attendance/static/src/components/attendance_kiosk/attendance_kiosk.scss',
            'employee_attendance/static/src/components/attendance_kiosk/attendance_kiosk.js',
            'employee_attendance/static/src/components/attendance_kiosk/attendance_kiosk.xml',
        ],
    },

    'demo': [
        'demo/demo.xml',
    ],
}
