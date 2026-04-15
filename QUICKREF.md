# Quick Reference Card

## 🚀 Getting Started (3 Steps)

### Step 1: Setup (First Time Only)
```bash
python setup.py
# Choose option 1 - Complete Setup
```

### Step 2: Start Server
```bash
python server.py
```

### Step 3: Connect Clients
```bash
# On same computer:
python client.py

# On different computer:
# 1. Edit client.py, change HOST to server's IP
# 2. python client.py
```

## 📝 All Commands

| Command | What It Does | Example |
|---------|--------------|---------|
| `BOOK <seat>` | Book a seat | `BOOK 5` |
| `CANCEL <seat>` | Cancel your booking | `CANCEL 5` |
| `VIEW` | See all seats (basic) | `VIEW` |
| `VIEW DETAILED` | See all seats with details | `VIEW DETAILED` |
| `STATUS <seat>` | Check a specific seat | `STATUS 5` |
| `MYBOOKINGS` | See your bookings | `MYBOOKINGS` |
| `AVAILABLE` | List free seats only | `AVAILABLE` |
| `STATS` | Server statistics | `STATS` |
| `HELP` | Show help | `HELP` |
| `EXIT` | Disconnect | `EXIT` |

## 🔧 Common Tasks

### Connect from Another Computer
```bash
# 1. On server, find IP address:
ipconfig   # Windows
ifconfig   # Linux/Mac

# 2. On client computer, edit client.py:
HOST = "192.168.1.100"  # Replace with server's IP

# 3. Run client:
python client.py
```

### Change Number of Seats
Edit `reservation_manager.py`, line ~30:
```python
self.seats = {str(i): None for i in range(1, 51)}  # 50 seats
```

### Run Tests
```bash
# Make sure server is running first!
python stress_test.py
```

### View Logs
```bash
# Transaction log
cat transactions.log

# Seat data
cat seats.json
```

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| Can't connect remotely | Check firewall, verify IP, ensure same network |
| Port already in use | Change PORT in server.py and client.py |
| Certificate errors | Run `python generate_cert.py` |
| Server won't start | Check if port 5000 is free: `netstat -an \| grep 5000` |

## 📊 Testing

### Quick Test (Single Client)
```bash
# Terminal 1
python server.py

# Terminal 2
python client.py
> BOOK 1
> VIEW
> EXIT
```

### Stress Test (Many Clients)
```bash
# Terminal 1
python server.py

# Terminal 2
python stress_test.py
```

## 🔒 Security Notes

- Uses SSL/TLS encryption
- Self-signed certificates (dev only)
- For production: use CA-signed certs
- Firewall: allow port 5000

## 📁 File Overview

| File | Purpose |
|------|---------|
| `server.py` | Main server |
| `client.py` | Client application |
| `reservation_manager.py` | Booking logic |
| `generate_cert.py` | Create SSL certs |
| `stress_test.py` | Testing suite |
| `setup.py` | Interactive setup |
| `seats.json` | Seat data (persistent) |
| `transactions.log` | Audit trail |
| `cert.pem` | SSL certificate |
| `key.pem` | SSL private key |

## 💡 Pro Tips

1. **Always start server before clients**
2. **Use AVAILABLE to see free seats quickly**
3. **Use MYBOOKINGS to check your bookings**
4. **Server data persists across restarts**
5. **Check transactions.log for debugging**
6. **Run stress tests to verify system**

## 🎯 Quick Examples

### Book Multiple Seats
```
> AVAILABLE
Available seats: 1, 2, 3, 4, 5...

> BOOK 1
SUCCESS: Seat 1 has been booked successfully!

> BOOK 5
SUCCESS: Seat 5 has been booked successfully!

> MYBOOKINGS
Your active bookings (2 total):
  Seat 1 - Booked at 2024-01-15 10:30:45
  Seat 5 - Booked at 2024-01-15 10:31:12
```

### Check Then Book
```
> STATUS 5
Seat 5: AVAILABLE

> BOOK 5
SUCCESS: Seat 5 has been booked successfully!

> STATUS 5
Seat 5: BOOKED
  Client ID: a1b2c3d4
  Booked at: 2024-01-15 10:30:45
```

### View and Cancel
```
> MYBOOKINGS
Your active bookings (1 total):
  Seat 5 - Booked at 2024-01-15 10:30:45

> CANCEL 5
SUCCESS: Seat 5 has been cancelled

> MYBOOKINGS
You have no active bookings
```

## 🌐 Network Setup Example

### Scenario: Server on Computer A, Client on Computer B

**Computer A (Server):**
```bash
# 1. Find IP
ipconfig
# Output: 192.168.1.100

# 2. Allow firewall
# Windows: Allow Python through Windows Firewall
# Linux: sudo ufw allow 5000

# 3. Start server
python server.py
```

**Computer B (Client):**
```bash
# 1. Edit client.py
# Change: HOST = "192.168.1.100"

# 2. (Optional) Copy cert.pem from Computer A

# 3. Run client
python client.py
```

---

**Need help?** Check README.md for complete documentation!
