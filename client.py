import socket as s
import sys
from threading import Thread
import time

server = s.socket(s.AF_INET, s.SOCK_STREAM)

server.connect(('127.0.0.1', 3115))

is_connected = False


def decode(message):
    return message.decode("utf-8").strip()


def send(message):
	res = message.encode("utf-8")
	server.send(res)


def receive():
	return decode(server.recv(2048))

def logout():
	server.close()
	sys.exit()

while (is_connected == False) :
	response = str(input("[client-@Arch]$ "))
	command = response.split(" ")
	if(command[0] != "/connect" and command[0] != "/login"):
		print("You are currently disconnected, please try to connect with /login or /connect")
	else:
		send(response)
		message = receive()
		if (message == "Rejected"):
			print("Connexion refused, try again")
		elif(message == "Accepted"):
			print("Connexion succesfully etablished")
			is_connected = True

def user_input():
	response = str(input("[client-@Arch]$ "))
	command = response.split(" ")
	send(response)
	if(command[0] == "/exit"):
		logout()
	time.sleep(0.2)

def setup_writer():
	while True:
		user_input()
		
def setup_reader():
	while True:
		message = receive()
		print(message)
		print("[client-@Arch]$ ")

writer = Thread(target=setup_writer)
writer.start()
reader = Thread(target=setup_reader)
reader.start()