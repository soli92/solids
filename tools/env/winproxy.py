"""winproxy.py — minimal HTTP proxy, listening only on 127.0.0.1, to be run with the Windows Python.

It serves whoever works in WSL: the corporate VPN routes internal hosts only for Windows processes, so
the WSL traffic (Playwright browser, curl, npm) goes through here and leaves through the Windows network.
It is not launched by hand: `tools/env/wsl_proxy.py` starts, stops and checks it, and copies this file
to the Windows temporary folder. Guide: `tools/README-wsl-vpn.md`.

It handles CONNECT (HTTPS, the traffic stays encrypted end-to-end) and plain HTTP requests with an absolute URL.
A plain HTTP connection carries a single request: the proxy asks the server for `Connection: close` and
closes the connection after the response, so a second request of the client to another host does not
end up on the server of the first. The client reopens the connection by itself.
It does not read, store or record the content: the log has only method and destination host.
Standard library only, Python 3.8+.

Usage: python winproxy.py [port]   (default 18765)
"""
import asyncio
import sys
from urllib.parse import urlsplit

DEFAULT_PORT = 18765

# headers that apply only between client and proxy (RFC 9110 §7.6.1): they do not go to the server
HOP_BY_HOP = {b"connection", b"proxy-connection", b"keep-alive"}


def split_hostport(hostport):
    """'host:443' or '[::1]:443' -> ('host', 443); the port is mandatory."""
    parts = urlsplit("//" + hostport)
    if not parts.hostname or parts.port is None:
        raise ValueError("destination without host or port")
    return parts.hostname, parts.port


def rewrite_request(head):
    """Head of a request with an absolute URL -> (host, port, head to forward to the server).

    It works on bytes: the target is not decoded, so non-ASCII bytes reach the server as they are.
    The line becomes relative (`GET /path?query HTTP/1.1`); hop-by-hop headers, including
    Proxy-Connection and those listed in Connection, are not forwarded; `Connection: close` is added.
    """
    lines = head.split(b"\r\n")
    method, target, version = lines[0].split(b" ", 2)
    scheme, sep, rest = target.partition(b"://")
    if not sep or scheme.lower() != b"http":
        raise ValueError("URL not absolute or scheme not http")
    cut = min((i for i in (rest.find(b"/"), rest.find(b"?"), rest.find(b"#")) if i >= 0), default=len(rest))
    hostport, tail = rest[:cut], rest[cut:].split(b"#", 1)[0]
    if not tail.startswith(b"/"):
        tail = b"/" + tail
    parts = urlsplit("//" + hostport.decode("ascii"))
    if not parts.hostname:
        raise ValueError("URL without host")
    host, port = parts.hostname, parts.port or 80

    headers = [h for h in lines[1:] if h]
    drop = set(HOP_BY_HOP)
    for h in headers:
        name, _, value = h.partition(b":")
        if name.strip().lower() == b"connection":
            drop.update(t.strip().lower() for t in value.split(b",") if t.strip())
    kept = [h for h in headers if h.partition(b":")[0].strip().lower() not in drop]
    out = b"\r\n".join([b" ".join((method, tail, version))] + kept + [b"Connection: close"]) + b"\r\n\r\n"
    return host, port, out


def close(writer):
    try:
        writer.close()
    except Exception:
        # deliberate fail-open: the socket may already be closed on the other side
        pass


async def pipe(reader, writer):
    """Copy from reader to writer; at the end of the data close only the write side (half-close), not the socket."""
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            writer.write(data)
            await writer.drain()
        if writer.can_write_eof():
            writer.write_eof()
    except Exception:
        # deliberate fail-open: a connection closed by either side ends only this tunnel
        close(writer)


async def handle(cr, cw):
    try:
        head = await cr.readuntil(b"\r\n\r\n")
    except Exception:
        close(cw)
        return
    try:
        method, target, _ = head.split(b"\r\n", 1)[0].split(b" ", 2)
    except ValueError:
        close(cw)
        return
    method = method.decode("latin-1")
    shown = "?"
    try:
        if method == "CONNECT":
            host, port = split_hostport(target.decode("ascii"))
            shown = f"{host}:{port}"
            ur, uw = await asyncio.wait_for(asyncio.open_connection(host, port), 20)
            cw.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            await cw.drain()
        else:
            host, port, out = rewrite_request(head)
            shown = f"{host}:{port}"
            ur, uw = await asyncio.wait_for(asyncio.open_connection(host, port), 20)
            uw.write(out)
            await uw.drain()
    except Exception as e:
        print(f"errore verso {shown}: {e.__class__.__name__}", flush=True)
        cw.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")
        close(cw)
        return
    print(f"{method} {shown}", flush=True)
    try:
        if method == "CONNECT":
            await asyncio.gather(pipe(cr, uw), pipe(ur, cw))
        else:
            # one request per connection: once the server response is done the client side is closed too
            upload = asyncio.ensure_future(pipe(cr, uw))
            await pipe(ur, cw)
            upload.cancel()
    finally:
        close(uw)
        close(cw)


async def main(port):
    srv = await asyncio.start_server(handle, "127.0.0.1", port)
    print(f"proxy su 127.0.0.1:{port}", flush=True)
    async with srv:
        await srv.serve_forever()


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT))
