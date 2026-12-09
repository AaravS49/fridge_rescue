from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, InputRequired, Length, Optional, Regexp, ValidationError


class RegisterForm(FlaskForm):
    name = StringField("Your name", validators=[DataRequired(), Length(max=60)])
    email = StringField("Email", filters=[lambda value: (value or "").strip()], validators=[DataRequired(), Length(max=254), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password", message="Passwords must match.")])
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Log in")


class CreateHouseholdForm(FlaskForm):
    name = StringField("Household name", validators=[DataRequired(), Length(max=80)])
    submit = SubmitField("Create household")


class JoinHouseholdForm(FlaskForm):
    invite_code = StringField(
        "Invite code",
        filters=[lambda value: (value or "").strip()],
        validators=[DataRequired(), Regexp(r"^[0-9a-fA-F]{10}$", message="Enter the 10-character invite code.")],
    )
    submit = SubmitField("Join household")


class IngredientForm(FlaskForm):
    name = StringField("Ingredient", validators=[DataRequired(), Length(max=80)])
    quantity = DecimalField("Quantity", places=None, validators=[InputRequired()])
    unit = SelectField("Unit", choices=[("items", "items"), ("g", "grams"), ("kg", "kilograms"), ("ml", "milliliters"), ("l", "liters"), ("cups", "cups"), ("tbsp", "tablespoons"), ("tsp", "teaspoons"), ("packs", "packs")])
    best_by = DateField("Best-by date", validators=[InputRequired()])
    submit = SubmitField("Save ingredient")

    def validate_quantity(self, field):
        value = field.data
        if value is None or not value.is_finite():
            raise ValidationError("Enter a valid quantity.")
        if not Decimal("0.01") <= value <= Decimal("1000000"):
            raise ValidationError("Quantity must be between 0.01 and 1,000,000.")
        if value != value.quantize(Decimal("0.01")):
            raise ValidationError("Use up to two decimal places.")


class SaveRecipeForm(FlaskForm):
    note = TextAreaField("Your note (optional)", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Save recipe")


class DeleteForm(FlaskForm):
    submit = SubmitField("Remove")
