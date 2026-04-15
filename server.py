import socket
import ssl
import threading
import uuid
import time
import signal
import sys
from typing import Dict, Tuple

from reservation_manager import ReservationManager

# Configuration
HOST = "0.0.0.0"  # Listen on all network interfaces for cross-system connections
PORT = 5000
MAX_CLIENTS = 100
TIMEOUT = 300  # 5 minutes client timeout

# Global state
manager = ReservationManager()
active_connections: Dict[str, Tuple[socket.socket, str]] = {}
server_running = True

class ClientHandler:
    """Handles individual client connections"""
    
    def __init__(self, conn: socket.socket, addr: Tuple[str, int]):
        self.conn = conn
        self.addr = addr
        self.client_id = str(uuid.uuid4())[:8]
        self.last_activity = time.time()
        self.name = None
        
    def send_response(self, message: str):
        """Send response to client with error handling"""
        try:
            self.conn.send(message.encode() + b"\n")
            self.last_activity = time.time()
        except Exception as e:
            print(f"Error sending to {self.client_id}: {e}")
            raise
    
    def parse_command(self, data: str) -> Tuple[str, str]:
        """Parse client command with validation"""
        parts = data.strip().split(maxsplit=1)
        
        if not parts:
            return "INVALID", ""
        
        command = parts[0].upper()
        args = parts[1] if len(parts) > 1 else ""
        
        return command, args
    
    def handle_book(self, seat_id: str) -> str:
        """Handle BOOK command"""
        if not seat_id:
            return "ERROR: Usage: BOOK <seat_number>"
        
        return manager.book(seat_id, self.client_id, self.name, self.addr[0])
    
    def handle_cancel(self, seat_id: str) -> str:
        """Handle CANCEL command"""
        if not seat_id:
            return "ERROR: Usage: CANCEL <seat_number>"
        
        return manager.cancel(seat_id, self.client_id, self.name)
    
    def handle_status(self, seat_id: str) -> str:
        """Handle STATUS command"""
        if not seat_id:
            return "ERROR: Usage: STATUS <seat_number>"
        
        return manager.status(seat_id)
    
    def handle_view(self, args: str) -> str:
        """Handle VIEW command"""
        detailed = args.strip().upper() == "DETAILED"
        return manager.view(detailed=detailed)
    
    def handle_mybookings(self) -> str:
        """Handle MYBOOKINGS command"""
        return manager.my_bookings(self.client_id)
    
    def handle_available(self) -> str:
        """Handle AVAILABLE command - show only available seats"""
        available = manager.get_available_seats()
        if not available:
            return "No seats available"
        return f"Available seats: {', '.join(sorted(available, key=int))}"
    
    def handle_stats(self) -> str:
        """Handle STATS command - server statistics"""
        return manager.get_statistics()
    
    def get_help_message(self) -> str:
        """Return help message with all commands"""
        return """
╔════════════════════════════════════════════════════════════╗
║           DISTRIBUTED RESERVATION SYSTEM - HELP            ║
╠════════════════════════════════════════════════════════════╣
║ BOOK <seat>      - Book a specific seat                    ║
║ CANCEL <seat>    - Cancel your booking                     ║
║ VIEW             - View all seats (basic)                  ║
║ VIEW DETAILED    - View all seats with booking info        ║
║ STATUS <seat>    - Get detailed status of a seat           ║
║ MYBOOKINGS       - View your active bookings               ║
║ AVAILABLE        - List all available seats                ║
║ STATS            - Show server statistics                  ║
║ HELP             - Show this help message                  ║
║ EXIT             - Disconnect from server                  ║
╠════════════════════════════════════════════════════════════╣
║ Examples:                                                  ║
║   BOOK 5         - Book seat number 5                      ║
║   CANCEL 5       - Cancel seat 5 (if you booked it)        ║
║   STATUS 5       - Check if seat 5 is available            ║
╚════════════════════════════════════════════════════════════╝
"""
    
    def handle_connection(self):
        """Main client handling loop"""
        try:
            # Store connection
            active_connections[self.client_id] = (self.conn, self.addr[0])
            
            # Ask for user name
            self.send_response("Enter your name:")

            try:
                name_input = self.conn.recv(1024).decode().strip()
                if not name_input:
                    self.name = f"Guest_{self.client_id}"
                else:
                    self.name = name_input
            except:
                self.name = f"Guest_{self.client_id}"

            # Send welcome message
            welcome = f"""
╔════════════════════════════════════════════════════════════╗
║      DISTRIBUTED RESERVATION SYSTEM - Connected!           ║
╠════════════════════════════════════════════════════════════╣
║ Your Client ID: {self.client_id:<42}                       ║
║ Server Address: {HOST}:{PORT}                              ║
║ Type 'HELP' for available commands                         ║
╚════════════════════════════════════════════════════════════╝
"""
            self.send_response(welcome)
            
            print(f"[+] Client connected: {self.addr} | ID: {self.client_id} | Name: {self.name}")
            
            while True:
                # Set socket timeout
                self.conn.settimeout(TIMEOUT)
                
                try:
                    data = self.conn.recv(1024).decode().strip()
                except socket.timeout:
                    self.send_response("Connection timeout due to inactivity")
                    break
                
                if not data:
                    break
                
                # Parse command
                command, args = self.parse_command(data)
                
                print(f"[{self.client_id}] Command: {command} {args}")
                
                # Route command to handler
                try:
                    if command == "BOOK":
                        response = self.handle_book(args)
                    elif command == "CANCEL":
                        response = self.handle_cancel(args)
                    elif command == "VIEW":
                        response = self.handle_view(args)
                    elif command == "STATUS":
                        response = self.handle_status(args)
                    elif command == "MYBOOKINGS":
                        response = self.handle_mybookings()
                    elif command == "AVAILABLE":
                        response = self.handle_available()
                    elif command == "STATS":
                        response = self.handle_stats()
                    elif command == "HELP":
                        response = self.get_help_message()
                    elif command == "EXIT":
                        response = "Goodbye! Your session has been terminated."
                        self.send_response(response)
                        break
                    else:
                        response = f"ERROR: Unknown command '{command}'\nType 'HELP' for available commands"
                    
                    self.send_response(response)
                    
                except Exception as e:
                    error_msg = f"ERROR: Failed to process command: {str(e)}"
                    self.send_response(error_msg)
                    print(f"[!] Error handling command from {self.client_id}: {e}")
        
        except Exception as e:
            print(f"[!] Client {self.client_id} error: {e}")
        
        finally:
            # Cleanup
            if self.client_id in active_connections:
                del active_connections[self.client_id]
            
            try:
                self.conn.close()
            except:
                pass
            
            print(f"[-] Client disconnected: {self.addr} | ID: {self.client_id}")


def signal_handler(sig, frame):
    """Handle graceful shutdown"""
    global server_running
    print("\n[*] Shutting down server...")
    server_running = False
    
    # Close all active connections
    for client_id, (conn, _) in list(active_connections.items()):
        try:
            conn.send(b"Server is shutting down...\n")
            conn.close()
        except:
            pass
    
    sys.exit(0)


def start_server():
    """Start the reservation server"""
    global server_running
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create SSL context
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")
        
        # Create server socket
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(MAX_CLIENTS)
        
        # Wrap with SSL
        secure_server = context.wrap_socket(server, server_side=True)
        
        print("=" * 60)
        print("  DISTRIBUTED RESERVATION SYSTEM - SERVER")
        print("=" * 60)
        print(f"  Server started on {HOST}:{PORT}")
        print(f"  Max clients: {MAX_CLIENTS}")
        print(f"  SSL/TLS: Enabled")
        print(f"  Data persistence: Enabled")
        print("=" * 60)
        print("  To connect from another system:")
        print(f"  1. Get this server's IP address")
        print(f"  2. Update HOST in client.py to server's IP")
        print(f"  3. Copy cert.pem to client system")
        print("=" * 60)
        print("  Press Ctrl+C to stop server")
        print("=" * 60)
        
        while server_running:
            try:
                # Set timeout for accept to allow checking server_running
                secure_server.settimeout(1.0)
                
                try:
                    conn, addr = secure_server.accept()
                    
                    # Create and start client handler thread
                    handler = ClientHandler(conn, addr)
                    thread = threading.Thread(
                        target=handler.handle_connection,
                        daemon=True
                    )
                    thread.start()
                    
                except socket.timeout:
                    continue
                
            except Exception as e:
                if server_running:
                    print(f"[!] Error accepting connection: {e}")
    
    except FileNotFoundError:
        print("[!] ERROR: SSL certificates not found!")
        print("[!] Please run: python generate_cert.py")
        sys.exit(1)
    
    except Exception as e:
        print(f"[!] Server error: {e}")
        sys.exit(1)
    
    finally:
        try:
            secure_server.close()
        except:
            pass


if __name__ == "__main__":
    start_server()