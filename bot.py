import discord
import os
import sqlite3
import threading

from discord.ext import commands
from web import run


# ============================================================
# DATABASE SETUP
# ============================================================

db = sqlite3.connect("swearjar.db")
cursor = db.cursor()


# Stores each user's total swear count
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    total INTEGER DEFAULT 0
)
""")


# Stores each swear used by each user
cursor.execute("""
CREATE TABLE IF NOT EXISTS swear_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    word TEXT
)
""")


# Stores total server swear count
cursor.execute("""
CREATE TABLE IF NOT EXISTS server (
    id INTEGER PRIMARY KEY,
    total INTEGER DEFAULT 0
)
""")


cursor.execute("""
INSERT OR IGNORE INTO server (id, total)
VALUES (1, 0)
""")


db.commit()



# ============================================================
# SWEAR LIST
# Add/remove words here
# ============================================================

swear_words = [
    "fuck",
    "shit",
    "bitch",
    "asshole",
    "dick",
    "damn",
    "hell",
    "piss",
    "i quit",
    "hm",
    "im dying",
    "you piece of-",
    "mother-"
    
]



# ============================================================
# CENSOR FUNCTION
# Example:
# fuck -> f*ck
# shit -> s*it
# ============================================================

def censor_word(word):

    if len(word) <= 2:
        return word

    return word[0] + "*" + word[2:]



# ============================================================
# DATABASE FUNCTIONS
# ============================================================

def add_swear(user_id, word):

    # Add one to user's total
    cursor.execute("""
    INSERT INTO users(user_id, total)
    VALUES (?, 1)

    ON CONFLICT(user_id)
    DO UPDATE SET total = total + 1
    """,
    (str(user_id),))


    # Save the exact word used
    cursor.execute("""
    INSERT INTO swear_logs(user_id, word)
    VALUES (?, ?)
    """,
    (str(user_id), word))


    # Add to server total
    cursor.execute("""
    UPDATE server
    SET total = total + 1
    WHERE id = 1
    """)


    db.commit()



def get_user_stats(user_id):

    cursor.execute("""
    SELECT total
    FROM users
    WHERE user_id = ?
    """,
    (str(user_id),))


    result = cursor.fetchone()

    total = result[0] if result else 0



    cursor.execute("""
    SELECT word, COUNT(*)
    FROM swear_logs
    WHERE user_id = ?
    GROUP BY word
    ORDER BY COUNT(*) DESC
    """,
    (str(user_id),))


    words = cursor.fetchall()


    return total, words




def get_server_stats():

    cursor.execute("""
    SELECT user_id, total
    FROM users
    ORDER BY total DESC
    """)

    users = cursor.fetchall()


    cursor.execute("""
    SELECT total
    FROM server
    WHERE id = 1
    """)

    total = cursor.fetchone()[0]


    return users, total




# ============================================================
# DISCORD BOT SETUP
# ============================================================

intents = discord.Intents.default()

# Required for reading messages
intents.message_content = True


bot = commands.Bot(
    command_prefix="!",
    intents=intents
)



# ============================================================
# EVENTS
# ============================================================

@bot.event
async def on_ready():

    print(f"Logged in as {bot.user}")



@bot.event
async def on_message(message):

    # Ignore bots
    if message.author.bot:
        return


    content = message.content.lower()


    # Check for swear words silently
    for word in swear_words:

        if word in content:

            add_swear(
                message.author.id,
                word
            )


    # Keep commands working
    await bot.process_commands(message)




# ============================================================
# COMMANDS
# ============================================================


@bot.command()
async def swearjar(ctx, member: discord.Member = None):

    # ========================================================
    # USER STATS
    # Usage:
    # !swearjar @User
    # ========================================================

    if member:

        total, words = get_user_stats(member.id)


        embed = discord.Embed(
            title=f"🫙 Swear Jar - {member.display_name}",
            color=0x00FFFF
        )


        embed.add_field(
            name="Total Swears",
            value=f"**{total}**",
            inline=False
        )


        if words:

            breakdown = ""

            for word, amount in words:

                breakdown += (
                    f"`{censor_word(word)}`: {amount}\n"
                )


            embed.add_field(
                name="Word Breakdown",
                value=breakdown,
                inline=False
            )

        else:

            embed.add_field(
                name="Word Breakdown",
                value="No swears recorded",
                inline=False
            )


        await ctx.send(embed=embed)

        return



    # ========================================================
    # SERVER STATS
    # Usage:
    # !swearjar
    # ========================================================


    users, total = get_server_stats()


    embed = discord.Embed(
        title="🫙 Server Swear Jar",
        description=f"Total Server Swears: **{total}**",
        color=0x00FFFF
    )


    if not users:

        embed.add_field(
            name="Empty",
            value="Nobody has sworn yet."
        )


    else:

        leaderboard = ""


        for index, data in enumerate(users[:10], start=1):

            user_id, count = data

            user = bot.get_user(int(user_id))


            name = (
                user.display_name
                if user
                else f"User {user_id}"
            )


            leaderboard += (
                f"**{index}. {name}** - "
                f"{count} swears\n"
            )


        embed.add_field(
            name="Leaderboard",
            value=leaderboard,
            inline=False
        )


    await ctx.send(embed=embed)




# ============================================================
# RENDER KEEPALIVE SERVER
# ============================================================

threading.Thread(
    target=run
).start()



# ============================================================
# START BOT
# ============================================================

TOKEN = os.getenv("DISCORD_TOKEN")

bot.run(TOKEN)
