import socket
import ssl
import sys

# Configuration
HOST = "127.0.0.1"   # Change to server IP for different laptop
PORT = 5000

class ReservationClient:
    def __init__(self):
        self.sock = None
        self.secure_sock = None
        self.connected = False

    def connect(self):
        """Establish secure connection to server"""
        try:
            # SSL (no certificate issues)
            context = ssl._create_unverified_context()

            # Create socket
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

            # Wrap with SSL
            self.secure_sock = context.wrap_socket(
                self.sock,
                server_hostname=HOST
            )

            print(f"[*] Connecting to {HOST}:{PORT}...")
            self.secure_sock.connect((HOST, PORT))

            self.connected = True
            print("[+] Connected successfully!")

            # Receive welcome message
            # Receive "Enter your name:"
            prompt = self.receive_response()
            print(prompt)

            # Send name
            name = input("Enter your name: ")
            self.secure_sock.send((name + "\n").encode())

            # Now receive actual welcome message
            welcome = self.receive_response()
            print(welcome)

            return True

        except ConnectionRefusedError:
            print(f"[!] ERROR: Could not connect to {HOST}:{PORT}")
            print("[!] Make sure the server is running")
            return False

        except Exception as e:
            print(f"[!] Connection error: {e}")
            return False

    def send_command(self, command: str):
        try:
            self.secure_sock.send((command + "\n").encode())
            return True
        except Exception as e:
            print(f"[!] Error sending command: {e}")
            self.connected = False
            return False

    def receive_response(self) -> str:
        try:
            response = self.secure_sock.recv(8192).decode()
            return response.strip()
        except Exception as e:
            print(f"[!] Error receiving response: {e}")
            self.connected = False
            return ""

    def display_menu(self):
        print("""
============================================================
            RESERVATION SYSTEM - MAIN MENU
============================================================
BOOK <seat>      - Book a seat
CANCEL <seat>    - Cancel booking
VIEW             - View all seats
VIEW DETAILED    - View detailed seat info
STATUS <seat>    - Check seat status
MYBOOKINGS       - Your bookings
AVAILABLE        - Available seats
STATS            - Server stats
HELP             - Help
EXIT             - Quit
============================================================
""")

    def run(self):
        if not self.connect():
            return

        self.display_menu()

        while self.connected:
            try:
                cmd = input("Enter command: ").strip()

                if not cmd:
                    continue

                if cmd.upper() == "EXIT":
                    self.send_command("EXIT")
                    break

                if not self.send_command(cmd):
                    break

                response = self.receive_response()
                if response:
                    print("\n" + "-" * 50)
                    print(response)
                    print("-" * 50)
                else:
                    break

            except KeyboardInterrupt:
                print("\n[*] Interrupted")
                break

        self.disconnect()

    def disconnect(self):
        try:
            if self.secure_sock:
                self.secure_sock.close()
            if self.sock:
                self.sock.close()
        except:
            pass

        print("[*] Disconnected")


def main():
    print("=" * 60)
    print("  DISTRIBUTED RESERVATION SYSTEM - CLIENT")
    print("=" * 60)
    print(f"  Target Server: {HOST}:{PORT}")
    print("=" * 60)

    client = ReservationClient()
    client.run()


if __name__ == "__main__":
    main()