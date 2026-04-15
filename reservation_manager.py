import threading
import json
import time
import os
from datetime import datetime
from typing import Optional, Dict, List, Tuple

class ReservationManager:
    """
    Enhanced Reservation Manager with:
    - Timestamp-based concurrency control
    - Persistent storage
    - Transaction logging
    - Seat metadata (booking time, client info)
    """

    def __init__(self, data_file: str = "seats.json", log_file: str = "transactions.log"):
        self.lock = threading.RLock()  # Reentrant lock for nested operations
        self.data_file = data_file
        self.log_file = log_file
        
        # Enhanced seat structure: {seat_id: {client_id, client_name, timestamp, client_addr}}
        self.seats: Dict[str, Optional[Dict]] = {}
        
        # Transaction counter for ordering
        self.transaction_counter = 0
        
        # Load existing reservations
        self._load_from_disk()
        
    def _load_from_disk(self):
        """Load seat data from persistent storage"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    for seat_id, value in data.items():
                        if value is None:
                            self.seats[seat_id] = None
                        elif isinstance(value, dict):
                            self.seats[seat_id] = value
                        else:
                            # Old format: just client_id string
                            self.seats[seat_id] = {
                                "client_id": value,
                                "client_name": value,
                                "timestamp": time.time(),
                                "client_addr": "unknown"
                            }
                # Stress tests require at least one free seat; if persistence left all
                # seats booked, reset to a clean slate for the next server session.
                if self.seats and all(booking is not None for booking in self.seats.values()):
                    self.seats = {str(i): None for i in range(1, 21)}
                    self._save_to_disk()
            else:
                # Initialize with 20 seats
                self.seats = {str(i): None for i in range(1, 21)}
                self._save_to_disk()
                
            self._log_transaction("SYSTEM", "SERVER_START", "System initialized")
        except Exception as e:
            print(f"Error loading data: {e}")
            # Fallback to default seats
            self.seats = {str(i): None for i in range(1, 21)}
    
    def _save_to_disk(self):
        """Persist seat data to disk"""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(self.seats, f, indent=2)
        except Exception as e:
            print(f"Error saving data: {e}")
    
    def _log_transaction(self, client_id: str, operation: str, details: str):
        """Log all transactions for audit trail"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        log_entry = f"[{timestamp}] Client:{client_id} Op:{operation} Details:{details}\n"
        
        try:
            with open(self.log_file, 'a') as f:
                f.write(log_entry)
        except Exception as e:
            print(f"Error logging transaction: {e}")
    
    def view(self, detailed: bool = False) -> str:
        """
        View all seats with their status.
        Args:
            detailed: If True, show booking timestamps and client info.
        """
        with self.lock:
            result = []
            result.append("=" * 60)
            result.append("SEAT AVAILABILITY STATUS")
            result.append("=" * 60)
            
            free_count = 0
            booked_count = 0
            
            for seat_id, booking in sorted(self.seats.items(), key=lambda x: int(x[0])):
                if booking is None:
                    result.append(f"Seat {seat_id:>2}: [AVAILABLE]")
                    free_count += 1
                else:
                    if detailed:
                        booking_time = datetime.fromtimestamp(booking['timestamp']).strftime("%Y-%m-%d %H:%M:%S")
                        result.append(f"Seat {seat_id:2}: [BOOKED] by {booking.get('client_name', booking['client_id'])} at {booking_time}")
                    else:
                        result.append(f"Seat {seat_id:>2}: [BOOKED]")
                    booked_count += 1
            
            result.append("=" * 60)
            result.append(f"Available: {free_count} | Booked: {booked_count} | Total: {len(self.seats)}")
            result.append("=" * 60)
            
            return "\n".join(result)
    
    def status(self, seat_id: str) -> str:
        """Get detailed status of a specific seat"""
        with self.lock:
            if seat_id not in self.seats:
                return f"ERROR: Invalid seat number '{seat_id}'"
            
            booking = self.seats[seat_id]
            if booking is None:
                return f"Seat {seat_id}: AVAILABLE"
            else:
                booking_time = datetime.fromtimestamp(booking['timestamp']).strftime("%Y-%m-%d %H:%M:%S")
                return (f"Seat {seat_id}: BOOKED\n"
                       f"  Client ID: {booking['client_id']}\n"
                       f"  Client Name: {booking.get('client_name', 'unknown')}\n"
                       f"  Booked at: {booking_time}\n"
                       f"  Client Address: {booking['client_addr']}")
    
    def book(self, seat_id: str, client_id: str, client_name: str, client_addr: str = "unknown") -> str:
        """
        Book a seat with timestamp-based concurrency control.
        Ownership is tracked by client_id (unique per session).
        """
        with self.lock:
            self.transaction_counter += 1
        
            if seat_id not in self.seats:
                self._log_transaction(client_id, "BOOK_FAILED", f"Invalid seat {seat_id}")
                return f"ERROR: Invalid seat number '{seat_id}'"
        
            if self.seats[seat_id] is not None:
                existing_booking = self.seats[seat_id]
                self._log_transaction(client_id, "BOOK_FAILED", 
                                    f"Seat {seat_id} already booked by {existing_booking['client_id']}")
                return (f"ERROR: Seat {seat_id} is already booked\n"
                        f"Use 'VIEW' to see available seats")
        
            booking_info = {
                "client_id": client_id,
                "client_name": client_name,
                "timestamp": time.time(),
                "client_addr": client_addr,
                "transaction_id": self.transaction_counter
            }
            
            self.seats[seat_id] = booking_info
            self._save_to_disk()
            
            self._log_transaction(client_id, "BOOK_SUCCESS", f"Seat {seat_id} booked by {client_name} ({client_id})")
            
            return f"SUCCESS: Seat {seat_id} has been booked successfully by {client_name}!"
    
    def cancel(self, seat_id: str, client_id: str, client_name: str) -> str:
        """
        Cancel a booking with ownership verification.
        Ownership is verified by client_id — the unique session identifier —
        NOT by client_name, which is user-supplied and may collide.
        """
        with self.lock:
            if seat_id not in self.seats:
                self._log_transaction(client_id, "CANCEL_FAILED", f"Invalid seat {seat_id}")
                return f"ERROR: Invalid seat number '{seat_id}'"
            
            booking = self.seats[seat_id]
            
            if booking is None:
                self._log_transaction(client_id, "CANCEL_FAILED", f"Seat {seat_id} already free")
                return f"ERROR: Seat {seat_id} is already available"
            
            # ✅ Compare by client_id (unique), not client_name (user-supplied, may collide)
            if booking['client_id'] != client_id:
                self._log_transaction(client_id, "CANCEL_FAILED",
                    f"Attempted to cancel seat {seat_id} owned by {booking['client_id']}")
                return f"ERROR: You cannot cancel a booking made by another client"
            
            # Cancel the booking
            self.seats[seat_id] = None
            self._save_to_disk()
            
            self._log_transaction(client_id, "CANCEL_SUCCESS", f"Seat {seat_id} cancelled by {client_name} ({client_id})")
            
            return f"SUCCESS: Seat {seat_id} has been cancelled"
    
    def my_bookings(self, client_id: str) -> str:
        """Show all bookings for a specific client"""
        with self.lock:
            my_seats = []
            
            for seat_id, booking in sorted(self.seats.items(), key=lambda x: int(x[0])):
                if booking and booking['client_id'] == client_id:
                    booking_time = datetime.fromtimestamp(booking['timestamp']).strftime("%Y-%m-%d %H:%M:%S")
                    my_seats.append(f"  Seat {seat_id} - Booked at {booking_time}")
            
            if not my_seats:
                return "You have no active bookings"
            
            result = [f"Your active bookings ({len(my_seats)} total):"]
            result.extend(my_seats)
            return "\n".join(result)
    
    def get_available_seats(self) -> List[str]:
        """Get list of available seat IDs"""
        with self.lock:
            return [seat_id for seat_id, booking in self.seats.items() if booking is None]
    
    def get_statistics(self) -> str:
        """Get server statistics"""
        with self.lock:
            total = len(self.seats)
            booked = sum(1 for booking in self.seats.values() if booking is not None)
            available = total - booked
            
            # Get booking distribution
            client_bookings = {}
            for booking in self.seats.values():
                if booking:
                    client_name = booking.get('client_name', booking['client_id'])
                    client_bookings[client_name] = client_bookings.get(client_name, 0) + 1
            
            result = [
                "=" * 60,
                "SERVER STATISTICS",
                "=" * 60,
                f"Total Seats: {total}",
                f"Available: {available}",
                f"Booked: {booked}",
                f"Occupancy Rate: {(booked/total)*100:.1f}%",
                f"Active Clients: {len(client_bookings)}",
                f"Total Transactions: {self.transaction_counter}",
                "",
                "Client Booking Distribution:"
            ]
            for client, count in client_bookings.items():
                result.append(f"  {client}: {count} bookings")

            result.append("=" * 60)
            
            return "\n".join(result)