"""
portal.py — Interfaz web de gestión del dispositivo.

Servidor Flask que permite, desde cualquier navegador conectado a la
red WiFi de la Pi, gestionar las premisas y la configuración.

Funcionalidades:
  - Login con PIN
  - Ver premisas de cada nivel y tipo
  - Añadir premisas nuevas
  - Cambiar el perfil activo

Se lanza en un hilo separado para no bloquear el bucle principal.
"""

import os
import threading
from flask import Flask, request, session, redirect, url_for, jsonify
from modules.config import cargar_config, guardar_config

BASE_DIR     = os.path.join(os.path.dirname(__file__), '..')
PERFILES_DIR = os.path.join(BASE_DIR, 'data', 'perfiles')
PIN_DEFAULT  = "1234"

app = Flask(__name__)
app.secret_key = "storypi-secret-2024"


def get_perfiles():
    ruta = os.path.abspath(PERFILES_DIR)
    if not os.path.exists(ruta):
        return []
    return sorted([d for d in os.listdir(ruta) if os.path.isdir(os.path.join(ruta, d))])


def get_premisas(perfil, tipo):
    ruta = os.path.abspath(os.path.join(PERFILES_DIR, perfil, f"{tipo}.txt"))
    if not os.path.exists(ruta):
        return []
    with open(ruta, 'r', encoding='utf-8') as f:
        lineas = [l.strip() for l in f.readlines()]
    return [l for l in lineas if l]


def guardar_premisas(perfil, tipo, premisas):
    ruta = os.path.abspath(os.path.join(PERFILES_DIR, perfil, f"{tipo}.txt"))
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write('\n'.join(premisas))


def login_requerido(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('autenticado'):
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


@app.route('/')
@login_requerido
def index():
    config = cargar_config()
    return render_pagina(get_perfiles(), config.get('perfil_activo', ''), None, None)


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        config = cargar_config()
        if request.form.get('pin') == config.get('pin', PIN_DEFAULT):
            session['autenticado'] = True
            return redirect(url_for('index'))
        error = "PIN incorrecto"
    return render_login(error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/perfil/<nombre>')
@login_requerido
def ver_perfil(nombre):
    config = cargar_config()
    if nombre not in get_perfiles():
        return redirect(url_for('index'))
    return render_pagina(get_perfiles(), config.get('perfil_activo', ''), nombre, None)


@app.route('/perfil/<nombre>/<tipo>')
@login_requerido
def ver_premisas(nombre, tipo):
    config = cargar_config()
    if nombre not in get_perfiles() or tipo not in ['detonantes', 'protagonistas', 'conflictos']:
        return redirect(url_for('index'))
    premisas = get_premisas(nombre, tipo)
    return render_pagina(get_perfiles(), config.get('perfil_activo', ''), nombre, tipo, premisas)


@app.route('/api/anadir_premisa', methods=['POST'])
@login_requerido
def anadir_premisa():
    data   = request.get_json()
    perfil = data.get('perfil')
    tipo   = data.get('tipo')
    texto  = data.get('texto', '').strip()
    if not perfil or not tipo or not texto:
        return jsonify({'ok': False, 'error': 'Datos incompletos'})
    if tipo not in ['detonantes', 'protagonistas', 'conflictos']:
        return jsonify({'ok': False, 'error': 'Tipo no valido'})
    premisas = get_premisas(perfil, tipo)
    if texto in premisas:
        return jsonify({'ok': False, 'error': 'Esa premisa ya existe'})
    premisas.append(texto)
    guardar_premisas(perfil, tipo, premisas)
    return jsonify({'ok': True, 'total': len(premisas)})


@app.route('/api/cambiar_perfil', methods=['POST'])
@login_requerido
def cambiar_perfil():
    data   = request.get_json()
    perfil = data.get('perfil')
    if perfil not in get_perfiles():
        return jsonify({'ok': False, 'error': 'Perfil no encontrado'})
    config = cargar_config()
    config['perfil_activo'] = perfil
    guardar_config(config)
    return jsonify({'ok': True})


@app.route('/api/borrar_premisa', methods=['POST'])
@login_requerido
def borrar_premisa():
    data   = request.get_json()
    perfil = data.get('perfil')
    tipo   = data.get('tipo')
    indice = data.get('indice')
    if perfil is None or tipo is None or indice is None:
        return jsonify({'ok': False, 'error': 'Datos incompletos'})
    premisas = get_premisas(perfil, tipo)
    if indice < 0 or indice >= len(premisas):
        return jsonify({'ok': False, 'error': 'Indice fuera de rango'})
    premisas.pop(indice)
    guardar_premisas(perfil, tipo, premisas)
    return jsonify({'ok': True, 'total': len(premisas)})


def render_login(error=None):
    error_html = f'<p class="error">{error}</p>' if error else ''
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>StoryPi</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
:root{{--ink:#1a1a2e;--paper:#f5f0e8;--accent:#c0392b;--muted:#8a8070;--border:#d4c9b0}}
body{{min-height:100vh;background:var(--paper);display:flex;align-items:center;justify-content:center;font-family:'DM Sans',sans-serif;background-image:repeating-linear-gradient(0deg,transparent,transparent 27px,var(--border) 27px,var(--border) 28px)}}
.card{{background:white;border:2px solid var(--ink);padding:3rem 2.5rem;width:100%;max-width:380px;box-shadow:6px 6px 0 var(--ink);position:relative}}
.card::before{{content:'✦';position:absolute;top:-14px;left:50%;transform:translateX(-50%);background:white;padding:0 8px;color:var(--accent);font-size:1.2rem}}
h1{{font-family:'Playfair Display',serif;font-size:2rem;color:var(--ink);text-align:center;margin-bottom:.25rem}}
.subtitle{{text-align:center;color:var(--muted);font-size:.85rem;margin-bottom:2rem;font-weight:300;letter-spacing:.05em;text-transform:uppercase}}
label{{display:block;font-size:.75rem;font-weight:500;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:.5rem}}
input[type=password]{{width:100%;padding:.85rem 1rem;border:2px solid var(--border);font-size:1.5rem;letter-spacing:.3em;text-align:center;color:var(--ink);background:var(--paper);outline:none;transition:border-color .2s;font-family:'DM Sans',sans-serif}}
input:focus{{border-color:var(--ink)}}
button{{width:100%;margin-top:1.25rem;padding:.9rem;background:var(--ink);color:white;border:none;font-family:'DM Sans',sans-serif;font-size:.9rem;font-weight:500;letter-spacing:.1em;text-transform:uppercase;cursor:pointer;transition:background .2s}}
button:hover{{background:var(--accent)}}
.error{{margin-top:1rem;padding:.75rem;background:#fde8e8;border-left:3px solid var(--accent);color:var(--accent);font-size:.85rem;text-align:center}}
</style>
</head>
<body>
  <div class="card">
    <h1>StoryPi</h1>
    <p class="subtitle">Generador de Historias</p>
    <form method="POST">
      <label for="pin">PIN de acceso</label>
      <input type="password" id="pin" name="pin" maxlength="8" autofocus placeholder="····">
      <button type="submit">Entrar</button>
    </form>
    {error_html}
  </div>
</body>
</html>"""


def render_pagina(perfiles, perfil_activo, perfil_sel, tipo_sel, premisas=None):
    TIPOS  = ['detonantes', 'protagonistas', 'conflictos']
    ICONOS = {'detonantes': '&#9889;', 'protagonistas': '&#128100;', 'conflictos': '&#127744;'}
    LABELS = {'detonantes': 'Detonantes', 'protagonistas': 'Protagonistas', 'conflictos': 'Conflictos'}

    sidebar = ''
    for p in perfiles:
        cls   = 'activo' if p == perfil_sel else ''
        badge = ' <span class="badge">activo</span>' if p == perfil_activo else ''
        sidebar += f'<a href="/perfil/{p}" class="perfil-link {cls}">{p.upper()}{badge}</a>'

    tabs_html = contenido_html = ''

    if perfil_sel:
        for t in TIPOS:
            cls   = 'activo' if t == tipo_sel else ''
            count = len(get_premisas(perfil_sel, t))
            tabs_html += f'<a href="/perfil/{perfil_sel}/{t}" class="tab {cls}">{ICONOS[t]} {LABELS[t]} <span class="count">{count}</span></a>'

        if tipo_sel and premisas is not None:
            items = ''.join([f'<li class="premisa-item"><span class="num">{i+1}</span><span class="texto">{p}</span><button class="btn-borrar" onclick="borrar({i})">✕</button></li>' for i, p in enumerate(premisas)])
            if not items:
                items = '<li class="vacio">No hay premisas todavia. Anade la primera!</li>'
            contenido_html = f"""
            <div class="premisas-panel">
              <div class="panel-header">
                <h2>{ICONOS[tipo_sel]} {LABELS[tipo_sel]} <span class="muted">- {perfil_sel.upper()}</span></h2>
                <span class="total">{len(premisas)} premisas</span>
              </div>
              <ul class="premisas-lista">{items}</ul>
              <div class="anadir-form">
                <h3>Anadir nueva premisa</h3>
                <textarea id="nueva" placeholder="Escribe aqui la nueva premisa..." rows="3"></textarea>
                <button class="btn-anadir" onclick="anadir()">+ Anadir</button>
                <p class="feedback" id="fb"></p>
              </div>
            </div>
            <script>
            async function anadir(){{
              const texto=document.getElementById('nueva').value.trim();
              const fb=document.getElementById('fb');
              if(!texto){{fb.textContent='Escribe algo primero.';fb.className='feedback error';return;}}
              const r=await fetch('/api/anadir_premisa',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{perfil:'{perfil_sel}',tipo:'{tipo_sel}',texto}})}});
              const d=await r.json();
              if(d.ok){{fb.textContent='Anadida. Total: '+d.total;fb.className='feedback ok';document.getElementById('nueva').value='';setTimeout(()=>location.reload(),900);}}
              else{{fb.textContent=d.error;fb.className='feedback error';}}
            }}
            async function borrar(indice){{
              if(!confirm('Borrar esta premisa?')) return;
              const r=await fetch('/api/borrar_premisa',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{perfil:'{perfil_sel}',tipo:'{tipo_sel}',indice}})}});
              const d=await r.json();
              if(d.ok) location.reload();
            }}
            </script>"""
        else:
            contenido_html = '<div class="selecciona">Selecciona un tipo de premisa arriba.</div>'

    opciones = ''.join([f'<option value="{p}" {"selected" if p == perfil_activo else ""}>{p.upper()}</option>' for p in perfiles])
    selector = f"""<div class="perfil-activo-panel">
      <span class="label-activo">Perfil en uso:</span>
      <select id="sel" onchange="cambiar(this.value)">{opciones}</select>
    </div>
    <script>
    async function cambiar(p){{
      const r=await fetch('/api/cambiar_perfil',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{perfil:p}})}});
      const d=await r.json();
      if(d.ok){{const e=document.getElementById('sel');e.style.borderColor='#27ae60';setTimeout(()=>e.style.borderColor='',1500);}}
    }}
    </script>"""

    bienvenida = '' if perfil_sel else '<div class="bienvenida"><h2>Bienvenido a StoryPi</h2><p>Selecciona un perfil en el panel izquierdo.</p></div>'

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>StoryPi</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;1,400&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
:root{{--ink:#1a1a2e;--paper:#f5f0e8;--accent:#c0392b;--green:#27ae60;--muted:#8a8070;--border:#d4c9b0;--white:#fff}}
body{{font-family:'DM Sans',sans-serif;background:var(--paper);color:var(--ink);min-height:100vh;display:flex;flex-direction:column}}
header{{background:var(--ink);color:white;padding:1rem 2rem;display:flex;align-items:center;justify-content:space-between;border-bottom:3px solid var(--accent)}}
.logo{{font-family:'Playfair Display',serif;font-size:1.4rem}}.logo span{{color:var(--accent);font-style:italic}}
.header-right{{display:flex;align-items:center;gap:1.5rem}}
.perfil-activo-panel{{display:flex;align-items:center;gap:.5rem}}
.label-activo{{color:#aaa;text-transform:uppercase;letter-spacing:.05em;font-size:.72rem}}
select{{background:transparent;color:white;border:1px solid #444;padding:.3rem .6rem;font-family:'DM Sans',sans-serif;font-size:.85rem;cursor:pointer;outline:none;transition:border-color .3s}}
select option{{background:var(--ink)}}
.btn-logout{{color:#aaa;text-decoration:none;font-size:.78rem;text-transform:uppercase;letter-spacing:.05em}}
.btn-logout:hover{{color:var(--accent)}}
.main-layout{{display:flex;flex:1}}
aside{{width:220px;background:var(--white);border-right:2px solid var(--border);padding:1.5rem 0;flex-shrink:0}}
.sidebar-title{{font-size:.68rem;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);padding:0 1.25rem;margin-bottom:.75rem}}
.perfil-link{{display:block;padding:.65rem 1.25rem;text-decoration:none;color:var(--ink);font-size:.88rem;font-weight:500;transition:background .15s;border-left:3px solid transparent}}
.perfil-link:hover{{background:var(--paper);border-left-color:var(--border)}}
.perfil-link.activo{{background:var(--paper);border-left-color:var(--accent);color:var(--accent)}}
.badge{{font-size:.62rem;background:var(--green);color:white;padding:.1rem .4rem;margin-left:.4rem;font-weight:400}}
.contenido{{flex:1;padding:2rem;max-width:800px}}
.tabs{{display:flex;gap:.5rem;margin-bottom:1.5rem;flex-wrap:wrap}}
.tab{{text-decoration:none;padding:.5rem 1rem;border:2px solid var(--border);color:var(--muted);font-size:.82rem;font-weight:500;transition:all .15s;display:flex;align-items:center;gap:.4rem;background:white}}
.tab:hover{{border-color:var(--ink);color:var(--ink)}}
.tab.activo{{border-color:var(--ink);background:var(--ink);color:white}}
.count{{background:rgba(255,255,255,.2);padding:.1rem .4rem;font-size:.72rem}}
.tab:not(.activo) .count{{background:var(--paper);color:var(--muted)}}
.premisas-panel{{background:white;border:2px solid var(--border)}}
.panel-header{{padding:1rem 1.5rem;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between}}
.panel-header h2{{font-family:'Playfair Display',serif;font-size:1.2rem;font-weight:400}}
.muted{{color:var(--muted);font-size:.9rem}}
.total{{font-size:.78rem;color:var(--muted);background:var(--paper);padding:.2rem .6rem;border:1px solid var(--border)}}
.premisas-lista{{list-style:none;max-height:360px;overflow-y:auto;padding:.5rem 0}}
.premisa-item{{padding:.6rem 1.5rem;font-size:.88rem;line-height:1.5;border-bottom:1px solid #f0ebe0;display:flex;gap:.75rem;align-items:center}}
.premisa-item:hover{{background:var(--paper)}}
.premisa-item .texto{{flex:1}}
.btn-borrar{{background:none;border:none;color:var(--border);font-size:.8rem;cursor:pointer;padding:.2rem .4rem;transition:color .15s;flex-shrink:0;width:auto;margin:0;letter-spacing:0;text-transform:none}}
.btn-borrar:hover{{color:var(--accent);background:none}}
.num{{font-size:.7rem;color:var(--muted);min-width:1.5rem;text-align:right;flex-shrink:0}}
.vacio{{padding:2rem 1.5rem;color:var(--muted);font-style:italic;font-size:.88rem;text-align:center}}
.anadir-form{{padding:1.25rem 1.5rem;border-top:2px solid var(--border);background:var(--paper)}}
.anadir-form h3{{font-size:.78rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:.75rem;font-weight:500}}
textarea{{width:100%;padding:.75rem 1rem;border:2px solid var(--border);font-family:'DM Sans',sans-serif;font-size:.9rem;color:var(--ink);background:white;resize:vertical;outline:none;transition:border-color .2s;line-height:1.5}}
textarea:focus{{border-color:var(--ink)}}
.btn-anadir{{margin-top:.75rem;padding:.65rem 1.5rem;background:var(--ink);color:white;border:none;font-family:'DM Sans',sans-serif;font-size:.82rem;font-weight:500;letter-spacing:.08em;text-transform:uppercase;cursor:pointer;transition:background .2s}}
.btn-anadir:hover{{background:var(--accent)}}
.feedback{{margin-top:.6rem;font-size:.82rem;min-height:1.2em}}
.feedback.ok{{color:var(--green)}}.feedback.error{{color:var(--accent)}}
.selecciona{{padding:3rem 2rem;color:var(--muted);font-style:italic;text-align:center;font-family:'Playfair Display',serif;font-size:1.1rem}}
.bienvenida{{padding:4rem 2rem;text-align:center}}
.bienvenida h2{{font-family:'Playfair Display',serif;font-size:1.8rem;margin-bottom:.5rem}}
.bienvenida p{{color:var(--muted);font-size:.9rem}}
</style>
</head>
<body>
<header>
  <div class="logo">Story<span>Pi</span></div>
  <div class="header-right">
    {selector}
    <a href="/logout" class="btn-logout">Salir</a>
  </div>
</header>
<div class="main-layout">
  <aside>
    <p class="sidebar-title">Perfiles</p>
    {sidebar or '<p style="padding:0 1.25rem;color:var(--muted);font-size:.82rem">Sin perfiles</p>'}
  </aside>
  <div class="contenido">
    {'<div class="tabs">'+tabs_html+'</div>' if tabs_html else ''}
    {contenido_html or bienvenida}
  </div>
</div>
</body>
</html>"""


class Portal:
    def __init__(self, config):
        self.puerto = config.get('portal', {}).get('puerto', 5000)
        self._hilo  = None

    def iniciar(self):
        self._hilo = threading.Thread(
            target=lambda: app.run(host='0.0.0.0', port=self.puerto, debug=False, use_reloader=False),
            daemon=True
        )
        self._hilo.start()
        print(f"[Portal] Servidor web iniciado en http://0.0.0.0:{self.puerto}")

    def detener(self):
        print("[Portal] Servidor web detenido.")
