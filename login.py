"""À lancer UNE fois sur ton PC : connecte le compte Telegram « lecteur » et affiche
la clé de session (TG_SESSION) à copier dans .env et dans les secrets GitHub.

Telegram t'envoie un code dans l'appli : c'est toi qui le tapes ici.
Cette clé donne accès au compte : ne la partage avec personne et ne la mets jamais dans le code.
"""
import os

from telethon.sync import TelegramClient
from telethon.sessions import StringSession

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

api_id = int(os.getenv("TG_API_ID") or input("TG_API_ID : "))
api_hash = os.getenv("TG_API_HASH") or input("TG_API_HASH : ")

with TelegramClient(StringSession(), api_id, api_hash) as client:
    print("\nConnecté en tant que :", client.get_me().first_name)
    print("\nCopie cette ligne dans .env et dans le secret GitHub TG_SESSION :\n")
    print("TG_SESSION=" + client.session.save())
