"""Verify live credential rotation through the installed host ABI and curl."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
import socket
import ssl
import subprocess
from threading import Event
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic


def pending_handshake(port, directory, identity, transition, pending, resume):
    context = ssl.create_default_context(cafile=str(Path(directory) / "a-root.pem"))
    context.load_verify_locations(cafile=str(Path(directory) / "b-root.pem"))
    context.load_cert_chain(str(Path(directory) / f"{identity}-cert.pem"),
                            str(Path(directory) / f"{identity}-key.pem"))
    context.set_alpn_protocols(["h2"])
    incoming = ssl.MemoryBIO()
    outgoing = ssl.MemoryBIO()
    tls = context.wrap_bio(incoming, outgoing, server_hostname="127.0.0.1")
    with socket.create_connection(("127.0.0.1", port), timeout=4) as peer:
        local_port = peer.getsockname()[1]
        # Separate the initial write from the first read. A fast loopback
        # server can finish a nonblocking SSLSocket handshake in one call.
        try:
            tls.do_handshake()
        except ssl.SSLWantReadError:
            hello = outgoing.read()
            if not hello:
                raise AssertionError("missing initial TLS flight")
            peer.sendall(hello)
        else:
            raise AssertionError("handshake completed without peer input")
        pending.put(local_port)
        if not resume.wait(timeout=5):
            raise TimeoutError(f"rotation did not release handshake on port {local_port}")

        def drive(operation, timeout):
            deadline = monotonic() + timeout
            while True:
                try:
                    result = operation()
                except ssl.SSLWantReadError:
                    need_read = True
                else:
                    need_read = False
                if outgoing.pending:
                    peer.settimeout(remaining(deadline))
                    peer.sendall(outgoing.read())
                if not need_read:
                    return result
                peer.settimeout(remaining(deadline))
                block = peer.recv(16384)
                if block:
                    incoming.write(block)
                else:
                    incoming.write_eof()

        try:
            drive(tls.do_handshake, 4)
            if tls.selected_alpn_protocol() != "h2":
                raise AssertionError("auxiliary peer did not negotiate HTTP/2")
            # TLS 1.3 can report an authentication alert after handshake.
            try:
                if drive(lambda: tls.read(1), 0.2):
                    return local_port, "HTTP/2 data"
            except socket.timeout:
                return local_port, "no alert before read deadline"
            return local_port, "closed"
        except ssl.SSLError as error:
            if transition == "drain" and error.errno == ssl.SSL_ERROR_SYSCALL:
                return local_port, "TLS transport closed during drain"
            if error.reason not in {"TLSV1_ALERT_UNKNOWN_CA", "UNEXPECTED_EOF_WHILE_READING"}:
                raise
            return local_port, error.reason
        except ConnectionError as error:
            return local_port, type(error).__name__


def remaining(deadline):
    seconds = deadline - monotonic()
    if seconds <= 0:
        raise socket.timeout("TLS peer deadline reached")
    return seconds


def signal_failure(future, pending):
    error = future.exception()
    if error is not None:
        pending.put(error)


def rotate_during_handshakes(command, transition, port, directory):
    pending = Queue(maxsize=8)
    resume = Event()
    # Each auxiliary TLS socket stays on its own native thread. The held
    # HTTP/2 exchange is owned by a separate curl process.
    with ThreadPoolExecutor(max_workers=4) as workers:
        handshakes = [
            workers.submit(pending_handshake, port, directory, identity,
                           transition, pending, resume)
            for identity in ("a", "b", "a", "b")
        ]
        for handshake in handshakes:
            handshake.add_done_callback(lambda future: signal_failure(future, pending))
        try:
            ports = set()
            deadline = monotonic() + 5
            for _ in handshakes:
                ready = pending.get(timeout=remaining(deadline))
                if isinstance(ready, BaseException):
                    raise ready
                ports.add(ready)
            if len(ports) != len(handshakes):
                raise AssertionError("auxiliary handshakes must use distinct sockets")
            print(f"{transition}: four initial flights sent on ports {sorted(ports)}")
            command(transition)
        finally:
            resume.set()
        for handshake in handshakes:
            local_port, outcome = handshake.result(timeout=6)
            print(f"{transition} auxiliary TLS port={local_port} {outcome}")


def exercise(fixture, curl, protocol, security, directory):
    with subprocess.Popen(
        [fixture, protocol, security], cwd=directory,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    ) as server:
        try:
            port = int(server.stdout.readline())

            def command(value):
                server.stdin.write(value + "\n")
                server.stdin.flush()
                if server.stdout.readline() != "ok\n":
                    raise AssertionError(f"server did not acknowledge {value}")

            def request(trust, client=None, transition=None, reject=False):
                args = [curl, "-q", "--silent", "--show-error", "--noproxy", "*",
                        "--max-time", "12", "--cacert", f"{trust}-root.pem",
                        "--write-out", "\\n%{http_version} %{http_code}",
                        {"1.1": "--http1.1", "2": "--http2",
                         "3": "--http3-only"}[protocol]]
                if client is not None:
                    args.extend(["--cert", f"{client}-cert.pem",
                                 "--key", f"{client}-key.pem"])
                args.append(f"https://127.0.0.1:{port}/tls")
                with subprocess.Popen(
                    args, cwd=directory, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True,
                ) as peer:
                    try:
                        if not reject:
                            command("hold")
                            if transition is not None:
                                if protocol == "2" and security == "mtls" and transition != "bad-key":
                                    rotate_during_handshakes(command, transition, port, directory)
                                else:
                                    command(transition)
                            if transition in ("bad-key", "keep"):
                                # A new process forces a new connection, including QUIC.
                                identity = "b" if transition == "keep" else "a"
                                other = [arg.replace("a-root.pem", identity + "-root.pem")
                                         .replace("a-cert.pem", identity + "-cert.pem")
                                         .replace("a-key.pem", identity + "-key.pem")
                                         for arg in args]
                                with subprocess.Popen(other, cwd=directory, stdout=subprocess.PIPE,
                                                      stderr=subprocess.PIPE, text=True) as fresh:
                                    try:
                                        command("overlap")
                                        reply, detail = fresh.communicate(timeout=5)
                                        if fresh.returncode or reply != f"new-handshake\n{protocol} 200":
                                            raise AssertionError((transition, reply, detail))
                                    finally:
                                        if fresh.poll() is None:
                                            fresh.kill()
                            command("respond")
                        output, error = peer.communicate(timeout=6)
                        expected = f"rotation-ok\n{protocol} 200"
                        if reject:
                            command("no-request")
                            if (peer.returncode not in {35, 55, 56, 60, 95, 96}
                                    or not output.endswith(" 000")):
                                raise AssertionError(
                                    f"no explicit credential refusal for trust={trust}, "
                                    f"client={client}: exit={peer.returncode}, "
                                    f"{output!r} {error!r}"
                                )
                        elif peer.returncode != 0 or output != expected:
                            raise AssertionError(
                                f"expected {expected!r}, got {output!r}: {error}"
                            )
                        elif transition is not None and protocol == "2" and security == "mtls":
                            command("no-request")
                            print(f"{transition}: held HTTP/2 reply verified and no auxiliary request admitted")
                    finally:
                        if peer.poll() is None:
                            peer.kill()

            mutual = security == "mtls"
            a = "a" if mutual else None
            b = "b" if mutual else None
            command("stale")
            command("bad-key")
            if mutual:
                command("bad-trust")
            request("a", a, transition="bad-key")
            request("a", a, transition="keep")
            request("a", b, reject=True)
            if mutual:
                request("b", a, reject=True)
                request("b", reject=True)
            request("b", b, transition="drain")
            request("b", a, reject=True)
            request("a", a)
            command("finish")
            if server.wait(timeout=5) != 0:
                raise AssertionError("server teardown failed")
        finally:
            if server.poll() is None:
                server.kill()
    print(f"HTTP/{protocol} {security}: rollback, keep and drain passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("curl", type=Path)
    parser.add_argument("protocol", choices=("1.1", "2", "3"))
    parser.add_argument("security", choices=("tls", "mtls"))
    args = parser.parse_args()
    with TemporaryDirectory(prefix="coakka-tls-reload-", dir=Path.cwd()) as directory:
        exercise(str(args.fixture.resolve()), str(args.curl.resolve()),
                 args.protocol, args.security, directory)


if __name__ == "__main__":
    main()
