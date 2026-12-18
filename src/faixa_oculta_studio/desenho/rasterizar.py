"""Transforma SVG/HTML em PNG, para a conferência visual (pela IA) e para o Julio olhar.

Tenta, nesta ordem, o que já estiver instalado (não instala nada):
1. Playwright para Python (Chromium);
2. Playwright para Node (o mesmo motor que o HyperFrames usa);
3. Chrome/Chromium pela linha de comando (o Chrome do Mac ou o que o HyperFrames baixou);
4. qlmanage (vem no macOS; serve para SVG simples).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..erros import ErroStudio


class ErroRasterizar(ErroStudio):
    pass


def _playwright_python(origem: Path, destino: Path, largura: int, altura: int) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pag = nav.new_page(viewport={"width": largura, "height": altura})
        pag.goto(origem.resolve().as_uri())
        pag.screenshot(path=str(destino))
        nav.close()
    return True


_JS = """const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({viewport:{width:%d,height:%d}});
await p.goto(process.argv[2]); await p.screenshot({path: process.argv[3]}); await b.close(); })();"""


def _playwright_node(origem: Path, destino: Path, largura: int, altura: int) -> bool:
    node = shutil.which("node")
    if not node:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "foto.js"
        script.write_text(_JS % (largura, altura), encoding="utf-8")
        raiz_global = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip() if shutil.which("npm") else ""
        env = {**os.environ, "NODE_PATH": raiz_global}
        r = subprocess.run([node, str(script), origem.resolve().as_uri(), str(destino)], capture_output=True, text=True,
                           env=env, timeout=120)
        return r.returncode == 0 and destino.exists()


def achar_chrome() -> str | None:
    """Um Chrome que funcione sem janela: o instalado no Mac ou o baixado pelo HyperFrames (puppeteer)."""
    candidatos = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        *sorted(map(str, Path.home().glob(".cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell")), reverse=True),
        *sorted(map(str, Path.home().glob(".cache/puppeteer/chrome/*/*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")), reverse=True),
        shutil.which("chromium") or "", shutil.which("google-chrome") or "", "/opt/pw-browsers/chromium",
    ]
    return next((c for c in candidatos if c and Path(c).is_file() and os.access(c, os.X_OK)), None)


def _chrome_cli(origem: Path, destino: Path, largura: int, altura: int) -> bool:
    chrome = achar_chrome()
    if not chrome:
        return False
    r = subprocess.run([chrome, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        f"--window-size={largura},{altura}", "--virtual-time-budget=4000",
                        f"--screenshot={destino.resolve()}", origem.resolve().as_uri()],
                       capture_output=True, text=True, timeout=120)
    return r.returncode == 0 and destino.exists()


def _qlmanage(origem: Path, destino: Path, largura: int, altura: int) -> bool:
    if not shutil.which("qlmanage") or origem.suffix != ".svg":
        return False
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["qlmanage", "-t", "-s", str(max(largura, altura)), "-o", tmp, str(origem)],
                           capture_output=True, text=True, timeout=120)
        gerado = Path(tmp) / (origem.name + ".png")
        if r.returncode == 0 and gerado.exists():
            shutil.copyfile(gerado, destino)
            return True
    return False


MOTORES = (_playwright_python, _playwright_node, _chrome_cli, _qlmanage)


# ---------- rodar uma página e ler o resultado (medição de layout) ----------
# A página escreve o resultado (texto/JSON) em <pre id="fos-saida"> e põe window.__fos_ok = true.

def _ler_playwright_python(pagina: Path, largura: int, altura: int) -> str | None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pag = nav.new_page(viewport={"width": largura, "height": altura})
        pag.goto(pagina.resolve().as_uri())
        pag.wait_for_function("window.__fos_ok === true", timeout=30000)
        texto = pag.inner_text("#fos-saida")
        nav.close()
    return texto


_JS_LER = """const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({viewport:{width:%d,height:%d}});
await p.goto(process.argv[2]); await p.waitForFunction('window.__fos_ok === true', null, {timeout: 30000});
process.stdout.write(await p.innerText('#fos-saida')); await b.close(); })();"""


def _ler_playwright_node(pagina: Path, largura: int, altura: int) -> str | None:
    node = shutil.which("node")
    if not node:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "ler.js"
        script.write_text(_JS_LER % (largura, altura), encoding="utf-8")
        raiz_global = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip() if shutil.which("npm") else ""
        r = subprocess.run([node, str(script), pagina.resolve().as_uri()], capture_output=True, text=True,
                           env={**os.environ, "NODE_PATH": raiz_global}, timeout=120)
        return r.stdout if r.returncode == 0 and r.stdout.strip() else None


def _ler_chrome_cli(pagina: Path, largura: int, altura: int) -> str | None:
    import html as _html

    chrome = achar_chrome()
    if not chrome:
        return None
    r = subprocess.run([chrome, "--headless", "--disable-gpu", "--no-sandbox", f"--window-size={largura},{altura}",
                        "--virtual-time-budget=10000", "--dump-dom", pagina.resolve().as_uri()],
                       capture_output=True, text=True, timeout=120)
    m = re.search(r'<pre id="fos-saida"[^>]*>(.*?)</pre>', r.stdout, re.S)
    return _html.unescape(m.group(1)) if r.returncode == 0 and m and m.group(1).strip() else None


def ler_pagina(pagina: Path, largura: int = 720, altura: int = 1280) -> str:
    """Abre a página num navegador sem janela, espera o script dela terminar e devolve o texto de #fos-saida."""
    for motor in (_ler_playwright_python, _ler_playwright_node, _ler_chrome_cli):
        try:
            texto = motor(pagina, largura, altura)
        except Exception:  # noqa: BLE001 - motor quebrado: tenta o próximo
            continue
        if texto:
            return texto
    raise ErroRasterizar("Não consegui abrir a página para medir as cenas.",
                         "Isso usa o mesmo navegador da conferência; rode 'fos diagnostico'.")


def tamanho_svg(svg: str) -> tuple[int, int] | None:
    m = re.search(r'<svg[^>]*\swidth="(\d+)"[^>]*\sheight="(\d+)"', svg)
    return (int(m.group(1)), int(m.group(2))) if m else None


def para_png(origem: Path, destino: Path, largura: int | None = None, altura: int | None = None) -> Path:
    """Foto do SVG/HTML no tamanho dele (SVG: lê width/height; dá para forçar com largura/altura)."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    pagina = origem
    with tempfile.TemporaryDirectory() as tmp:
        if origem.suffix == ".svg":
            svg = origem.read_text(encoding="utf-8")
            largura, altura = (largura and altura and (largura, altura)) or tamanho_svg(svg) or (1080, 1920)
            # Navegador fotografa melhor o SVG dentro de uma página sem margem.
            pagina = Path(tmp) / "pagina.html"
            pagina.write_text('<!doctype html><html><body style="margin:0">' + svg + "</body></html>", encoding="utf-8")
        largura, altura = largura or 1080, altura or 1920
        for motor in MOTORES:
            try:
                if motor(origem if motor is _qlmanage else pagina, destino, largura, altura):
                    return destino
            except Exception:  # noqa: BLE001 - motor quebrado: tenta o próximo
                continue
    raise ErroRasterizar("Não achei como transformar o desenho em imagem para conferir.",
                         "No Mac isso usa o Chromium do HyperFrames; rode 'fos diagnostico' e me mande o resultado.")
