import threading
from web import start_web

threading.Thread(target=start_web).start()

bot.run(TOKEN)
