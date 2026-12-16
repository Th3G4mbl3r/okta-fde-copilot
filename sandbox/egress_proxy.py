#!/usr/bin/env python3
"""Outbound proxy: the only way out of a customer container.

Allows HTTPS tunnels to the exact host names given as arguments, on port 443.
Everything else is refused. It sees host names, never the encrypted content.
Standard library only.
"""

import asyncio
import ipaddress
import re
import socket
import sys

PORT = 3128
ALLOW_PRIVATE = False  # Tests only.
REQUEST = re.compile(r"^CONNECT ([A-Za-z0-9.-]{1,253}):(\d{1,5}) HTTP/1\.[01]$")


def log(message):
    print(message, flush=True)


def wanted_host(line, allowed):
    """Return (host, port) if the request is allowed, else None."""
    match = REQUEST.match(line)
    if not match:
        return None
    host, port = match.group(1).lower().rstrip("."), int(match.group(2))
    return (host, port) if host in allowed and port == 443 else None


async def resolve(host, port):
    """Refuse private addresses, so an allowed name cannot reach your network."""
    found = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses = list(dict.fromkeys(item[4][0] for item in found))
    if not ALLOW_PRIVATE:
        addresses = [a for a in addresses if ipaddress.ip_address(a).is_global]
    return addresses


async def relay(reader, writer):
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            writer.write(data)
            await writer.drain()
        if writer.can_write_eof():
            writer.write_eof()
    except OSError:
        writer.close()


async def refuse(writer, status, message):
    log(message)
    writer.write(("HTTP/1.1 %s\r\nContent-Length: 0\r\nConnection: close\r\n\r\n" % status).encode())
    await writer.drain()


async def handle(reader, writer, allowed):
    remote = None
    try:
        head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 15)
        line = head.split(b"\r\n")[0].decode("latin-1")
        target = wanted_host(line, allowed)
        if not target:
            # Log only the host, because a plain HTTP address can hold secrets.
            host = re.sub(r"^\S+ (?:https?://)?([^/\s?]*).*$", r"\1", line)
            return await refuse(writer, "403 Forbidden", "BLOCKED " + re.sub(r"[^A-Za-z0-9.:-]", "?", host)[:200])
        for address in await resolve(*target):
            try:
                remote = await asyncio.wait_for(asyncio.open_connection(address, target[1]), 10)
                break
            except (OSError, asyncio.TimeoutError):
                continue
        if not remote:
            return await refuse(writer, "502 Bad Gateway", "FAILED " + target[0])
        writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
        await writer.drain()
        await asyncio.gather(relay(reader, remote[1]), relay(remote[0], writer))
    except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
        pass
    finally:
        for stream in (writer, remote[1] if remote else None):
            if stream:
                stream.close()


async def serve(allowed, host="0.0.0.0", port=PORT):
    return await asyncio.start_server(lambda r, w: handle(r, w, allowed), host, port, limit=16384)


async def main():
    allowed = {name.lower().rstrip(".") for name in sys.argv[1:]}
    if not allowed:
        sys.exit("no allowed hosts given")
    server = await serve(allowed)
    log("READY")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
