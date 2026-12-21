# from odoo import http


# class CustomRestaurant(http.Controller):
#     @http.route('/custom_restaurant/custom_restaurant', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/custom_restaurant/custom_restaurant/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('custom_restaurant.listing', {
#             'root': '/custom_restaurant/custom_restaurant',
#             'objects': http.request.env['custom_restaurant.custom_restaurant'].search([]),
#         })

#     @http.route('/custom_restaurant/custom_restaurant/objects/<model("custom_restaurant.custom_restaurant"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('custom_restaurant.object', {
#             'object': obj
#         })

