from flask_ckeditor import CKEditorField
from flask_wtf import FlaskForm
from wtforms.fields.simple import StringField, SubmitField
from wtforms.validators import DataRequired


class Form(FlaskForm):
    title = StringField('Title', validators=[DataRequired()])
    img_url = StringField('Image url', validators=[DataRequired()])
    subtitle = StringField('Subtitle', validators=[DataRequired()])
    body = CKEditorField('Body')
    submit = SubmitField('Submit')


# TODO: Create a RegisterForm to register new users

class RegisterForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired()])
    password = StringField('Password', validators=[DataRequired()])
    register = SubmitField('Register')


# TODO: Create a LoginForm to login existing users

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired()])
    password = StringField('Password', validators=[DataRequired()])
    login = SubmitField('Login')

# TODO: Create a CommentForm so users can leave comments below posts

class CommentForm(FlaskForm):
    comment = CKEditorField('Comment')
    submit = SubmitField('Submit Comment')