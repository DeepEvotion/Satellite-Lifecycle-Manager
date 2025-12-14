from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, IntegerField, DateTimeField, BooleanField
from wtforms.validators import DataRequired, Length, Regexp, ValidationError, Email, Optional
from app.models import SystemInstance, SystemType, User


class SystemTypeForm(FlaskForm):
    """Форма создания/редактирования вида системы"""
    name = StringField('Название', validators=[
        DataRequired(message='Название обязательно'),
        Length(min=3, max=100, message='От 3 до 100 символов')
    ])
    description = TextAreaField('Описание', validators=[
        Length(max=500, message='Максимум 500 символов')
    ])
    
    def validate_name(self, field):
        existing = SystemType.query.filter_by(name=field.data).first()
        if existing:
            raise ValidationError('Вид системы с таким названием уже существует')


class SystemInstanceForm(FlaskForm):
    """Форма создания/редактирования системы"""
    serial_number = StringField('Серийный номер', validators=[
        DataRequired(message='Серийный номер обязателен'),
        Length(min=3, max=100, message='От 3 до 100 символов'),
        Regexp(r'^[A-Z0-9-]+$', message='Только заглавные буквы, цифры и дефис')
    ])
    system_type_id = SelectField('Тип системы', coerce=int, validators=[
        DataRequired(message='Выберите тип системы')
    ])
    status = SelectField('Статус', choices=[
        ('design', 'Проектирование'),
        ('production', 'Производство'),
        ('testing', 'Тестирование'),
        ('ready', 'Готова'),
        ('operational', 'В эксплуатации'),
        ('decommissioned', 'Списана')
    ], validators=[DataRequired()])
    
    def __init__(self, *args, **kwargs):
        super(SystemInstanceForm, self).__init__(*args, **kwargs)
        self.system_type_id.choices = [
            (st.id, st.name) for st in SystemType.query.order_by(SystemType.name).all()
        ]
    
    def validate_serial_number(self, field):
        existing = SystemInstance.query.filter_by(serial_number=field.data).first()
        if existing:
            raise ValidationError('Система с таким серийным номером уже существует')


class EventForm(FlaskForm):
    """Форма добавления события"""
    description = TextAreaField('Описание события', validators=[
        DataRequired(message='Описание обязательно'),
        Length(min=10, max=1000, message='От 10 до 1000 символов')
    ])


class CommentForm(FlaskForm):
    """Форма добавления комментария"""
    content = TextAreaField('Комментарий', validators=[
        DataRequired(message='Комментарий не может быть пустым'),
        Length(min=1, max=2000, message='Максимум 2000 символов')
    ])


class ReminderForm(FlaskForm):
    """Форма создания напоминания"""
    title = StringField('Заголовок', validators=[
        DataRequired(message='Заголовок обязателен'),
        Length(min=3, max=200, message='От 3 до 200 символов')
    ])
    description = TextAreaField('Описание', validators=[
        Length(max=1000, message='Максимум 1000 символов')
    ])
    due_date = DateTimeField('Срок выполнения', format='%Y-%m-%dT%H:%M', validators=[
        DataRequired(message='Укажите срок выполнения')
    ])
    reminder_type = SelectField('Тип', choices=[
        ('check', 'Проверка'),
        ('maintenance', 'Обслуживание'),
        ('test', 'Тестирование'),
        ('other', 'Другое')
    ])


class UserForm(FlaskForm):
    """Форма создания/редактирования пользователя"""
    username = StringField('Имя пользователя', validators=[
        DataRequired(message='Имя пользователя обязательно'),
        Length(min=3, max=80, message='От 3 до 80 символов'),
        Regexp(r'^[a-zA-Z0-9_]+$', message='Только буквы, цифры и подчеркивание')
    ])
    email = StringField('Email', validators=[
        Optional(),
        Email(message='Неверный формат email')
    ])
    role = SelectField('Роль', choices=[
        ('admin', 'Администратор'),
        ('senior_engineer', 'Старший инженер'),
        ('junior_engineer', 'Младший инженер')
    ], validators=[DataRequired()])
    
    def validate_username(self, field):
        existing = User.query.filter_by(username=field.data).first()
        if existing:
            raise ValidationError('Пользователь с таким именем уже существует')


class SearchForm(FlaskForm):
    """Форма расширенного поиска"""
    query = StringField('Поиск', validators=[
        Length(max=200, message='Максимум 200 символов')
    ])
    system_type_id = SelectField('Тип системы', coerce=int, validators=[Optional()])
    status = SelectField('Статус', choices=[
        ('', 'Все'),
        ('design', 'Проектирование'),
        ('production', 'Производство'),
        ('testing', 'Тестирование'),
        ('ready', 'Готова'),
        ('operational', 'В эксплуатации'),
        ('decommissioned', 'Списана')
    ])
    date_from = DateTimeField('Дата от', format='%Y-%m-%d', validators=[Optional()])
    date_to = DateTimeField('Дата до', format='%Y-%m-%d', validators=[Optional()])
    
    def __init__(self, *args, **kwargs):
        super(SearchForm, self).__init__(*args, **kwargs)
        self.system_type_id.choices = [('', 'Все')] + [
            (st.id, st.name) for st in SystemType.query.order_by(SystemType.name).all()
        ]


class ParameterForm(FlaskForm):
    """Форма для параметра системы"""
    name = StringField('Название параметра', validators=[
        DataRequired(message='Название обязательно'),
        Length(min=2, max=100, message='От 2 до 100 символов')
    ])
    data_type = SelectField('Тип данных', choices=[
        ('string', 'Строка'),
        ('number', 'Число'),
        ('date', 'Дата'),
        ('boolean', 'Да/Нет')
    ])


class WikiPageForm(FlaskForm):
    """Форма создания/редактирования Wiki страницы"""
    title = StringField('Заголовок', validators=[
        DataRequired(message='Заголовок обязателен'),
        Length(min=3, max=200, message='От 3 до 200 символов')
    ])
    content = TextAreaField('Содержание (Markdown)', validators=[
        DataRequired(message='Содержание обязательно')
    ])
    category = StringField('Категория', validators=[
        Length(max=100, message='Максимум 100 символов')
    ])
    comment = StringField('Комментарий к изменению', validators=[
        Length(max=500, message='Максимум 500 символов')
    ])
