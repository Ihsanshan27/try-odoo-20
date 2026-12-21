{
    'name': "HR Extension",
    'summary': "Practice extending built-in Employees (hr.employee) with BPJS, Emergency Relation, and Uniform Size",
    'description': """
Learning module demonstrating Odoo inheritance on hr.employee:
- Field-level security (groups="hr.group_hr_user" on bpjs_number)
- View inheritance (inherit_id + xpath) on hr.view_employee_form
    """,
    'author': "My Company",
    'category': 'Human Resources',
    'version': '0.1',
    'depends': ['hr'],
    'data': [
        'views/hr_employee_views.xml',
    ],
    'application': False,
    'installable': True,
    'auto_install': False,
}
