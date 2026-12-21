from odoo import fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    delivery_note = fields.Text(
        string='Delivery Note',
        help='Special delivery instructions printed on the Quotation / Sales Order PDF.',
    )
    discount_reason = fields.Char(
        string='Discount Reason',
        help='Required when any order line has a discount greater than 10%.',
    )

    def action_confirm(self):
        """Override Confirm action to enforce approval note on high discounts."""
        for order in self:
            has_high_discount = any(line.discount > 10.0 for line in order.order_line)
            if has_high_discount and not order.discount_reason:
                raise UserError(
                    'Orders with a discount above 10% require a Discount Reason before confirming.'
                )
        return super().action_confirm()
