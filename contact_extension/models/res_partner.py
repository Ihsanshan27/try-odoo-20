import re
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    # _inherit (without _name) extends the existing res.partner table in-place
    _inherit = 'res.partner'

    nik_ktp = fields.Char(
        string='NIK (KTP)',
        size=16,
        help='16-digit Indonesian National ID number (numbers only).',
    )
    customer_level = fields.Selection(
        [
            ('regular', 'Regular'),
            ('vip', 'VIP'),
            ('platinum', 'Platinum'),
        ],
        string='Customer Level',
        default='regular',
    )

    @api.constrains('nik_ktp')
    def _check_nik_ktp(self):
        """Validate NIK format whenever nik_ktp is filled in."""
        for rec in self:
            if rec.nik_ktp and not re.fullmatch(r'\d{16}', rec.nik_ktp):
                raise ValidationError('NIK (KTP) must be exactly 16 digits (numbers only).')
