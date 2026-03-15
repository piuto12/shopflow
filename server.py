"""
ShopFlow — Complete Backend Server
====================================
One Python file handles EVERYTHING:
  - Serves all HTML pages
  - REST API for all data (products, customers, sales)
  - Saves data to data.json (shared by all devices)
  - HTTPS for camera access on mobile

HOW TO RUN:
  Windows  : Double-click START.bat
  Mac/Linux: bash START.sh
  Any OS   : python server.py

OPEN IN BROWSER:
  Admin     : https://localhost:8443/admin.html    (your computer)
  Customer  : https://YOUR_IP:8443/customer.html   (phone)
"""

import json, os, ssl, socket, threading, webbrowser, sys, tempfile, time, secrets
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime

# ── Admin session tokens (in-memory) ─────────────────────────
_admin_tokens = set()

# ── Config ────────────────────────────────────────────────────
PORT      = int(os.getenv('PORT', '8443'))
HTTP_PORT = int(os.getenv('SHOPFLOW_HTTP_PORT', '8000'))
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json')
SERVE_DIR = os.path.dirname(os.path.abspath(__file__))
IS_CLOUD  = any(os.getenv(var) for var in ('RENDER', 'RAILWAY_ENVIRONMENT', 'FLY_APP_NAME'))
USE_SSL   = os.getenv('SHOPFLOW_USE_SSL', '1').lower() in ('1', 'true', 'yes') and not IS_CLOUD
OPEN_BROWSER = os.getenv('SHOPFLOW_OPEN_BROWSER', '1').lower() in ('1', 'true', 'yes') and not IS_CLOUD

# ── Default data ──────────────────────────────────────────────
DEFAULT_DATA = {
  "products": [
    {"id":"P001","name":"Basmati Rice 1kg",   "price":120,"stock":45,"category":"Grocery",       "emoji":"🌾","sold":0},
    {"id":"P002","name":"Tata Tea 250g",       "price":95, "stock":30,"category":"Beverages",     "emoji":"🍵","sold":0},
    {"id":"P003","name":"Amul Butter 500g",    "price":280,"stock":12,"category":"Dairy",         "emoji":"🧈","sold":0},
    {"id":"P004","name":"Lay's Chips",         "price":30, "stock":60,"category":"Snacks",        "emoji":"🍟","sold":0},
    {"id":"P005","name":"Colgate Paste",       "price":85, "stock":25,"category":"Personal Care", "emoji":"🦷","sold":0},
    {"id":"P006","name":"Maggi Noodles",       "price":14, "stock":80,"category":"Snacks",        "emoji":"🍜","sold":0},
    {"id":"P007","name":"Sunflower Oil 1L",    "price":160,"stock":3, "category":"Grocery",       "emoji":"🫙","sold":0},
    {"id":"P008","name":"Horlicks 500g",       "price":320,"stock":8, "category":"Beverages",     "emoji":"🥛","sold":0},
    {"id":"P009","name":"Aashirvaad Atta 5kg", "price":250,"stock":20,"category":"Grocery",       "emoji":"🌽","sold":0},
    {"id":"P010","name":"Kissan Jam 500g",     "price":110,"stock":18,"category":"Snacks",        "emoji":"🍓","sold":0}
  ],
  "customers": [],
  "sales":     [],
  "bill":      1001,
  "settings":  {"upi_id": "", "shop_name": "ShopFlow", "admin_user": "admin", "admin_pass": "admin123"}
}

# ── Data helpers ──────────────────────────────────────────────
_lock = threading.Lock()

def load():
    with _lock:
        if not os.path.exists(DATA_FILE):
            save(DEFAULT_DATA)
            return json.loads(json.dumps(DEFAULT_DATA))
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

def save(data):
    with _lock:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

def data_hash():
    """Quick hash to detect changes for polling."""
    d = load()
    return f"{len(d['sales'])}|{len(d['customers'])}|{sum(p['stock'] for p in d['products'])}"

def get_request_base_url(headers=None):
    proto = 'https' if USE_SSL else 'http'
    host = ''
    if headers:
        proto = headers.get('X-Forwarded-Proto') or proto
        host = headers.get('X-Forwarded-Host') or headers.get('Host') or ''

    if host:
        host_only = host.split(':')[0].strip().lower()
        if host_only not in ('localhost', '127.0.0.1', '::1'):
            return f'{proto}://{host}'

    return f"{proto}://{get_ip()}:{PORT}"

def get_mobile_base_url(headers=None):
    if IS_CLOUD or not USE_SSL:
        return get_request_base_url(headers)
    return f'http://{get_ip()}:{HTTP_PORT}'

# ── HTTP Handler ──────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        status = str(args[1]) if len(args) > 1 else ''
        col = '\033[32m' if status.startswith('2') else '\033[33m' if status.startswith('3') else '\033[31m'
        print(f"  {col}[{self.address_string()}]\033[0m {args[0]}")

    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type',  'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, location):
        self.send_response(302)
        self.send_header('Location', location)
        self._cors()
        self.end_headers()

    def send_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        types = {'.html':'text/html','.css':'text/css','.js':'application/javascript',
                 '.json':'application/json','.png':'image/png','.ico':'image/x-icon'}
        ct = types.get(ext, 'application/octet-stream')
        try:
            with open(path, 'rb') as f:
                data = f.read()
            self.send_response(200)
            self.send_header('Content-Type',   ct)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control',  'no-cache')
            self._cors()
            self.end_headers()
            self.wfile.write(data)
        except FileNotFoundError:
            self.send_json(404, {'error': 'File not found: ' + path})

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin',  '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Permissions-Policy', 'camera=*')

    def read_body(self):
        length = int(self.headers.get('Content-Length', 0))
        return json.loads(self.rfile.read(length)) if length else {}

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_GET(self):
        p = urlparse(self.path)
        path = p.path.rstrip('/')

        # ── API Routes ──────────────────────────────────────
        if path == '/api/products':
            self.send_json(200, load()['products'])

        elif path == '/api/customers':
            self.send_json(200, load()['customers'])

        elif path == '/api/sales':
            self.send_json(200, load()['sales'])

        elif path == '/api/stats':
            d   = load()
            rev = sum(s['total'] for s in d['sales'])
            low = [p for p in d['products'] if p['stock'] <= 5]
            self.send_json(200, {
                'revenue':       rev,
                'orders':        len(d['sales']),
                'customers':     len(d['customers']),
                'low_stock':     len(low),
                'low_stock_items': low,
                'products':      len(d['products'])
            })

        elif path == '/api/hash':
            # Fast polling endpoint — returns data fingerprint
            self.send_json(200, {'hash': data_hash(), 'ts': time.time()})

        elif path == '/api/recent':
            d = load()
            self.send_json(200, {
                'sales':     d['sales'][-10:][::-1],
                'customers': d['customers'][-5:][::-1]
            })

        elif path == '/api/server-info':
            base_url = get_request_base_url(self.headers)
            mobile_base_url = get_mobile_base_url(self.headers)
            self.send_json(200, {
                'base_url': base_url,
                'mobile_base_url': mobile_base_url,
                'admin_url': f'{base_url}/admin.html',
                'customer_url': f'{mobile_base_url}/customer.html',
                'register_url': f'{mobile_base_url}/register'
            })

        elif path == '/register':
            self.redirect('/customer.html?tab=register')

        elif path == '/api/settings':
            d = load()
            s = dict(d.get('settings', {'upi_id': '', 'shop_name': 'ShopFlow'}))
            s.pop('admin_pass', None)   # never expose password to frontend
            self.send_json(200, s)

        # ── Static files ────────────────────────────────────
        else:
            filename = 'customer.html' if path in ('', '/') else path.lstrip('/')
            filepath = os.path.join(SERVE_DIR, filename)
            if os.path.exists(filepath) and os.path.isfile(filepath):
                self.send_file(filepath)
            else:
                # Try adding .html
                if not filename.endswith('.html'):
                    alt = os.path.join(SERVE_DIR, filename + '.html')
                    if os.path.exists(alt):
                        self.send_file(alt); return
                self.send_json(404, {'error': 'Not found'})

    def do_POST(self):
        p    = urlparse(self.path)
        path = p.path.rstrip('/')
        body = self.read_body()

        # ── LOGIN — only existing customers ────────────────────
        if path == '/api/customers/login':
            phone = (body.get('phone') or '').strip()
            name  = (body.get('name')  or '').strip().lower()
            if not phone or not name:
                self.send_json(400, {'error': 'Phone and name required'}); return
            d = load()
            existing = next((c for c in d['customers'] if c['phone'] == phone), None)
            if not existing:
                self.send_json(404, {'error': 'No account found with this phone number. Please register first.'}); return
            # Verify name matches (case-insensitive, partial match allowed)
            if name not in existing['name'].lower():
                self.send_json(401, {'error': 'Name does not match our records for this phone number.'}); return
            existing['visits'] = existing.get('visits', 0) + 1
            save(d)
            self.send_json(200, {'customer': existing})

        # ── REGISTER — create new customer only ─────────────────
        elif path == '/api/customers/register':
            name  = (body.get('name')  or '').strip()
            phone = (body.get('phone') or '').strip()
            email = (body.get('email') or '').strip()
            if not name or not phone:
                self.send_json(400, {'error': 'Name and phone required'}); return
            d = load()
            existing = next((c for c in d['customers'] if c['phone'] == phone), None)
            if existing:
                self.send_json(409, {'error': 'An account with this phone number already exists. Please sign in instead.'}); return
            cid = 'C' + str(len(d['customers']) + 1).zfill(3)
            c   = {'id': cid, 'name': name, 'phone': phone, 'email': email,
                   'visits': 1, 'totalSpent': 0,
                   'joinDate': datetime.now().strftime('%d/%m/%Y')}
            d['customers'].append(c)
            save(d)
            self.send_json(201, {'customer': c})

        # ── Create sale / bill ───────────────────────────────
        elif path == '/api/sales':
            cart     = body.get('cart', [])
            phone    = body.get('phone', '')
            method   = body.get('method', 'Cash')
            customer = body.get('customer', 'Guest')
            if not cart:
                self.send_json(400, {'error': 'Cart is empty'}); return
            d = load()
            # Check stock
            for item in cart:
                prod = next((p for p in d['products'] if p['id'] == item['id']), None)
                if not prod:
                    self.send_json(400, {'error': f"Product {item['id']} not found"}); return
                if prod['stock'] < item['qty']:
                    self.send_json(400, {'error': f"Not enough stock for {prod['name']}"}); return
            # Calculate totals
            subtotal = sum(i['price'] * i['qty'] for i in cart)
            gst      = round(subtotal * 0.18)
            total    = subtotal + gst
            bill_id  = f"BILL-{d['bill']}"
            d['bill'] += 1
            # Deduct stock
            for item in cart:
                for p in d['products']:
                    if p['id'] == item['id']:
                        p['stock'] -= item['qty']
                        p['sold']   = p.get('sold', 0) + item['qty']
            # Update customer spend
            cust = next((c for c in d['customers'] if c['phone'] == phone), None)
            if cust:
                cust['totalSpent'] = cust.get('totalSpent', 0) + total
            # Save bill
            bill = {
                'id':       bill_id,
                'customer': customer,
                'phone':    phone,
                'items':    cart,
                'subtotal': subtotal,
                'gst':      gst,
                'total':    total,
                'method':   method,
                'time':     datetime.now().strftime('%d/%m/%Y %H:%M')
            }
            d['sales'].append(bill)
            save(d)
            self.send_json(201, bill)

        elif path == '/api/settings':
            d = load()
            if 'settings' not in d:
                d['settings'] = {}
            for key in ['upi_id', 'shop_name', 'admin_user']:
                if key in body and str(body[key]).strip():
                    d['settings'][key] = str(body[key]).strip()
            if 'admin_pass' in body and str(body['admin_pass']).strip():
                d['settings']['admin_pass'] = str(body['admin_pass']).strip()
            save(d)
            resp = dict(d['settings']); resp.pop('admin_pass', None)
            self.send_json(200, resp)

        elif path == '/api/admin/login':
            user = (body.get('user') or '').strip()
            pw   = (body.get('pass') or '').strip()
            if not user or not pw:
                self.send_json(400, {'error': 'Username and password required'}); return
            d = load()
            s = d.get('settings', {})
            ok_user = s.get('admin_user', 'admin')
            ok_pass = s.get('admin_pass', 'admin123')
            if user == ok_user and pw == ok_pass:
                token = secrets.token_hex(32)
                _admin_tokens.add(token)
                self.send_json(200, {'token': token, 'user': ok_user})
            else:
                self.send_json(401, {'error': 'Invalid username or password'})

        else:
            self.send_json(404, {'error': 'Route not found'})

    def do_PUT(self):
        p    = urlparse(self.path)
        path = p.path.rstrip('/')
        body = self.read_body()

        # ── Update customer profile ──────────────────────────
        if path.startswith('/api/customers/'):
            cid = path.split('/')[-1]
            d   = load()
            cust = next((c for c in d['customers'] if c['id'] == cid), None)
            if not cust:
                self.send_json(404, {'error': 'Customer not found'}); return
            for key in ['name', 'phone', 'email']:
                if key in body and body[key]:
                    cust[key] = body[key].strip()
            save(d)
            self.send_json(200, cust)

        # ── Update product ───────────────────────────────────
        elif path.startswith('/api/products/'):
            pid = path.split('/')[-1]
            d   = load()
            prod = next((p for p in d['products'] if p['id'] == pid), None)
            if not prod:
                self.send_json(404, {'error': 'Product not found'}); return
            for key in ['name', 'price', 'stock', 'category', 'emoji']:
                if key in body:
                    prod[key] = body[key]
            save(d)
            self.send_json(200, prod)

        # ── Restock ─────────────────────────────────────────
        elif path.startswith('/api/restock/'):
            pid = path.split('/')[-1]
            qty = int(body.get('qty', 0))
            d   = load()
            prod = next((p for p in d['products'] if p['id'] == pid), None)
            if not prod:
                self.send_json(404, {'error': 'Product not found'}); return
            prod['stock'] += qty
            save(d)
            self.send_json(200, prod)

        else:
            self.send_json(404, {'error': 'Route not found'})

    def do_DELETE(self):
        p    = urlparse(self.path)
        path = p.path.rstrip('/')

        if path.startswith('/api/products/'):
            pid = path.split('/')[-1]
            d   = load()
            d['products'] = [p for p in d['products'] if p['id'] != pid]
            save(d)
            self.send_json(200, {'ok': True})
        else:
            self.send_json(404, {'error': 'Route not found'})


# ── SSL Certificate ───────────────────────────────────────────
def make_ssl_cert(ip):
    cert = os.path.join(tempfile.gettempdir(), 'shopflow.crt')
    key  = os.path.join(tempfile.gettempdir(), 'shopflow.key')
    # Reuse if fresh
    if os.path.exists(cert) and os.path.exists(key):
        if time.time() - os.path.getmtime(cert) < 86400 * 30:
            return cert, key
    try:
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.backends import default_backend
        import datetime, ipaddress
        k = rsa.generate_private_key(65537, 2048, default_backend())
        n = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'ShopFlow')])
        now = datetime.datetime.utcnow()
        sans = [x509.DNSName('localhost'), x509.IPAddress(ipaddress.IPv4Address('127.0.0.1'))]
        try: sans.append(x509.IPAddress(ipaddress.IPv4Address(ip)))
        except: pass
        c = (x509.CertificateBuilder().subject_name(n).issuer_name(n)
             .public_key(k.public_key()).serial_number(x509.random_serial_number())
             .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=365))
             .add_extension(x509.SubjectAlternativeName(sans), critical=False)
             .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
             .sign(k, hashes.SHA256(), default_backend()))
        with open(cert, 'wb') as f: f.write(c.public_bytes(serialization.Encoding.PEM))
        with open(key,  'wb') as f: f.write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
        return cert, key
    except ImportError:
        import subprocess
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',key,'-out',cert,'-days','365','-nodes','-subj',f'/CN=ShopFlow'],check=True,capture_output=True)
        return cert, key


# ── Get local IP ──────────────────────────────────────────────
def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]; s.close(); return ip
    except: return '127.0.0.1'


# ── Main ──────────────────────────────────────────────────────
def main():
    os.chdir(SERVE_DIR)
    # Init data file
    if not os.path.exists(DATA_FILE):
        save(DEFAULT_DATA)
        print('  ✅ Created data.json with sample products')

    ip = get_ip()
    print('\n' + '═'*58)
    print('  🏪  ShopFlow Server — Starting...')
    print('═'*58)

    # SSL for local use. Cloud platforms terminate TLS before traffic reaches this server.
    ctx = None
    if USE_SSL:
        try:
            print('  🔐 Generating SSL certificate...')
            cert, key = make_ssl_cert(ip)
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert, key)
            print('  ✅ HTTPS ready (camera will work on phone)')
        except Exception as e:
            print(f'  ⚠️  HTTPS failed: {e}')
            print('  ℹ️  Falling back to HTTP (camera may not work)')
    else:
        print('  ☁️  Cloud mode detected: using plain HTTP behind platform HTTPS')

    # Start server
    server = HTTPServer(('', PORT), Handler)
    server.allow_reuse_address = True
    if ctx:
        server.socket = ctx.wrap_socket(server.socket, server_side=True)

    http_server = None
    if USE_SSL and not IS_CLOUD and HTTP_PORT != PORT:
        http_server = HTTPServer(('', HTTP_PORT), Handler)
        http_server.allow_reuse_address = True
        threading.Thread(target=http_server.serve_forever, daemon=True).start()

    proto = 'https' if ctx else 'http'
    mobile_proto = 'http' if http_server else proto
    mobile_port = HTTP_PORT if http_server else PORT
    print()
    print('═'*58)
    print('  🏪  ShopFlow — RUNNING!')
    print('═'*58)
    print()
    print(f'  🖥️   ADMIN (open on computer):')
    print(f'      {proto}://localhost:{PORT}/admin.html')
    print()
    print(f'  📱  CUSTOMER (open on phone):')
    print(f'      {mobile_proto}://{ip}:{mobile_port}/customer.html')
    print(f'  📝  REGISTER (scan/open on phone):')
    print(f'      {mobile_proto}://{ip}:{mobile_port}/register')
    print()
    if ctx:
        print(f'  📌  HTTPS is still available for camera features:')
        print(f'      {proto}://{ip}:{PORT}/customer.html')
    print()
    print(f'  💾  Data saved to: data.json (shared by all devices)')
    print()
    print('  Press Ctrl+C to stop')
    print('═'*58 + '\n')

    # Open admin in browser only for local runs.
    if OPEN_BROWSER:
        def open_b():
            time.sleep(1.5)
            webbrowser.open(f'{proto}://localhost:{PORT}/admin.html')
        threading.Thread(target=open_b, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        if http_server:
            http_server.shutdown()
        print('\n\n  🛑 Server stopped.\n')


if __name__ == '__main__':
    main()
