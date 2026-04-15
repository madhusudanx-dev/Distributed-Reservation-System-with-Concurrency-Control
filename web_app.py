from flask import Flask, render_template, request
import socket
import ssl

app = Flask(__name__)

HOST = "127.0.0.1"
PORT = 5000


def send_command(command, name=None):
    try:
        context = ssl._create_unverified_context()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        secure_sock = context.wrap_socket(sock, server_hostname=HOST)

        secure_sock.connect((HOST, PORT))

        # Receive "Enter your name"
        secure_sock.recv(1024)

        # Send name
        if name:
            secure_sock.send((name + "\n").encode())
        else:
            secure_sock.send(b"WebUser\n")

        # Receive welcome
        secure_sock.recv(1024)

        # Send command
        secure_sock.send((command + "\n").encode())

        response = secure_sock.recv(4096).decode()

        secure_sock.close()

        return response

    except Exception as e:
        return f"Error: {e}"


@app.route("/", methods=["GET", "POST"])
def index():
    result = ""

    if request.method == "POST":
        name = request.form.get("name")
        command = request.form.get("command")

        if command:
            result = send_command(command, name)

    return render_template("index.html", result=result)


# ✅ FIXED POSITION (ABOVE app.run)
@app.route("/stress")
def stress():
    import subprocess
    try:
        result = subprocess.run(
            ["python", "stress_test.py"],
            capture_output=True,
            text=True
        )
        output = result.stdout + result.stderr
    except Exception as e:
        output = str(e)

    return f"<pre>{output}</pre><br><a href='/'>Go Back</a>"


if __name__ == "__main__":
    app.run(port=8000, debug=True)