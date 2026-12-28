import os, json, urllib.request
import discord
from discord.ext import commands

TOKEN = os.environ["DISCORD_TOKEN"]
AI_KEY = os.environ.get("AI_API_KEY", "")
AI_URL = os.environ.get("AI_BASE_URL", "https://api-inference.modelscope.cn/v1/chat/completions")
AI_MODEL = "Qwen/Qwen2.5-32B-Instruct"
ANDROID_APK_URL = "https://qian.baqian.space/download/V1.9.3/YiQiLaiGuanDan-V1.9.3.apk"
IOS_IPA_URL = "https://qian.baqian.space/download/V1.9.3/YiQiLaiGuanDan-V1.9.3.ipa"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"synced {len(synced)} slash command(s): {[c.name for c in synced]}", flush=True)
    except Exception as e:
        print(f"tree.sync failed: {e}", flush=True)
    print("online", bot.user, flush=True)


@bot.tree.command(name="android", description="下载安卓 APK（最新版 V1.9.3）")
async def android_command(interaction: discord.Interaction):
    await interaction.response.send_message(f"安卓 APK 下载（最新版 V1.9.3）：{ANDROID_APK_URL}")


@bot.tree.command(name="ios", description="下载 iOS IPA（最新版 V1.9.3）")
async def ios_command(interaction: discord.Interaction):
    await interaction.response.send_message(f"iOS IPA 下载（最新版 V1.9.3）：{IOS_IPA_URL}")


@bot.command()
async def guandan(ctx):
    await ctx.send("一起来掼蛋 V1.9.3，安卓/苹果/网页三端互通！安卓用 /android，iOS 用 /ios 下载。")


@bot.event
async def on_message(msg):
    if msg.author.bot:
        return
    if bot.user in msg.mentions:
        q = msg.content.replace(f"<@{bot.user.id}>", "").strip()
        if not AI_KEY:
            await msg.reply("AI还没接密钥，先用 !guandan 吧")
        else:
            data = json.dumps({"model": AI_MODEL, "messages": [{"role": "user", "content": q or "你好"}]}).encode()
            req = urllib.request.Request(AI_URL, data=data, headers={"Authorization": f"Bearer {AI_KEY}", "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    ans = json.loads(r.read())["choices"][0]["message"]["content"]
            except Exception as e:
                ans = f"AI出错：{e}"
            await msg.reply(ans[:1900])
    await bot.process_commands(msg)


bot.run(TOKEN)
