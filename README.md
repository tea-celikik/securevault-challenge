# SecureVault Security Challenge

## Description
SecureVault is an intentionally vulnerable Flask-based site. It gives us the challenge to find these vulnerabilities by exploiting them, giving us the knowledge to fix them.

---

## Project Structure
* ``app.py`` - intentionally vulnerable Flask-based site, with all the vulnerabilities
* ``app-fixed.py``- fixed version of app.py, with the vulnerabilities fixed
* ``requirements.txt``- all the versions used in this project
* ``README.md`` - instructions on how to run and use the project
* ``.gitignore`` - lists files excluded from version control

---

## Setup

### 1. Clone the repository
```bash 
git clone https://github.com/tea-celikik/securevault-challenge.git
cd securevault-challenge
```

### 2. Create and activate a virtual environment
```bash
virtualenv -p Python3.11 .venv
```
For Linux/Mac
```bash
source .venv/bin/activate 
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set the FLASK_SECRET_KEY environment variable
For Linux/Mac
```bash
export FLASK_SECRET_KEY="your-secret-key-here"
```

**Short tip**: A Secret Key is set for security reasons, and it is desirable to set it when starting the site.

### 5. Run the application
For fixed version
```bash
python app-fixed.py
```

For old version, with vulnerabilities
```bash
python app.py
```

The site starts on http://127.0.0.1:5000

---

# Findings

### 1. Hardcoded Secret Key

**Severity:**  High 

**Location:** `app.py`, line 5

**Description:** The key is directly readable, embedded in the code file

**Exploitation:** Since the source code is publicly available on GitHub, the hardcoded secret key `supersecretkey123` is exposed to anyone who reads the repository. Using the command `flask-unsign --sign --cookie "{'username': 'admin'}" --secret "supersecretkey123"`, an attacker can forge a valid session cookie that impersonates the admin user

**Impact:** Once the session cookie is valid, the attacker can view all users' stored vault passwords in plaintext, using them in his advantage

### 2. Broken Authentication (Session Forgery)

**Severity:**  Critical

**Location:** `app.py`, line 82

**Description:** The site determines admin privileges by checking ```session['username'] == 'admin'```. Since Flask sessions are stored in client-side cookies, a user can modify the username field to impersonate any other user, including admin

**Exploitation:** An attacker can obtain a valid admin session cookie through an XSS attack and then inject the stolen cookie into their own browser, through the Inspect Element in the Browser. This works because ```session['username'] == 'admin'``` only checks string equality, without role verification

**Impact:** Even with a strong secret key, the attacker can gain access to admin privileges, without any credentials through any cookie-stealing attack

### 3. Server-Side Template Injection (SSTI)

**Severity:** Critical

**Location:** `app.py`, line 103

**Description:** The /search endpoint passes user input into `render_template_string()` through an f-string, making the input part of the template itself rather than data within the template.

**Exploitation:** An attacker can input {{7*7}} in the search bar. The response gives 49, which confirms template injection. They then can escalate by inputting {{config}}, to gain access to the entire Flask configuration, which includes the SECRET_KEY. This works because the endpoint passes the user input directly into `render_template_string()` as part of the template itself, instead of as a data parameter, allowing Jinja2 to evaluate it.

**Impact:** With this, even if the attacker doesn't have access to the secret key, which he will use to make his own session cookie, with {{config}}, he can gain access to the SECRET_KEY, allowing him to use it for further exploitation

### 4. Plaintext Password Storage

**Severity:** High

**Location:** `app.py`, line 8-12

**Description:** User passwords are stored as plaintext strings in the `users` dictionary. There is no hashing or any other form of protection applied before storage. Because the source code is publicly available on GitHub, all credentials are immediately readable by anyone who views the repository, which makes it easier for an attack

**Exploitation:** With access to the source code, anyone who views the repository can read all credentials directly from the `users` dictionary. An attacker can read `"admin": "password123"` and can log in immediately as an admin user. From there, the attacker can gain access to the admin vault, where vulnerable information is stored

**Impact:** With plaintext storage, an attacker can easily access any user's credentials, without any tools. If a user reused the same password on other services such as email, banking, those accounts are also compromised.

### 5. Insecure Session Configuration

**Severity:** Medium

**Location:** 'app.py', line 122

**Description:** The site has `debug=True`, which enables Werkzeug debugger. No secure cookie flags are set, which means session cookies are transmitted without protections, which leaves them exposed

**Exploitation:** An attacker can trigger an error to access the Werkzeug debugger console in the browser, which allows running arbitrary Python code on the server. Without the `HttpOnly` flag, session cookies can also be stolen through a JavaScript injection, such as through the SSTI vulnerability already present in the application

**Impact:** The debug console gives an attacker full control over the server. The missing cookie flags make it easy to steal session tokens and impersonate any user, including admin

### 6. Information Disclosure

**Severity:** Medium

**Location:** `app.py`, line 38 and line ~86 

**Description:** Two separate information disclosure issues:
1. The login page contains a credentials hint (`Try: admin/password123 or user/qwerty`) that reveals valid usernames and passwords directly in the HTML.
2. The admin panel displays vault passwords in plaintext using `str(vault)`, exposing all users' stored credentials to anyone with admin access.

**Fix status:** The login hint was removed in `app-fixed.py`. Vault encryption was identified as the proper fix for the second issue but considered out of scope for this challenge. Vault data still appears in plaintext in the admin panel of the fixed version. This is documented as a known limitation.

---

## Fixes Applied

### 1. Secret Key from Environment Variable

**Vulnerability addressed:** `1. Hardcoded Secret Key`

**Code change:** `secret_key = os.environ.get('FLASK_SECRET_KEY')`

**Why this works:** Instead of keeping the SECRET_KEY directly in the code, it is stored in an environment variable, outside the code. If the environment variable is not set, the app refuses to start, this prevents accidentally running with a missing or default key - `if not secret_key:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is not set")`

### 2. Role-Based Authorization

**Vulnerability addressed:** `2. Broken Authentication (Session Forgery)`

**Code change:** `roles = {
    "admin": "administrator",
    "user": "user",
    "guest": "user",
}`

**Why this works:** Users have roles which decides what privileges they will have. The role mapping is stored on the server, not in the cookie, so even with a forged cookie, the attacker cannot grain the admin role.

### 3. Safe Template Rendering

**Vulnerability addressed:** `3. Server-Side Template Injection (SSTI)`

**Code change:** `<h1>Search Results for: {{ query }}</h1>` `query=query`

**Why this works:** The search bar doesn't interpret the input as an executable code, it interprets it as a string, that way {{config}} is now treated as a string, not as an executable code

### 4. Password Hashing with bcrypt

**Vulnerability addressed:** `4. Plaintext Password Storage`

**Code change:** `users = {
    name: bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    for name, password in _initial_users.items()
}`

**Why this works:** Instead of storing passwords as plaintext, we use bcrypt to hash them. Hashing is one-way, you cannot reverse a hash back to the original password. Even if an attacker reads the users dictionary, they only see hashes, not real passwords

### 5. Secure Session Configuration

**Vulnerability addressed:** `5. Insecure Session Configuration`

**Code change:** `app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
)`

**Why this works:** `HttpOnly` prevents JavaScript from reading the session cookie, while `SameSite` restricts the cookie from being sent in cross-site requests

### 6. Debug Mode Disabled

Debug mode was disabled because, when it is enabled, Flask displays error pages along with a Python console that anyone can use to execute server code.

---

## Testing

- SSTI test: {{7*7}} doesn't give me 49, it gives me "Results found none"
- Session forgery: old cookies which use the old SECRET_KEY, are not valid
- Login: Still works normal, the login page doesn't include the usernames and its passwords at all

---

## Lessons Learned

- My biggest "aha" moment was the /search endpoint, when I realized what damage the input {{config}} could actually do
- I got surprised when I saw the usernames along with their passwords, right on the login page, thinking what big potential attacks can be made
- I realized that the tool Bandit only found two out of six vulnerabilities, it only found hardcoded passwords and `debug=True`, which makes me think that tools such as this one, can miss variety of important vulnerabilities, which is why we need to do more manual testing, rather than relying only on automatic tools
- Defence in depth is also important when it comes to security, for example the fact that even if we put the SECRET_KEY in an environment variable, by accessing the configuration file, by just "searching" it like {{config}}, it's useless to say that the config file is in secure hands. Just because one security measure works, doesn't mean others will too

---

## Tools Used

- Python 3.14 / Flask
- flask-unsign (session manipulation)
- bcrypt (password hashing)
- bandit (static code analysis)
- Browser Developer Tools (cookie inspection)
- Base64 decoding (reading session cookies)

---

## Disclaimer

This project is purely educational. All vulnerabilities were identified and exploited on an intentionally vulnerable application (SecureVault from BeyondMachines) in a controlled local environment. The techniques described should never be used against systems without explicit authorization

---

## Author

* Tea Celikik
