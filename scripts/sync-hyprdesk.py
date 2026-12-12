#!/usr/bin/env python3
"""Sincroniza el sitio con las releases y el historial de cambios de HyprDesk.

Opciones: --dry-run, --releases archivo.json, --changelog archivo.md
"""

import argparse
import datetime
import html
import json
import os
import pathlib
import re
import sys
import urllib.request
import zoneinfo

REPO = "Besori-Company/HyprDesk"
RAIZ = pathlib.Path(__file__).resolve().parent.parent

# ==================== Lo único que cambia entre las dos webs ====================
CHANGELOG = "docs/CHANGELOG.es.md"
PAGINA_VERSIONES = "pages/hyprdesk-versiones.html"
PAGINA_CATALOGO = "pages/catalogo.html"
DISPONIBLE = "Disponible"
MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()


def formato_fecha(d):
    return f"{d.day} {MESES[d.month - 1]} {d.year}"


# ==================== Lectura ====================
def descargar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "besori-web-sync"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def numero(version):
    return tuple(int(n) for n in version.split("."))


def leer_releases(texto):
    """Releases publicadas, de la más nueva a la más antigua."""
    releases = [r for r in json.loads(texto)
                if not r["draft"] and not r["prerelease"]
                and re.fullmatch(r"v\d+\.\d+\.\d+", r["tag_name"])]
    if not releases:
        sys.exit("error: no hay ninguna release publicada")
    return sorted(releases, key=lambda r: numero(r["tag_name"][1:]), reverse=True)


def leer_changelog(texto):
    """Devuelve {versión: (resumen, [cambios])}."""
    notas = {}
    for bloque in re.split(r"^## ", texto, flags=re.M)[1:]:
        titulo, _, cuerpo = bloque.partition("\n")
        version = titulo.strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            sys.exit(f"error: título no válido en {CHANGELOG}: «## {version}»")
        resumen, cambios = [], []
        for linea in filter(str.strip, cuerpo.splitlines()):
            if re.match(r"\s+[-*] ", linea):
                sys.exit(f"error: la {version} tiene una sublista en {CHANGELOG}")
            if re.match(r"[-*] ", linea):
                cambios.append(linea[2:].strip())
            elif cambios:
                cambios[-1] += " " + linea.strip()
            else:
                resumen.append(linea.strip())
        if not resumen:
            sys.exit(f"error: a la {version} le falta el resumen en {CHANGELOG}")
        notas[version] = (" ".join(resumen), cambios)
    return notas


# ==================== Página de versiones ====================
def a_html(texto):
    texto = html.escape(texto, quote=False)
    texto = re.sub(r"`([^`]+)`", r"<code>\1</code>", texto)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", texto)


def pintar(plantilla, release, nota, abierta=False):
    tag = release["tag_name"]
    publicada = datetime.datetime.fromisoformat(
        release["published_at"].replace("Z", "+00:00"))
    fecha = publicada.astimezone(zoneinfo.ZoneInfo("Europe/Madrid")).date()
    pesos = {a["name"]: f"{round(a['size'] / 1e6)} MB" for a in release["assets"]}
    resumen, cambios = nota

    lista = ""
    if cambios:
        sangria = " " * 24
        lista = (f'{sangria}<ul class="hv-cambios">\n'
                 + "".join(f"{sangria}    <li>{a_html(c)}</li>\n" for c in cambios)
                 + f"{sangria}</ul>\n")

    valores = {
        "TAG": tag,
        "ANCLA": tag.replace(".", "-"),
        "FECHA_ISO": fecha.isoformat(),
        "FECHA": formato_fecha(fecha),
        "RESUMEN": a_html(resumen),
        "CAMBIOS": lista,
        "ABIERTA": " open" if abierta else "",
    }

    def valor(m):
        clave = m.group(1)
        if clave.startswith("PESO "):
            if clave[5:] not in pesos:
                sys.exit(f"error: la release {tag} no tiene {clave[5:]}")
            return pesos[clave[5:]]
        return valores[clave]

    return re.sub(r"\{\{([^}]+)\}\}", valor, plantilla)


def pagina_versiones(texto, releases, notas):
    faltan = [r["tag_name"] for r in releases if r["tag_name"][1:] not in notas]
    if faltan:
        sys.exit(f"error: faltan en {CHANGELOG}: {', '.join(faltan)}")

    plantillas = RAIZ / "scripts/plantillas"
    ultima = (plantillas / "ultima.html").read_text(encoding="utf-8")
    anterior = (plantillas / "anterior.html").read_text(encoding="utf-8")
    bloques = {
        "ultima": pintar(ultima, releases[0], notas[releases[0]["tag_name"][1:]]),
        "anteriores": "\n".join(
            pintar(anterior, r, notas[r["tag_name"][1:]], abierta=i == 0)
            for i, r in enumerate(releases[1:])),
    }
    for nombre, bloque in bloques.items():
        texto, veces = re.subn(
            rf"(<!-- {nombre}:inicio[^\n]*-->\n).*?( *<!-- {nombre}:fin -->)",
            lambda m: m.group(1) + bloque + m.group(2), texto, flags=re.S)
        if veces != 1:
            sys.exit(f"error: marcas «{nombre}» encontradas {veces} veces "
                     f"en {PAGINA_VERSIONES} (se esperaba exactamente 1)")
    return texto


# ==================== Resto del sitio ====================
def reglas(tag, version, pesos, html_hyprdesk):
    """Devuelve {ruta: [(patrón, reemplazo, etiqueta, flags), ...]}."""
    json_ld = (r'("softwareVersion":\s*")[^"]*(")',
               rf'\g<1>{version}\g<2>', "softwareVersion del JSON-LD", 0)

    reglas_hyprdesk = [
        (r'(id="hd-version"[^>]*>)[^<]*(</span>)',
         rf'\g<1>{DISPONIBLE} · {tag}\g<2>', "versión del badge", 0),
        json_ld,
    ]
    for nombre, bytes_ in sorted(pesos.items()):
        if f'<span class="hd-descargas__nombre">{nombre}</span>' not in html_hyprdesk:
            continue
        reglas_hyprdesk.append((
            rf'(<span class="hd-descargas__nombre">{re.escape(nombre)}</span>'
            rf'.*?<span class="hd-descargas__peso">)[^<]*(</span>)',
            rf'\g<1>{round(bytes_ / 1e6)} MB\g<2>', f"peso de {nombre}", re.S))

    return {
        "pages/hyprdesk.html": reglas_hyprdesk,
        PAGINA_VERSIONES: [json_ld],
        PAGINA_CATALOGO: [json_ld],
        "index.html": [json_ld],
        "llms.txt": [(rf'{DISPONIBLE} \(v[^)]*\)',
                      f"{DISPONIBLE} ({tag})", "versión en llms.txt", 0)],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--releases", type=pathlib.Path)
    ap.add_argument("--changelog", type=pathlib.Path)
    args = ap.parse_args()

    releases = leer_releases(
        args.releases.read_text(encoding="utf-8") if args.releases else
        descargar(f"https://api.github.com/repos/{REPO}/releases?per_page=100"))
    notas = leer_changelog(
        args.changelog.read_text(encoding="utf-8") if args.changelog else
        descargar(f"https://raw.githubusercontent.com/{REPO}/main/{CHANGELOG}"))

    tag = releases[0]["tag_name"]
    pesos = {a["name"]: a["size"] for a in releases[0]["assets"]}
    html_hyprdesk = (RAIZ / "pages/hyprdesk.html").read_text(encoding="utf-8")

    pendientes = {}
    for ruta, lista in reglas(tag, tag[1:], pesos, html_hyprdesk).items():
        archivo = RAIZ / ruta
        texto = original = archivo.read_text(encoding="utf-8")

        for patron, reemplazo, etiqueta, flags in lista:
            encontrados = len(re.findall(patron, texto, flags))
            if encontrados != 1:
                sys.exit(f"error: «{etiqueta}» aparece {encontrados} veces "
                         f"en {ruta} (se esperaba exactamente 1)")
            texto = re.sub(patron, reemplazo, texto, count=1, flags=flags)

        if ruta == PAGINA_VERSIONES:
            texto = pagina_versiones(texto, releases, notas)

        if texto != original:
            pendientes[archivo] = texto
            print(f"  {ruta}")

    if not pendientes:
        print(f"Sin cambios: el sitio ya está en {tag}")
        return

    print(f"Actualizado a {tag} (ver arriba)")
    if args.dry_run:
        print("(--dry-run: no se ha escrito nada)")
        return

    for archivo, texto in pendientes.items():
        archivo.write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    main()
