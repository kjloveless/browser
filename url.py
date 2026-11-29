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
            return bytes(body)

        chunk = resp.read(size)
        if len(chunk) != size or resp.read(2) != b"\r\n":
            raise ValueError("incomplete http chunk")
        body.extend(chunk)

class URL:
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
        if self.scheme == "file":
            file = open(self.host, "r")
            content = file.read()
            file.close()
            return content

        s = socket.socket(
            family=socket.AF_INET,
            type=socket.SOCK_STREAM,
            proto=socket.IPPROTO_TCP,
        )
        s.connect((self.host, self.port))

        if self.scheme == "https":
            ctx = ssl.create_default_context()
            s = ctx.wrap_socket(s, server_hostname=self.host)
        req = "GET {} HTTP/1.1\r\n".format(self.path)
        req += "Host: {}\r\n".format(self.host)
        req += "Connection: close\r\n"
        req += "User-Agent: aurora\r\n"
        req += "Accept-Encoding: gzip\r\n"
        req += "\r\n"
        s.send(req.encode("utf8"))

        resp = s.makefile("rb")
        statusline = resp.readline().decode("latin-1")
        version, status, explanation = statusline.split(" ", 2)

        resp_headers = {}
        while True:
            line = resp.readline()
            if line == b"\r\n": break
            header, value = line.decode("latin-1").split(":", 1)
            resp_headers[header.casefold()] = value.strip()

        transfer = resp_headers.get("transfer-encoding", "").lower()
        if transfer == "chunked":
            body = read_chunked(resp)
        elif not transfer:
            body = resp.read()
        else:
            raise ValueError(f"unsupported transfer encoding: {transfer}")

        encoding = resp_headers.get("content-encoding", "identity").lower()
        if encoding == "gzip":
            body = gzip.decompress(body)
        elif encoding != "identity":
            raise ValueError(f"unsupported content encoding: {encoding}")

        s.close()
        resp.close()
        return body.decode("utf8")
