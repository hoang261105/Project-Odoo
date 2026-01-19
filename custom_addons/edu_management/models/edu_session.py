from odoo import models, fields, api
from datetime import date, timedelta
from odoo.exceptions import ValidationError, UserError
from odoo.tools import format_date
from odoo.fields import Date


class EduSession(models.Model):
    _name = "edu.session"
    _description = "Quản lý buổi học"

    name = fields.Char(string="Tên buổi học", required=True)
    code = fields.Char(string="Mã buổi học", readonly=True, copy=False)
    
    state = fields.Selection(
        [
            ('draft', 'Hội thảo'),
            ('open', 'Mở lớp'),
            ('running', 'Đang diễn ra'),
            ('done', 'Đã hoàn thành'),
            ('cancel', 'Hủy bỏ'),
        ],
        string='Trạng thái',
        default='draft',
        required=True
    )

    start_date = fields.Date(
        string='Ngày bắt đầu'
    )

    duration = fields.Float(
        string='Thời lượng (ngày)'
    )

    course_id = fields.Many2one(
        'edu.course',
        string='Khóa học',
    )

    instructor_id = fields.Many2one(
        'res.partner',
        string='Giảng viên',
        domain="[('is_instructor','=',True)]",
        ondelete='set null'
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
        string="Học viên",
        domain="[('is_instructor','=',False)]"
    )

    product_id = fields.Many2one(
        'product.template',
        string="Học phí",
        domain="[('is_edu_fee','=',True)]"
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

    display_name = fields.Char(
        compute="_compute_display_name",
        store=True
    )

    revenue = fields.Monetary(
        string="Doanh thu",
        compute="_compute_revenue",
        store=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id
    )

    is_this_week = fields.Boolean(compute="_compute_is_this_week", store=True)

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
        if self.course_id and self.course_id.responsible_id:
            self.instructor_id = self.course_id.responsible_id.partner_id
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
            instructor = record.instructor_id
            if (
                instructor
                and instructor.is_instructor
                and instructor in record.student_ids
            ):
                raise ValidationError(
                    "Giảng viên phụ trách không được là học viên của chính lớp này."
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

    @api.depends('name', 'code', 'start_date')
    def _compute_display_name(self):
        for record in self:
            start_date = ''
            if record.start_date:
                start_date = format_date(self.env, record.start_date)

            record.display_name = (
                f"[{record.code}] {record.name}"
                + (f" - {start_date}" if start_date else "")
            )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)

        # Ngày hiện tại theo timezone user
        today = Date.context_today(self)

        # Set mặc định là ngày mai
        res['start_date'] = today + timedelta(days=1)

        return res
    
    def action_open(self):
        for rec in self:
            if not rec.classroom_id:
                raise UserError("Bạn phải chọn Phòng học trước khi mở lớp.")

            if not rec.instructor_id:
                raise UserError("Bạn phải chọn Giảng viên trước khi mở lớp.")

            rec.state = 'open'

    def action_running(self):
        for rec in self:
            if rec.state != 'open':
                raise ValidationError("Chỉ có thể bắt đầu lớp khi đang ở trạng thái Open.")
            rec.state = 'running'

    def action_done(self):
        for rec in self:
            if rec.state != 'running':
                raise ValidationError("Chỉ có thể hoàn tất lớp khi đang ở trạng thái Running.")
            rec.state = 'done'

    def action_cancel(self):
        for rec in self:
            if rec.state in ('running', 'done'):
                raise UserError("Không thể hủy lớp khi lớp đã diễn ra hoặc đã kết thúc.")
            rec.state = 'cancel'

    def action_reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'

    def copy(self, default=None):
        self.ensure_one()
        default = dict(default or {})

        default.update({
            'state': 'draft',          
            'student_ids': [(5, 0, 0)]
        })

        return super(EduSession, self).copy(default)
    
    def unlink(self):
        for rec in self:
            if rec.state not in ('draft', 'cancel'):
                raise ValidationError(
                    "Chỉ được phép xóa lớp ở trạng thái Draft hoặc Cancel."
                )
        return super().unlink()
    
    @api.depends('student_ids', 'course_id.product_id.list_price')
    def _compute_revenue(self):
        for session in self:
            price = session.course_id.product_id.list_price if session.course_id and session.course_id.product_id else 0.0
            student_count = len(session.student_ids)
            session.revenue = student_count * price

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []

        domain = []

        if name:
            domain = ['|',
                ('code', operator, name),
                ('instructor_id.name', operator, name)
            ]

        records = self.search(domain + args, limit=limit)
        return records.name_get()

    @api.depends('start_date')
    def _compute_is_this_week(self):
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)

        for rec in self:
            rec.is_this_week = bool(
                rec.start_date and week_start <= rec.start_date <= week_end
            )