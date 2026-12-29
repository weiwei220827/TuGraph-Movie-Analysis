"""Bidirectional TCP/Unix forwarding for the loopback-only homework service."""
import argparse
import os
import socket
import threading
try:
 from socketserver import ThreadingTCPServer, ThreadingMixIn, UnixStreamServer, BaseRequestHandler
except ImportError:
 from SocketServer import ThreadingTCPServer, ThreadingMixIn, UnixStreamServer, BaseRequestHandler

def relay(source,dest):
 try:
  while True:
   block=source.recv(65536)
   if not block:break
   dest.sendall(block)
 except OSError:
  pass
 finally:
  try:dest.shutdown(socket.SHUT_WR)
  except OSError:pass

def handler(family,address):
 class Forward(BaseRequestHandler):
  def handle(self):
   remote=socket.socket(family,socket.SOCK_STREAM)
   try:
    remote.settimeout(5)
    remote.connect(address)
    remote.settimeout(None)
    down=threading.Thread(target=relay,args=(remote,self.request))
    down.daemon=True
    down.start()
    relay(self.request,remote)
    down.join(timeout=4)
   finally:remote.close()
 return Forward

class ThreadedUnix(ThreadingMixIn,UnixStreamServer):
 daemon_threads=True

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('direction',choices=['tcp-to-unix','unix-to-tcp'])
 parser.add_argument('port',type=int)
 parser.add_argument('path')
 args=parser.parse_args()
 tcp=('127.0.0.1',args.port)
 if args.direction=='tcp-to-unix':
  ThreadingTCPServer.allow_reuse_address=True
  server=ThreadingTCPServer(tcp,handler(socket.AF_UNIX,args.path))
 else:
  if os.path.exists(args.path):os.unlink(args.path)
  server=ThreadedUnix(args.path,handler(socket.AF_INET,tcp))
  os.chmod(args.path,0o666)
 server.serve_forever()

if __name__=='__main__':main()

