from flask import Flask, request, render_template_string, redirect, url_for, session, send_file
import smtplib
from email.mime.text import MIMEText
import csv
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "secret123"

ADMIN_PASSWORD = "admin123"

# ===================== HTML TEMPLATES ===================== #

STYLE = """
<style>
    body {
        background: #eef2f7;
        font-family: 'Segoe UI', sans-serif;
        margin: 0;
        padding: 0;
    }

    .container {
        width: 360px;
        margin: 60px auto;
        background: #fff;
        padding: 25px;
        border-radius: 12px;
        box-shadow: 0 6px 16px rgba(0,0,0,0.1);
    }

    h2 {
        text-align: center;
        color: #0d47a1;
        margin-bottom: 20px;
    }

    input[type=text],
    input[type=password],
    input[type=date] {
        width: 100%;
        padding: 12px;
        border: 1px solid #b0bec5;
        border-radius: 6px;
        margin-bottom: 15px;
        font-size: 15px;
    }

    input[type=submit], .btn {
        width: 100%;
        background: #1976d2;
        color: white;
        padding: 12px;
        border: none;
        border-radius: 6px;
        cursor: pointer;
        text-align:center;
        display:block;
        font-size: 16px;
        text-decoration:none;
    }

    input[type=submit]:hover, .btn:hover {
        background: #0d47a1;
    }

    table {
        width: 90%;
        margin: 20px auto;
        border-collapse: collapse;
        background: white;
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0px 4px 12px rgba(0,0,0,0.1);
    }

    th {
        background: #1976d2;
        color: white;
        padding: 12px;
        font-size: 16px;
    }

    td {
        padding: 10px;
        border-bottom: 1px solid #ddd;
        text-align:center;
    }

    tr:hover {
        background: #f1f8ff;
    }

    .top-bar {
        text-align:center;
        margin-top:20px;
    }

    .danger {
        background: #d32f2f !important;
    }

    .danger:hover {
        background: #9a0007 !important;
    }

    .small-btn {
        padding: 8px;
        width: 140px;
        margin: auto;
    }
</style>
"""

# --------------------- Login Page ---------------------- #

LOGIN_HTML = STYLE + """
<div class="container">
    <h2>🔐 Connexion Admin</h2>
    <form method="post">
        <input type="password" name="password" placeholder="Mot de passe">
        <input type="submit" value="Se connecter">
    </form>
</div>
"""

# --------------------- Form Page ---------------------- #

FORM_HTML = STYLE + """
<div class="container">
    <h2>📝 Pointage Employé</h2>
    <form method="post">
        <input type="text" name="name" placeholder="Nom" required>
        <input type="text" name="time" placeholder="Heure (08:00)" required>
        <input type="submit" value="Enregistrer">
    </form>
    <br>
    <a class="btn" href="/login">🔐 Espace Admin</a>
</div>
"""

# ------------------ Admin Dashboard ------------------ #

ADMIN_HTML = STYLE + """
<h2>📄 Liste des enregistrements</h2>

<div class="container" style="width:400px;">
    <form method="get">
        <input type="date" name="date">
        <input type="submit" value="Filtrer">
    </form>

    <a class="btn small-btn" href="/download">⬇ Télécharger CSV</a>
    <br>
    <a class="btn danger small-btn" href="/logout">🚪 Déconnexion</a>
</div>

<table>
    <tr>
        <th>Nom</th>
        <th>Heure</th>
        <th>Date</th>
        <th>Supprimer</th>
    </tr>

    {% for i,row in enumerate(data) %}
    <tr>
        <td>{{row[0]}}</td>
        <td>{{row[1]}}</td>
        <td>{{row[2]}}</td>
        <td><a class="btn danger small-btn" href="/delete/{{i}}">🗑</a></td>
    </tr>
    {% endfor %}
</table>

<div class="top-bar">
    <a class="btn" style="width:200px;" href="/">⬅ Retour</a>
</div>
"""

# ===================== ROUTES ===================== #

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == "POST":
        name = request.form["name"]
        time = request.form["time"]

        save_to_csv(name, time)
        send_email(f"Employé : {name} | Heure : {time}")

        return "<h3 style='text-align:center;color:green;'>✔ Enregistré avec succès</h3>"

    return render_template_string(FORM_HTML)


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == "POST":
        if request.form["password"] == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect("/admin")
        else:
            return "❌ Mot de passe incorrect"

    return render_template_string(LOGIN_HTML)


@app.route('/logout')
def logout():
    session.pop("admin", None)
    return redirect("/login")


@app.route('/admin')
def admin():
    if not session.get("admin"):
        return redirect("/login")

    data = []
    if os.path.exists("pointage.csv"):
        with open("pointage.csv", "r", encoding="utf-8") as f:
            rows = list(csv.reader(f))
            date_filter = request.args.get("date")

            if date_filter:
                data = [row for row in rows if row[2].startswith(date_filter)]
            else:
                data = rows

    return render_template_string(ADMIN_HTML, data=data)


@app.route('/delete/<int:index>')
def delete(index):
    if not session.get("admin"):
        return redirect("/login")

    with open("pointage.csv", "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    if 0 <= index < len(rows):
        rows.pop(index)

    with open("pointage.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    return redirect("/admin")


@app.route('/download')
def download():
    if not session.get("admin"):
        return redirect("/login")

    return send_file("pointage.csv", as_attachment=True)


# ===================== FUNCTIONS ===================== #

def save_to_csv(name, time):
    with open("pointage.csv", "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([name, time, datetime.now().strftime("%Y-%m-%d %H:%M:%S")])


def send_email(msg):
    sender = "your_email@gmail.com"
    password = "your_app_password"
    receiver = "your_email@gmail.com"

    message = MIMEText(msg)
    message["Subject"] = "Nouvelle présence"
    message["From"] = sender
    message["To"] = receiver

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(sender, password)
        s.send_message(message)


# ===================== RUN ===================== #

if __name__ == "__main__":
    app.run()