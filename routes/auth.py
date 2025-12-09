from flask import Blueprint, render_template, redirect, url_for, request
from forms.auth_forms import RegisterForm, LoginForm
from models.user import User
from app import db, bcrypt
from flask_login import login_user, logout_user

auth = Blueprint("auth", __name__)

@auth.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(username=form.username.data).first()
        if existing:
            # if username already exists just redirect back to login; you can add flash if you want
            return redirect(url_for("auth.login"))
        hashed = bcrypt.generate_password_hash(form.password.data)
        user = User(username=form.username.data, password=hashed)
        db.session.add(user)
        db.session.commit()
        return redirect(url_for("auth.login"))
    # optional: you could redirect to login since we show register form there
    return render_template("register.html", form=form)

@auth.route("/login", methods=["GET", "POST"])
def login():
    login_form = LoginForm()
    register_form = RegisterForm()

    if login_form.validate_on_submit():
        user = User.query.filter_by(username=login_form.username.data).first()
        if user and bcrypt.check_password_hash(user.password, login_form.password.data):
            login_user(user)
            return redirect(url_for("dashboard.dashboard_home"))
        # if credentials wrong, just fall through; you can add flash later if you care

    return render_template(
        "login.html",
        form=login_form,
        reg_form=register_form
    )

@auth.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
