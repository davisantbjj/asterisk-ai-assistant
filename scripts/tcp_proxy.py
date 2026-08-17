"""
Proxy TCP simples que escuta em 0.0.0.0:5060
e redireciona para 127.0.0.1:15060 (Docker/Asterisk).
Roda direto no Windows, sem depender de netsh portproxy.
"""
import socket
import threading
import sys

LISTEN_HOST = "0.0.0.0"
LISTEN_PORT = 5060
TARGET_HOST = "127.0.0.1"
TARGET_PORT = 15060

def forward(src, dst):
    try:
        while True:
            data = src.recv(4096)
            if not data:
                break
            dst.sendall(data)
    except:
        pass
    finally:
        src.close()
        dst.close()

def handle_client(client_sock):
    try:
        target_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        target_sock.connect((TARGET_HOST, TARGET_PORT))
        t1 = threading.Thread(target=forward, args=(client_sock, target_sock), daemon=True)
        t2 = threading.Thread(target=forward, args=(target_sock, client_sock), daemon=True)
        t1.start()
        t2.start()
        t1.join()
        t2.join()
    except Exception as e:
        print(f"Erro: {e}")
        client_sock.close()

def main():
    # Remove portproxy antigo se existir
    import subprocess
    subprocess.run(["netsh", "interface", "portproxy", "reset"], capture_output=True)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((LISTEN_HOST, LISTEN_PORT))
    server.listen(5)
    print(f"Proxy TCP rodando: {LISTEN_HOST}:{LISTEN_PORT} -> {TARGET_HOST}:{TARGET_PORT}")
    print("Aguardando conexoes do Linphone...")

    try:
        while True:
            client_sock, addr = server.accept()
            print(f"Conexao recebida de {addr[0]}:{addr[1]}")
            t = threading.Thread(target=handle_client, args=(client_sock,), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("Proxy encerrado.")
        server.close()

if __name__ == "__main__":
    main()
