from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import json
import os
from datetime import datetime

app = Flask(__name__, static_folder='static')
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), 'data.db')
DEFAULT_PASSWORD = "30000000"
EXPIRY_DATE = "2027-05-08"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    try:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE,
                department TEXT NOT NULL, group_name TEXT DEFAULT '',
                role TEXT NOT NULL DEFAULT 'staff',
                password TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS receipts (
                id TEXT PRIMARY KEY, employee TEXT NOT NULL,
                department TEXT NOT NULL, group_name TEXT DEFAULT '',
                customer_name TEXT, customer_company TEXT,
                province TEXT, city TEXT, industry TEXT,
                receipt_date TEXT, status TEXT DEFAULT '已收回执',
                meeting_date TEXT, registered_capital REAL,
                turnover REAL, is_decision_maker INTEGER DEFAULT 1,
                data_source TEXT DEFAULT '其他', remark TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS meetings (
                id TEXT PRIMARY KEY, employee TEXT NOT NULL,
                department TEXT NOT NULL, group_name TEXT DEFAULT '',
                customer_name TEXT, customer_company TEXT,
                meeting_date TEXT, province TEXT, city TEXT,
                industry TEXT, result TEXT DEFAULT '待到场',
                material TEXT DEFAULT '未审核',
                registered_capital REAL, turnover REAL,
                is_decision_maker INTEGER DEFAULT 1,
                participation_status TEXT DEFAULT '待到场',
                data_source TEXT DEFAULT '其他',
                negotiator TEXT, linked_receipt_id TEXT,
                remark TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                id TEXT PRIMARY KEY, sign_date TEXT,
                producer TEXT NOT NULL, department TEXT,
                customer_name TEXT, project_type TEXT,
                sign_amount REAL, net_performance REAL,
                receipt REAL, settled INTEGER DEFAULT 0,
                data_source TEXT DEFAULT '其他',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS work_stats (
                id TEXT PRIMARY KEY, date TEXT,
                employee TEXT NOT NULL, department TEXT,
                phone_count INTEGER DEFAULT 0,
                new_wechats TEXT DEFAULT '[]',
                intention_clients TEXT DEFAULT '[]',
                research_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        init_default_users(conn)
    finally:
        conn.close()


def init_default_users(conn):
    cursor = conn.execute("SELECT COUNT(*) as cnt FROM users")
    if cursor.fetchone()['cnt'] == 0:
        users = [
            ("u1", "尹妍彦", "一区八部", "一区八部一组", "director", DEFAULT_PASSWORD),
            ("u2", "刘鸿", "一区二部", "", "manager", DEFAULT_PASSWORD),
            ("u3", "毛金心", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u4", "王钰皓", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u5", "张斌", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u6", "霍帅博", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u7", "杨周", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u8", "欧阳锦涛", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u9", "苏海雯", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u10", "彭梦娇", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u11", "张烨喆", "一区二部", "", "staff", DEFAULT_PASSWORD),
            ("u12", "张志勇", "一区六部", "", "manager", DEFAULT_PASSWORD),
            ("u13", "杨子杨", "一区六部", "", "staff", DEFAULT_PASSWORD),
            ("u14", "刘芳汐", "一区六部", "", "staff", DEFAULT_PASSWORD),
            ("u15", "王久辉", "一区六部", "", "staff", DEFAULT_PASSWORD),
            ("u16", "韩少萌", "一区六部", "", "staff", DEFAULT_PASSWORD),
            ("u17", "沙宁宁", "一区六部", "", "staff", DEFAULT_PASSWORD),
            ("u18", "舒嘉绮", "一区八部", "一区八部一组", "staff", DEFAULT_PASSWORD),
            ("u19", "隋明昱", "一区八部", "一区八部一组", "staff", DEFAULT_PASSWORD),
            ("u20", "李佳奇", "一区八部", "一区八部一组", "staff", DEFAULT_PASSWORD),
            ("u21", "梁琪", "一区八部", "一区八部一组", "staff", DEFAULT_PASSWORD),
            ("u22", "王仕炜", "一区八部", "一区八部一组", "staff", DEFAULT_PASSWORD),
            ("u23", "李昆微", "一区八部", "一区八部一组", "staff", DEFAULT_PASSWORD),
            ("u24", "武嘉鑫", "一区八部", "一区八部二组", "supervisor", DEFAULT_PASSWORD),
            ("u25", "谢松泽", "一区八部", "一区八部二组", "staff", DEFAULT_PASSWORD),
            ("u26", "杨阳", "一区八部", "一区八部二组", "staff", DEFAULT_PASSWORD),
        ]
        conn.executemany(
            "INSERT INTO users (id, name, department, group_name, role, password) VALUES (?, ?, ?, ?, ?, ?)",
            users
        )
        conn.commit()


def row_to_dict(row):
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


init_db()


@app.route('/')
def index():
    return send_from_directory('static', 'index.html')


@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    name = data.get('name', '')
    password = data.get('password', '')

    if datetime.now() > datetime.strptime(EXPIRY_DATE, '%Y-%m-%d'):
        return jsonify({'success': False, 'message': '系统已过期'}), 403

    conn = get_db()
    try:
        cursor = conn.execute("SELECT * FROM users WHERE name = ? AND password = ?", (name, password))
        user = cursor.fetchone()
        if user:
            user_dict = row_to_dict(user)
            user_dict.pop('password', None)
            user_dict['group'] = user_dict.pop('group_name', '')
            return jsonify({'success': True, 'user': user_dict})
        return jsonify({'success': False, 'message': '账号或密码错误'}), 401
    finally:
        conn.close()


@app.route('/api/change-password', methods=['POST'])
def change_password():
    data = request.json
    name = data.get('name', '')
    old_pwd = data.get('oldPassword', '')
    new_pwd = data.get('newPassword', '')

    conn = get_db()
    try:
        cursor = conn.execute("SELECT * FROM users WHERE name = ?", (name,))
        user = cursor.fetchone()
        if not user:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        if user['password'] != old_pwd:
            return jsonify({'success': False, 'message': '原密码错误'}), 400

        conn.execute("UPDATE users SET password = ? WHERE name = ?", (new_pwd, name))
        conn.commit()
        return jsonify({'success': True, 'message': '密码修改成功'})
    finally:
        conn.close()


@app.route('/api/users', methods=['GET', 'POST'])
def handle_users():
    conn = get_db()
    try:
        if request.method == 'GET':
            cursor = conn.execute("SELECT id, name, department, group_name, role FROM users ORDER BY department, name")
            users = []
            for row in cursor.fetchall():
                d = row_to_dict(row)
                d['group'] = d.pop('group_name', '')
                users.append(d)
            return jsonify(users)

        data = request.json
        cursor = conn.execute("SELECT COUNT(*) as cnt FROM users")
        count = cursor.fetchone()['cnt']
        new_id = f"u{count + 1}"

        conn.execute(
            "INSERT INTO users (id, name, department, group_name, role, password) VALUES (?, ?, ?, ?, ?, ?)",
            (new_id, data['name'], data['department'], data.get('group', ''), data.get('role', 'staff'), DEFAULT_PASSWORD)
        )
        conn.commit()

        return jsonify({
            'id': new_id, 'name': data['name'],
            'department': data['department'],
            'group': data.get('group', ''),
            'role': data.get('role', 'staff')
        })
    finally:
        conn.close()


@app.route('/api/users/<user_id>', methods=['DELETE'])
def delete_user(user_id):
    conn = get_db()
    try:
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return jsonify({'success': True})
    finally:
        conn.close()


@app.route('/api/receipts', methods=['GET', 'POST'])
def handle_receipts():
    conn = get_db()
    try:
        if request.method == 'GET':
            cursor = conn.execute("SELECT * FROM receipts ORDER BY created_at DESC")
            rows = []
            for row in cursor.fetchall():
                d = row_to_dict(row)
                d['group'] = d.pop('group_name', '')
                d['isDecisionMaker'] = bool(d.pop('is_decision_maker', 1))
                d['customerName'] = d.pop('customer_name', '')
                d['customerCompany'] = d.pop('customer_company', '')
                d['receiptDate'] = d.pop('receipt_date', '')
                d['meetingDate'] = d.pop('meeting_date', '')
                d['registeredCapital'] = d.pop('registered_capital', None)
                d['dataSource'] = d.pop('data_source', '其他')
                rows.append(d)
            return jsonify(rows)

        data = request.json
        rid = f"r_{int(datetime.now().timestamp() * 1000)}"

        conn.execute('''
            INSERT INTO receipts (id, employee, department, group_name, customer_name, customer_company,
                province, city, industry, receipt_date, status, meeting_date, registered_capital,
                turnover, is_decision_maker, data_source, remark)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            rid, data['employee'], data['department'], data.get('group', ''),
            data['customerName'], data.get('customerCompany', ''),
            data.get('province', ''), data.get('city', ''), data.get('industry', ''),
            data.get('receiptDate', datetime.now().isoformat().split('T')[0]),
            '已收回执', data.get('meetingDate', ''),
            data.get('registeredCapital', None), data.get('turnover', None),
            1 if data.get('isDecisionMaker', True) else 0,
            data.get('dataSource', '其他'), data.get('remark', '')
        ))

        if data.get('meetingDate'):
            mid = f"m_{int(datetime.now().timestamp() * 1000)}"
            conn.execute('''
                INSERT INTO meetings (id, employee, department, group_name, customer_name, customer_company,
                    meeting_date, province, city, industry, result, material, registered_capital,
                    turnover, is_decision_maker, participation_status, data_source, linked_receipt_id, remark)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                mid, data['employee'], data['department'], data.get('group', ''),
                data['customerName'], data.get('customerCompany', ''),
                data['meetingDate'], data.get('province', ''), data.get('city', ''),
                data.get('industry', ''), '待到场', '未审核',
                data.get('registeredCapital', None), data.get('turnover', None),
                1 if data.get('isDecisionMaker', True) else 0,
                '待到场', data.get('dataSource', '其他'), rid, '由回执自动创建'
            ))

        conn.commit()

        cursor = conn.execute("SELECT * FROM receipts WHERE id = ?", (rid,))
        row = cursor.fetchone()
        d = row_to_dict(row)
        d['group'] = d.pop('group_name', '')
        d['isDecisionMaker'] = bool(d.pop('is_decision_maker', 1))
        d['customerName'] = d.pop('customer_name', '')
        d['customerCompany'] = d.pop('customer_company', '')
        d['receiptDate'] = d.pop('receipt_date', '')
        d['meetingDate'] = d.pop('meeting_date', '')
        d['registeredCapital'] = d.pop('registered_capital', None)
        d['dataSource'] = d.pop('data_source', '其他')
        return jsonify(d)
    finally:
        conn.close()


@app.route('/api/receipts/<receipt_id>', methods=['PUT', 'DELETE'])
def handle_receipt(receipt_id):
    conn = get_db()
    try:
        if request.method == 'DELETE':
            conn.execute("DELETE FROM receipts WHERE id = ?", (receipt_id,))
            conn.execute("DELETE FROM meetings WHERE linked_receipt_id = ?", (receipt_id,))
            conn.commit()
            return jsonify({'success': True})

        data = request.json
        fields = []
        values = []
        field_map = {
            'customerName': 'customer_name', 'customerCompany': 'customer_company',
            'registeredCapital': 'registered_capital',
            'isDecisionMaker': 'is_decision_maker',
            'dataSource': 'data_source', 'meetingDate': 'meeting_date',
            'receiptDate': 'receipt_date', 'remark': 'remark',
            'province': 'province', 'city': 'city', 'turnover': 'turnover',
        }

        for frontend_key, db_key in field_map.items():
            if frontend_key in data:
                val = data[frontend_key]
                if frontend_key == 'isDecisionMaker':
                    val = 1 if val else 0
                fields.append(f"{db_key} = ?")
                values.append(val)

        if fields:
            values.append(receipt_id)
            conn.execute(f"UPDATE receipts SET {', '.join(fields)} WHERE id = ?", values)
            conn.commit()

        cursor = conn.execute("SELECT * FROM receipts WHERE id = ?", (receipt_id,))
        row = cursor.fetchone()
        if row:
            d = row_to_dict(row)
            d['group'] = d.pop('group_name', '')
            d['isDecisionMaker'] = bool(d.pop('is_decision_maker', 1))
            d['customerName'] = d.pop('customer_name', '')
            d['customerCompany'] = d.pop('customer_company', '')
            d['receiptDate'] = d.pop('receipt_date', '')
            d['meetingDate'] = d.pop('meeting_date', '')
            d['registeredCapital'] = d.pop('registered_capital', None)
            d['dataSource'] = d.pop('data_source', '其他')
            return jsonify(d)
        return jsonify({'error': 'Not found'}), 404
    finally:
        conn.close()


@app.route('/api/meetings', methods=['GET', 'POST'])
def handle_meetings():
    conn = get_db()
    try:
        if request.method == 'GET':
            cursor = conn.execute("SELECT * FROM meetings ORDER BY created_at DESC")
            rows = []
            for row in cursor.fetchall():
                d = row_to_dict(row)
                d['group'] = d.pop('group_name', '')
                d['isDecisionMaker'] = bool(d.pop('is_decision_maker', 1))
                d['customerName'] = d.pop('customer_name', '')
                d['customerCompany'] = d.pop('customer_company', '')
                d['meetingDate'] = d.pop('meeting_date', '')
                d['registeredCapital'] = d.pop('registered_capital', None)
                d['dataSource'] = d.pop('data_source', '其他')
                d['linkedReceiptId'] = d.pop('linked_receipt_id', None)
                d['participationStatus'] = d.pop('participation_status', '待到场')
                rows.append(d)
            return jsonify(rows)

        data = request.json
        mid = f"m_{int(datetime.now().timestamp() * 1000)}"
        conn.execute('''
            INSERT INTO meetings (id, employee, department, group_name, customer_name, customer_company,
                meeting_date, province, city, industry, result, material, registered_capital,
                turnover, is_decision_maker, participation_status, data_source, negotiator, remark)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            mid, data['employee'], data['department'], data.get('group', ''),
            data['customerName'], data.get('customerCompany', ''),
            data.get('meetingDate', ''), data.get('province', ''), data.get('city', ''),
            data.get('industry', ''), data.get('result', '待到场'), data.get('material', '未审核'),
            data.get('registeredCapital', None), data.get('turnover', None),
            1 if data.get('isDecisionMaker', True) else 0,
            data.get('participationStatus', '待到场'), data.get('dataSource', '其他'),
            data.get('negotiator', ''), data.get('remark', '')
        ))
        conn.commit()

        cursor = conn.execute("SELECT * FROM meetings WHERE id = ?", (mid,))
        row = cursor.fetchone()
        d = row_to_dict(row)
        d['group'] = d.pop('group_name', '')
        d['isDecisionMaker'] = bool(d.pop('is_decision_maker', 1))
        d['customerName'] = d.pop('customer_name', '')
        d['customerCompany'] = d.pop('customer_company', '')
        d['meetingDate'] = d.pop('meeting_date', '')
        d['registeredCapital'] = d.pop('registered_capital', None)
        d['dataSource'] = d.pop('data_source', '其他')
        d['linkedReceiptId'] = d.pop('linked_receipt_id', None)
        d['participationStatus'] = d.pop('participation_status', '待到场')
        return jsonify(d)
    finally:
        conn.close()


@app.route('/api/meetings/<meeting_id>', methods=['PUT', 'DELETE'])
def handle_meeting(meeting_id):
    conn = get_db()
    try:
        if request.method == 'DELETE':
            conn.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))
            conn.commit()
            return jsonify({'success': True})

        data = request.json
        fields = []
        values = []
        field_map = {
            'result': 'result', 'participationStatus': 'participation_status',
            'negotiator': 'negotiator', 'dataSource': 'data_source',
            'material': 'material', 'meetingDate': 'meeting_date',
            'remark': 'remark',
        }

        for frontend_key, db_key in field_map.items():
            if frontend_key in data:
                fields.append(f"{db_key} = ?")
                values.append(data[frontend_key])

        if fields:
            values.append(meeting_id)
            conn.execute(f"UPDATE meetings SET {', '.join(fields)} WHERE id = ?", values)
            conn.commit()

        cursor = conn.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,))
        row = cursor.fetchone()
        if row:
            d = row_to_dict(row)
            d['group'] = d.pop('group_name', '')
            d['isDecisionMaker'] = bool(d.pop('is_decision_maker', 1))
            d['customerName'] = d.pop('customer_name', '')
            d['customerCompany'] = d.pop('customer_company', '')
            d['meetingDate'] = d.pop('meeting_date', '')
            d['registeredCapital'] = d.pop('registered_capital', None)
            d['dataSource'] = d.pop('data_source', '其他')
            d['linkedReceiptId'] = d.pop('linked_receipt_id', None)
            d['participationStatus'] = d.pop('participation_status', '待到场')
            return jsonify(d)
        return jsonify({'error': 'Not found'}), 404
    finally:
        conn.close()


@app.route('/api/payments', methods=['GET', 'POST'])
def handle_payments():
    conn = get_db()
    try:
        if request.method == 'GET':
            cursor = conn.execute("SELECT * FROM payments ORDER BY created_at DESC")
            rows = []
            for row in cursor.fetchall():
                d = row_to_dict(row)
                d['signDate'] = d.pop('sign_date', '')
                d['customerName'] = d.pop('customer_name', '')
                d['projectType'] = d.pop('project_type', '')
                d['signAmount'] = d.pop('sign_amount', None)
                d['netPerformance'] = d.pop('net_performance', None)
                d['dataSource'] = d.pop('data_source', '其他')
                d['settled'] = bool(d.pop('settled', 0))
                rows.append(d)
            return jsonify(rows)

        data = request.json
        pid = f"p_{int(datetime.now().timestamp() * 1000)}"
        conn.execute('''
            INSERT INTO payments (id, sign_date, producer, department, customer_name, project_type,
                sign_amount, net_performance, receipt, settled, data_source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            pid, data.get('signDate', ''), data['producer'], data.get('department', ''),
            data.get('customerName', ''), data.get('projectType', ''),
            data.get('signAmount', None), data.get('netPerformance', None),
            data.get('receipt', None), 1 if data.get('settled') else 0,
            data.get('dataSource', '其他')
        ))
        conn.commit()

        cursor = conn.execute("SELECT * FROM payments WHERE id = ?", (pid,))
        row = cursor.fetchone()
        d = row_to_dict(row)
        d['signDate'] = d.pop('sign_date', '')
        d['customerName'] = d.pop('customer_name', '')
        d['projectType'] = d.pop('project_type', '')
        d['signAmount'] = d.pop('sign_amount', None)
        d['netPerformance'] = d.pop('net_performance', None)
        d['dataSource'] = d.pop('data_source', '其他')
        d['settled'] = bool(d.pop('settled', 0))
        return jsonify(d)
    finally:
        conn.close()


@app.route('/api/payments/<payment_id>', methods=['PUT', 'DELETE'])
def handle_payment(payment_id):
    conn = get_db()
    try:
        if request.method == 'DELETE':
            conn.execute("DELETE FROM payments WHERE id = ?", (payment_id,))
            conn.commit()
            return jsonify({'success': True})

        data = request.json
        fields = []
        values = []
        field_map = {
            'signDate': 'sign_date', 'producer': 'producer',
            'department': 'department', 'customerName': 'customer_name',
            'projectType': 'project_type', 'signAmount': 'sign_amount',
            'netPerformance': 'net_performance', 'receipt': 'receipt',
            'settled': 'settled', 'dataSource': 'data_source',
        }

        for frontend_key, db_key in field_map.items():
            if frontend_key in data:
                val = data[frontend_key]
                if frontend_key == 'settled':
                    val = 1 if val else 0
                fields.append(f"{db_key} = ?")
                values.append(val)

        if fields:
            values.append(payment_id)
            conn.execute(f"UPDATE payments SET {', '.join(fields)} WHERE id = ?", values)
            conn.commit()

        cursor = conn.execute("SELECT * FROM payments WHERE id = ?", (payment_id,))
        row = cursor.fetchone()
        if row:
            d = row_to_dict(row)
            d['signDate'] = d.pop('sign_date', '')
            d['customerName'] = d.pop('customer_name', '')
            d['projectType'] = d.pop('project_type', '')
            d['signAmount'] = d.pop('sign_amount', None)
            d['netPerformance'] = d.pop('net_performance', None)
            d['dataSource'] = d.pop('data_source', '其他')
            d['settled'] = bool(d.pop('settled', 0))
            return jsonify(d)
        return jsonify({'error': 'Not found'}), 404
    finally:
        conn.close()


@app.route('/api/work-stats', methods=['GET', 'POST'])
def handle_work_stats():
    conn = get_db()
    try:
        if request.method == 'GET':
            cursor = conn.execute("SELECT * FROM work_stats ORDER BY date DESC LIMIT 200")
            rows = []
            for row in cursor.fetchall():
                d = row_to_dict(row)
                d['newWechats'] = json.loads(d.pop('new_wechats', '[]') or '[]')
                d['intentionClients'] = json.loads(d.pop('intention_clients', '[]') or '[]')
                d['phoneCount'] = d.pop('phone_count', 0)
                d['researchCount'] = d.pop('research_count', 0)
                rows.append(d)
            return jsonify(rows)

        data = request.json
        wsid = f"ws_{int(datetime.now().timestamp() * 1000)}"
        conn.execute('''
            INSERT INTO work_stats (id, date, employee, department, phone_count, new_wechats, intention_clients, research_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            wsid, data.get('date', datetime.now().isoformat().split('T')[0]),
            data['employee'], data.get('department', ''),
            data.get('phoneCount', 0),
            json.dumps(data.get('newWechats', [])),
            json.dumps(data.get('intentionClients', [])),
            data.get('researchCount', 0)
        ))
        conn.commit()
        return jsonify({'id': wsid, **data})
    finally:
        conn.close()


@app.route('/api/work-stats/<stat_id>', methods=['DELETE'])
def delete_work_stat(stat_id):
    conn = get_db()
    try:
        conn.execute("DELETE FROM work_stats WHERE id = ?", (stat_id,))
        conn.commit()
        return jsonify({'success': True})
    finally:
        conn.close()


@app.route('/api/import', methods=['POST'])
def import_data():
    data = request.json
    conn = get_db()
    try:
        if 'receipts' in data and data['receipts']:
            for r in data['receipts']:
                rid = r.get('id', f"r_{int(datetime.now().timestamp() * 1000)}")
                conn.execute('''
                    INSERT OR REPLACE INTO receipts
                    (id, employee, department, group_name, customer_name, customer_company,
                     province, city, industry, receipt_date, status, meeting_date,
                     registered_capital, turnover, is_decision_maker, data_source, remark, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    rid, r.get('employee', ''), r.get('department', ''), r.get('group', ''),
                    r.get('customerName', ''), r.get('customerCompany', ''),
                    r.get('province', ''), r.get('city', ''), r.get('industry', ''),
                    r.get('receiptDate', ''), r.get('status', '已收回执'), r.get('meetingDate', ''),
                    r.get('registeredCapital'), r.get('turnover'),
                    1 if r.get('isDecisionMaker', True) else 0,
                    r.get('dataSource', '其他'), r.get('remark', ''),
                    r.get('createdAt', datetime.now().isoformat())
                ))

        if 'meetings' in data and data['meetings']:
            for m in data['meetings']:
                mid = m.get('id', f"m_{int(datetime.now().timestamp() * 1000)}")
                conn.execute('''
                    INSERT OR REPLACE INTO meetings
                    (id, employee, department, group_name, customer_name, customer_company,
                     meeting_date, province, city, industry, result, material,
                     registered_capital, turnover, is_decision_maker, participation_status,
                     data_source, negotiator, linked_receipt_id, remark, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    mid, m.get('employee', ''), m.get('department', ''), m.get('group', ''),
                    m.get('customerName', ''), m.get('customerCompany', ''),
                    m.get('meetingDate', ''), m.get('province', ''), m.get('city', ''),
                    m.get('industry', ''), m.get('result', '待到场'), m.get('material', '未审核'),
                    m.get('registeredCapital'), m.get('turnover'),
                    1 if m.get('isDecisionMaker', True) else 0,
                    m.get('participationStatus', '待到场'), m.get('dataSource', '其他'),
                    m.get('negotiator', ''), m.get('linkedReceiptId', ''), m.get('remark', ''),
                    m.get('createdAt', datetime.now().isoformat())
                ))

        if 'payments' in data and data['payments']:
            for p in data['payments']:
                pid = p.get('id', f"p_{int(datetime.now().timestamp() * 1000)}")
                conn.execute('''
                    INSERT OR REPLACE INTO payments
                    (id, sign_date, producer, department, customer_name, project_type,
                     sign_amount, net_performance, receipt, settled, data_source, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    pid, p.get('signDate', ''), p.get('producer', ''), p.get('department', ''),
                    p.get('customerName', ''), p.get('projectType', ''),
                    p.get('signAmount'), p.get('netPerformance'), p.get('receipt'),
                    1 if p.get('settled') else 0, p.get('dataSource', '其他'),
                    p.get('createdAt', datetime.now().isoformat())
                ))

        conn.commit()
        return jsonify({'success': True, 'message': '数据导入成功'})
    finally:
        conn.close()


@app.route('/api/health')
def health():
    conn = get_db()
    try:
        stats = {}
        for table in ['users', 'receipts', 'meetings', 'payments', 'work_stats']:
            cursor = conn.execute(f"SELECT COUNT(*) as cnt FROM {table}")
            stats[table] = cursor.fetchone()['cnt']
        return jsonify({'status': 'ok', **stats})
    finally:
        conn.close()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
