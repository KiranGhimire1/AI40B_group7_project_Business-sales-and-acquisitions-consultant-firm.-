from flask import Flask
from extensions import db, mail  # Import mail from extensions
from routes.password_routes import password_bp

app = Flask(__name__)

# 1. App Configuration
app.config['SECRET_KEY'] = 'super-secret-key-change-this' 
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 2. Email Configuration (Gmail Example)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False

# ⚠️ IMPORTANT: Replace these with your actual Gmail and App Password
app.config['MAIL_USERNAME'] = 'your_email@gmail.com'
app.config['MAIL_PASSWORD'] = 'your_16_digit_app_password' # Do NOT use your normal password!
app.config['MAIL_DEFAULT_SENDER'] = 'your_email@gmail.com'

# 3. Initialize Extensions
db.init_app(app)
mail.init_app(app)  # Bind mail to the app

# 4. Register Blueprints
app.register_blueprint(password_bp)

# 5. Create Database Tables
with app.app_context():
    from models.user import User
    from models.reset_token import PasswordResetToken
    db.create_all()

from flask import redirect

@app.route('/')
def home():
    return redirect('/forgot-password')

if __name__ == '__main__':
    app.run(debug=True)



from flask import redirect  # add this import at the top

