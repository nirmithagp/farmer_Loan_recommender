from flask import Flask, render_template, request, redirect, jsonify, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Job, SavedJob
from scraper import scrape_naukri, scrape_linkedin
from datetime import datetime
import pandas as pd
import io

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'

# === Database Configuration ===
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///job_portal.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# === Initialize Extensions ===
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ============================
# ROUTES
# ============================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        if User.query.filter_by(email=email).first():
            return "Email already exists!"
        new_user = User(email=email, password=password)
        db.session.add(new_user)
        db.session.commit()
        return redirect('/login')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect('/dashboard')
        return "Invalid credentials!"
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/')

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', email=current_user.email)

# ---- Job Search ----
@app.route('/search', methods=['POST'])
@login_required
def search():
    keyword = request.json.get('keyword', 'Python Developer')
    location = request.json.get('location', 'Remote')

    jobs = []
    try:
        jobs.extend(scrape_naukri(keyword, location))
    except Exception as e:
        print(f"Naukri scraping error: {e}")
    try:
        jobs.extend(scrape_linkedin(keyword, location))
    except Exception as e:
        print(f"LinkedIn scraping error: {e}")

    return jsonify(jobs)

# ---- Saved Jobs ----
@app.route('/saved-jobs')
@login_required
def saved_jobs():
    saved = SavedJob.query.filter_by(user_id=current_user.id).all()
    jobs = []
    for s in saved:
        job = Job.query.get(s.job_id)
        if job:
            jobs.append({
                'id': job.id,
                'source': job.source,
                'title': job.title,
                'company': job.company,
                'location': job.location,
                'salary': job.salary,
                'url': job.url,
                'date_scraped': job.date_scraped.strftime('%Y-%m-%d') if job.date_scraped else 'N/A'
            })
    return jsonify(jobs)

# ---- Save Job ----
@app.route('/save-job', methods=['POST'])
@login_required
def save_job():
    job_data = request.json
    job = Job.query.filter_by(url=job_data['url']).first()
    if not job:
        job = Job(
            source=job_data['source'],
            title=job_data['title'],
            company=job_data['company'],
            location=job_data['location'],
            salary=job_data['salary'],
            url=job_data['url'],
            date_scraped=datetime.utcnow()
        )
        db.session.add(job)
        db.session.commit()

    existing = SavedJob.query.filter_by(user_id=current_user.id, job_id=job.id).first()
    if existing:
        return jsonify({'success': False, 'message': 'Job already saved!'})

    saved_job = SavedJob(user_id=current_user.id, job_id=job.id)
    db.session.add(saved_job)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Job saved successfully!'})

# ---- Unsave Job ----
@app.route('/unsave-job/<int:job_id>', methods=['DELETE'])
@login_required
def unsave_job(job_id):
    saved_job = SavedJob.query.filter_by(user_id=current_user.id, job_id=job_id).first()
    if saved_job:
        db.session.delete(saved_job)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Job removed!'})
    return jsonify({'success': False, 'message': 'Job not found!'})

# ---- Download Saved Jobs as CSV/Excel ----
@app.route('/download-saved-jobs')
@login_required
def download_saved_jobs():
    saved = SavedJob.query.filter_by(user_id=current_user.id).all()
    
    jobs_list = []
    for s in saved:
        job = Job.query.get(s.job_id)
        if job:
            jobs_list.append({
                'Title': job.title,
                'Company': job.company,
                'Location': job.location,
                'Salary': job.salary,
                'Source': job.source,
                'URL': job.url,
                'Date Scraped': job.date_scraped.strftime('%Y-%m-%d') if job.date_scraped else 'N/A'
            })
    
    if not jobs_list:
        return "No saved jobs to download.", 400

    df = pd.DataFrame(jobs_list)
    output = io.BytesIO()
    # You can choose Excel instead of CSV
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Saved Jobs')
    output.seek(0)

    return send_file(output,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                     as_attachment=True,
                     download_name='saved_jobs.xlsx')


# ============================
# MAIN
# ============================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)

    