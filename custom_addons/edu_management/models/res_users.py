from odoo import models, fields


class ResUsers(models.Model):
    _inherit = "res.users"

    course_ids = fields.One2many(
        'edu.course',
        'responsible_id',
        string='Khóa học'
    )