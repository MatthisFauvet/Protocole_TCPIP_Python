
# Introduction

L'objectif de ce mini projet était de coder un serveur et client en python. Différentes fonctionnalités étaient demandé sur le serveur et client :

- Une commande de connexion qui oblige l'utilisateur à s'authentifier avant de pouvoir communiquer avec le serveur et les autres utilisateurs : `/login <Login>` et/ou `/connect <Login>`
- Une commande listant les utilisateurs connecté : `/users`
- Une commande permettant aux utilisateurs de se déconnecter du serveur : `/exit`
- Une commande permettant a un utilisateur d'envoyer un message à tous les utilisateurs connecté au serveur : `/tell [message]`
- Une commande pour envoyer un message privée et chiffré à un autre utilisateur `/whisper <user> [message]`
# I - Première partie - Le serveur :

## 1) Le fonctionnement

Pour créer un serveur on créer le fichier python `server.py` dans lequel on importe la librairie `socket` qui permettra de simuler un serveur. Pour ça, on renseigne les paramètres nécessaires pour que `socket` fonctionne. Ensuite on lui attribue une IP (dans notre cas on choisit l'adresse localhost 127.0.0.1) puis un port sur lequel se connecter, ici `1531`. 

```python
users = []
user_sessions = {}
server = s.socket(s.AF_INET, s.SOCK_STREAM)

listen_port = 3115
server.bind(("127.0.0.1", listen_port))
server.listen()

print("Serveur en attente...")
```

Une fois le serveur en route, on le configure pour recevoir et envoyer des messages. Cependant, lorsqu'un utilisateur se connecte au serveur, celui-ci se bloque pour lui et ne peux plus répondre aux autres. Ainsi il faut trouver une solution pour créer des sessions à chaque utilisateur qui se connecte sur le serveur. Pour ça, on va créer plusieurs `thread` pour faire fonctionner le serveur. A chaque nouvelle connexion, le serveur créer un thread pour ce nouvel utilisateur. Permettant de communiquer avec lui sans pour autant bloquer les autres.

```python
def create_session(client, addr):
	thread = Thread(target=run_session, args=(client, addr), daemon=True)
	thread.start()

while True:
	c, ca = server.accept()
	create_session(c, ca)
```

Pour chaque thread, on lui donne deux arguments :
- `client` : La sessions du client (elle permet de communiquer avec lui)
- `addr` : Les informations du client

## 2) Réception et envoie des messages

On créer la fonction `run_session` qui fait tourner une boucle infinie `while 1`. Cette boucle attend obligatoirement un message car le serveur sert juste de relais entre les utilisateurs. Dans cette boucle, on :
1. Attends un message encoder en octet du client titulaire de la session.  
2. Décode le message pour le transformer en `String` (Chaîne de caractères)
3. Parse le message en fonction des espaces. (Le texte `/tell Bonjour à tous` deviendra \["/tell", "Bonjour à tous"])
4. Stock la commande dans la variable `request_command` pour une meilleure analyse des commandes 

```python
request = client.recv(2048)
request = request.decode("utf-8").strip()
request_split = request.split(" ")
request_command = request_split[0]
```

### a) Les commandes

#### Commandes `/connect`, `/login`

```python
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
```

Dans un premier temps, on récupère le login que souhaite utiliser le client. Si le nom saisit est déjà renseigné dans le tableau `users`, alors personne ne peut se connecter avec cet identifiant et la connexion est refusée. Aussi, on renvoie un message au client avec la méthode `send` de `socket` pour l'avertir.

Si l'utilisateur tente de se connecter avec un pseudo non utilisé, alors on autorise la connexion. Et on ajoute le nom de l'utilisateur dans le tableau dans `users`. Aussi on le rajoute dans un dictionnaire user_sessions avec le nom utilisateur comme clé (`key`) et la session comme valeur (`value`)

### `/users`

```python
elif request_command == "/users":
	client.send(encode(", ".join(str(user) for user in users)))
```

Si le client envoie la commande `/users`, le serveur construit une chaîne de caractères contenant l’ensemble des pseudos actuellement connectés.  
Pour cela, il parcourt la liste `users` et concatène chaque nom séparé par une virgule.  
Ensuite, il envoie le résultat au client via la méthode `send` de `socket`.  
### `/exit`

```python
elif (request_command == "/exit") :
	users.remove(username)
	client.close()
	print(f"User {username} is now disconnected")
	break
```

Si le client envoie la commande `/exit`, alors cela signifie qu’il souhaite se déconnecter du serveur.  

Dans ce cas, son pseudo est retiré de la liste `users`, la connexion `socket` associée au client est fermée, et le serveur affiche un message de confirmation dans la console indiquant que l’utilisateur s’est déconnecté.  

Enfin, la boucle est interrompue avec `break` pour terminer la session côté serveur.  
### `/tell`

```python
elif (request_command == "/tell"):
	message = ""
	for i in range(1, len(request_split)):
		message += request_split[i] + " "  
	
	for user in users:
		addressee = user_sessions.get(user)
		if addressee is not None:
			addressee.send(encode("\n" + "FROM " + username + " : " + message + "\n"))
```

Lorsque la commande `/tell` est utilisée, cela correspond à l’envoi d’un message général à **tous les utilisateurs connectés**.  

Le serveur reconstruit d’abord le message complet à partir des éléments du tableau `request_split` (tout ce qui suit la commande `/tell`).  Ensuite, pour chaque utilisateur présent dans `users`, il récupère la session correspondante depuis le dictionnaire `user_sessions`.  

Si une session est trouvée, le message est envoyé à l’utilisateur sous la forme :  
`FROM <expéditeur> : <message>`. Chaque utilisateur connecté reçoit donc le message.  

### `/whisper`

```python
elif (request_command == "/whisper"):
	if addressee is not None:
		message = ""
	for i in range(2, len(request_split)):
		message += request_split[i] + " "
		addressee.send(encode("\n" + "FROM " + username + " : " + message + "\n"))
```

La commande `/whisper` permet d’envoyer un message **privé** à un utilisateur spécifique.  
Si le destinataire (`addressee`) est valide (non nul), le serveur reconstruit le message en regroupant tous les mots situés après le pseudo dans `request_split`.  
Puis, ce message est envoyé uniquement à l’utilisateur ciblé, et non à l’ensemble des connectés.  
Le message est affiché chez le destinataire sous le format :  `FROM <expéditeur> : <message>`

---

# II - Seconde partie - Côté Client

## 1) Fonctionnement

De la même manière que pour le serveur, on créer un objet `socket` en renseignant les mêmes informations que le serveur pour qu'il puisse se connecter dessus.

```python
server = s.socket(s.AF_INET, s.SOCK_STREAM)
server.connect(('127.0.0.1', 3115))
is_connected = False
```

Le booléen `is_connected` garde l’état de la session côté client : `False` tant que l’authentification n’est pas faite.

## 2) Fonctions utilitaires

```python
def decode(message):
    return message.decode("utf-8").strip()
```
- Transforme les **octets** reçus via le réseau en **chaîne de caractères UTF-8**.
- `strip()` supprime les espaces et retours ligne en fin de message. 
    _Justification :_ les protocoles texte ajoutent souvent `\n`. En normalisant, on peut faire des comparaisons directes comme `"Accepted"` ou `"Rejected"` sans se soucier des sauts de ligne.
    

```python
def send(message):
    res = message.encode("utf-8")
    server.send(res)
```
- Prépare un envoi en **encodant** la chaîne en UTF-8, puis en l’expédiant sur la socket.
- **Note:** `socket.send` peut, en théorie, n’écrire qu’une partie des octets. Comme ici on envoie de **petites commandes**, c’est généralement suffisant. Pour des messages plus gros, on préférerait `sendall` pour garantir l’envoi complet.

```python
def receive():
    return decode(server.recv(2048))
```
- Attend **bloquant** la réception de données (jusqu’à 2048 octets), puis **décode** et **nettoie** le message.
- **Blocant** signifie que le thread reste en attente tant que rien n’arrive du serveur.


#### Déconnexion :

Ferme la socket puis **termine le programme**.  
À utiliser lorsque l’utilisateur tape `/exit` ou en cas de fin de session voulue.

```python
def logout():
    server.close()
    sys.exit()
```
## 3) Boucle d’authentification initiale

Tant que l’utilisateur n’est pas connecté, seules les commandes `/connect` ou `/login` sont autorisées.  
Le client envoie la commande avec la fonction `send` et **attend** la réponse du serveur `recv` :

- `"Rejected"` → connexion refusée (pseudo pris, etc.),
- `"Accepted"` → session établie, `is_connected = True`.

```python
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
```

## 4) Création des thread de réception et envoie

À partir du moment où la connexion est active, deux choses doivent se passer en même temps :
- l’utilisateur doit pouvoir saisir et envoyer des commandes,
- le client doit aussi être capable de recevoir et d’afficher des messages venant du serveur à n’importe quel moment.

Si le programme restait mono-thread, il se bloquerait dès qu’il attend une saisie au clavier avec `input()`, ce qui empêcherait de lire les messages du serveur. À l’inverse, s’il attend un message réseau, l’utilisateur ne pourrait plus rien taper.

C’est pour cette raison qu’on sépare la logique en **deux fils d’exécution** :
- un **thread writer** qui lit en continu les commandes de l’utilisateur et les envoie,
- un **thread reader** qui reste à l’écoute du serveur et affiche immédiatement ce qui arrive.

Ce choix rend la communication « temps réel » : même si l’utilisateur est en train d’écrire une commande, un message du serveur peut apparaître à l’écran.

**Lancement des threads**

Enfin, les deux threads sont lancés simultanément. À partir de ce moment, l’envoi et la réception se font en parallèle, garantissant une communication fluide et réactive.

```python
writer = Thread(target=setup_writer)
writer.start()
reader = Thread(target=setup_reader)
reader.start()
```

### a) Gestion des entrées utilisateur

Cette fonction gère une commande saisie au clavier. Elle l’envoie directement au serveur et, si l’utilisateur tape `/exit`, déclenche une déconnexion propre.

```python
def user_input():
    response = str(input("[client-@Arch]$ "))
    command = response.split(" ")
    send(response)
    if(command[0] == "/exit"):
        logout()
    time.sleep(0.2)
```

La petite pause (`time.sleep(0.2)`) permet d’éviter que la boucle tourne trop vite et de laisser le temps au thread lecteur d’afficher les messages.

#### b) Thread de lecture

De son côté, le thread « reader » tourne en boucle en attendant des messages du serveur.  
Chaque fois qu’un message arrive, il est affiché, puis le prompt est redonné à l’utilisateur.

```python
def setup_reader():
    while True:
        message = receive()
        print(message)
        print("[client-@Arch]$ ")
```

