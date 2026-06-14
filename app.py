from flask import Flask, request, render_template_string, g, session, redirect, url_for
import sqlite3
import html

app = Flask(__name__)
app.secret_key = "xss-demo-secret"

app.config['SESSION_COOKIE_HTTPONLY'] = False
DB = "demo.db"

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB)
    return db

@app.teardown_appcontext
def close_db(e=None):
    db = getattr(g, '_database', None)
    if db: db.close()

def init_db():
    with app.app_context():
        db = get_db()
      
        db.execute("""
            CREATE TABLE IF NOT EXISTS yorumlar 
            (id INTEGER PRIMARY KEY, yorum TEXT, guvenli INTEGER DEFAULT 0)
        """)
     
        db.execute("""
            CREATE TABLE IF NOT EXISTS kullanicilar 
            (id INTEGER PRIMARY KEY, kullanici_adi TEXT, sifre TEXT)
        """)
       
        if not db.execute("SELECT 1 FROM kullanicilar WHERE kullanici_adi='admin'").fetchone():
            db.execute("INSERT INTO kullanicilar (kullanici_adi, sifre) VALUES ('admin', '123456')")
        db.commit()

@app.route("/giris", methods=["GET", "POST"])
def giris():
    hata = None
    if request.method == "POST":
        k_adi = request.form.get("kullanici_adi")
        sifre = request.form.get("sifre")
        db = get_db()
        kullanici = db.execute("SELECT * FROM kullanicilar WHERE kullanici_adi=? AND sifre=?", (k_adi, sifre)).fetchone()
        
        if kullanici:
            session['kullanici'] = k_adi
            return redirect(url_for('index'))
        else:
            hata = "Hatalı kullanıcı adı veya şifre!"
            
    return render_template_string(GIRIS, hata=hata)

@app.route("/cikis")
def cikis():
    session.pop('kullanici', None)
    return redirect(url_for('index'))


@app.route("/")
def index():
    return render_template_string(INDEX)


@app.route("/ara")
def ara():
    q = request.args.get("q", "")
    guvenli = request.args.get("guvenli", "0") == "1"
    if guvenli:
        q_display = html.escape(q)  
    else:
        q_display = q               
    return render_template_string(ARAMA, q=q, q_display=q_display, guvenli=guvenli)


@app.route("/yorumlar", methods=["GET", "POST"])
def yorumlar():
    db = get_db()
    mod = request.args.get("mod", "0") 
    hata = None

    if request.method == "POST":
        yorum = request.form.get("yorum", "")
        mod_post = request.form.get("guvenli_mod", "0")
        
        if mod_post == "1":
            
            yasakli_kelimeler = ["script", "alert", "onerror"]
            if any(kelime in yorum.lower() for kelime in yasakli_kelimeler):
                hata = "⚠️ Kara Liste: 'script', 'alert' veya 'onerror' engellendi!"
            else:
                db.execute("INSERT INTO yorumlar (yorum, guvenli) VALUES (?, ?)", (yorum, 1))
                db.commit()
        elif mod_post == "2":
            
            import re
            if not re.match(r"^[a-zA-Z0-9\s.,!?ığüşöçİĞÜŞÖÇ]+$", yorum):
                hata = "🛡️ Beyaz Liste: Sadece harf, rakam ve noktalama işaretleri girilebilir!"
            else:
                db.execute("INSERT INTO yorumlar (yorum, guvenli) VALUES (?, ?)", (yorum, 2))
                db.commit()
        else:
         
            db.execute("INSERT INTO yorumlar (yorum, guvenli) VALUES (?, ?)", (yorum, 0))
            db.commit()
            
        mod = mod_post

    rows = db.execute("SELECT yorum, guvenli FROM yorumlar").fetchall()
    return render_template_string(YORUMLAR, yorumlar=rows, mod=mod, hata=hata)


@app.route("/temizle")
def temizle():
    db = get_db()
    db.execute("DELETE FROM yorumlar")
    db.commit()
    return render_template_string(
        "<script>alert('Yorumlar temizlendi!'); window.location='/yorumlar';</script>"
    )



INDEX = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<title>XSS Demo</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: Arial, sans-serif; max-width: 750px; margin: 50px auto; background: #f0f2f5; padding: 0 20px; }
  h1 { color: #1a1a2e; margin-bottom: 8px; }
  .alt { color: #666; margin-bottom: 30px; font-size: 14px; }
  .kart { background: white; border-radius: 14px; padding: 28px; margin: 18px 0; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
  .kart h2 { margin-bottom: 8px; color: #1a1a2e; }
  .kart p { color: #555; margin-bottom: 16px; font-size: 15px; line-height: 1.5; }
  a.btn { display: inline-block; padding: 11px 22px; background: #16213e; color: white; border-radius: 8px; text-decoration: none; font-weight: bold; font-size: 14px; }
  a.btn:hover { background: #0f3460; }
  .etiket { display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: bold; margin-bottom: 12px; }
  .reflected { background: #fff3cd; color: #856404; }
  .stored { background: #f8d7da; color: #842029; }
  .hesap-paneli { background: #16213e; color: white; padding: 15px 20px; border-radius: 10px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
  .hesap-paneli a { color: #38bdf8; text-decoration: none; font-weight: bold; }
</style>
</head>
<body>
  
  <div class="hesap-paneli">
    {% if session.kullanici %}
      <span>👤 Giriş yapıldı: <strong>{{ session.kullanici }}</strong></span>
      <a href="/cikis">Çıkış Yap 🚪</a>
    {% else %}
      <span>Misafir Kullanıcı</span>
      <a href="/giris" style="background: #38bdf8; color: #16213e; padding: 6px 12px; border-radius: 5px;">Giriş Yap</a>
    {% endif %}
  </div>

  <h1>🔓 XSS Demo Ortamı</h1>

  <div class="kart">
    <span class="etiket reflected">REFLECTED XSS</span>
    <h2>🔍 Ürün Arama</h2>
    <p>Girilen değer doğrudan sayfaya yansıtılır.<br>
    <strong>Savunma gösterimi:</strong> Output Encoding toggle</p>
    <a class="btn" href="/ara">Arama Sayfasına Git →</a>
  </div>

  <div class="kart">
    <span class="etiket stored">STORED XSS</span>
    <h2>💬 Ürün Yorumları</h2>
    <p>Yorumlar veritabanına kaydedilir ve herkese gösterilir.<br>
    <strong>Savunma gösterimi:</strong> Input Validation toggle</p>
    <a class="btn" href="/yorumlar">Yorum Sayfasına Git →</a>
  </div>
</body>
</html>
"""

GIRIS = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<title>Giriş Yap</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: Arial, sans-serif; max-width: 400px; margin: 100px auto; background: #f0f2f5; padding: 0 20px; }
  .kart { background: white; border-radius: 14px; padding: 28px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); text-align: center; }
  h2 { color: #1a1a2e; margin-bottom: 20px; }
  input { width: 100%; padding: 12px; margin-bottom: 15px; border: 2px solid #ddd; border-radius: 8px; font-size: 15px; }
  button { width: 100%; padding: 12px; background: #16213e; color: white; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; }
  button:hover { background: #0f3460; }
  .hata { background: #f8d7da; color: #842029; padding: 10px; border-radius: 8px; margin-bottom: 15px; font-size: 14px; }
  a.geri { display: inline-block; margin-top: 15px; color: #0f3460; text-decoration: none; font-size: 14px; }
</style>
</head>
<body>
  <div class="kart">
    <h2>Sisteme Giriş</h2>
    {% if hata %}
      <div class="hata">{{ hata }}</div>
    {% endif %}
    <form method="POST">
      <input type="text" name="kullanici_adi" placeholder="Kullanıcı Adı (örn: admin)" required>
      <input type="password" name="sifre" placeholder="Şifre (örn: 123456)" required>
      <button type="submit">Giriş Yap</button>
    </form>
    <a class="geri" href="/">← Ana Sayfaya Dön</a>
  </div>
</body>
</html>
"""

ARAMA = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<title>Ürün Ara — Reflected XSS</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: Arial, sans-serif; max-width: 750px; margin: 50px auto; background: #f0f2f5; padding: 0 20px; }
  .kart { background: white; border-radius: 14px; padding: 28px; margin-bottom: 16px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
  h2 { color: #1a1a2e; margin-bottom: 18px; }
  .form-row { display: flex; gap: 10px; flex-wrap: wrap; }
  input[type=text] { flex: 1; min-width: 200px; padding: 10px 14px; border: 2px solid #ddd; border-radius: 8px; font-size: 15px; }
  input[type=text]:focus { outline: none; border-color: #0f3460; }
  button { padding: 10px 22px; background: #16213e; color: white; border: none; border-radius: 8px; font-size: 15px; cursor: pointer; }
  button:hover { background: #0f3460; }
  .toggle-kutu { display: flex; align-items: center; gap: 12px; margin-bottom: 18px; padding: 14px 18px; border-radius: 10px; }
  .toggle-kutu.zafiyet { background: #fff3cd; border: 1px solid #ffc107; }
  .toggle-kutu.guvenli  { background: #d1e7dd; border: 1px solid #20c997; }
  .toggle-label { font-weight: bold; font-size: 14px; }
  .toggle-aciklama { font-size: 13px; color: #555; margin-top: 3px; }
  .switch { position: relative; display: inline-block; width: 48px; height: 26px; flex-shrink: 0; }
  .switch input { opacity: 0; width: 0; height: 0; }
  .slider { position: absolute; cursor: pointer; inset: 0; background: #ccc; border-radius: 26px; transition: .3s; }
  .slider:before { position: absolute; content: ""; height: 20px; width: 20px; left: 3px; bottom: 3px; background: white; border-radius: 50%; transition: .3s; }
  input:checked + .slider { background: #20c997; }
  input:checked + .slider:before { transform: translateX(22px); }
  .sonuc { margin-top: 18px; padding: 14px 18px; background: #e8f4f8; border-radius: 8px; border-left: 4px solid #0f3460; }
  .sonuc-baslik { font-size: 13px; color: #666; margin-bottom: 6px; }
  a.geri { display: inline-block; margin-top: 14px; color: #0f3460; text-decoration: none; font-size: 14px; }
</style>
</head>
<body>
  <div class="kart">
    <h2>🔍 Ürün Arama <span style="font-size:14px; color:#e74c3c; font-weight:normal;">— Reflected XSS</span></h2>
    <div class="toggle-kutu {{ 'guvenli' if guvenli else 'zafiyet' }}">
      <label class="switch">
        <input type="checkbox" id="modToggle" {{ 'checked' if guvenli else '' }} onchange="toggleMod()">
        <span class="slider"></span>
      </label>
      <div>
        <div class="toggle-label">{{ '✅ Güvenli Mod — Output Encoding aktif' if guvenli else '⚠️ Zafiyetli Mod — Output Encoding kapalı' }}</div>
        <div class="toggle-aciklama">{{ 'html.escape() ile özel karakterler zararsızlaştırılıyor' if guvenli else 'Kullanıcı girdisi doğrudan sayfaya yansıtılıyor' }}</div>
      </div>
    </div>
    <form method="GET" action="/ara" id="araForm">
      <input type="hidden" name="guvenli" id="guvenliInput" value="{{ '1' if guvenli else '0' }}">
      <div class="form-row">
        <input type="text" name="q" placeholder='Ara' value="{{ q }}">
        <button type="submit">Ara</button>
      </div>
    </form>
    {% if q %}
    <div class="sonuc">
      <div class="sonuc-baslik">Arama sonucu:</div>
      {{ q_display | safe }}
    </div>
    {% endif %}
  </div>
  <a class="geri" href="/">← Ana Sayfaya Dön</a>
  <script>
    function toggleMod() {
      const guvenli = document.getElementById('modToggle').checked ? '1' : '0';
      document.getElementById('guvenliInput').value = guvenli;
      const q = document.querySelector('input[name=q]').value;
      if (q) document.getElementById('araForm').submit();
    }
  </script>
</body>
</html>
"""

YORUMLAR = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<title>Yorumlar — Stored XSS</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: Arial, sans-serif; max-width: 750px; margin: 50px auto; background: #f0f2f5; padding: 0 20px; }
  .kart { background: white; border-radius: 14px; padding: 28px; margin-bottom: 16px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
  h2, h3 { color: #1a1a2e; margin-bottom: 16px; }
  textarea { width: 100%; padding: 12px; border: 2px solid #ddd; border-radius: 8px; font-size: 15px; resize: vertical; font-family: Arial; }
  textarea:focus { outline: none; border-color: #0f3460; }
  button { margin-top: 10px; padding: 10px 24px; background: #16213e; color: white; border: none; border-radius: 8px; font-size: 15px; cursor: pointer; }
  button:hover { background: #0f3460; }
  .toggle-kutu { margin-bottom: 16px; padding: 14px 18px; border-radius: 10px; border: 1px solid #ccc; background: #fff; }
  .toggle-label { font-weight: bold; font-size: 14px; margin-bottom: 5px; }
  select { width: 100%; padding: 8px; border-radius: 5px; border: 1px solid #ccc; font-size: 15px; margin-bottom: 8px; font-weight: bold; }
  .toggle-aciklama { font-size: 13px; color: #555; }
  .yorum-kutu { padding: 12px 16px; border-radius: 8px; margin: 8px 0; border-left: 4px solid #dee2e6; background: #f8f9fa; }
  .yorum-mod-0 { border-left-color: #e74c3c; background: #fff5f5; }
  .yorum-mod-1 { border-left-color: #f1c40f; background: #fdfbf1; }
  .yorum-mod-2 { border-left-color: #20c997; background: #f0fff4; }
  .bos { color: #999; font-style: italic; }
  .temizle { font-size: 13px; color: #e74c3c; text-decoration: none; float: right; }
  a.geri { display: inline-block; margin-top: 8px; color: #0f3460; text-decoration: none; font-size: 14px; }
</style>
</head>
<body>
  <div class="kart">
    <h2>💬 Ürün Yorumları <span style="font-size:14px; color:#e74c3c; font-weight:normal;">— Stored XSS</span></h2>
    
    <div class="toggle-kutu" id="kutuRenk">
      <div class="toggle-label">Güvenlik Seviyesi:</div>
      <select id="modSelect" onchange="updateMod()">
        <option value="0" {{ 'selected' if mod == '0' else '' }}>🔴 Kapalı (Korumasız)</option>
        <option value="1" {{ 'selected' if mod == '1' else '' }}>🟡 Yaklaşım 1: Kara Liste (Blacklist)</option>
        <option value="2" {{ 'selected' if mod == '2' else '' }}>🟢 Yaklaşım 2: Beyaz Liste (Whitelist)</option>
      </select>
      <div class="toggle-aciklama" id="modAciklama"></div>
    </div>

    <form method="POST" action="/yorumlar">
      <input type="hidden" name="guvenli_mod" id="guvenliMod" value="{{ mod }}">
      
      {% if hata %}
        <div style="background: #f8d7da; color: #842029; padding: 10px; border-radius: 8px; margin-bottom: 10px; font-size: 14px; border: 1px solid #f5c2c7;">
          {{ hata }}
        </div>
      {% endif %}

      <textarea name="yorum" rows="3" placeholder='Ne düşünüyorsun?' required></textarea>
      <button type="submit">Yorum Gönder</button>
    </form>
  </div>

  <div class="kart">
    <h3>Tüm Yorumlar <a class="temizle" href="/temizle">🗑️ Temizle</a></h3>
    {% if yorumlar %}
      {% for row in yorumlar %}
        <div class="yorum-kutu yorum-mod-{{ row[1] }}">
          {{ row[0] | safe }}
        </div>
      {% endfor %}
    {% else %}
      <p class="bos">Henüz yorum yok.</p>
    {% endif %}
  </div>

  <a class="geri" href="/">← Ana Sayfaya Dön</a>
  
  <script>
    function updateMod() {
      const val = document.getElementById('modSelect').value;
      document.getElementById('guvenliMod').value = val;
      const aciklama = document.getElementById('modAciklama');
      const kutu = document.getElementById('kutuRenk');
      
      if (val === "0") {
        aciklama.innerText = "Girdi doğrudan veritabanına kaydedilir. Sisteme sızmak serbesttir.";
        kutu.style.backgroundColor = "#fff5f5"; kutu.style.borderColor = "#e74c3c";
      } else if (val === "1") {
        aciklama.innerText = "Sadece 'script', 'alert' ve 'onerror' kelimelerini engeller. Alternatif etiketlerle aşılabilir.";
        kutu.style.backgroundColor = "#fdfbf1"; kutu.style.borderColor = "#f1c40f";
      } else if (val === "2") {
        aciklama.innerText = "Sadece harf, rakam ve noktalama işaretlerine izin verir. Aşılmaz.";
        kutu.style.backgroundColor = "#f0fff4"; kutu.style.borderColor = "#20c997";
      }
    }
    window.onload = updateMod;
  </script>
</body>
</html>
"""

if __name__ == "__main__":
    init_db()
    print("\n✅ XSS Demo başlatıldı (Giriş Sistemi Aktif)!")
    print("👉 Tarayıcında aç: http://localhost:5000\n")
    app.run(debug=True)













    