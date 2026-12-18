"""Loopback-only HTTP service. Preserve the shared application socket on restart."""
import msvcrt
import threading
from http.server import ThreadingHTTPServer

def guard(root):
    handle=(root/'heartbeat.instance').open('a+b')
    handle.seek(0)
    try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        handle.close()
        raise
    return handle

class Server(ThreadingHTTPServer):
    request_queue_size=128
    allow_reuse_address=False
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(5)
        return sock,addr

def bind(port,handler):
    for p in range(port,min(port+11,65536)):
        try:return Server(('127.0.0.1',p),handler)
        except OSError:continue
    raise OSError('Faixa de portas indisponível')

class Supervisor:
    def __init__(self,server,monitor):
        self.server=server
        self.monitor=monitor
        self.done=threading.Event()
        self.running=False
        self.thread=None
        self.lock=threading.Lock()
        self.requested=threading.Event()

    def start(self):
        with self.lock:
            if self.thread and self.thread.is_alive():return
            self.thread=threading.Thread(target=self.loop,daemon=True)
            self.thread.start()

    def loop(self):
        failures=0
        while not self.done.is_set():
            self.running=True
            try:
                self.server.serve_forever(.15)
                if not self.requested.is_set() and not self.done.is_set():
                    raise RuntimeError('Serviço interrompido')
            except Exception:
                failures+=1
                self.monitor.event(None,'Falha no serviço local')
            finally:self.running=False
            if self.done.is_set():return
            if self.requested.is_set():
                self.requested.clear()
                failures=0
            if failures>3:
                self.monitor.event(None,'Serviço interrompido após três reinícios')
                return
            if failures and self.done.wait(2**(failures-1)):return
            self.monitor.grace('Serviço reiniciado')

    def restart(self):
        if self.running:
            self.requested.set()
            self.server.shutdown()
        else:self.start()

    def close(self):
        self.done.set()
        if self.running:self.server.shutdown()
        if self.thread:self.thread.join(3)
