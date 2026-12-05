import socket
import ssl
import gzip

def read_chunked(resp):
    body = bytearray()
    while True:
        line = resp.readline()
        size = line.split(b";", 1)[0].strip()

        if not size or any(c not in b"0123456789abcdefABCDEF" for c in size):
            raise ValueError("invalid http chunk size")

        size = int(size, 16)
        if size == 0:
            while True:
                trailer = resp.readline()
                if trailer == b"\r\n":
                    return bytes(body)
                if not trailer:
                    raise EOFError("connection closed during chunk trailers")

        chunk = resp.read(size)
        if len(chunk) != size or resp.read(2) != b"\r\n":
            raise ValueError("incomplete http chunk")
        body.extend(chunk)

class URL:
    connections = {}

    def open_connection(self):
        s = socket.create_connection((self.host, self.port))
        try:
            if self.scheme == "https":
                ctx = ssl.create_default_context()
                s = ctx.wrap_socket(s, server_hostname=self.host)
            return s, s.makefile("rb")
        except Exception:
            s.close()
            raise

    def __init__(self, url):
        self.scheme, url = url.split("://", 1)
        assert self.scheme in ["http", "https", "file"]

        if "/" not in url:
            url = url + "/"
        self.host, url = url.split("/", 1)
        self.path = "/" + url
        if self.scheme == "http":
            self.port = 80
        elif self.scheme == "https":
            self.port = 443

        if ":" in self.host:
            self.host, port = self.host.split(":", 1)
            self.port = int(port)

    def __str__(self):
        if self.scheme == "file":
            return "file://" + self.host
        
        port_part = ":" + str(self.port)
        if self.scheme == "https" and self.port == 443:
            port_part = ""
        if self.scheme == "http" and self.port == 80:
            port_part = ""
        return self.scheme + "://" + self.host + port_part + self.path


    def resolve(self, url):
        if "://" in url: return URL(url)
        if not url.startswith("/"):
            dir, _ = self.path.rsplit("/", 1)
            while url.startswith("../"):
                _, url = url.split("/", 1)
                if "/" in dir:
                    dir, _ = dir.rsplit("/", 1)
            url = dir + "/" + url
        if url.startswith("//"):
            return URL(self.scheme + ":" + url)
        else:
            return URL(self.scheme + "://" + self.host + \
                    ":" + str(self.port) + url)
    
    def request(self):
        _, body = self.request_with_url()
        return body

    def request_with_url(self):
        current = self
        max_redirects = 10

        for redirects in range(max_redirects + 1):
            body, location = current._request_once()
            if location is None:
                return current, body

            if redirects == max_redirects:
                raise ValueError(f"too many redirects (limit {max_redirects}")

            target = current.resolve(location)
            if target.scheme not in ("http", "https"):
                raise ValueError(f"unsupported redirect scheme: {target.scheme}")
            current = target

    def _request_once(self):
        if self.scheme == "file":
            file = open(self.host, "r")
            content = file.read()
            file.close()
            return content, None

        key = (self.scheme, self.host.lower(), self.port)
        connection = self.connections.pop(key, None)

        default_port = 443 if self.scheme == "https" else 80
        host = self.host if self.port == default_port else f"{self.host}:{self.port}"
        req = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {host}\r\n"
            "Connection: keep-alive\r\n"
            "User-Agent: aurora/0.0.1\r\n"
            "Accept-Encoding: gzip\r\n"
            "\r\n"
        ).encode("utf8")
        
        while True:
            reused = connection is not None
            s, resp = connection if reused else self.open_connection()
            try:
                s.sendall(req)
                statusline = resp.readline()
                if not statusline:
                    raise EOFError("connection closed before http status")
                break
            except (OSError, EOFError):
                resp.close()
                s.close()
                if not reused:
                    raise
                connection = None

        keep_alive = False
        try:
            version, status, *_ = statusline.decode("latin-1").split()
            resp_headers = {}
            while True:
                line = resp.readline()
                if line == b"\r\n": break
                if not line: raise EOFError("connection closed during http headers")

                header, value = line.decode("latin-1").split(":", 1)
                resp_headers[header.casefold()] = value.strip()

            options = {
                    token.strip().lower()
                    for token in resp_headers.get("connection", "").split(",")
            }
            reusable = version == "HTTP/1.1" and "close" not in options
            transfer = resp_headers.get("transfer-encoding", "").lower()

            if status in ("204", "304"):
                body = b""
            elif transfer == "chunked":
                body = read_chunked(resp)
            elif transfer:
                raise ValueError(f"unsupported transfer encoding: {transfer}")
            elif "content-length" in resp_headers:
                length = resp_headers["content-length"]
                if not length.isascii() or not length.isdecimal():
                    raise ValueError(f"invalid content length: {length}")
                size = int(length)
                body = resp.read(size)
                if len(body) != size:
                    raise EOFError("connection closed before the full body arrived")
            else:
                body = resp.read()
                reusable = False
            keep_alive = reusable
        finally:
            if keep_alive:
                self.connections[key] = (s, resp)
            else:
                resp.close()
                s.close()

        location = resp_headers.get("location")
        if status in ("301", "302", "303", "307", "308") and location:
            return None, location
        
        encoding = resp_headers.get("content-encoding", "identity").lower()
        if encoding == "gzip":
            body = gzip.decompress(body)
        elif encoding != "identity":
            raise ValueError(f"unsupported content encoding: {encoding}")

        return body.decode("utf8"), None
