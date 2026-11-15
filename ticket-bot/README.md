# Bot de tickets — ReaperGaming Boutique

Ce bot affiche un panneau de boutons dans 🎫┃ouvrir-un-ticket, avec trois types de demande : **Commande**, **Support** et **Config sur mesure**.

Quand un membre clique sur un bouton :
- **Ouverture** : un salon privé (lui + staff) s'ouvre dans la catégorie TICKETS. Un membre ne peut avoir qu'un ticket ouvert à la fois.
- **Bouton 📦 Livré** (staff seulement) : le client reçoit le rôle 🎖️ Agent impérial.
- **Bouton 🔒 Fermer** : la conversation est envoyée en fichier .txt dans 🖥️┃logs, puis le salon est supprimé.

## Installation
1. **Activer l'intent** : sur discord.com/developers → ton application → **Bot**, active **Message Content Intent**. Il sert à lire les messages pour le fichier de transcription.
2. **Installer les dépendances** : `pip install -r requirements.txt` (Python 3.10 ou plus).
3. **Lancer le bot** : `DISCORD_TOKEN=ton_token python bot.py`.

Au premier lancement, le bot poste lui-même le panneau dans 🎫┃ouvrir-un-ticket.

Le bot doit tourner en continu, sinon les boutons ne répondent plus.
