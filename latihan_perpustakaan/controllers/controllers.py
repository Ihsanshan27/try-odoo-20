from odoo import http


class LatihanPerpustakaan(http.Controller):
    @http.route('/latihan_perpustakaan/latihan_perpustakaan', auth='public')
    def index(self, **kw):
        return "Hello, world"

    @http.route('/latihan_perpustakaan/latihan_perpustakaan/objects', auth='public')
    def list(self, **kw):
        return http.request.render('latihan_perpustakaan.listing', {
            'root': '/latihan_perpustakaan/latihan_perpustakaan',
            'objects': http.request.env['latihan_perpustakaan.latihan_perpustakaan'].search([]),
        })

    @http.route('/latihan_perpustakaan/latihan_perpustakaan/objects/<model("latihan_perpustakaan.latihan_perpustakaan"):obj>', auth='public')
    def object(self, obj, **kw):
        return http.request.render('latihan_perpustakaan.object', {
            'object': obj
        })

