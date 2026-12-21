from odoo import models, fields, api


class latihan_perpustakaan(models.Model):
    _name = 'latihan_perpustakaan.latihan_perpustakaan'
    _description = 'latihan_perpustakaan.latihan_perpustakaan'

    name = fields.Char()
    umur = fields.Integer()
    pekerjaan = fields.Char()
    description = fields.Text()

    @api.depends('umur')
    def _value_pc(self):
        for record in self:
            record.umur = float(record.umur) / 100

