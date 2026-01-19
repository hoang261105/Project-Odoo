from odoo import models, fields, api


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
        string="Lớp đang dạy",
        domain=[('state', '=', 'running')]
    )

    session_attending_ids = fields.Many2many(
        'edu.session',
        'edu_session_student_rel',
        'partner_id',
        'session_id',
        string="Lớp đang học"
    )

    @api.depends('session_teaching_ids')
    def _compute_teaching_session_count(self):
        for partner in self:
            partner.teaching_session_count = len(partner.session_teaching_ids)

    def action_open_teaching_sessions(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Lớp đang dạy',
            'res_model': 'edu.session',
            'view_mode': 'kanban,tree,form',
            'domain': [
                ('instructor_id', '=', self.id)
            ],
            'context': {
                'default_instructor_id': self.id
            }
        }

    def write(self, vals):
        res = super().write(vals)

        # Nếu bỏ tick giảng viên
        if 'is_instructor' in vals and not vals['is_instructor']:
            Session = self.env['edu.session']

            for partner in self:
                sessions = Session.search([('instructor_id', '=', partner.id)])
                sessions.write({'instructor_id': False})

        return res
