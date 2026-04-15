#!/usr/bin/env python3
"""
Stress Test for Distributed Reservation System

Tests:
1. Concurrent bookings to same seat (double-booking prevention)
2. High load with many concurrent clients
3. Cancel operations under load
4. Mixed operations (book, cancel, view)
5. Race conditions and deadlock detection
"""

import socket
import ssl
import threading
import time
import random
from typing import List, Dict
from collections import defaultdict

HOST = "127.0.0.1"
PORT = 5000

class StressTestClient:
    """Simulated client for stress testing"""
    
    def __init__(self, client_id: int):
        self.client_id = client_id
        self.name = f"TestClient_{client_id}"
        self.sock = None
        self.secure_sock = None
        self.results = []
        
    def recv_until_newline(self, timeout=5.0) -> str:
        """Receive response and drain any immediately available trailing bytes."""
        data = b""
        try:
            # Block for first bytes.
            self.secure_sock.settimeout(timeout)
            first = self.secure_sock.recv(4096)
            if not first:
                return ""
            data += first

            # Then quickly drain any remaining bytes from multiline banners/responses.
            self.secure_sock.settimeout(0.05)
            while True:
                chunk = self.secure_sock.recv(4096)
                if not chunk:
                    break
                data += chunk
        except socket.timeout:
            pass
        return data.decode(errors="replace")

    def connect(self) -> bool:
        """Connect to server and complete the name handshake"""
        try:
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.secure_sock = context.wrap_socket(self.sock)
            self.secure_sock.connect((HOST, PORT))
            
            # Step 1: Server asks "Enter your name:"
            prompt = self.recv_until_newline(timeout=5.0)
            if "Enter your name" not in prompt:
                # Unexpected — consume whatever arrived and try anyway
                pass
            
            # Step 2: Send our name
            self.secure_sock.send(self.name.encode() + b"\n")
            
            # Step 3: Receive welcome banner
            self.recv_until_newline(timeout=5.0)
            
            return True
        except Exception as e:
            print(f"Client {self.client_id} connection failed: {e}")
            return False
    
    def send_command(self, command: str) -> str:
        """Send command and get response"""
        try:
            self.secure_sock.send(command.encode() + b"\n")
            response = self.recv_until_newline(timeout=5.0)
            return response
        except Exception as e:
            return f"ERROR: {e}"
    
    def close(self):
        """Close connection"""
        try:
            self.send_command("EXIT")
            self.secure_sock.close()
        except:
            pass


def test_double_booking_prevention():
    """
    TEST 1: Double Booking Prevention
    Multiple clients try to book the same seat simultaneously
    """
    print("\n" + "=" * 60)
    print("TEST 1: Double Booking Prevention")
    print("=" * 60)
    print("Testing: 20 clients trying to book seat #3 simultaneously")
    
    num_clients = 20
    seat_picker = StressTestClient(-1)
    if not seat_picker.connect():
        print("  ✗ FAIL: Could not connect to pick target seat")
        return False
    available = seat_picker.send_command("AVAILABLE")
    seat_picker.close()

    if "Available seats:" not in available:
        print("  ✗ FAIL: No available seats for test")
        return False
    target_seat = available.split("Available seats:", 1)[1].strip().split(",")[0].strip()
    results = []
    results_lock = threading.Lock()
    
    def attempt_booking(client_id):
        client = StressTestClient(client_id)
        if client.connect():
            response = client.send_command(f"BOOK {target_seat}")
            with results_lock:
                results.append({
                    'client_id': client_id,
                    'response': response,
                    'success': 'SUCCESS' in response
                })
            client.close()
        else:
            with results_lock:
                results.append({'client_id': client_id, 'response': 'CONNECT_FAIL', 'success': False})
    
    # Launch all clients simultaneously
    threads = []
    start_time = time.time()
    
    for i in range(num_clients):
        t = threading.Thread(target=attempt_booking, args=(i,))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    end_time = time.time()
    
    # Analyze results
    successful = sum(1 for r in results if r['success'])
    failed = len(results) - successful
    
    print(f"\nResults:")
    print(f"  Total clients: {num_clients}")
    print(f"  Successful bookings: {successful}")
    print(f"  Failed bookings: {failed}")
    print(f"  Time taken: {end_time - start_time:.2f}s")
    
    if successful == 1:
        print("  ✓ PASS: Only 1 booking succeeded (no double booking)")
    else:
        print(f"  ✗ FAIL: {successful} bookings succeeded (double booking detected!)")
    
    return successful == 1


def test_high_load():
    """
    TEST 2: High Load Test
    Many clients performing various operations
    """
    print("\n" + "=" * 60)
    print("TEST 2: High Load Test")
    print("=" * 60)
    print("Testing: 50 clients with random operations")
    
    num_clients = 50
    results = defaultdict(int)
    results_lock = threading.Lock()
    errors = []
    
    def random_operations(client_id):
        client = StressTestClient(client_id)
        if not client.connect():
            with results_lock:
                errors.append(f"Client {client_id}: Connection failed")
            return
        
        operations = [
            f"BOOK {random.randint(1, 20)}",
            "VIEW",
            "AVAILABLE",
            f"STATUS {random.randint(1, 20)}",
            "MYBOOKINGS"
        ]
        
        for _ in range(5):  # Each client does 5 operations
            op = random.choice(operations)
            response = client.send_command(op)
            
            with results_lock:
                if "SUCCESS" in response:
                    results['success'] += 1
                elif "ERROR" in response:
                    results['errors'] += 1
                else:
                    results['other'] += 1
            
            time.sleep(random.uniform(0.01, 0.1))
        
        client.close()
    
    threads = []
    start_time = time.time()
    
    for i in range(num_clients):
        t = threading.Thread(target=random_operations, args=(i,))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    end_time = time.time()
    
    total_ops = sum(results.values())
    
    print(f"\nResults:")
    print(f"  Total clients: {num_clients}")
    print(f"  Total operations: {total_ops}")
    print(f"  Successful: {results['success']}")
    print(f"  Errors: {results['errors']}")
    print(f"  Other responses: {results['other']}")
    print(f"  Connection errors: {len(errors)}")
    print(f"  Time taken: {end_time - start_time:.2f}s")
    print(f"  Ops/second: {total_ops/(end_time - start_time):.2f}")
    
    if len(errors) == 0:
        print("  ✓ PASS: All clients connected successfully")
    else:
        print(f"  ⚠ WARNING: {len(errors)} connection failures")
    
    return len(errors) == 0


def test_concurrent_cancel():
    """
    TEST 3: Concurrent Cancel Test
    One client books a seat, then that same client tries to cancel it
    while other clients simultaneously try (and fail) to cancel it.
    """
    print("\n" + "=" * 60)
    print("TEST 3: Concurrent Cancel Test")
    print("=" * 60)
    print("Testing: Owner cancels booking while others try concurrently")

    picker = StressTestClient(-2)
    if not picker.connect():
        print("  ✗ FAIL: Could not connect to pick target seat")
        return False
    available = picker.send_command("AVAILABLE")
    picker.close()

    if "Available seats:" not in available:
        print("  ✗ FAIL: No available seats for test")
        return False
    target_seat = available.split("Available seats:", 1)[1].strip().split(",")[0].strip()

    # Use a dedicated, known client to book the seat
    booker = StressTestClient(9999)
    if not booker.connect():
        print("  ✗ FAIL: Could not connect to server for initial booking")
        return False

    # Cancel any pre-existing booking on that seat first (best-effort)
    booker.send_command(f"CANCEL {target_seat}")

    booking_response = booker.send_command(f"BOOK {target_seat}")
    print(f"  Initial booking response: {booking_response.strip()}")

    if "SUCCESS" not in booking_response:
        print("  ✗ FAIL: Could not create initial booking")
        booker.close()
        return False

    # Now have multiple non-owner clients try to cancel (all should fail)
    # AND have the owner cancel at the same time
    num_non_owners = 9
    results = []
    results_lock = threading.Lock()

    def non_owner_cancel(client_id):
        client = StressTestClient(client_id)
        if client.connect():
            response = client.send_command(f"CANCEL {target_seat}")
            with results_lock:
                results.append({
                    'client_id': client_id,
                    'owner': False,
                    'response': response,
                    'success': 'SUCCESS' in response
                })
            client.close()

    def owner_cancel():
        response = booker.send_command(f"CANCEL {target_seat}")
        with results_lock:
            results.append({
                'client_id': 9999,
                'owner': True,
                'response': response,
                'success': 'SUCCESS' in response
            })

    threads = []
    for i in range(num_non_owners):
        t = threading.Thread(target=non_owner_cancel, args=(i,))
        threads.append(t)
    owner_thread = threading.Thread(target=owner_cancel)
    threads.append(owner_thread)

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    booker.close()

    owner_results   = [r for r in results if r['owner']]
    nonowner_results = [r for r in results if not r['owner']]

    owner_success    = sum(1 for r in owner_results if r['success'])
    nonowner_success = sum(1 for r in nonowner_results if r['success'])

    print(f"\nResults:")
    print(f"  Owner cancel attempts: {len(owner_results)}  |  Succeeded: {owner_success}")
    print(f"  Non-owner cancel attempts: {len(nonowner_results)}  |  Succeeded: {nonowner_success}")

    passed = (owner_success == 1) and (nonowner_success == 0)
    if passed:
        print("  ✓ PASS: Only the owner could cancel; non-owners were correctly rejected")
    else:
        if owner_success != 1:
            print(f"  ✗ FAIL: Owner cancel succeeded {owner_success} times (expected 1)")
        if nonowner_success != 0:
            print(f"  ✗ FAIL: Non-owner cancel succeeded {nonowner_success} times (expected 0)")

    return passed


def test_booking_race_condition():
    """
    TEST 4: Booking Race Conditions
    Test for race conditions in booking logic
    """
    print("\n" + "=" * 60)
    print("TEST 4: Booking Race Conditions")
    print("=" * 60)
    print("Testing: 5 clients rapidly trying to book all 20 seats")
    
    num_seats = 20
    results = []
    results_lock = threading.Lock()
    
    def rapid_booking(client_id):
        client = StressTestClient(client_id)
        if client.connect():
            for seat in range(1, num_seats + 1):
                response = client.send_command(f"BOOK {seat}")
                with results_lock:
                    results.append({
                        'client': client_id,
                        'seat': seat,
                        'success': 'SUCCESS' in response
                    })
            client.close()
    
    # Launch 5 clients trying to book all seats
    threads = []
    start_time = time.time()
    
    for i in range(5):
        t = threading.Thread(target=rapid_booking, args=(i,))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    end_time = time.time()
    
    # Count successful bookings per seat
    seat_bookings = defaultdict(int)
    for r in results:
        if r['success']:
            seat_bookings[r['seat']] += 1
    
    # Check for double bookings
    double_booked = [seat for seat, count in seat_bookings.items() if count > 1]
    total_successful = sum(seat_bookings.values())

    print(f"\nResults:")
    print(f"  Total booking attempts: {len(results)}")
    print(f"  Successful bookings: {total_successful}")
    print(f"  Unique seats booked: {len(seat_bookings)}")
    print(f"  Time taken: {end_time - start_time:.2f}s")
    
    if double_booked:
        print(f"  ✗ FAIL: Double booking detected on seats: {double_booked}")
        return False
    else:
        print("  ✓ PASS: No double bookings detected")
        return True


def run_all_tests():
    """Run complete test suite"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "STRESS TEST SUITE - START" + " " * 23 + "║")
    print("╚" + "=" * 58 + "╝")
    
    tests = [
        ("Double Booking Prevention", test_double_booking_prevention),
        ("High Load", test_high_load),
        ("Concurrent Cancel", test_concurrent_cancel),
        ("Booking Race Conditions", test_booking_race_condition)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
            time.sleep(1)  # Pause between tests
        except Exception as e:
            print(f"\n✗ Test '{test_name}' crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "TEST SUITE SUMMARY" + " " * 30 + "║")
    print("╠" + "=" * 58 + "╣")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"║  {status}  {test_name:<45} ║")
    
    print("╠" + "=" * 58 + "╣")
    print(f"║  Total: {passed}/{total} tests passed" + " " * (45 - len(f"Total: {passed}/{total} tests passed")) + "║")
    print("╚" + "=" * 58 + "╝")
    
    return passed == total


if __name__ == "__main__":
    print("\nMake sure the server is running before starting tests!")
    input("Press Enter to continue...")
    
    success = run_all_tests()
    
    if success:
        print("\n✓ All tests passed!")
        exit(0)
    else:
        print("\n✗ Some tests failed!")
        exit(1)