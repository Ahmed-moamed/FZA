"""
End-to-end Verification Script for Future Zone Academy (FZA)
Tests Bottle web server and REST API endpoints in-process via webtest / TestApp or urllib
"""
import sys
import os
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, 'backend'))

import server
import database

def run_tests():
    print("Testing Future Zone Academy Backend...")
    app = server.app

    # We can use Bottle's built-in testing or request dispatching
    from io import BytesIO

    def make_request(path, method='GET', body=None, headers=None):
        env = {
            'REQUEST_METHOD': method,
            'PATH_INFO': path,
            'wsgi.input': BytesIO(json.dumps(body).encode('utf-8') if body else b''),
            'CONTENT_LENGTH': str(len(json.dumps(body).encode('utf-8'))) if body else '0',
            'CONTENT_TYPE': 'application/json' if body else '',
            'SERVER_NAME': 'localhost',
            'SERVER_PORT': '8000',
            'wsgi.version': (1, 0),
            'wsgi.url_scheme': 'http',
            'wsgi.errors': sys.stderr,
            'wsgi.multithread': False,
            'wsgi.multiprocess': False,
            'wsgi.run_once': False
        }
        status_headers = {}
        def start_response(status, response_headers, exc_info=None):
            status_headers['status'] = status
            status_headers['headers'] = dict(response_headers)
        
        result = app(env, start_response)
        data = b''.join(result)
        return status_headers['status'], status_headers['headers'], data

    # 1. Health
    status, headers, body = make_request('/api/health')
    assert '200' in status, f"Health check failed: {status}"
    health_json = json.loads(body.decode('utf-8'))
    print("✓ Health Check Passed:", health_json)

    # 2. Settings
    status, headers, body = make_request('/api/settings')
    assert '200' in status, f"Settings failed: {status}"
    settings = json.loads(body.decode('utf-8'))
    assert settings.get('phone_primary') == '01008361847', f"Primary phone mismatch: {settings}"
    assert settings.get('phone_secondary') == '01035652793', f"Secondary phone mismatch: {settings}"
    print("✓ Settings Check Passed. Primary Phone:", settings.get('phone_primary'))

    # 3. Programs
    status, headers, body = make_request('/api/programs')
    assert '200' in status, f"Programs failed: {status}"
    programs = json.loads(body.decode('utf-8'))
    assert len(programs) == 5, f"Expected 5 programs, got {len(programs)}"
    p_ids = [p['id'] for p in programs]
    assert 'nur' in p_ids and 'box' in p_ids and 'prog' in p_ids, f"Missing core programs: {p_ids}"
    print("✓ All 5 Programs Verified (Coding, Martial Arts, English, Quran, Nursery):", p_ids)

    # 4. Courses
    status, headers, body = make_request('/api/courses')
    assert '200' in status, f"Courses failed: {status}"
    courses = json.loads(body.decode('utf-8'))
    assert len(courses) >= 6, f"Expected at least 6 courses, got {len(courses)}"
    print(f"✓ Courses API Passed ({len(courses)} courses active)")

    # 5. Enrollments POST
    test_lead = {
        "name": "محمود عبد الرحمن",
        "phone": "01019876543",
        "course_id": "prog-kids",
        "is_parent": 1,
        "child_info": "عمر 9 سنوات",
        "package": "فردي",
        "notes": "مهتم بمجموعة السبت والثلاثاء"
    }
    status, headers, body = make_request('/api/enrollments', method='POST', body=test_lead)
    assert '200' in status, f"Enrollment POST failed: {status}, body={body}"
    res = json.loads(body.decode('utf-8'))
    assert res.get('success') is True, f"Response error: {res}"
    assert 'whatsapp_url' in res, "Missing WhatsApp URL in response"
    print("✓ Enrollment Lead Capture Test Passed. Generated WhatsApp URL:", res['whatsapp_url'][:80] + "...")

    # 6. Overview
    status, headers, body = make_request('/api/overview')
    assert '200' in status, f"Overview failed: {status}"
    ov = json.loads(body.decode('utf-8'))
    print("✓ Overview KPIs Passed. Total Leads:", ov.get('total_enrollments'), "Open Groups:", ov.get('open_groups'))

    # 7. CSV Export
    status, headers, body = make_request('/api/export/enrollments.csv')
    assert '200' in status, f"CSV Export failed: {status}"
    assert body.startswith(b'\xef\xbb\xbf'), "Missing UTF-8 BOM in CSV"
    print(f"✓ CSV Export Passed (UTF-8 BOM present, size: {len(body)} bytes)")

    # 8. Index.html serving
    status, headers, body = make_request('/')
    assert '200' in status, f"Index.html serving failed: {status}"
    assert b"Future Zone Academy" in body, "Index.html content mismatch"
    print(f"✓ Root / serves index.html properly ({len(body)} bytes)")

    # 9. Admin Dashboard serving
    status, headers, body = make_request('/admin')
    assert '200' in status, f"Admin serving failed: {status}"
    assert "لوحة تحكم FZA".encode('utf-8') in body, "Admin dashboard content mismatch"
    print(f"✓ /admin serves لوحة تحكم FZA.html properly ({len(body)} bytes)")

    print("\n=======================================================")
    print("  ALL 9 END-TO-END VERIFICATION CHECKS PASSED (100%)")
    print("=======================================================")

if __name__ == '__main__':
    run_tests()
