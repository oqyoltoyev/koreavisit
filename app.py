from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from functools import wraps
from flask import Response


app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///korea_center.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='qabulxona')  # Yangi qo'shildi
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class News(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(300), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class CourseApplication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=False)
    course_type = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='unread')  # unread, read
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Testimonial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(100))
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5)
    is_approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Admin authentication decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/api/news', methods=['GET'])
def get_news():
    try:
        news_list = News.query.order_by(News.created_at.desc()).all()
        result = [
            {
                'id': news.id,
                'title': news.title,
                'content': news.content,
                'image_url': news.image_url,
                'created_at': news.created_at.isoformat()
            }
            for news in news_list
        ]
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': 'Xatolik yuz berdi'}), 500


# Main routes
@app.route('/')
def index():
    news = News.query.filter_by(is_active=True).order_by(News.created_at.desc()).limit(5).all()
    testimonials = Testimonial.query.filter_by(is_approved=True).order_by(Testimonial.created_at.desc()).limit(6).all()
    return render_template('index.html', news=news, testimonials=testimonials)

# API routes for frontend
@app.route('/api/apply', methods=['POST'])
def apply_course():
    try:
        data = request.get_json()
        
        application = CourseApplication(
            full_name=data.get('fullName'),
            phone=data.get('phone'),
            course_type=data.get('courseType'),
            message=data.get('message', '')
        )
        
        db.session.add(application)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Arizangiz muvaffaqiyatli yuborildi! Tez orada siz bilan bog\'lanamiz.'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': 'Xatolik yuz berdi. Qaytadan urinib ko\'ring.'
        }), 500

@app.route('/api/contact', methods=['POST'])
def contact_message():
    try:
        data = request.get_json()
        
        message = ContactMessage(
            name=data.get('name'),
            email=data.get('email'),
            subject=data.get('subject'),
            message=data.get('message')
        )
        
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Xabaringiz muvaffaqiyatli yuborildi!'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': 'Xatolik yuz berdi. Qaytadan urinib ko\'ring.'
        }), 500

@app.route('/api/testimonial', methods=['POST'])
def add_testimonial():
    try:
        data = request.get_json()
        
        testimonial = Testimonial(
            name=data.get('name'),
            position=data.get('position', ''),
            content=data.get('content'),
            rating=int(data.get('rating', 5))
        )
        
        db.session.add(testimonial)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Fikringiz uchun rahmat! Moderatsiyadan so\'ng saytda ko\'rsatiladi.'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': 'Xatolik yuz berdi. Qaytadan urinib ko\'ring.'
        }), 500

# Admin routes
@app.route('/control')
def admin_login():
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/login.html')

@app.route('/control/login', methods=['POST'])
def admin_login_post():
    username = request.form.get('username')
    password = request.form.get('password')
    
    admin = Admin.query.filter_by(username=username).first()
    
    if admin and check_password_hash(admin.password_hash, password):
        session['admin_id'] = admin.id
        session['admin_username'] = admin.username
        return redirect(url_for('admin_dashboard'))
    else:
        flash('Noto\'g\'ri login yoki parol!', 'error')
        return redirect(url_for('admin_login'))

@app.route('/control/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login'))

@app.route('/control/dashboard')
@admin_required
def admin_dashboard():
    # Get statistics
    stats = {
        'total_applications': CourseApplication.query.count(),
        'pending_applications': CourseApplication.query.filter_by(status='pending').count(),
        'total_messages': ContactMessage.query.count(),
        'unread_messages': ContactMessage.query.filter_by(status='unread').count(),
        'total_news': News.query.count(),
        'active_news': News.query.filter_by(is_active=True).count(),
        'total_testimonials': Testimonial.query.count(),
        'pending_testimonials': Testimonial.query.filter_by(is_approved=False).count()
    }
    return render_template('admin/dashboard.html', stats=stats)

# Admin API routes
@app.route('/control/api/news', methods=['GET'])
@admin_required
def admin_get_news():
    news = News.query.order_by(News.created_at.desc()).all()
    return jsonify([{
        'id': n.id,
        'title': n.title,
        'content': n.content,
        'is_active': n.is_active,
        'created_at': n.created_at.strftime('%Y-%m-%d %H:%M'),
        'updated_at': n.updated_at.strftime('%Y-%m-%d %H:%M')
    } for n in news])

@app.route('/control/api/news', methods=['POST'])
@admin_required
def admin_add_news():
    data = request.get_json()
    
    news = News(
        title=data.get('title'),
        content=data.get('content'),
        image_url=data.get('image_url', None),  # Optional image URL
        is_active=data.get('is_active', True)
    )
    
    db.session.add(news)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Yangilik muvaffaqiyatli qo\'shildi!'})

@app.route('/control/api/news/<int:news_id>', methods=['PUT'])
@admin_required
def admin_update_news(news_id):
    news = News.query.get_or_404(news_id)
    data = request.get_json()
    
    news.title = data.get('title', news.title)
    news.content = data.get('content', news.content)
    news.is_active = data.get('is_active', news.is_active)
    news.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Yangilik muvaffaqiyatli yangilandi!'})

@app.route('/control/api/news/<int:news_id>', methods=['DELETE'])
@admin_required
def admin_delete_news(news_id):
    news = News.query.get_or_404(news_id)
    db.session.delete(news)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Yangilik muvaffaqiyatli o\'chirildi!'})

@app.route('/control/api/applications', methods=['GET'])
@admin_required
def admin_get_applications():
    applications = CourseApplication.query.order_by(CourseApplication.created_at.desc()).all()
    return jsonify([{
        'id': a.id,
        'full_name': a.full_name,
        'email': a.email,
        'phone': a.phone,
        'course_type': a.course_type,
        'message': a.message,
        'status': a.status,
        'created_at': a.created_at.strftime('%Y-%m-%d %H:%M')
    } for a in applications])

@app.route('/control/api/applications/<int:app_id>/status', methods=['PUT'])
@admin_required
def admin_update_application_status(app_id):
    application = CourseApplication.query.get_or_404(app_id)
    data = request.get_json()
    
    application.status = data.get('status', application.status)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Ariza holati yangilandi!'})

@app.route('/control/api/applications/<int:app_id>', methods=['DELETE'])
@admin_required
def admin_delete_application(app_id):
    application = CourseApplication.query.get_or_404(app_id)
    db.session.delete(application)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Ariza muvaffaqiyatli o\'chirildi!'})

@app.route('/control/api/messages', methods=['GET'])
@admin_required
def admin_get_messages():
    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return jsonify([{
        'id': m.id,
        'name': m.name,
        'email': m.email,
        'subject': m.subject,
        'message': m.message,
        'status': m.status,
        'created_at': m.created_at.strftime('%Y-%m-%d %H:%M')
    } for m in messages])

@app.route('/control/api/messages/<int:msg_id>/status', methods=['PUT'])
@admin_required
def admin_update_message_status(msg_id):
    message = ContactMessage.query.get_or_404(msg_id)
    data = request.get_json()
    
    message.status = data.get('status', message.status)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Xabar holati yangilandi!'})

@app.route('/control/api/messages/<int:msg_id>', methods=['DELETE'])
@admin_required
def admin_delete_message(msg_id):
    message = ContactMessage.query.get_or_404(msg_id)
    db.session.delete(message)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Xabar muvaffaqiyatli o\'chirildi!'})

@app.route('/control/api/testimonials', methods=['GET'])
@admin_required
def admin_get_testimonials():
    testimonials = Testimonial.query.order_by(Testimonial.created_at.desc()).all()
    return jsonify([{
        'id': t.id,
        'name': t.name,
        'position': t.position,
        'content': t.content,
        'rating': t.rating,
        'is_approved': t.is_approved,
        'created_at': t.created_at.strftime('%Y-%m-%d %H:%M')
    } for t in testimonials])

@app.route('/control/api/testimonials/<int:test_id>/approve', methods=['PUT'])
@admin_required
def admin_approve_testimonial(test_id):
    testimonial = Testimonial.query.get_or_404(test_id)
    data = request.get_json()
    
    testimonial.is_approved = data.get('is_approved', testimonial.is_approved)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Fikr holati yangilandi!'})

@app.route('/control/api/testimonials/<int:test_id>', methods=['DELETE'])
@admin_required
def admin_delete_testimonial(test_id):
    testimonial = Testimonial.query.get_or_404(test_id)
    db.session.delete(testimonial)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Fikr muvaffaqiyatli o\'chirildi!'})


# Added error handlers for 404 and 500 pages

@app.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('errors/500.html'), 500

@app.route('/robots.txt')
def robots_txt():
    content = """User-agent: *
Allow: /
Disallow: /control/
Disallow: /static/admin/
Sitemap: https://koreavisit.uz/sitemap.xml
"""
    return content, 200, {'Content-Type': 'text/plain'}
@app.route('/sitemap.xml')
def sitemap():
    pages = []
    today = datetime.utcnow().date().isoformat()

    # === Statik sahifalar ===
    static_urls = [
        ('/', '1.0', 'daily'),                   # Asosiy sahifa
        ('/contact', '0.8', 'monthly'),          # Kontakt sahifa
        ('/apply', '0.8', 'monthly'),            # Kursga ariza berish sahifa (agar mavjud bo'lsa)
        ('/testimonials', '0.6', 'monthly'),     # Fikr-mulohazalar sahifa (agar mavjud bo'lsa)
        ('/news', '0.7', 'weekly'),              # Yangiliklar umumiy ro'yxati
    ]
    for url, priority, freq in static_urls:
        pages.append({
            'loc': f"https://koreavisit.uz{url}",
            'lastmod': today,
            'changefreq': freq,
            'priority': priority
        })

    # === Dinamik yangilik sahifalari ===
    news_list = News.query.filter_by(is_active=True).order_by(News.created_at.desc()).all()
    for news in news_list:
        pages.append({
            'loc': f"https://koreavisit.uz/news/{news.id}",
            'lastmod': (news.updated_at or news.created_at).date().isoformat(),
            'changefreq': 'weekly',
            'priority': '0.7'
        })

    # === Tasdiqlangan testimonial sahifalari (agar har biri alohida ko'rsatilsa) ===
    testimonials = Testimonial.query.filter_by(is_approved=True).order_by(Testimonial.created_at.desc()).all()
    for t in testimonials:
        pages.append({
            'loc': f"https://koreavisit.uz/testimonial/{t.id}",
            'lastmod': t.created_at.date().isoformat(),
            'changefreq': 'monthly',
            'priority': '0.5'
        })

    # === XML shaklida formatlash ===
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for page in pages:
        xml.append("  <url>")
        xml.append(f"    <loc>{page['loc']}</loc>")
        xml.append(f"    <lastmod>{page['lastmod']}</lastmod>")
        xml.append(f"    <changefreq>{page['changefreq']}</changefreq>")
        xml.append(f"    <priority>{page['priority']}</priority>")
        xml.append("  </url>")
    xml.append('</urlset>')

    return Response('\n'.join(xml), mimetype='application/xml')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Create default admin if not exists
        if not Admin.query.filter_by(username='shep').first():
            admin = Admin(
                username='shep',
                password_hash=generate_password_hash('admin123')
            )
            db.session.add(admin)
            
            # Add sample news
            sample_news = [
                News(title="Koreya tilini o'rganish dasturi boshlandi", 
                     content="Yangi koreya tili kurslari uchun ro'yxatdan o'tish boshlandi. Boshlang'ich va o'rta darajalar mavjud."),
                News(title="Koreyada ta'lim olish imkoniyatlari", 
                     content="Janubiy Koreyaning eng yaxshi universitetlarida ta'lim olish uchun grant dasturlari e'lon qilindi."),
                News(title="Biznes maslahat xizmatlari kengaytirildi", 
                     content="Koreyada biznes boshlash va rivojlantirish bo'yicha yangi maslahat xizmatlari taqdim etilmoqda.")
            ]
            
            for news in sample_news:
                db.session.add(news)
            
            db.session.commit()
    
    app.run(debug=True)
