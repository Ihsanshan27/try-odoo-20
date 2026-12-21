{
    'name': 'Custom POS Restaurant',
    'version': '1.0',
    'category': 'Point of Sale',
    'summary': 'Kustomisasi POS Restaurant',
    'depends': ['pos_restaurant'],
    'data': [
        'views/views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'custom_restaurant/static/src/js/**/*.js',
            'custom_restaurant/static/src/xml/**/*.xml',
        ],
    },
    'installable': True,
    'application': False,
}