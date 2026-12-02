"""
Future Zone Academy (FZA) - Production Backend Server
REST API & Static File Server powered by Bottle & SQLite.
"""
import os
import sys
import json
import time
import re
import urllib.parse
from bottle import Bottle, request, response, static_file, run

# Ensure backend directory is in path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, 'backend'))

import database

# Initialize database if needed
database.init_db()

app = Bottle()

# --- CORS and JSON helpers ---
def enable_cors(fn):
    def _enable_cors(*args, **kwargs):
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Origin, Accept, Content-Type, X-Requested-With, X-CSRF-Token'
        if request.method == 'OPTIONS':
            return {}
        return fn(*args, **kwargs)
    return _enable_cors

def json_response(data, status=200):
    response.content_type = 'application/json; charset=utf-8'
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.status = status
    return json.dumps(data, ensure_ascii=False)

def get_json_body():
    try:
        return request.json or {}
    except Exception:
        try:
            return json.loads(request.body.read().decode('utf-8'))
        except Exception:
            return {}

def log_audit(role, action, entity, details):
    try:
        conn = database.get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_log (timestamp, user_role, action, entity, details) VALUES (?, ?, ?, ?, ?)",
            (int(time.time() * 1000), role, action, entity, details)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging audit: {e}")

# Phone normalization & validation
def normalize_digits(s):
    if not s:
        return ""
    hindi = "٠١٢٣٤٥٦٧٨٩"
    res = []
    for c in str(s):
        idx = hindi.find(c)
        res.append(str(idx) if idx != -1 else c)
    return "".join(res)

def validate_egyptian_phone(phone):
    cleaned = re.sub(r'[\s\-+]', '', normalize_digits(phone))
    return bool(re.match(r'^(20|0)?1[0125]\d{8}$', cleaned)), cleaned

def to_international_wa(phone):
    cleaned = re.sub(r'[\s\-+]', '', normalize_digits(phone))
    if cleaned.startswith('0'):
        cleaned = '2' + cleaned
    elif cleaned.startswith('1'):
        cleaned = '20' + cleaned
    elif not cleaned.startswith('20') and len(cleaned) == 10:
        cleaned = '20' + cleaned
    return cleaned

# --- Static Routes ---
@app.route('/')
@app.route('/index.html')
def serve_index():
    return static_file('index.html', root=BASE_DIR)

@app.route('/admin')
@app.route('/admin.html')
@app.route('/dashboard')
def serve_admin():
    return static_file('admin.html', root=BASE_DIR)

@app.route('/<filename:re:.*\\.(pdf|png|jpg|jpeg|svg|webp|css|js|ico|woff|woff2|ttf|txt|xml|webmanifest)>')
def serve_static(filename):
    return static_file(filename, root=BASE_DIR)

# --- API Routes ---

@app.route('/api/health', method=['GET', 'OPTIONS'])
@enable_cors
def api_health():
    return json_response({"status": "healthy", "service": "Future Zone Academy API", "time": int(time.time())})

# 1. Settings
@app.route('/api/settings', method=['GET', 'OPTIONS'])
@enable_cors
def get_settings():
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("SELECT key, value FROM settings")
    rows = cur.fetchall()
    conn.close()
    res = {r['key']: r['value'] for r in rows if r['key'] != 'admin_password'}
    if 'phone' in res and 'phone_primary' not in res:
        res['phone_primary'] = res['phone']
    if 'phone2' in res and 'phone_secondary' not in res:
        res['phone_secondary'] = res['phone2']
    if 'facebook' in res and 'facebook_url' not in res:
        res['facebook_url'] = res['facebook']
    return json_response(res)

@app.route('/api/settings', method=['POST', 'PUT', 'OPTIONS'])
@enable_cors
def save_settings():
    data = get_json_body()
    conn = database.get_db()
    cur = conn.cursor()
    key_aliases = {
        'phone_primary': 'phone',
        'phone_secondary': 'phone2',
        'facebook_url': 'facebook',
        'wa': 'whatsapp'
    }
    for k, v in data.items():
        db_key = key_aliases.get(k, k)
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (db_key, str(v)))
    conn.commit()
    conn.close()
    log_audit("owner", "تحديث الإعدادات", "settings", f"تم تحديث {len(data)} إعدادات")
    return json_response({"success": True, "message": "تم حفظ الإعدادات بنجاح"})

@app.route('/api/admin/login', method=['POST', 'OPTIONS'])
@enable_cors
def admin_login():
    data = get_json_body()
    email_in = str(data.get('email', '')).strip()
    pass_in = str(data.get('password', '')).strip()
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("SELECT key, value FROM settings WHERE key IN ('admin_email', 'admin_password')")
    rows = {r['key']: r['value'] for r in cur.fetchall()}
    conn.close()
    valid_email = rows.get('admin_email', 'www.fza123.com')
    valid_pass = rows.get('admin_password', 'Admin_123')
    if email_in == valid_email and pass_in == valid_pass:
        log_audit("owner", "تسجيل دخول", "auth", f"دخول ناجح: {email_in}")
        return json_response({"success": True})
    return json_response({"success": False, "error": "بيانات الدخول غير صحيحة"}, status=401)

# 2. Programs
@app.route('/api/programs', method=['GET', 'OPTIONS'])
@enable_cors
def get_programs():
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM programs WHERE is_active = 1 ORDER BY order_num ASC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return json_response(rows)

@app.route('/api/programs/<pid>', method=['PUT', 'OPTIONS'])
@enable_cors
def update_program(pid):
    data = get_json_body()
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE programs SET
            name = COALESCE(?, name),
            name_en = COALESCE(?, name_en),
            target_audience = COALESCE(?, target_audience),
            order_num = COALESCE(?, order_num),
            description = COALESCE(?, description),
            is_active = COALESCE(?, is_active)
        WHERE id = ?
    """, (
        data.get('name'),
        data.get('name_en') or data.get('en'),
        data.get('target_audience') or data.get('aud'),
        int(data['order_num']) if 'order_num' in data else (int(data['order']) if 'order' in data else None),
        data.get('description') or data.get('desc'),
        (1 if data['is_active'] else 0) if 'is_active' in data else (1 if data.get('on') else 0 if 'on' in data else None),
        pid
    ))
    conn.commit()
    conn.close()
    log_audit("owner", "تعديل برنامج", "programs", f"برنامج {pid}")
    return json_response({"success": True, "message": "تم تحديث البرنامج"})

# 3. Courses
@app.route('/api/courses', method=['GET', 'OPTIONS'])
@enable_cors
def get_courses():
    prog = request.query.get('program')
    search = request.query.get('q')
    conn = database.get_db()
    cur = conn.cursor()
    
    query = """
        SELECT c.*, p.name as program_name, p.color as program_color, i.name as instructor_name
        FROM courses c
        LEFT JOIN programs p ON c.program_id = p.id
        LEFT JOIN instructors i ON c.instructor_id = i.id
        WHERE c.status != 'archived'
    """
    params = []
    if prog and prog != 'all':
        query += " AND c.program_id = ?"
        params.append(prog)
    
    query += " ORDER BY c.is_featured DESC, c.price ASC"
    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]

    for r in rows:
        try:
            r['curriculum'] = json.loads(r['curriculum']) if r['curriculum'] else []
        except Exception:
            pass

    conn.close()
    return json_response(rows)

@app.route('/api/courses/<course_id>', method=['GET', 'OPTIONS'])
@enable_cors
def get_course_detail(course_id):
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.*, p.name as program_name, p.color as program_color, i.name as instructor_name, i.title as instructor_title, i.bio as instructor_bio
        FROM courses c
        LEFT JOIN programs p ON c.program_id = p.id
        LEFT JOIN instructors i ON c.instructor_id = i.id
        WHERE c.id = ? OR c.slug = ?
    """, (course_id, course_id))
    row = cur.fetchone()
    if not row:
        conn.close()
        return json_response({"error": "الدورة غير موجودة"}, status=404)
    
    res = dict(row)
    try:
        res['curriculum'] = json.loads(res['curriculum']) if res['curriculum'] else []
    except Exception:
        pass

    # fetch groups
    cur.execute("SELECT * FROM groups WHERE course_id = ? AND is_cancelled = 0", (res['id'],))
    res['groups'] = [dict(g) for g in cur.fetchall()]

    conn.close()
    return json_response(res)

@app.route('/api/courses', method=['POST', 'OPTIONS'])
@enable_cors
def create_course():
    data = get_json_body()
    title = data.get('title', '').strip()
    if not title:
        return json_response({"error": "عنوان الدورة مطلوب"}, status=400)
    
    cid = data.get('id') or data.get('slug') or ('c-' + str(int(time.time() * 1000)))
    slug = data.get('slug') or cid
    
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO courses (
            id, slug, program_id, title, level, duration, sessions_count, format,
            price, old_price, discount_2_pax, discount_3_pax, short_desc, about,
            learning_outcomes, curriculum, instructor_id, pdf_url, is_featured,
            status, is_sample, start_date, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        cid, slug, data.get('program_id') or data.get('program', 'prog'), title,
        data.get('level', 'مبتدئ'), data.get('duration', '8 أسابيع'), int(data.get('sessions_count') or data.get('ses', 0)),
        data.get('format', 'حضوري'), int(data.get('price', 0)),
        int(data['old_price']) if data.get('old_price') or data.get('old') else None,
        int(data.get('discount_2_pax') or data.get('d2', 10)),
        int(data.get('discount_3_pax') or data.get('d3', 15)),
        data.get('short_desc') or data.get('short', ''),
        data.get('about', ''),
        data.get('learning_outcomes') or data.get('learn', ''),
        json.dumps(data.get('curriculum') or data.get('mods', []), ensure_ascii=False) if isinstance(data.get('curriculum') or data.get('mods'), list) else str(data.get('curriculum') or data.get('mods', '')),
        data.get('instructor_id') or data.get('inst', ''),
        data.get('pdf_url') or data.get('pdf', ''),
        1 if data.get('is_featured') or data.get('feat') else 0,
        data.get('status', 'published'),
        1 if data.get('is_sample') else 0,
        data.get('start_date', ''),
        int(time.time() * 1000)
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "إضافة دورة", "courses", f"دورة جديدة: {title}")
    return json_response({"success": True, "id": cid, "message": "تمت إضافة الدورة بنجاح"})

@app.route('/api/courses/<course_id>', method=['PUT', 'OPTIONS'])
@enable_cors
def update_course(course_id):
    data = get_json_body()
    conn = database.get_db()
    cur = conn.cursor()
    
    cur.execute("""
        UPDATE courses SET
            program_id = COALESCE(?, program_id),
            title = COALESCE(?, title),
            level = COALESCE(?, level),
            duration = COALESCE(?, duration),
            sessions_count = COALESCE(?, sessions_count),
            format = COALESCE(?, format),
            price = COALESCE(?, price),
            old_price = ?,
            discount_2_pax = COALESCE(?, discount_2_pax),
            discount_3_pax = COALESCE(?, discount_3_pax),
            short_desc = COALESCE(?, short_desc),
            about = COALESCE(?, about),
            learning_outcomes = COALESCE(?, learning_outcomes),
            curriculum = COALESCE(?, curriculum),
            instructor_id = COALESCE(?, instructor_id),
            pdf_url = COALESCE(?, pdf_url),
            is_featured = COALESCE(?, is_featured),
            status = COALESCE(?, status),
            start_date = COALESCE(?, start_date)
        WHERE id = ? OR slug = ?
    """, (
        data.get('program_id') or data.get('program'),
        data.get('title'),
        data.get('level'),
        data.get('duration') or data.get('dur'),
        int(data['sessions_count']) if 'sessions_count' in data else (int(data['ses']) if 'ses' in data else None),
        data.get('format') or data.get('fmt'),
        int(data['price']) if 'price' in data else None,
        int(data['old_price']) if data.get('old_price') or data.get('old') else None,
        int(data['discount_2_pax']) if 'discount_2_pax' in data else (int(data['d2']) if 'd2' in data else None),
        int(data['discount_3_pax']) if 'discount_3_pax' in data else (int(data['d3']) if 'd3' in data else None),
        data.get('short_desc') or data.get('short'),
        data.get('about'),
        data.get('learning_outcomes') or data.get('learn'),
        json.dumps(data.get('curriculum') or data.get('mods'), ensure_ascii=False) if isinstance(data.get('curriculum') or data.get('mods'), list) else (data.get('curriculum') or data.get('mods')),
        data.get('instructor_id') or data.get('inst'),
        data.get('pdf_url') or data.get('pdf'),
        (1 if data['is_featured'] else 0) if 'is_featured' in data else (1 if data.get('feat') else 0 if 'feat' in data else None),
        data.get('status'),
        data.get('start_date'),
        course_id, course_id
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "تعديل دورة", "courses", f"تعديل الدورة: {course_id}")
    return json_response({"success": True, "message": "تم تحديث الدورة بنجاح"})

@app.route('/api/courses/<course_id>', method=['DELETE', 'OPTIONS'])
@enable_cors
def delete_course(course_id):
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("UPDATE courses SET status = 'archived' WHERE id = ? OR slug = ?", (course_id, course_id))
    conn.commit()
    conn.close()
    log_audit("editor", "أرشفة دورة", "courses", f"أرشفة الدورة {course_id}")
    return json_response({"success": True, "message": "تمت أرشفة الدورة"})

# 4. Groups
@app.route('/api/groups', method=['GET', 'OPTIONS'])
@enable_cors
def get_groups():
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT g.*, c.title as course_title, c.program_id,
        (SELECT COUNT(*) FROM enrollments e WHERE e.group_id = g.id AND e.status IN ('confirmed', 'paid')) as enrolled_count
        FROM groups g
        JOIN courses c ON g.course_id = c.id
        ORDER BY g.start_date ASC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return json_response(rows)

@app.route('/api/groups', method=['POST', 'OPTIONS'])
@enable_cors
def create_group():
    data = get_json_body()
    gid = data.get('id') or ('g-' + str(int(time.time() * 1000)))
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO groups (id, course_id, name, start_date, end_date, schedule, capacity, min_students, is_cancelled)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        gid, data.get('course_id') or data.get('course'),
        data.get('name', 'مجموعة جديدة'),
        data.get('start_date') or data.get('start'),
        data.get('end_date') or data.get('end'),
        data.get('schedule') or data.get('days', ''),
        int(data.get('capacity') or data.get('cap', 12)),
        int(data.get('min_students') or data.get('min', 8)),
        1 if data.get('is_cancelled') or data.get('cancelled') else 0
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "إضافة مجموعة", "groups", f"مجموعة جديدة: {data.get('name')}")
    return json_response({"success": True, "id": gid, "message": "تمت إضافة المجموعة بنجاح"})

@app.route('/api/groups/<gid>', method=['PUT', 'OPTIONS'])
@enable_cors
def update_group(gid):
    data = get_json_body()
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE groups SET
            name = COALESCE(?, name),
            start_date = COALESCE(?, start_date),
            end_date = COALESCE(?, end_date),
            schedule = COALESCE(?, schedule),
            capacity = COALESCE(?, capacity),
            min_students = COALESCE(?, min_students),
            is_cancelled = COALESCE(?, is_cancelled)
        WHERE id = ?
    """, (
        data.get('name'),
        data.get('start_date') or data.get('start'),
        data.get('end_date') or data.get('end'),
        data.get('schedule') or data.get('days'),
        int(data['capacity']) if 'capacity' in data else (int(data['cap']) if 'cap' in data else None),
        int(data['min_students']) if 'min_students' in data else (int(data['min']) if 'min' in data else None),
        (1 if data['is_cancelled'] else 0) if 'is_cancelled' in data else (1 if data.get('cancelled') else 0 if 'cancelled' in data else None),
        gid
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "تعديل مجموعة", "groups", f"تعديل المجموعة {gid}")
    return json_response({"success": True, "message": "تم تحديث المجموعة"})

@app.route('/api/groups/<gid>', method=['DELETE', 'OPTIONS'])
@enable_cors
def delete_group(gid):
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("UPDATE groups SET is_cancelled = 1 WHERE id = ?", (gid,))
    conn.commit()
    conn.close()
    log_audit("editor", "إلغاء مجموعة", "groups", f"إلغاء المجموعة {gid}")
    return json_response({"success": True, "message": "تم إلغاء المجموعة"})

# 5. Offers
@app.route('/api/offers', method=['GET', 'OPTIONS'])
@enable_cors
def get_offers():
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM offers WHERE is_active = 1")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return json_response(rows)

@app.route('/api/offers', method=['POST', 'OPTIONS'])
@enable_cors
def create_offer():
    data = get_json_body()
    oid = data.get('id') or ('o-' + str(int(time.time() * 1000)))
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO offers (id, title, type, value, scope, start_date, end_date, terms, is_stackable, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        oid, data.get('title'), data.get('type', 'percent'),
        float(data.get('value', 10)), data.get('scope', 'all'),
        data.get('start_date') or data.get('start'),
        data.get('end_date') or data.get('end'),
        data.get('terms', ''),
        1 if data.get('is_stackable') or data.get('stackable') else 0,
        1
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "إضافة عرض", "offers", f"عرض جديد: {data.get('title')}")
    return json_response({"success": True, "id": oid, "message": "تم حفظ العرض بنجاح"})

@app.route('/api/offers/<oid>', method=['PUT', 'OPTIONS'])
@enable_cors
def update_offer(oid):
    data = get_json_body()
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE offers SET
            title = COALESCE(?, title),
            type = COALESCE(?, type),
            value = COALESCE(?, value),
            scope = COALESCE(?, scope),
            start_date = COALESCE(?, start_date),
            end_date = ?,
            terms = COALESCE(?, terms),
            is_stackable = COALESCE(?, is_stackable)
        WHERE id = ?
    """, (
        data.get('title'),
        data.get('type'),
        float(data['value']) if 'value' in data else None,
        data.get('scope'),
        data.get('start_date') or data.get('start'),
        data.get('end_date') or data.get('end'),
        data.get('terms'),
        (1 if data['is_stackable'] else 0) if 'is_stackable' in data else (1 if data.get('stackable') else 0 if 'stackable' in data else None),
        oid
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "تعديل عرض", "offers", f"تعديل العرض {oid}")
    return json_response({"success": True, "message": "تم تحديث العرض"})

@app.route('/api/offers/<oid>', method=['DELETE', 'OPTIONS'])
@enable_cors
def delete_offer(oid):
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("UPDATE offers SET is_active = 0 WHERE id = ?", (oid,))
    conn.commit()
    conn.close()
    log_audit("editor", "حذف عرض", "offers", f"حذف العرض {oid}")
    return json_response({"success": True, "message": "تم حذف العرض"})

# 6. Instructors
@app.route('/api/instructors', method=['GET', 'OPTIONS'])
@enable_cors
def get_instructors():
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM instructors")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return json_response(rows)

@app.route('/api/instructors', method=['POST', 'OPTIONS'])
@enable_cors
def create_instructor():
    data = get_json_body()
    iid = data.get('id') or ('inst-' + str(int(time.time() * 1000)))
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO instructors (id, name, title, bio, qualifications, consent_published)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        iid, data.get('name'), data.get('title', ''), data.get('bio', ''),
        data.get('quals') or data.get('qualifications', ''),
        1 if data.get('consent') or data.get('consent_published') else 0
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "إضافة مدرس", "instructors", f"مدرس جديد: {data.get('name')}")
    return json_response({"success": True, "id": iid, "message": "تمت إضافة المدرب بنجاح"})

@app.route('/api/instructors/<iid>', method=['PUT', 'OPTIONS'])
@enable_cors
def update_instructor(iid):
    data = get_json_body()
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE instructors SET
            name = COALESCE(?, name),
            title = COALESCE(?, title),
            bio = COALESCE(?, bio),
            qualifications = COALESCE(?, qualifications),
            consent_published = COALESCE(?, consent_published)
        WHERE id = ?
    """, (
        data.get('name'),
        data.get('title'),
        data.get('bio'),
        data.get('quals') or data.get('qualifications'),
        (1 if data['consent_published'] else 0) if 'consent_published' in data else (1 if data.get('consent') else 0 if 'consent' in data else None),
        iid
    ))
    conn.commit()
    conn.close()
    log_audit("editor", "تعديل مدرس", "instructors", f"تعديل المدرس {iid}")
    return json_response({"success": True, "message": "تم تحديث بيانات المدرس"})

# Export Enrollments CSV
@app.route('/api/export/enrollments.csv', method=['GET', 'OPTIONS'])
@enable_cors
def export_enrollments_csv():
    import csv
    import io
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT e.id, e.name, e.phone, e.is_parent, e.child_info, c.title as course_title,
               g.name as group_name, e.package, e.status, e.internal_notes, e.created_at
        FROM enrollments e
        LEFT JOIN courses c ON e.course_id = c.id
        LEFT JOIN groups g ON e.group_id = g.id
        ORDER BY e.created_at DESC
    """)
    rows = cur.fetchall()
    conn.close()

    output = io.StringIO()
    # Write UTF-8 BOM so Excel opens Arabic correctly
    output.write('\ufeff')
    writer = csv.writer(output)
    writer.writerow([
        "معرف الطلب", "الاسم", "رقم الهاتف", "طبيعة المسجل", "بيانات الطفل",
        "الدورة", "المجموعة", "نوع الباقة", "الحالة", "ملاحظات", "تاريخ التسجيل"
    ])

    status_map = {
        'new': 'جديد',
        'contacted': 'تم التواصل',
        'confirmed': 'مؤكد',
        'paid': 'مدفوع',
        'cancelled': 'ملغى'
    }

    for r in rows:
        created_str = time.strftime('%Y-%m-%d %H:%M', time.localtime(r['created_at'] / 1000)) if r['created_at'] else ''
        writer.writerow([
            r['id'],
            r['name'],
            r['phone'],
            'ولي أمر' if r['is_parent'] else 'طالب',
            r['child_info'] or '',
            r['course_title'] or '',
            r['group_name'] or 'غير محددة',
            r['package'] or 'فردي',
            status_map.get(r['status'], r['status']),
            r['internal_notes'] or '',
            created_str
        ])

    csv_data = output.getvalue().encode('utf-8-sig')
    response.content_type = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = 'attachment; filename="FZA_Enrollments.csv"'
    return csv_data

# 7. Enrollments (Core Conversion Target)
@app.route('/api/enrollments', method=['GET', 'OPTIONS'])
@enable_cors
def get_enrollments():
    status = request.query.get('status')
    conn = database.get_db()
    cur = conn.cursor()
    query = """
        SELECT e.*, c.title as course_title, p.name as program_name, g.name as group_name
        FROM enrollments e
        LEFT JOIN courses c ON e.course_id = c.id
        LEFT JOIN programs p ON c.program_id = p.id
        LEFT JOIN groups g ON e.group_id = g.id
    """
    params = []
    if status and status != 'all':
        query += " WHERE e.status = ?"
        params.append(status)
    query += " ORDER BY e.created_at DESC"
    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return json_response(rows)

@app.route('/api/enrollments', method=['POST', 'OPTIONS'])
@enable_cors
def create_enrollment():
    data = get_json_body()
    name = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    course_id = data.get('course_id') or data.get('course', '')
    
    if len(name) < 3:
        return json_response({"error": "يرجى كتابة الاسم بالكامل (3 أحرف على الأقل)"}, status=400)
    
    is_valid_phone, clean_phone = validate_egyptian_phone(phone)
    if not is_valid_phone:
        return json_response({"error": "يرجى إدخال رقم هاتف مصري صحيح (مثال: 01012345678)"}, status=400)
    
    eid = 'e-' + str(int(time.time() * 1000))
    is_parent = 1 if data.get('is_parent') or data.get('parent') else 0
    child_info = data.get('child_info') or data.get('child', '')
    package = data.get('package') or data.get('pkg', 'فردي')
    group_id = data.get('group_id') or data.get('group', None)
    notes = data.get('notes') or data.get('note', '')

    conn = database.get_db()
    cur = conn.cursor()

    # Get course title
    cur.execute("SELECT title FROM courses WHERE id = ?", (course_id,))
    c_row = cur.fetchone()
    course_title = c_row['title'] if c_row else course_id

    # Get academy contact numbers
    cur.execute("SELECT value FROM settings WHERE key = 'whatsapp'")
    wa_row = cur.fetchone()
    wa_num = wa_row['value'] if wa_row else "201008361847"

    cur.execute("""
        INSERT INTO enrollments (
            id, name, phone, is_parent, child_info, course_id, group_id, package, status, internal_notes, created_at, is_sample
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        eid, name, clean_phone, is_parent, child_info, course_id, group_id, package, 'new', notes, int(time.time() * 1000), 0
    ))
    conn.commit()
    conn.close()

    # Prepare prefilled WhatsApp message
    msg = f"مرحبًا Future Zone Academy،\nأنا: {name}"
    if is_parent and child_info:
        msg += f" (ولي أمر: {child_info})"
    msg += f"\nأرغب في إتمام التسجيل في دورة: «{course_title}» (باقة {package}).\nرقم الهاتف: {clean_phone}"
    if notes:
        msg += f"\nملاحظة: {notes}"
    
    wa_url = f"https://wa.me/{wa_num}?text=" + urllib.parse.quote(msg)

    log_audit("public", "طلب تسجيل جديد", "enrollments", f"{name} - {course_title}")

    return json_response({
        "success": True,
        "id": eid,
        "message": "تم استلام طلب التسجيل بنجاح! سيتم التواصل معك فوراً.",
        "whatsapp_url": wa_url
    })

@app.route('/api/enrollments/<eid>', method=['PUT', 'OPTIONS'])
@enable_cors
def update_enrollment_status(eid):
    data = get_json_body()
    new_status = data.get('status')
    notes = data.get('internal_notes') or data.get('note')
    
    conn = database.get_db()
    cur = conn.cursor()
    if new_status and notes is not None:
        cur.execute("UPDATE enrollments SET status = ?, internal_notes = ? WHERE id = ?", (new_status, notes, eid))
    elif new_status:
        cur.execute("UPDATE enrollments SET status = ? WHERE id = ?", (new_status, eid))
    elif notes is not None:
        cur.execute("UPDATE enrollments SET internal_notes = ? WHERE id = ?", (notes, eid))
    conn.commit()
    conn.close()
    log_audit("support", "تحديث حالة طلب", "enrollments", f"طلب {eid} -> {new_status}")
    return json_response({"success": True, "message": "تم تحديث الطلب بنجاح"})

@app.route('/api/enrollments/<eid>', method=['DELETE', 'OPTIONS'])
@enable_cors
def delete_enrollment(eid):
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM enrollments WHERE id = ?", (eid,))
    conn.commit()
    conn.close()
    log_audit("owner", "حذف طلب", "enrollments", f"حذف الطلب {eid}")
    return json_response({"success": True, "message": "تم حذف الطلب"})

# 8. Overview KPIs
@app.route('/api/overview', method=['GET', 'OPTIONS'])
@enable_cors
def get_overview():
    conn = database.get_db()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) as total FROM enrollments")
    total_enrollments = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) as new_cnt FROM enrollments WHERE status = 'new'")
    new_enrollments = cur.fetchone()['new_cnt']

    cur.execute("SELECT COUNT(*) as confirmed FROM enrollments WHERE status IN ('confirmed', 'paid')")
    confirmed_enrollments = cur.fetchone()['confirmed']

    cur.execute("SELECT COUNT(*) as open_groups FROM groups WHERE is_cancelled = 0")
    open_groups = cur.fetchone()['open_groups']

    cur.execute("""
        SELECT p.id, p.name, p.color, COUNT(e.id) as count
        FROM programs p
        LEFT JOIN courses c ON c.program_id = p.id
        LEFT JOIN enrollments e ON e.course_id = c.id
        GROUP BY p.id
        ORDER BY p.order_num ASC
    """)
    by_program = [dict(r) for r in cur.fetchall()]

    # Capacity average
    cur.execute("""
        SELECT g.capacity,
        (SELECT COUNT(*) FROM enrollments e WHERE e.group_id = g.id AND e.status IN ('confirmed', 'paid')) as enrolled
        FROM groups g
        WHERE g.is_cancelled = 0
    """)
    groups_data = cur.fetchall()
    if groups_data:
        total_cap = sum(g['capacity'] for g in groups_data)
        total_enr = sum(g['enrolled'] for g in groups_data)
        avg_fill = round((total_enr / total_cap * 100)) if total_cap > 0 else 0
    else:
        avg_fill = 0

    conn.close()

    return json_response({
        "total_enrollments": total_enrollments,
        "new_enrollments": new_enrollments,
        "confirmed_enrollments": confirmed_enrollments,
        "open_groups": open_groups,
        "average_fullness": avg_fill,
        "by_program": by_program
    })

# 9. Audit Logs
@app.route('/api/audit', method=['GET', 'OPTIONS'])
@enable_cors
def get_audit():
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT 50")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return json_response(rows)

# 10. Database Reset
@app.route('/api/reset', method=['POST', 'OPTIONS'])
@enable_cors
def reset_db():
    conn = database.get_db()
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS settings")
    cur.execute("DROP TABLE IF EXISTS programs")
    cur.execute("DROP TABLE IF EXISTS instructors")
    cur.execute("DROP TABLE IF EXISTS courses")
    cur.execute("DROP TABLE IF EXISTS groups")
    cur.execute("DROP TABLE IF EXISTS offers")
    cur.execute("DROP TABLE IF EXISTS enrollments")
    cur.execute("DROP TABLE IF EXISTS audit_log")
    conn.commit()
    conn.close()
    database.init_db()
    return json_response({"success": True, "message": "تمت إعادة ضبط قاعدة البيانات بالكامل إلى الحالة الأولية."})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    print(f"============================================================")
    print(f"  Future Zone Academy (FZA) Server Running on http://127.0.0.1:{port}")
    print(f"  - Public Website: http://127.0.0.1:{port}/")
    print(f"  - Admin Dashboard: http://127.0.0.1:{port}/admin")
    print(f"  - API Endpoints: http://127.0.0.1:{port}/api/health")
    print(f"============================================================")
    run(app, host='127.0.0.1', port=port, reloader=False)
