from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    bpjs_number = fields.Char(
        string='BPJS Number',
        groups='hr.group_hr_user',
        help='Restricted to HR Officers/Managers via field-level security.',
    )
    emergency_relation = fields.Selection(
        [
            ('spouse', 'Spouse'),
            ('parent', 'Parent'),
            ('sibling', 'Sibling'),
            ('other', 'Other'),
        ],
        string='Emergency Relation',
    )
    uniform_size = fields.Selection(
        [
            ('s', 'S'),
            ('m', 'M'),
            ('l', 'L'),
            ('xl', 'XL'),
            ('xxl', 'XXL'),
        ],
        string='Uniform Size',
    )
