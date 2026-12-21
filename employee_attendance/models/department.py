from odoo import models, fields, api


class AttendanceDepartment(models.Model):
    _name = 'attendance.department'
    _description = 'Attendance Department'
    _rec_name = 'name'
    _order = 'name'

    name = fields.Char(string='Department Name', required=True)
    code = fields.Char(string='Department Code', required=True)
    manager_id = fields.Many2one('res.users', string='Manager')
    employee_ids = fields.One2many('attendance.employee', 'department_id', string='Employees')
    employee_count = fields.Integer(string='Employee Count', compute='_compute_employee_count')
    active = fields.Boolean(default=True)

    @api.depends('employee_ids')
    def _compute_employee_count(self):
        for rec in self:
            rec.employee_count = len(rec.employee_ids)

    def action_view_employees(self):
        """Open employees belonging to this department."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name} Employees',
            'res_model': 'attendance.employee',
            'view_mode': 'kanban,list,form',
            'domain': [('department_id', '=', self.id)],
            'context': {'default_department_id': self.id},
        }
