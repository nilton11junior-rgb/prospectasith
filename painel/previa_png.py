"""PNG da prévia: tenta Chrome/Chromium/Edge em modo headless; se não houver, desenha um cartão com a biblioteca padrão."""
import os, shutil, struct, subprocess, tempfile, zlib


def _fontes():
    # 5x7, bit 4 = coluna esquerda. Caracteres extras de português mapeados abaixo.
    raw = {
        " ": [0, 0, 0, 0, 0, 0, 0],
        "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
        "C": [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
        "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
        "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
        "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
        "G": [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0E],
        "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
        "J": [0x01, 0x01, 0x01, 0x01, 0x11, 0x11, 0x0E],
        "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
        "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
        "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
        "N": [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
        "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
        "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
        "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
        "S": [0x0E, 0x11, 0x10, 0x0E, 0x01, 0x11, 0x0E],
        "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
        "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
        "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
        "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
        "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
        "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
        "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
        "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
        "2": [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F],
        "3": [0x1F, 0x01, 0x02, 0x06, 0x01, 0x11, 0x0E],
        "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
        "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
        "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
        "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
        "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
        "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
        ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x04],
        ",": [0x00, 0x00, 0x00, 0x00, 0x00, 0x04, 0x08],
        "-": [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
        "+": [0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00],
        "*": [0x00, 0x15, 0x0E, 0x1F, 0x0E, 0x15, 0x00],
        "/": [0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10],
        ":": [0x00, 0x04, 0x00, 0x00, 0x00, 0x04, 0x00],
        "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04],
        "?": [0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04],
        "&": [0x0C, 0x12, 0x0C, 0x15, 0x12, 0x12, 0x0D],
        "'": [0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00],
    }
    extra = {"Á": "A", "À": "A", "Â": "A", "Ã": "A", "Ä": "A",
             "É": "E", "Ê": "E", "Í": "I", "Ó": "O", "Ô": "O", "Õ": "O",
             "Ú": "U", "Ü": "U", "Ç": "C", "Ñ": "N"}
    for k, v in extra.items():
        raw[k] = raw[v]
    for ch, rows in list(raw.items()):
        if ch.isalpha() and ch.upper() in raw and ch.lower() not in raw:
            raw[ch.lower()] = raw[ch.upper()]
    return raw


_FONT = _fontes()


def _png(pixels, largura, altura):
    def chunk(tipo, data):
        crc = zlib.crc32(tipo + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tipo + data + struct.pack(">I", crc)

    linhas = b"".join(b"\x00" + bytes(pixels[y * largura * 3:(y + 1) * largura * 3]) for y in range(altura))
    ihdr = struct.pack(">IIBBBBB", largura, altura, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(linhas, 9)) + chunk(b"IEND", b"")


def _pintar(buf, w, h, x, y, tw, th, cor):
    r, g, b = cor
    for yy in range(max(0, y), min(h, y + th)):
        i = (yy * w + max(0, x)) * 3
        for xx in range(max(0, x), min(w, x + tw)):
            buf[i:i + 3] = r, g, b
            i += 3


def _texto(buf, w, h, x, y, texto, cor, escala=3):
    cx = x
    for ch in texto:
        glifo = _FONT.get(ch) or _FONT.get(ch.upper()) or _FONT.get("?")
        for row, bits in enumerate(glifo):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    _pintar(buf, w, h, cx + col * escala, y + row * escala, escala, escala, cor)
        cx += 6 * escala
        if cx > w - 8:
            break
    return cx


def cartao(caminho, nome, nicho, nota, cidade, avaliacoes=0):
    """Cartão PNG (stdlib) usado quando não há navegador para fotografar o HTML."""
    w, h = 390, 700
    buf = bytearray([0xF4, 0xF1, 0xFB]) * (w * h)
    _pintar(buf, w, h, 0, 0, w, 150, (24, 16, 40))
    _texto(buf, w, h, 24, 28, "SITH.IA  PREVIA", (232, 220, 255), 3)
    _texto(buf, w, h, 24, 68, "Nao enviado automaticamente", (180, 168, 200), 2)
    linhas, atual = [], ""
    for pal in (nome or "Empresa").split():
        teste = (atual + " " + pal).strip()
        if len(teste) > 22 and atual:
            linhas.append(atual)
            atual = pal
        else:
            atual = teste
    if atual:
        linhas.append(atual)
    y = 180
    for linha in linhas[:3]:
        _texto(buf, w, h, 24, y, linha[:22], (32, 20, 56), 4)
        y += 36
    _texto(buf, w, h, 24, y + 8, (nicho or "Servicos")[:28], (80, 64, 110), 3)
    y += 44
    _texto(buf, w, h, 24, y, (cidade or "")[:28], (80, 64, 110), 3)
    y += 50
    if nota:
        aval = f"({avaliacoes} av.)" if avaliacoes else ""
        _texto(buf, w, h, 24, y, f"* {str(nota).replace('.', ',')}  {aval}"[:28], (160, 110, 30), 3)
    _pintar(buf, w, h, 24, 580, 342, 64, (110, 70, 200))
    _texto(buf, w, h, 70, 600, "Falar no WhatsApp", (255, 255, 255), 3)
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(_png(buf, w, h))
    return caminho


def binario_chrome():
    env = os.environ.get("PROSPECTA_CHROME") or os.environ.get("CHROME_BIN")
    candidatos = [env] if env else []
    for nome in ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser",
                 "msedge", "chrome", "Google Chrome"):
        candidatos.append(shutil.which(nome))
    home = os.path.expanduser("~")
    candidatos += [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        os.path.join(home, r"AppData\Local\Google\Chrome\Application\chrome.exe"),
    ]
    vistos = set()
    for c in candidatos:
        if c and c not in vistos and os.path.isfile(c) and os.access(c, os.X_OK if os.name != "nt" else os.F_OK):
            vistos.add(c)
            return c
    return None


def fotografar_html(html_path, png_path, timeout=25):
    """Tira print do HTML com Chrome/Edge headless. Devolve True se o PNG foi gerado pelo navegador."""
    chrome = binario_chrome()
    if not chrome:
        return False
    html_path = os.path.abspath(html_path)
    png_path = os.path.abspath(png_path)
    uri = "file:///" + html_path.replace("\\", "/")
    with tempfile.TemporaryDirectory(prefix="prospecta-chrome-") as perfil:
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
               f"--user-data-dir={perfil}", "--window-size=390,844", f"--screenshot={png_path}", uri]
        try:
            subprocess.run(cmd, check=True, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            return False
    return os.path.isfile(png_path) and os.path.getsize(png_path) > 32
