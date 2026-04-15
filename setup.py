#!/usr/bin/env python3
"""
Quick Setup Script for Distributed Reservation System

This script helps you set up and run the system quickly.
"""

import os
import sys
import subprocess
import platform

def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)

def check_python_version():
    """Check if Python version is compatible"""
    print_header("Checking Python Version")
    
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print("❌ ERROR: Python 3.7 or higher required!")
        return False
    
    print("✓ Python version is compatible")
    return True

def check_openssl():
    """Check if OpenSSL is available"""
    print_header("Checking OpenSSL")
    
    try:
        result = subprocess.run(['openssl', 'version'], 
                              capture_output=True, 
                              text=True)
        print(f"OpenSSL: {result.stdout.strip()}")
        print("✓ OpenSSL is installed")
        return True
    except FileNotFoundError:
        print("❌ OpenSSL not found!")
        print("\nPlease install OpenSSL:")
        
        system = platform.system()
        if system == "Windows":
            print("  Windows: Download from https://slproweb.com/products/Win32OpenSSL.html")
        elif system == "Darwin":
            print("  macOS: brew install openssl")
        elif system == "Linux":
            print("  Linux: sudo apt-get install openssl (Debian/Ubuntu)")
            print("         sudo yum install openssl (CentOS/RHEL)")
        
        return False

def generate_certificates():
    """Generate SSL certificates"""
    print_header("Generating SSL Certificates")
    
    if os.path.exists('cert.pem') and os.path.exists('key.pem'):
        print("Certificates already exist!")
        response = input("Regenerate? (y/n): ").strip().lower()
        if response != 'y':
            print("Using existing certificates")
            return True
    
    try:
        subprocess.run(['python', 'generate_cert.py'], check=True)
        print("✓ Certificates generated successfully")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to generate certificates")
        return False

def get_ip_address():
    """Get local IP address"""
    import socket
    try:
        # Create a socket to get local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def show_connection_info():
    """Display connection information"""
    print_header("Connection Information")
    
    ip = get_ip_address()
    
    print(f"\n📍 Server IP Address: {ip}")
    print(f"📍 Server Port: 5000")
    print("\n📝 To connect from another system:")
    print(f"   1. Edit client.py")
    print(f"   2. Change HOST = '127.0.0.1' to HOST = '{ip}'")
    print(f"   3. (Optional) Copy cert.pem to client system")
    print(f"   4. Run client.py on that system")

def show_menu():
    """Display main menu"""
    print_header("Distributed Reservation System - Setup")
    
    print("\nWhat would you like to do?\n")
    print("1. Complete Setup (recommended for first time)")
    print("2. Generate Certificates Only")
    print("3. Start Server")
    print("4. Start Client")
    print("5. Run Tests")
    print("6. Show Connection Info")
    print("7. Exit")
    
    return input("\nEnter choice (1-7): ").strip()

def complete_setup():
    """Run complete setup"""
    print_header("Complete Setup")
    
    if not check_python_version():
        return False
    
    if not check_openssl():
        return False
    
    if not generate_certificates():
        return False
    
    show_connection_info()
    
    print("\n✓ Setup complete!")
    print("\nNext steps:")
    print("  1. Run 'python server.py' to start the server")
    print("  2. Run 'python client.py' to connect as a client")
    print("  3. Run 'python stress_test.py' to run tests")
    
    return True

def start_server():
    """Start the server"""
    print_header("Starting Server")
    
    if not os.path.exists('cert.pem') or not os.path.exists('key.pem'):
        print("❌ Certificates not found!")
        print("Please run setup first (option 1)")
        return
    
    print("\nStarting server... (Press Ctrl+C to stop)")
    try:
        subprocess.run(['python', 'server.py'])
    except KeyboardInterrupt:
        print("\n\nServer stopped")

def start_client():
    """Start the client"""
    print_header("Starting Client")
    
    print("\nStarting client... (Type EXIT to disconnect)")
    try:
        subprocess.run(['python', 'client.py'])
    except KeyboardInterrupt:
        print("\n\nClient stopped")

def run_tests():
    """Run stress tests"""
    print_header("Running Tests")
    
    print("\nMake sure the server is running first!")
    response = input("Is the server running? (y/n): ").strip().lower()
    
    if response != 'y':
        print("Please start the server first (option 3)")
        return
    
    print("\nRunning stress tests...")
    try:
        subprocess.run(['python', 'stress_test.py'])
    except KeyboardInterrupt:
        print("\n\nTests interrupted")

def main():
    """Main entry point"""
    while True:
        choice = show_menu()
        
        if choice == '1':
            complete_setup()
            input("\nPress Enter to continue...")
        
        elif choice == '2':
            if check_openssl():
                generate_certificates()
            input("\nPress Enter to continue...")
        
        elif choice == '3':
            start_server()
            input("\nPress Enter to continue...")
        
        elif choice == '4':
            start_client()
            input("\nPress Enter to continue...")
        
        elif choice == '5':
            run_tests()
            input("\nPress Enter to continue...")
        
        elif choice == '6':
            show_connection_info()
            input("\nPress Enter to continue...")
        
        elif choice == '7':
            print("\nGoodbye!")
            break
        
        else:
            print("\n❌ Invalid choice! Please enter 1-7")
            input("\nPress Enter to continue...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nExiting...")
        sys.exit(0)
