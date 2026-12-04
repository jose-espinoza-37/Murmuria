"""Se une a una partida en red como jugador automático (útil para probar solo).
   python tools/bot_red.py [ip] [puerto]"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from engine.config import cargar_config
from net.botred import BotRed

ip = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
puerto = int(sys.argv[2]) if len(sys.argv) > 2 else cargar_config()["red"]["puerto"]
bot = BotRed(ip, puerto)
print("Bot conectándose a %s:%d ..." % (ip, puerto))
while bot.hilo.is_alive():
    time.sleep(0.5)
print("Terminó:", bot.s.error or "partida completa")
