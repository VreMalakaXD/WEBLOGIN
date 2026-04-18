import email
from email.message import EmailMessage
import imaplib
import smtplib
import random as rand
import os
from dotenv import load_dotenv
from email.header import decode_header

load_dotenv("secrets.env")

mail = os.getenv("mail")
password = os.getenv("passkey")

if mail and password:
    smtpObj = smtplib.SMTP_SSL('smtp.gmail.com', 465)
    smtpObj.login(mail, password)
else:
    smtpObj = None

reset_codes = {}  # Store reset codes temporarily

def sendPasswordResetEmail(recep, newPassword=None):
    if not smtpObj:
        raise Exception("Email not configured")
    reset_code = rand.randint(100000, 999999)
    reset_codes[recep] = reset_code
    msg = EmailMessage()
    msg['Subject'] = 'Password Reset Request'
    msg['From'] = mail
    msg['To'] = recep
    msg.set_content(f'Your password reset code is: {reset_code}\n')
    smtpObj.send_message(msg)
    return reset_code

def verifyResetCode(email, code):
    if email in reset_codes and reset_codes[email] == int(code):
        del reset_codes[email]  # Remove after use
        return True
    return False

