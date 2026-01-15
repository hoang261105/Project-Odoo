from odoo import models, fields, api


class EduClassroom(models.Model):
    _name = "edu.classroom"
    _description = "Quản lý lớp học"

    name = fields.Char(string="Tên lớp học", required=True)
    capacity = fields.Integer(string="Sức chứa", required=True)

    @api.onchange("capacity")
    def _onchange_seats(self):
        if self.capacity is not None and self.capacity < 0:
            self.capacity = 0
            return {
                'warning': {
                    'title': "Giá trị không hợp lệ",
                    'message': "Số ghế không được nhỏ hơn 0. Hệ thống đã tự động đặt về 0."
                }
            }