"""Open a fresh loopback session. Close the terminal to stop it."""
import webbrowser
from app import server, startup


def main():
    with server(0, model=startup()) as session:
        url = f"http://127.0.0.1:{session.server_port}/"
        print("TrustMesh is running at", url, flush=True)
        webbrowser.open_new_tab(url)
        try:
            session.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
