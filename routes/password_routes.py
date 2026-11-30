from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db, mail
from models import User, PasswordResetToken
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Message
import random
import string

password_bp = Blueprint('password_bp', __name__)

# ==========================================
# ROUTE 1: FORGOT PASSWORD (Email or OTP)
# ==========================================
@password_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        method = request.form.get('method') # 'email' or 'otp'
        
        user = User.query.filter_by(email=email).first()
        
        if user:
            # Generate the token record
            reset_token = PasswordResetToken.generate(user.id)
            
            if method == 'otp':
                # Generate a 6-digit OTP
                otp_code = ''.join(random.choices(string.digits, k=6))
                reset_token.otp_code = otp_code
                
                # Save to database BEFORE sending email
                db.session.add(reset_token)
                db.session.commit()
                
                # Send Email with OTP
                try:
                    msg = Message("Your Password Reset OTP", recipients=[user.email])
                    msg.body = f"Your 6-digit verification code is: {otp_code}\n\nThis code expires in 1 hour."
                    mail.send(msg)
                    flash("An OTP code has been sent to your email.", "success")
                except Exception as e:
                    print(f"Error sending email: {e}")
                    flash("Failed to send OTP email. Check terminal for errors.", "error")
                
                # Redirect to the OTP verification page
                return redirect(url_for('password_bp.verify_otp', token=reset_token.token))
            
            else: # method == 'email'
                # Save to database BEFORE sending email
                db.session.add(reset_token)
                db.session.commit()
                
                # Create the reset link
                reset_link = url_for('password_bp.reset_password', token=reset_token.token, _external=True)
                
                # Send Email with Link
                try:
                    msg = Message("Password Reset Request", recipients=[user.email])
                    msg.body = f"Click this link to reset your password:\n{reset_link}\n\nThis link expires in 1 hour."
                    mail.send(msg)
                    flash("A reset link has been sent to your email.", "success")
                except Exception as e:
                    print(f"Error sending email: {e}")
                    flash("Failed to send reset email. Check terminal for errors.", "error")
                    
        else:
            # Security: Don't reveal if email exists or not
            flash("If that email is registered, a reset link has been sent.", "success")
            
        return redirect(url_for('password_bp.forgot_password'))
        
    return render_template('forgot_password.html')


# ==========================================
# ROUTE 2: VERIFY OTP
# ==========================================
@password_bp.route('/verify-otp/<token>', methods=['GET', 'POST'])
def verify_otp(token):
    reset_record = PasswordResetToken.query.filter_by(token=token).first()
    
    # Check if token is valid
    if not reset_record or not reset_record.is_valid():
        flash("The session is invalid or has expired.", "error")
        return redirect(url_for('password_bp.forgot_password'))
        
    if request.method == 'POST':
        user_otp = request.form.get('otp')
        
        if user_otp == reset_record.otp_code:
            # OTP is correct! Redirect to reset password page
            return redirect(url_for('password_bp.reset_password', token=token))
        else:
            flash("Incorrect OTP. Please try again.", "error")
            
    return render_template('verify_otp.html', token=token)


# ==========================================
# ROUTE 3: RESET PASSWORD (Enter new password)
# ==========================================
@password_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    reset_record = PasswordResetToken.query.filter_by(token=token).first()
    
    if not reset_record or not reset_record.is_valid():
        flash("The reset link is invalid or has expired.", "error")
        return redirect(url_for('password_bp.forgot_password'))
        
    if request.method == 'POST':
        new_password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if new_password != confirm_password:
            flash("Passwords do not match. Please try again.", "error")
            return render_template('reset_password.html')
            
        if len(new_password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template('reset_password.html')
            
        user = User.query.get(reset_record.user_id)
        if user:
            # Hash the new password and save
            user.password = generate_password_hash(new_password)
            
            # Delete the token so it can't be reused
            db.session.delete(reset_record) 
            db.session.commit() 
            
            flash("Your password has been successfully reset! Please log in.", "success")
            # CHANGE THIS to your actual login route if needed
            return redirect('/login') 
            
    return render_template('reset_password.html')