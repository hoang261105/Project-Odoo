from odoo import models, fields


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_instructor = fields.Boolean(
        string="Là giảng viên",
        default=False
    )

    teaching_session_count = fields.Integer(
        string="Lớp đang dạy",
        compute="_compute_teaching_session_count"
    )

    session_teaching_ids = fields.One2many(
        'edu.session',
        'instructor_id',
        string="Lớp đang dạy"
    )

    session_attending_ids = fields.Many2many(
        'edu.session',
        'edu_session_student_rel',   
        'partner_id',               
        'session_id',                  
        string="Lớp đang học"
    )

    def _compute_teaching_session_count(self):
        Session = self.env['edu.session']
        for partner in self:
            user = self.env['res.users'].search(
                [('partner_id', '=', partner.id)],
                limit=1
            )
            if user:
                partner.teaching_session_count = Session.search_count([
                    ('instructor_id', '=', user.id)
                ])
            else:
                partner.teaching_session_count = 0

    def action_open_teaching_sessions(self):
        self.ensure_one()

        user = self.env['res.users'].search(
            [('partner_id', '=', self.id)],
            limit=1
        )

        return {
            'type': 'ir.actions.act_window',
            'name': 'Lớp đang dạy',
            'res_model': 'edu.session',
            'view_mode': 'kanban,tree,form',
            'domain': [('instructor_id', '=', user.id)] if user else [('id', '=', 0)],
            'context': {
                'default_instructor_id': user.id if user else False
            }
        }
