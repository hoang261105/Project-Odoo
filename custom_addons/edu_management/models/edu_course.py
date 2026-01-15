from odoo import models, fields, api
from odoo.exceptions import ValidationError


class EduCourse(models.Model):
    _name = "edu.course"
    _description = "Quản lý khóa học"

    name = fields.Char(string="Tên khóa học", required=True)

    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Tên khóa học đã tồn tại!'),
    ]    

    description = fields.Text(string="Mô tả khóa học")
    active = fields.Boolean(string="Active", default=True)

    level = fields.Selection(
        string="Level khóa học",
        selection=[
            ('basic', 'Basic'),
            ('adv', 'Adv'),
        ],  
    )

    subject_id = fields.Many2one(
        "edu.subject",
        string="Môn học",
    )

    responsible_id = fields.Many2one(
        'res.users',
        string='Người phụ trách',
    )

    session_ids = fields.One2many(
        'edu.session',
        'course_id',
        string='Danh sách lớp'
    )

    session_count = fields.Integer(
        string="Số lớp",
        compute="_compute_session_count"
    )

    @api.constrains('name')
    def _check_unique_course_name(self):
        for record in self:
            if not record.name:
                continue

            domain = [
                ('id', '!=', record.id),
                ('name', '=ilike', record.name.strip()),
            ]
            if self.search_count(domain):
                raise ValidationError("Tên khóa học đã tồn tại!")
    
    def action_view_sessions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Danh sách lớp học',
            'res_model': 'edu.session',
            'view_mode': 'tree,form',
            'domain': [('course_id', '=', self.id)],
            'context': {
                'default_course_id': self.id
            }
        }
    
    def _compute_session_count(self):
        Session = self.env['edu.session']
        for record in self:
            record.session_count = Session.search_count([
                ('course_id', '=', record.id)
            ])


class ResUsers(models.Model):
    _inherit = "res.users"

    course_ids = fields.One2many(
        'edu.course',
        'responsible_id',
        string='Khóa học'
    )