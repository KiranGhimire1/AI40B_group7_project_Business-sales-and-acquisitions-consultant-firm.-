from app import app
from models import User
from werkzeug.security import check_password_hash

with app.app_context():
    user = User.query.filter_by(email='test@example.com').first()
    if user:
        # Test the OLD password
        old_pass_works = check_password_hash(user.password, 'oldpassword123')
        # Test the NEW password
        new_pass_works = check_password_hash(user.password, 'newpassword123')
        
        print(f"Old password works? {old_pass_works} (Should be False)")
        print(f"New password works? {new_pass_works} (Should be True)")