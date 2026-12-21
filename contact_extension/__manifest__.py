{
    'name': "Contact Extension",
    'summary': "Practice extending built-in Contacts (res.partner) with NIK and Customer Level",
    'description': """
Learning module demonstrating Odoo inheritance:
- Model inheritance (_inherit = 'res.partner') with custom fields and validation
- View inheritance (inherit_id + xpath) for Form, List, and Search views
    """,
    'author': "My Company",
    'category': 'Sales/CRM',
    'version': '0.1',
    # Depend on built-in modules that we extend (never edit Odoo core directly!)
    'depends': ['base', 'contacts'],
    'data': [
        'views/res_partner_views.xml',
    ],
    # False because this module extends an existing app rather than creating a new standalone app
    'application': False,
    'installable': True,
    'auto_install': False,
}
