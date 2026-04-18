from asyncio import sleep

from flask import Flask,render_template,abort, redirect, url_for, request
from markupsafe import Markup
import sqlite3 as sql
import os 
import pandas as pd
from dotenv import load_dotenv
from email.message import EmailMessage
import emailhandler


debugMode = True

def resetDir():
    fileName = __file__
    if type(fileName.split("\\")) == list and len(fileName.split("\\"))>1:
        fileName = fileName.split("\\")[-1]
        filePath = __file__.replace(fileName,"")
    else:
        fileName = fileName.split("/")[-1]
        filePath = __file__.replace(fileName,"")
    os.chdir(filePath)
    return os.path.abspath(filePath)
resetDir()

app = Flask(__name__)
with sql.connect('logins.db', timeout=10.0) as con:
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users 
    (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, firstName TEXT , lastName TEXT, email TEXT UNIQUE)""")

    cur.execute("""INSERT INTO users (username, password, firstName, lastName, email)
        VALUES ('ADMIN', 'admin123', 'Admin', 'Admn', 'admin@gmail.com')
        ON CONFLICT(username) DO NOTHING""")
    
    con.commit()

    print(pd.read_sql_query("SELECT * FROM users", con))
    

@app.route("/")
@app.route("/index")
@app.route("/login",methods=["GET", "POST"])
def index():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        with sql.connect('logins.db') as con:
            cur = con.cursor()
            cur.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
            print("SELECT * FROM users WHERE username='{}' AND password='{}'".format(username, password))
            user = cur.fetchone()
            print(user)
            if user:
                error_message = "Login successful! Welcome, {} {}.".format(user[3], user[4],username)    
                return render_template('dashboard.html', username=user[3])
                #return render_template("welcome.html", name= user[3])
            else:
                error = "Invalid username or password. Please try again."
                return render_template('login.html', error=error, success=False, username=username)
    return render_template('login.html')

@app.route("/recover", methods=["GET", "POST"])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('Email').lower()
        with sql.connect('logins.db') as con:
            cur = con.cursor()
            cur.execute("SELECT * FROM users WHERE email=?", (email,))
            user = cur.fetchone()
            if user:
                new_password = "newpassword123"
                emailhandler.sendPasswordResetEmail(email, new_password)
                success_message = "A password reset email has been sent to {}.".format(email)
                return render_template('checkEmail.html', success=success_message)
            else:
                error_message = "No account found with that email address."
                return render_template('Fpassword.html', error=error_message)
    return render_template('Fpassword.html')


@app.route("/checkemail", methods=["GET", "POST"])  
def check_email():
    return render_template('checkEmail.html')


@app.route("/recovercode", methods=["GET", "POST"])
def forgot_password_code():
    if request.method == 'POST':
        email = request.form.get('Email', '').lower()
        reset_code = request.form.get('reset_code', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if new_password or confirm_password:
            if not email:
                error_message = "Email is required."
                return render_template('Fpassword_code.html', error=error_message, code_verified=True, email=email)
            if new_password != confirm_password:
                error_message = "Passwords do not match."
                return render_template('Fpassword_code.html', error=error_message, code_verified=True, email=email)
            if not new_password:
                error_message = "Please enter a new password."
                return render_template('Fpassword_code.html', error=error_message, code_verified=True, email=email)

            with sql.connect('logins.db') as con:
                cur = con.cursor()
                cur.execute("UPDATE users SET password=? WHERE email=?", (new_password, email))
                con.commit()
            success_message = "Your password has been updated. You can now log in with your new password."
            sleep(2) 
            return render_template('Login.html', success=success_message)

        if emailhandler.verifyResetCode(email, reset_code):
            return render_template('Fpassword_code.html', code_verified=True, email=email)
        else:
            error_message = "Invalid email or reset code. Please try again."
            return render_template('Fpassword_code.html', error=error_message, email=email)
    return render_template('Fpassword_code.html')

@app.route("/Fpassword")
def fpassword():
    return render_template('Fpassword.html')

@app.route('/formTest2')
@app.route('/formTest2/', methods=['GET', 'POST'])
def formTest2():
    if request.method == 'POST':
        firstname = request.form.get('fname')
        lastname = request.form.get('lname')
        error = None 
        return render_template("register.html", error=error)
    
@app.route("/registration", methods=["GET", "POST"])
def register_user():
    iferror = None
    success = None
    if request.method == 'POST':
        fname = str(request.form.get('Firstname')).lower().capitalize()
        lname = str(request.form.get('Lastname')).lower().capitalize()
        email = str(request.form.get('Email')).lower()
        username = str(request.form.get('username'))
        password = str(request.form.get('password'))
        print(f"({username}, {password}, {fname}, {lname}, {email})")
        with sql.connect('logins.db') as con:
            cur = con.cursor()
            try:
                cur.execute("INSERT INTO users (username, password, firstName, lastName, email) VALUES (?, ?, ?, ?, ?)", (username, password, fname, lname, email))
                con.commit()
                success = True
            except sql.IntegrityError as e:
                success = False
                if "UNIQUE constraint failed: users.username" in str(e):
                    iferror = "Username already exists. Please choose a different username."
                elif "UNIQUE constraint failed: users.email" in str(e):
                    iferror = "Email already exists. Please use a different email."
                else:
                    iferror = "Database error: {}".format(str(e))
        if debugMode:
            print(pd.read_sql_query("SELECT * FROM users", con)) 
        if success:
            return render_template("registration.html", error = iferror, success = success, failNmae = None, failLast = None, failEmail = None)
        else:
            return render_template("registration.html", error = iferror, success = success, failNmae = fname, failLast = lname, failEmail = email)
    return render_template("registration.html", error = iferror, success = success, failNmae = None, failLast = None, failEmail = None)

@app.route("/dashboard",methods=["GET", "POST"])
def dashboard(username=None):
    if username == None:
        return redirect(url_for('index'))
    else:
        return render_template('dashboard.html', username=username)
if __name__ == '__main__':
    app.run(debug=debugMode,host='0.0.0.0')