from flask import Flask, render_template, request, redirect, url_for, session, flash
from db import get_db_connection
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'rahasia_super_aman'


# ===========================
# FILTER UNTUK FORMAT RUPIAH
# ===========================
@app.template_filter('rupiah')
def rupiah_format(value):
    """Ubah angka menjadi format Rupiah."""
    try:
        return f"Rp {int(value):,}".replace(",", ".")
    except (ValueError, TypeError):
        return "Rp 0"


# ===========================
# LOGIN & REGISTER
# ===========================
@app.route('/')
def login():
    return render_template('login.html')


@app.route('/login', methods=['POST'])
def login_post():
    email = request.form['email']
    password = request.form['password']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
    user = cursor.fetchone()
    conn.close()

    if user:
        session['user_id'] = user['id']
        session['email'] = user['email']
        flash("✅ Login berhasil!")
        return redirect(url_for('tabungan'))
    else:
        flash("❌ Email atau password salah!")
        return redirect(url_for('login'))


@app.route('/register')
def register():
    return render_template('register.html')


@app.route('/register', methods=['POST'])
def register_post():
    email = request.form['email']
    password = request.form['password']

    if not email.endswith("@gmail.com"):
        flash("⚠️ Gunakan alamat Gmail yang valid.")
        return redirect(url_for('register'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (email, password) VALUES (%s, %s)", (email, password))
        conn.commit()
        flash("✅ Registrasi berhasil! Silakan login.")
    except Exception as e:
        print("Error:", e)
        flash("⚠️ Email sudah terdaftar.")
    finally:
        conn.close()

    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    session.clear()
    flash("Anda telah logout.")
    return redirect(url_for('login'))


# ===========================
# TABUNGAN
# ===========================
@app.route('/tabungan')
def tabungan():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Hitung total saldo tabungan
    cursor.execute("SELECT COALESCE(SUM(jumlah), 0) AS saldo FROM riwayat WHERE user_id=%s", (session['user_id'],))
    saldo = cursor.fetchone()['saldo']

    # Ambil riwayat tabungan user
    cursor.execute("SELECT * FROM riwayat WHERE user_id=%s ORDER BY id DESC", (session['user_id'],))
    riwayat = cursor.fetchall()

    conn.close()
    return render_template('index.html', saldo=saldo, riwayat=riwayat)


@app.route('/tambah', methods=['POST'])
def tambah():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    jumlah = request.form.get('jumlah')
    if jumlah and jumlah.replace('.', '', 1).isdigit():
        conn = get_db_connection()
        cursor = conn.cursor()
        tanggal = datetime.now().strftime('%Y-%m-%d')
        cursor.execute(
            "INSERT INTO riwayat (user_id, tanggal, jumlah) VALUES (%s, %s, %s)",
            (session['user_id'], tanggal, jumlah)
        )
        conn.commit()
        conn.close()
        flash("✅ Tabungan berhasil ditambahkan!")
    else:
        flash("⚠️ Jumlah tidak valid.")
    return redirect(url_for('tabungan'))


@app.route('/hapus_riwayat/<int:id>')
def hapus_riwayat(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM riwayat WHERE id=%s AND user_id=%s", (id, session['user_id']))
    conn.commit()
    conn.close()
    flash("🗑️ Catatan berhasil dihapus.")
    return redirect(url_for('tabungan'))


# ===========================
# GAJI
# ===========================
@app.route('/gaji')
def gaji():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM keuangan WHERE user_id=%s ORDER BY id DESC", (session['user_id'],))
    data = cursor.fetchall()

    saldo = 0
    for d in data:
        if d['jenis'] == 'pemasukan':
            saldo += d['jumlah']
        elif d['jenis'] == 'pengeluaran':
            saldo -= d['jumlah']

    conn.close()
    return render_template('gaji.html', data=data, saldo=saldo)


@app.route('/tambah_keuangan', methods=['POST'])
def tambah_keuangan():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    jenis = request.form.get('jenis')
    keterangan = request.form.get('keterangan')
    jumlah = request.form.get('jumlah')

    if jenis and keterangan and jumlah.replace('.', '', 1).isdigit():
        conn = get_db_connection()
        cursor = conn.cursor()
        tanggal = datetime.now().strftime('%Y-%m-%d')
        cursor.execute(
            "INSERT INTO keuangan (user_id, jenis, keterangan, jumlah, tanggal) VALUES (%s, %s, %s, %s, %s)",
            (session['user_id'], jenis, keterangan, jumlah, tanggal)
        )
        conn.commit()
        conn.close()
        flash("✅ Catatan gaji berhasil ditambahkan!")
    else:
        flash("⚠️ Data belum lengkap atau jumlah tidak valid.")

    return redirect(url_for('gaji'))


@app.route('/hapus_keuangan/<int:id>')
def hapus_keuangan(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM keuangan WHERE id=%s AND user_id=%s", (id, session['user_id']))
    conn.commit()
    conn.close()
    flash("🗑️ Data gaji berhasil dihapus.")
    return redirect(url_for('gaji'))


# ===========================
# PROFIL
# ===========================
@app.route('/profil')
def profil():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('profil.html', user=session.get('email'))


# ===========================
# RUN APP
# ===========================
if __name__ == '__main__':
    app.run(debug=True)
