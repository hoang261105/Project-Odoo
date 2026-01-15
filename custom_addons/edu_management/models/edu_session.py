from odoo import models, fields, api
from datetime import timedelta
from odoo.exceptions import ValidationError


class EduSession(models.Model):
    _name = "edu.session"
    _description = "Quản lý buổi học"

    name = fields.Char(string="Tên buổi học", required=True)
    code = fields.Char(string="Mã buổi học", readonly=True, copy=False)
    
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('running', 'Running'),
            ('done', 'Done'),
        ],
        string='State',
        default='draft',
        required=True
    )

    start_date = fields.Date(
        string='Start Date'
    )

    duration = fields.Float(
        string='Duration'
    )

    course_id = fields.Many2one(
        'edu.course',
        string='Khóa học',
    )

    instructor_id = fields.Many2one(
        'res.users',
        string='Giảng viên',
        domain="[('is_instructor','=',True)]"
    )

    classroom_id = fields.Many2one(
        'edu.classroom',
        string='Phòng học'
    )

    student_ids = fields.Many2many(
        'res.partner',
        'edu_session_student_rel',
        'session_id',
        'partner_id',
        string="Học viên"
    )

    student_count = fields.Integer(
        string="Số học viên",
        compute="_compute_student_count",
        store=True
    )

    taken_seats = fields.Float(
        string="Tỷ lệ học viên (%)",
        compute="_compute_taken_seats"
    )

    end_date = fields.Date(
        string="Ngày kết thúc",
        compute="_compute_end_date",
        store=True
    )

    total_days = fields.Integer(
        string="Tổng số ngày",
        compute="_compute_total_days",
        store=True
    )

    @api.depends('student_ids')
    def _compute_student_count(self):
        for record in self:
            record.student_count = len(record.student_ids)

    @api.constrains("student_ids", "classroom_id")
    def _check_classroom_capacity(self):
        for record in self:
            if record.classroom_id and record.student_ids:
                if len(record.student_ids) > record.classroom_id.capacity:
                    raise ValidationError(
                        "Lớp đã đủ sinh viên (vượt quá sức chứa phòng học)."
                    )

    @api.model
    def create(self, vals):
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code('edu.session')
        return super().create(vals)
    
    @api.depends('student_ids', 'classroom_id.capacity')
    def _compute_taken_seats(self):
        for record in self:
            if record.classroom_id and record.classroom_id.capacity:
                record.taken_seats = (
                    len(record.student_ids) / record.classroom_id.capacity
                ) * 100
            else:
                record.taken_seats = 0.0

    @api.depends('start_date', 'duration')
    def _compute_end_date(self):
        for record in self:
            if record.start_date and record.duration:
                record.end_date = record.start_date + timedelta(days=record.duration)
            else:
                record.end_date = False

    @api.onchange("course_id")
    def _onchange_course_id(self):
        if self.course_id:
            self.instructor_id = self.course_id.responsible_id
        else:
            self.instructor_id = False

    @api.depends('start_date', 'end_date')
    def _compute_total_days(self):
        for record in self:
            if record.end_date:
                record.total_days = (record.end_date - record.start_date).days
            else:
                record.total_days = 0

    @api.constrains('instructor_id', 'student_ids')
    def _check_instructor_not_student(self):
        for record in self:
            if not record.instructor_id or not record.student_ids:
                continue

            instructor_partner = record.instructor_id.partner_id

            if instructor_partner in record.student_ids:
                raise ValidationError(
                    "Giảng viên phụ trách không được là học viên của lớp này."
                )

    @api.constrains('duration')
    def _check_duration_positive(self):
        for record in self:
            if record.duration is not None and record.duration <= 0:
                raise ValidationError("Thời lượng buổi học phải là số dương.")
            
    @api.constrains('start_date')
    def _check_start_date(self):
        for record in self:
            if not record.start_date:
                raise ValidationError("Ngày bắt đầu không được để trống.")

    @api.constrains('classroom_id', 'start_date', 'end_date')
    def _check_classroom_overlapping(self):
        for record in self:
            if not record.classroom_id or not record.start_date or not record.end_date:
                continue

            domain = [
                ('id', '!=', record.id),
                ('classroom_id', '=', record.classroom_id.id),
                ('start_date', '<', record.end_date),
                ('end_date', '>', record.start_date),
            ]

            conflict_sessions = self.search(domain, limit=1)

            if conflict_sessions:
                raise ValidationError(
                    "Phòng học này đã được sử dụng cho một lớp khác "
                    "trong khoảng thời gian trùng nhau."
                )
