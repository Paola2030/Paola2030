"""Servidor local con recarga automática.

Uso:  python servidor.py        (abre http://localhost:8000)
      python servidor.py 5500   (otro puerto)

Sirve los archivos de esta carpeta y recarga el navegador
cada vez que guardas un .html, .css o .js.
"""
import http.server
import os
import socketserver
import sys
import webbrowser

PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
CARPETA = os.path.dirname(os.path.abspath(__file__))
EXTENSIONES = (".html", ".css", ".js")

SCRIPT_RECARGA = b"""
<script>
(() => {
  let ultimo = null;
  setInterval(async () => {
    try {
      const r = await fetch('/__cambios', { cache: 'no-store' });
      const v = await r.text();
      if (ultimo !== null && v !== ultimo) location.reload();
      ultimo = v;
    } catch (e) {}
  }, 500);
})();
</script>
"""


def ultima_modificacion():
    ultimo = 0.0
    for raiz, dirs, archivos in os.walk(CARPETA):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for nombre in archivos:
            if nombre.endswith(EXTENSIONES):
                try:
                    ultimo = max(ultimo, os.path.getmtime(os.path.join(raiz, nombre)))
                except OSError:
                    pass
    return str(ultimo)


class Manejador(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=CARPETA, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path == "/__cambios":
            datos = ultima_modificacion().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
            return

        ruta = self.translate_path(self.path)
        if os.path.isdir(ruta):
            ruta = os.path.join(ruta, "index.html")
        if ruta.endswith(".html") and os.path.isfile(ruta):
            with open(ruta, "rb") as f:
                html = f.read()
            if b"</body>" in html:
                html = html.replace(b"</body>", SCRIPT_RECARGA + b"</body>", 1)
            else:
                html += SCRIPT_RECARGA
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        super().do_GET()

    def log_message(self, formato, *args):
        if "/__cambios" not in self.path:
            super().log_message(formato, *args)


class Servidor(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    url = f"http://localhost:{PUERTO}"
    with Servidor(("127.0.0.1", PUERTO), Manejador) as httpd:
        print(f"Sirviendo {CARPETA}\nAbre {url}  (Ctrl+C para detener)")
        webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")
