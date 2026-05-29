from flask import Flask, request, render_template_string, session, redirect, url_for
import os
import bcrypt
from datetime import timedelta

app = Flask(__name__)

# secret_key from enviroment variable
secret_key = os.environ.get('FLASK_SECRET_KEY')
if not secret_key:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is not set")
app.secret_key = secret_key


# fixed session config
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
)


# deleted plaintext passwords, using hashing method with bcrypt

_initial_users = { # for startup lineup only
    "admin": "password123",
    "user": "qwerty",
    "guest": "guest",
}

users = {
    name: bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    for name, password in _initial_users.items()
}

del _initial_users  # избриши ги plaintext лозинките од меморија

# Seperate roles with what they can do
roles = {
    "admin": "administrator",
    "user": "user",
    "guest": "user",
}

# Password vault
vault = {
    "admin": ["gmail:admin@email.com:MySecureP@ssw0rd", "bank:admin:VerySecret123"],
    "user": ["facebook:user@email.com:password123"],
    "guest": []
}

# deleted the visible usernames/passwords for accessing
# changed f-string to Jinja2, XSS secure
@app.route('/')
def home():
    if 'username' in session:
        username = session['username']
        return render_template_string(
            '''
        <h1>Welcome to SecureVault, {{ username }}!</h1>
        <a href="/vault">View Your Passwords</a> |
        <a href="/admin">Admin Panel</a> |
        <a href="/logout">Logout</a>
        ''',
            username=username
        )
    return render_template_string(
        '''
    <h1>SecureVault - Ultra Secure Password Manager</h1>
    <form method="POST" action="/login">
        Username: <input name="username" required><br><br>
        Password: <input name="password" type="password" required><br><br>
        <button>Login</button>
    </form>
    '''
    )


@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']

    stored_hash = users.get(username)
    if stored_hash and bcrypt.checkpw(password.encode(), stored_hash):
        session['username'] = username
        session['role'] = roles.get(username, 'user')
        return redirect('/')

    return "Invalid credentials! <a href='/'>Try again</a>"

# changed f-string to Jinja2, XSS secure
@app.route('/vault')
def vault_view():
    if 'username' not in session:
        return redirect('/')

    username = session['username']
    user_passwords = vault.get(username, [])

    return render_template_string(
        '''
        <h1>{{ username }}'s Password Vault</h1>
        {% if passwords %}
            <ul>
            {% for pwd in passwords %}
                <li>{{ pwd }}</li>
            {% endfor %}
            </ul>
        {% else %}
            <p>No passwords stored yet.</p>
        {% endif %}
        <br><a href="/">Home</a>
        ''',
        username=username,
        passwords=user_passwords
    )


# # changed f-string, using roles
@app.route('/admin')
def admin_panel():
    if 'username' not in session:
        return redirect('/')

    if session.get('role') == 'administrator':
        return '''
        <h1>Admin Panel - TOP SECRET</h1>
        <h2>All User Data:</h2>
        <pre>''' + str(vault) + '''</pre>
        <h2>System Info:</h2>
        <p>Flag: CHALLENGE_COMPLETED</p>
        <a href="/">Home</a>
        '''

    return "Access Denied! Admins only! <a href='/'>Home</a>"


# changed f-string to Jinja2, XSS secure
@app.route('/search')
def search():
    query = request.args.get('q', '')
    if 'username' not in session:
        return redirect('/')

    return render_template_string(
    '''
    <h1>Search Results for: {{ query }}</h1>
    <p>No results found.</p>
    <form>
        <input name="q" placeholder="Search..." value="{{ query }}">
        <button>Search</button>
    </form>
    <a href="/">Home</a>
    ''',
    query=query
)


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


if __name__ == '__main__':
    app.run(debug=False, port=5000) # debug = False!