# -*- coding: utf-8 -*-
{
    'name': "edu_management",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'product'],

    # always loaded
    'data': [
        'security/edu_groups.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/edu_course_views.xml',
        'views/edu_session_views.xml',
        'views/edu_classroom_views.xml',
        'views/product_views.xml',
        'views/res_partner_views.xml',
        'views/edu_menu.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'application': True,
    'installable': True,
    'license': "LGPL-3"
}


