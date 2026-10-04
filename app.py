import os
import ssl
import certifi
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from datetime import datetime

# DB imports must be after db is defined if using circular imports, but here models.py uses db from flask_sqlalchemy
# models.py expects db to be imported from it
from models import db, User, StockPreference, AlertHistory

# Fix for MacOS SSL
try:
    def create_custom_ssl_context():
        return ssl.create_default_context(cafile=certifi.where())
    ssl._create_default_https_context = create_custom_ssl_context
except AttributeError:
    pass

load_dotenv()

basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'default-secret-key-change-me')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'assetguard.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.template_filter('datetime')
def format_datetime(value):
    if value is None:
        return ""
    return value.strftime('%Y-%m-%d %H:%M')

# Top 30 Tech & Finance Stocks
STOCK_LIST = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA', 'META', 'NFLX', 'IBM', 'INTC',
    'AMD', 'ORCL', 'CRM', 'ADBE', 'CSCO', 'PYPL', 'SQ', 'SHOP', 'UBER', 'ABNB',
    'JPM', 'BAC', 'WFC', 'C', 'GS', 'MS', 'BLK', 'V', 'MA', 'AXP'
]

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user:
            flash('Email already registered.')
            return redirect(url_for('register'))
        
        new_user = User(email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        login_user(new_user)
        return redirect(url_for('dashboard'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash('Please check your login details and try again.')
            return redirect(url_for('login'))
            
        login_user(user)
        return redirect(url_for('dashboard'))
        
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Fetch active preferences
    user_prefs = {pref.symbol: pref for pref in current_user.stock_preferences if pref.is_active}
    
    # Fetch history
    history = AlertHistory.query.filter_by(user_id=current_user.id).order_by(AlertHistory.timestamp.desc()).all()
    
    return render_template('dashboard.html', 
                           stock_list=sorted(STOCK_LIST), 
                           user_prefs=user_prefs, 
                           history=history,
                           name=current_user.email)

@app.route('/dashboard/add', methods=['POST'])
@login_required
def add_stock():
    symbol = request.form.get('symbol')
    drop_threshold = float(request.form.get('drop_threshold', 2.0))
    rise_threshold = float(request.form.get('rise_threshold', 5.0))

    if symbol in STOCK_LIST:
        existing = StockPreference.query.filter_by(user_id=current_user.id, symbol=symbol).first()
        if existing:
            existing.is_active = True
            existing.drop_threshold = drop_threshold
            existing.rise_threshold = rise_threshold
        else:
            new_pref = StockPreference(
                user_id=current_user.id, 
                symbol=symbol,
                drop_threshold=drop_threshold,
                rise_threshold=rise_threshold
            )
            db.session.add(new_pref)
        db.session.commit()
        flash(f'Added {symbol} (Drop: {drop_threshold}%, Rise: {rise_threshold}%) to watchlist.')
    else:
        flash('Invalid stock selection.')
    return redirect(url_for('dashboard'))

@app.route('/dashboard/remove/<symbol>')
@login_required
def remove_stock(symbol):
    pref = StockPreference.query.filter_by(user_id=current_user.id, symbol=symbol).first()
    if pref:
        db.session.delete(pref)
        db.session.commit()
        flash(f'Removed {symbol} from watchlist.')
    return redirect(url_for('dashboard'))

@app.route('/check-now')
@login_required
def check_now():
    # Helper to run check for current user immediateley
    from main import StockMonitor
    monitor = StockMonitor()
    
    prefs = [p for p in current_user.stock_preferences if p.is_active]
    alerts_sent = 0
    
    for pref in prefs:
        price, prev = monitor.fetch_price(pref.symbol)
        if price:
            # analyze_movement returns (bool_triggered, type_str)
            triggered, alert_type = monitor.analyze_movement(price, prev, pref.rise_threshold, pref.drop_threshold)
            if triggered:
                monitor.send_alert(pref.symbol, price, prev, current_user.email, alert_type, current_user.id)
                alerts_sent += 1
            
    if alerts_sent > 0:
        flash(f'Check complete. {alerts_sent} Alert(s) sent!')
    else:
        flash('Check complete. No significant movements detected.')
        
    return redirect(url_for('dashboard'))

@app.route('/send-verification', methods=['POST'])
@login_required
def send_verification():
    from main import StockMonitor
    monitor = StockMonitor()
    
    # Generate verification URL (simplified, no token for now as per "once" request basic flow)
    # In prod, use URLSafeTimedSerializer
    verification_url = url_for('verify_confirm', _external=True)
    
    status = monitor.send_verification_email(current_user.email, current_user.id, verification_url)
    
    if status in [200, 202]:
        flash('Verification email sent! Check your inbox.')
    else:
        flash('Error sending email. Check server logs.')
        
    return redirect(url_for('dashboard'))

@app.route('/verify-confirm')
@login_required
def verify_confirm():
    current_user.is_verified = True
    db.session.commit()
    flash('Success! Your account is verified. System is fully operational.')
    return redirect(url_for('dashboard'))

def init_db():
    print("Initialize Database: Creating all tables...")
    with app.app_context():
        db.create_all()
        print("Database initialized.")

if __name__ == '__main__':
    if not os.path.exists('assetguard.db'):
        init_db()
    app.run(debug=True, port=5001)
