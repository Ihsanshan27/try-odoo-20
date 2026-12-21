from odoo import api, fields, models


class RestaurantTable(models.Model):
    _inherit = 'restaurant.table'

    area_meja = fields.Selection([
        ('indoor', 'Indoor'),
        ('outdoor', 'Outdoor / Smoking'),
        ('vip', 'VIP Room'),
    ], string='Area Meja', default='indoor')

    @api.model
    def _load_pos_data_fields(self, config_id):
        fields_list = super()._load_pos_data_fields(config_id)
        fields_list.append('area_meja')
        return fields_list