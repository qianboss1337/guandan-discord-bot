import os, json, urllib.request
import discord
from discord.ext import commands
TOKEN=os.environ["DISCORD_TOKEN"]
AI_KEY=os.environ.get("AI_API_KEY","")
AI_URL=os.environ.get("AI_BASE_URL","https://api-inference.modelscope.cn/v1/chat/completions")
AI_MODEL=os.environ.get("AI_MODEL","Qwen/Qwen2.5-7B-Instruct")
intents=discord.Intents.default(); intents.message_content=True
bot=commands.Bot(command_prefix="!",intents=intents)
@bot.event
async def on_ready(): print("online",bot.user)
@bot.command()
async def guandan(ctx):
    await ctx.send("一起来掼蛋 V1.9.3，安卓/苹果/网页三端互通\n下载：https://qian.baqian.space/admin\n网页版：http://42.194.194.77:8989/play/")
@bot.event
async def on_message(msg):
    if msg.author.bot: return
    if bot.user in msg.mentions:
        q=msg.content.replace(f"<@{bot.user.id}>","").replace(f"<@!{bot.user.id}>","").strip() or "你好"
        if not AI_KEY:
            await msg.reply("AI还没接密钥，先用 !guandan 看掼蛋信息"); return
        data=json.dumps({"model":AI_MODEL,"messages":[{"role":"system","content":"你是掼蛋小助手，简短中文回复。"},{"role":"user","content":q}]}).encode()
        req=urllib.request.Request(AI_URL,data=data,headers={"Content-Type":"application/json","Authorization":"Bearer "+AI_KEY})
        try:
            with urllib.request.urlopen(req,timeout=60) as r:
                ans=json.loads(r.read())["choices"][0]["message"]["content"]
        except Exception as e:
            ans=f"AI出错：{e}"
        await msg.reply(ans[:1900])
    await bot.process_commands(msg)
bot.run(TOKEN)
