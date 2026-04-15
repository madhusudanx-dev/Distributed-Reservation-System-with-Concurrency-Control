#!/usr/bin/env python3
"""
Generate SSL certificates for the reservation system

This creates self-signed certificates for development/testing.
For production, use proper CA-signed certificates.
"""

import subprocess
import sys
import os

def generate_certificates():
    """Generate SSL certificate and key"""
    
    print("=" * 60)
    print("  SSL Certificate Generator")
    print("=" * 60)
    
    # Check if openssl is available
    try:
        result = subprocess.run(['openssl', 'version'], 
                              capture_output=True, 
                              text=True)
        print(f"OpenSSL version: {result.stdout.strip()}")
    except FileNotFoundError:
        print("ERROR: OpenSSL not found!")
        print("Please install OpenSSL first.")
        sys.exit(1)
    
    # Check if certificates already exist
    if os.path.exists('cert.pem') or os.path.exists('key.pem'):
        response = input("\nCertificates already exist. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("Cancelled.")
            return
    
    print("\nGenerating self-signed certificate...")
    
    try:
        # Generate certificate
        subprocess.run([
            "openssl",
            "req",
            "-new",
            "-x509",
            "-days",
            "365",
            "-nodes",
            "-out",
            "cert.pem",
            "-keyout",
            "key.pem",
            "-subj",
            "/C=IN/ST=Karnataka/L=Bengaluru/O=ReservationSystem/CN=localhost"
        ], check=True)
        
        print("\n✓ Certificate generated successfully!")
        print("  - cert.pem (certificate)")
        print("  - key.pem (private key)")
        print("\nFor remote connections:")
        print("  Copy cert.pem to the client system")
        print("=" * 60)
        
    except subprocess.CalledProcessError as e:
        print(f"\n✗ Error generating certificate: {e}")
        sys.exit(1)


if __name__ == "__main__":
    generate_certificates()
