from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = 'change-this-secret-before-deployment'
DB_PATH = Path(__file__).with_name('bizz_sprint2.db')


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner_role TEXT NOT NULL DEFAULT 'seller',
            business_name TEXT NOT NULL, industry TEXT NOT NULL, location TEXT NOT NULL,
            asking_price REAL NOT NULL, annual_revenue REAL DEFAULT 0, annual_profit REAL DEFAULT 0,
            assets REAL DEFAULT 0, description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', verification_status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
        # Migrate databases created by the earlier Sprint 2 prototype.
        cols = {r['name'] for r in con.execute('PRAGMA table_info(listings)').fetchall()}
        for name, definition in [('annual_profit','REAL DEFAULT 0'),('assets','REAL DEFAULT 0'),
                                 ('verification_status',"TEXT NOT NULL DEFAULT 'pending'")]:
            if name not in cols:
                con.execute(f'ALTER TABLE listings ADD COLUMN {name} {definition}')
        con.execute('''CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_role TEXT NOT NULL,
            listing_id INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_role, listing_id), FOREIGN KEY(listing_id) REFERENCES listings(id))''')
        count = con.execute('SELECT COUNT(*) FROM listings').fetchone()[0]
        if count == 0:
            samples = [
              ('seller','Himalayan Coffee House','Food & Beverage','Kathmandu, Nepal',85000,120000,26000,40000,'Established neighborhood café with loyal customers and room for expansion.','published','approved'),
              ('seller','Everest Digital Studio','Technology','Lalitpur, Nepal',125000,175000,42000,25000,'Creative and digital services studio serving small and medium businesses.','published','approved'),
              ('seller','Green Valley Agro','Agriculture','Chitwan, Nepal',65000,90000,18000,35000,'Small agricultural business with stable local distribution.','pending','pending')]
            con.executemany('''INSERT INTO listings(owner_role,business_name,industry,location,asking_price,annual_revenue,annual_profit,assets,description,status,verification_status)
              VALUES(?,?,?,?,?,?,?,?,?,?,?)''', samples)


@app.before_request
def ensure_db():
    init_db()


def current_role():
    return session.get('role', 'seller')


@app.route('/')
def dashboard():
    role = current_role()
    with db() as con:
        published = con.execute("SELECT COUNT(*) FROM listings WHERE status='published' AND verification_status='approved'").fetchone()[0]
        own = con.execute('SELECT COUNT(*) FROM listings WHERE owner_role=?', (role,)).fetchone()[0]
        recent = con.execute("SELECT * FROM listings WHERE status='published' AND verification_status='approved' ORDER BY created_at DESC LIMIT 5").fetchall()
        my_listings = con.execute('SELECT * FROM listings WHERE owner_role=? ORDER BY created_at DESC', (role,)).fetchall()
        saved = con.execute('SELECT COUNT(*) FROM watchlist WHERE user_role=?',(role,)).fetchone()[0]
        own_financials = con.execute(
            'SELECT COALESCE(SUM(annual_revenue),0), COALESCE(SUM(annual_profit),0), COALESCE(SUM(assets),0) FROM listings WHERE owner_role=?',
            (role,)
        ).fetchone()
        pending_count = con.execute(
            "SELECT COUNT(*) FROM listings WHERE owner_role=? AND verification_status='pending'", (role,)
        ).fetchone()[0]
    revenue = float(own_financials[0] or 0)
    profit = float(own_financials[1] or 0)
    assets = float(own_financials[2] or 0)
    industry_multiples = {'Technology': 4.0, 'Food & Beverage': 2.5, 'Agriculture': 2.0, 'Retail': 2.2, 'Other': 2.0}
    estimated_value = 0.0
    for item in my_listings:
        estimated_value += max(float(item['annual_profit'] or 0) * industry_multiples.get(item['industry'], 2.0), 0) + float(item['assets'] or 0) * 0.8
    margin = (profit / revenue * 100) if revenue > 0 else 0
    return render_template(
        'dashboard.html', role=role, total=published, own=own, recent=recent,
        my_listings=my_listings, saved=saved, revenue=revenue, profit=profit,
        assets=assets, estimated_value=estimated_value, margin=margin,
        pending_count=pending_count
    )


@app.route('/set-role/<role>')
def set_role(role):
    if role not in ('seller', 'buyer', 'admin'): role = 'seller'
    session['role'] = role
    return redirect(url_for('dashboard'))


@app.route('/browse')
def browse():
    q=request.args.get('q','').strip(); industry=request.args.get('industry','').strip(); location=request.args.get('location','').strip()
    sql="SELECT * FROM listings WHERE status='published' AND verification_status='approved'"; params=[]
    if q: sql += ' AND (business_name LIKE ? OR description LIKE ? OR industry LIKE ?)'; params += [f'%{q}%']*3
    if industry: sql += ' AND industry LIKE ?'; params.append(f'%{industry}%')
    if location: sql += ' AND location LIKE ?'; params.append(f'%{location}%')
    sql += ' ORDER BY created_at DESC'
    with db() as con:
        listings=con.execute(sql,params).fetchall()
        industries=con.execute("SELECT DISTINCT industry FROM listings WHERE status='published' AND verification_status='approved' ORDER BY industry").fetchall()
        saved_ids={r['listing_id'] for r in con.execute('SELECT listing_id FROM watchlist WHERE user_role=?',(current_role(),)).fetchall()}
    return render_template('browse.html',listings=listings,industries=industries,filters=request.args,saved_ids=saved_ids)


@app.route('/listings/new', methods=['GET','POST'])
def new_listing():
    if current_role() not in ('seller','admin'):
        flash('Switch to Seller mode to submit a business listing.','warning'); return redirect(url_for('dashboard'))
    if request.method=='POST':
        try:
            price=float(request.form.get('asking_price','0')); revenue=float(request.form.get('annual_revenue','0') or 0)
            profit=float(request.form.get('annual_profit','0') or 0); assets=float(request.form.get('assets','0') or 0)
        except ValueError:
            flash('Financial fields must contain valid numbers.','danger'); return render_template('listing_form.html',listing=None)
        vals=[request.form.get(x,'').strip() for x in ['business_name','industry','location','description']]
        if not all(vals) or price<=0 or min(revenue,profit,assets)<0:
            flash('Complete all fields. Price must be positive and financial values cannot be negative.','danger'); return render_template('listing_form.html',listing=None)
        with db() as con:
            con.execute('''INSERT INTO listings(owner_role,business_name,industry,location,asking_price,annual_revenue,annual_profit,assets,description,status,verification_status)
              VALUES(?,?,?,?,?,?,?,?,?,'pending','pending')''',(current_role(),*vals[:3],price,revenue,profit,assets,vals[3]))
        flash('Listing submitted. It will appear in Browse Businesses after admin verification.','success'); return redirect(url_for('dashboard'))
    return render_template('listing_form.html',listing=None)


@app.route('/listings/<int:listing_id>/edit',methods=['GET','POST'])
def edit_listing(listing_id):
    with db() as con: listing=con.execute('SELECT * FROM listings WHERE id=?',(listing_id,)).fetchone()
    if not listing: flash('Listing not found.','danger'); return redirect(url_for('dashboard'))
    if current_role()!='admin' and listing['owner_role']!=current_role(): flash('You can only edit your own listing.','danger'); return redirect(url_for('dashboard'))
    if request.method=='POST':
        try: price=float(request.form.get('asking_price','0')); revenue=float(request.form.get('annual_revenue','0') or 0); profit=float(request.form.get('annual_profit','0') or 0); assets=float(request.form.get('assets','0') or 0)
        except ValueError: flash('Enter valid financial numbers.','danger'); return render_template('listing_form.html',listing=listing)
        vals=[request.form.get(x,'').strip() for x in ['business_name','industry','location','description']]
        if not all(vals) or price<=0 or min(revenue,profit,assets)<0: flash('Check the required fields and financial values.','danger'); return render_template('listing_form.html',listing=listing)
        with db() as con:
            con.execute('''UPDATE listings SET business_name=?,industry=?,location=?,asking_price=?,annual_revenue=?,annual_profit=?,assets=?,description=?,status='pending',verification_status='pending' WHERE id=?''',(*vals[:3],price,revenue,profit,assets,vals[3],listing_id))
        flash('Changes saved. The listing has been sent for verification again.','success'); return redirect(url_for('dashboard'))
    return render_template('listing_form.html',listing=listing)


@app.route('/listings/<int:listing_id>/status', methods=['POST'])
def change_listing_status(listing_id):
    """Dashboard Publish / Unpublish button (previously missing -> caused 404/405)."""
    new_status = request.form.get('status')
    if new_status not in ('published', 'draft'):
        flash('Invalid status.', 'danger'); return redirect(url_for('dashboard'))
    with db() as con:
        listing = con.execute('SELECT * FROM listings WHERE id=?', (listing_id,)).fetchone()
        if not listing:
            flash('Listing not found.', 'danger'); return redirect(url_for('dashboard'))
        if current_role() != 'admin' and listing['owner_role'] != current_role():
            flash('You can only change your own listing.', 'danger'); return redirect(url_for('dashboard'))
        if new_status == 'published' and listing['verification_status'] != 'approved':
            flash('This listing must be approved by an admin before it can be published.', 'warning')
            return redirect(url_for('dashboard'))
        con.execute('UPDATE listings SET status=? WHERE id=?', (new_status, listing_id))
    flash('Listing published.' if new_status == 'published' else 'Listing unpublished.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/listings/<int:listing_id>')
def listing_detail(listing_id):
    with db() as con: listing=con.execute("SELECT * FROM listings WHERE id=? AND status='published' AND verification_status='approved'",(listing_id,)).fetchone()
    if not listing: flash('Verified business listing not found.','warning'); return redirect(url_for('browse'))
    return render_template('detail.html',listing=listing)


@app.route('/watchlist')
def watchlist():
    with db() as con:
        items=con.execute('''SELECT l.* FROM listings l JOIN watchlist w ON l.id=w.listing_id WHERE w.user_role=? ORDER BY w.created_at DESC''',(current_role(),)).fetchall()
    return render_template('watchlist.html',items=items)


@app.route('/watchlist/<int:listing_id>/toggle',methods=['POST'])
def toggle_watchlist(listing_id):
    if current_role()=='admin': flash('Watchlist is intended for buyer accounts. Switch to Buyer mode.','warning'); return redirect(request.referrer or url_for('browse'))
    with db() as con:
        exists=con.execute('SELECT id FROM watchlist WHERE user_role=? AND listing_id=?',(current_role(),listing_id)).fetchone()
        if exists: con.execute('DELETE FROM watchlist WHERE user_role=? AND listing_id=?',(current_role(),listing_id)); flash('Removed from your watchlist.','success')
        else:
            valid=con.execute("SELECT id FROM listings WHERE id=? AND status='published' AND verification_status='approved'",(listing_id,)).fetchone()
            if valid: con.execute('INSERT OR IGNORE INTO watchlist(user_role,listing_id) VALUES(?,?)',(current_role(),listing_id)); flash('Business saved to your watchlist.','success')
    return redirect(request.referrer or url_for('watchlist'))


@app.route('/valuation',methods=['GET','POST'])
def valuation():
    result=None
    if request.method=='POST':
        try:
            revenue=float(request.form.get('revenue','0')); profit=float(request.form.get('profit','0')); assets=float(request.form.get('assets','0'))
            industry=request.form.get('industry','Other'); multiple={'Technology':4.0,'Food & Beverage':2.5,'Agriculture':2.0,'Retail':2.2,'Other':2.0}.get(industry,2.0)
            if min(revenue,profit,assets)<0 or not any([revenue,profit,assets]): raise ValueError
            earnings_value=max(profit*multiple,0); asset_value=assets*0.8
            estimate=earnings_value+asset_value
            result={'earnings_value':earnings_value,'asset_value':asset_value,'estimate':estimate,'multiple':multiple,'industry':industry}
        except ValueError: flash('Enter valid non-negative figures and at least one value greater than zero.','danger')
    return render_template('valuation.html',result=result)


@app.route('/admin')
def admin_dashboard():
    if current_role()!='admin': flash('Admin mode is required to access this page.','warning'); return redirect(url_for('dashboard'))
    with db() as con:
        counts={
          'all':con.execute('SELECT COUNT(*) FROM listings').fetchone()[0],
          'pending':con.execute("SELECT COUNT(*) FROM listings WHERE verification_status='pending'").fetchone()[0],
          'approved':con.execute("SELECT COUNT(*) FROM listings WHERE verification_status='approved'").fetchone()[0],
          'rejected':con.execute("SELECT COUNT(*) FROM listings WHERE verification_status='rejected'").fetchone()[0]}
        pending=con.execute("SELECT * FROM listings WHERE verification_status='pending' ORDER BY created_at ASC").fetchall()
        latest=con.execute('SELECT * FROM listings ORDER BY created_at DESC LIMIT 8').fetchall()
    return render_template('admin.html',counts=counts,pending=pending,latest=latest)


@app.route('/admin/listings/<int:listing_id>/verify',methods=['POST'])
def verify_listing(listing_id):
    if current_role()!='admin': flash('Admin mode is required.','danger'); return redirect(url_for('dashboard'))
    decision=request.form.get('decision')
    if decision not in ('approved','rejected'): return redirect(url_for('admin_dashboard'))
    with db() as con:
        con.execute('UPDATE listings SET verification_status=?, status=? WHERE id=?',(decision,'published' if decision=='approved' else 'draft',listing_id))
    flash('Listing '+decision+'.','success'); return redirect(url_for('admin_dashboard'))


if __name__=='__main__':
    app.run(debug=True)
