{
    'name': "Sale Extension",
    'summary': "Practice extending Sales (sale.order) with discount validation, delivery notes, and PDF report inheritance",
    'description': """
Learning module demonstrating Odoo inheritance on sale.order:
- Overriding business logic (action_confirm) with super()
- Form & List view inheritance (sale.view_order_form, sale.sale_order_tree)
- QWeb PDF report inheritance (sale.report_saleorder_document)
    """,
    'author': "My Company",
    'category': 'Sales/Sales',
    'version': '0.1',
    'depends': ['sale_management'],
    'data': [
        'views/sale_order_views.xml',
        'report/sale_report_templates.xml',
    ],
    'application': False,
    'installable': True,
    'auto_install': False,
}
