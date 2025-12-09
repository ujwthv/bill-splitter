from flask_wtf import FlaskForm
from wtforms import StringField, FloatField, SubmitField
from wtforms.validators import InputRequired

class CreateBillForm(FlaskForm):
    name = StringField(validators=[InputRequired()])
    submit = SubmitField()
