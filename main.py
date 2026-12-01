import hashlib
from datetime import datetime
from functools import wraps
import werkzeug
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_ckeditor import CKEditor, CKEditorField
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from sqlalchemy.orm import Mapped, mapped_column, relationship
from flask_bootstrap import Bootstrap5
from sqlalchemy import Integer, String, ForeignKey, Text
import requests
import smtplib
from flask_login import UserMixin, login_user, LoginManager, login_required, current_user, logout_user
from werkzeug.security import check_password_hash
from wtforms.fields.simple import StringField,SubmitField
from wtforms.validators import DataRequired
from forms import Form, LoginForm, RegisterForm, CommentForm

mail = "testuserbob28@gmail.com"
password = "senx stbb ryos vjnd"


API_URL = "https://api.npoint.io/9f6792b036a57c233116"
app = Flask(__name__)


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///blog.db"
app.config['SECRET_KEY'] = 'hi'
Bootstrap5(app)

db = SQLAlchemy(app)

ckeditor = CKEditor(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def admin_required(func):
    @wraps(func)
    def decorated_function(*args, **kwargs):
        # 1. Make sure the user is logged in and has an integer ID
        if not current_user.is_authenticated or current_user.get_id() != "1":
            abort(403)
        return func(*args, **kwargs)

    return decorated_function

class User(UserMixin, db.Model):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(1000), nullable=False)
    blogs: Mapped[list["Blog"]] = relationship("Blog", back_populates="user")
    comments: Mapped[list["Comments"]] = relationship("Comments",back_populates="user")

    def gravatar_url(self, size: int = 48, default: str = "identicon") -> str:
        clean_email = self.email.strip().lower().encode("utf-8")
        email_hash = hashlib.sha256(clean_email).hexdigest()
        return f"https://www.gravatar.com/avatar/{email_hash}?s={size}&d={default}"


class Blog(db.Model):
    __tablename__ = "blog"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    img_url: Mapped[str] = mapped_column(String(250), nullable=False)
    subtitle: Mapped[str] = mapped_column(String(250), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(String(250), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False)
    user: Mapped["User"] = relationship("User", back_populates="blogs")
    comments: Mapped[list["Comments"]] = relationship("Comments",back_populates="blog")

    def __repr__(self):
        return f"Blog :{self.title}"

class Comments(db.Model):
    __tablename__ = "comment"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comment: Mapped[str] = mapped_column(String(250),nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id"), nullable=False)
    user: Mapped["User"] = relationship("User", back_populates="comments")
    blog_id: Mapped[int] = mapped_column(Integer, ForeignKey("blog.id"), nullable=False)
    blog: Mapped["Blog"] = relationship("Blog", back_populates="comments" )


with app.app_context():
    db.create_all()

@app.route('/')
def get_all_posts():
    all_posts = Blog.query.all()
    print(all_posts)
    return render_template("index.html", posts=all_posts)

@app.route('/about')
def abt_page():
    return render_template("about.html")

@app.route('/contact' , methods=["GET","POST"])
def contact_page():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        message = request.form["message"]
        print(name,message,email,phone)
        # Properly formatted email with headers
        email_message = (
            f"Subject: New Contact Form Submission\n\n"
            # f"To: maryamkumble@gmail.com\n"
            # f"Reply-To: {email}\n\n"  # Double newline separates headers from body
            f"Name: {name}\n"
            f"Email: {email}\n"
            f"Phone: {phone}\n"
            f"Message:{message}"
        )
        with smtplib.SMTP("smtp.gmail.com",port=587) as connection:
            connection.starttls()
            connection.login(user=mail, password=password)
            connection.sendmail(
                from_addr=mail,to_addrs="maryamkumble@gmail.com",
                msg=email_message
            )
        return render_template("contact.html", title="Successfully sent your message")

    else:
        return render_template("contact.html",title="Contact me")


@app.route('/post/<int:id>',methods=["GET","POST"])
def post_page(id):
    blog = db.get_or_404(Blog,id)
    form = CommentForm()
    if request.method == "POST":
        if form.validate_on_submit() and current_user.is_authenticated:
            comment_obj = Comments(comment=form.comment.data,user=current_user,user_id=current_user.id,blog=blog,blog_id=id)
            db.session.add(comment_obj)
            db.session.commit()
            return redirect(url_for('post_page',id=id))
        else:
            flash("Try loging in to comment.")
            return redirect(url_for('login'))
    return render_template("post.html",blog=blog,form=form,)

@app.route('/new_post',methods=['GET','POST'])
@login_required
@admin_required
def create_new_post():
    form = Form()
    if form.validate_on_submit():
        title = form.title.data
        img_url = form.img_url.data
        subtitle = form.subtitle.data
        body = form.body.data
        date = datetime.now().strftime("%B %d, %Y")
        blog = Blog(title=title,img_url=img_url,subtitle=subtitle,body=body,date=date,user=current_user)
        db.session.add(blog)
        db.session.commit()
        return redirect(url_for('get_all_posts'))
    return render_template("new_post.html",form=form)


@app.route('/edit_post/<int:id>',methods=['GET','POST'])
@login_required
@admin_required
def edit_post(id):
    post = db.get_or_404(Blog,id)
    form = Form(
        title=post.title,
        img_url=post.img_url,
        subtitle=post.subtitle,
        body=post.body
    )

    if form.validate_on_submit():
        post.title = form.title.data
        post.img_url = form.img_url.data
        post.subtitle = form.subtitle.data
        post.body = form.body.data
        db.session.commit()
        return redirect(url_for('post_page',id=id))
    return render_template("new_post.html",form=form)

@app.route('/delete_post/<int:id>',methods=['GET','POST'])
@login_required
@admin_required
def delete(id):
    post = db.get_or_404(Blog,id)
    db.session.delete(post)
    db.session.commit()
    return redirect(url_for('get_all_posts'))

@app.route('/register',methods=['GET','POST'])
def register():
    register_form = RegisterForm()
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        hashed_password = werkzeug.security.generate_password_hash(password, method='pbkdf2:sha256', salt_length=8)
        name = request.form['name']
        if db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none():
            flash("You already registered. Try loging in.")
        else:
            user = User(email=email, password=hashed_password, name=name)
            db.session.add(user)
            db.session.commit()
        return redirect(url_for('login'))
    return render_template("register.html",form=register_form)


@app.route('/login',methods=['GET','POST'])
def login():
    login_form = LoginForm()
    if request.method == 'POST':
        password = request.form['password']
        email = request.form['email']
        user = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()
        if not user:
            flash("Your Email doesn't exist. Try again.")
        elif user and  check_password_hash(user.password,password):
            login_user(user)
            return redirect(url_for("get_all_posts"))
        else:
            flash("Your Password doesn't match. Try again.")
        return redirect(url_for('login'))
    return render_template("login.html",form=login_form)



@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('get_all_posts'))


if __name__ == "__main__":
    app.run(debug=True)

