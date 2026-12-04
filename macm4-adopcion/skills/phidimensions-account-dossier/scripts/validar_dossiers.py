# -*- coding: utf-8 -*-
"""Valida completitud de los dossiers .docx de una carpeta de cuentas.
Uso: python3 validar_dossiers.py <carpeta_base>
Revisa: 10 secciones, tabla de ejecutivos (sec 7) y tabla de contactos (sec 8)
con decisor principal contactable (email y/o telefono real)."""
import glob, os, sys
from docx import Document

BASE = sys.argv[1] if len(sys.argv) > 1 else '.'
SEC = ['1. Resumen','2. Identif','3. Situac','4. Estatus','5. Stack','6. Triangu','7. Mapa','8. Puntos','9. Plan','10. Fuentes']

def real_email(v):
    return ('@' in v and 'inferido' not in v.lower() and 'sin email' not in v.lower() and 'dispone' not in v.lower() and 'formato' not in v.lower())

def real_phone(v):
    return any(c.isdigit() for c in v) and 'pendiente' not in v.lower()

files = sorted(glob.glob(os.path.join(BASE, '**', '*.docx'), recursive=True))
print('Dossiers:', len(files))
for f in files:
    d = Document(f); paras = [p.text for p in d.paragraphs]
    secs = sum(1 for s in SEC if any(s in p for p in paras))
    ctab = etab = None
    for t in d.tables:
        h = [c.text.strip() for c in t.rows[0].cells]
        if 'Email' in h and ('Telefono' in h or 'Teléfono' in h): ctab = t
        if h[:1] == ['Persona'] and 'LinkedIn' in h and 'Email' not in h: etab = t
    flags = []
    if secs < 10: flags.append('faltan-secs:%d' % secs)
    if not etab: flags.append('SIN-MAPA-EJECUTIVOS')
    if not ctab or len(ctab.rows) < 2:
        flags.append('SIN-TABLA-CONTACTO')
    else:
        r = [c.text.strip() for c in ctab.rows[1].cells]
        if 'identificar' in r[0].lower() or 'por capturar' in r[0].lower(): flags.append('PRIMARIO-SIN-DECISOR')
        if not (real_email(r[1]) or real_phone(r[2])): flags.append('PRIMARIO-SIN-CONTACTO')
    print(os.path.basename(f).ljust(34), 'OK' if not flags else ' | '.join(flags))
