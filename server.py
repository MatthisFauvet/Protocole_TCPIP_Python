import socket as s
import sys
from threading import Thread

users = []
user_sessions = {}
server = s.socket(s.AF_INET, s.SOCK_STREAM)

listen_port = 3115
server.bind(("127.0.0.1", listen_port))
server.listen()

print("Serveur en attente...")


def encode(message):
    return message.encode("utf-8")


def decode(message):
    return message.decode("utf-8").strip()


def send(message):
    res = message.encode("utf-8")
    server.send(res)


def run_session(client, addr):
    username = ""
    while True:
        
        request = client.recv(2048)
        request = request.decode("utf-8").strip()
        request_split = request.split(" ")
        request_command = request_split[0]


        if (request_command == "/connect" or request_command == "/login"):
            username = request_split[1]
            if username in users:
                print(f"Rejected : user {username} is already connected")
                client.send(encode("Rejected"))
            else:
                users.append(username)
                user_sessions[username] = client
                print(f"User {username} is now connected")
                client.send(encode("Accepted"))

        elif request_command == "/users":
            client.send(encode(", ".join(str(user) for user in users)))

        elif (request_command == "/exit") :
            users.remove(username)
            client.close()
            print(f"User {username} is now disconnected")
            break

        elif (request_command == "/tell"):
            message = ""
            for i in range(1, len(request_split)):
                message += request_split[i] + " "

            for user in users:
                addressee = user_sessions.get(user)
                if addressee is not None:
                    addressee.send(encode("\n" + "FROM " + username + " : " + message + "\n"))
        
        elif (request_command == "/whisper"):
            if addressee is not None:
                message = ""
                for i in range(2, len(request_split)):
                    message += request_split[i] + " "
                addressee.send(encode("\n" + "FROM " + username + " : " + message + "\n"))


def create_session(client, addr):
    thread = Thread(target=run_session, args=(client, addr), daemon=True)
    thread.start()


while True:
    c, ca = server.accept()
    create_session(c, ca)


# implémenter
# pseudo unique
# /users (list les utilisateurs) Done
# /whisper user message (doit être chiffré)
# /quit || exit

# Bonus créer un user admin
# /kick user
# /shutdown
# /room name
# /rooms
# /join room
# si admin quite -> /shutdown
