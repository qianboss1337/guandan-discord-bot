import os, json, asyncio, re, datetime, urllib.request, urllib.error
import discord
from discord.ext import commands

TOKEN = os.environ["DISCORD_TOKEN"]
AI_KEY = os.environ.get("AI_API_KEY", "")
# OpenRouter API; key from AI_API_KEY env
AI_URL = "https://openrouter.ai/api/v1/chat/completions"
AI_MODEL = "openrouter/free"
FALLBACK_VERSION = "V1.9.4"
def latest_version():
    try:
        req = urllib.request.Request("https://qian.baqian.space/api/version", headers={"User-Agent": "guandan-discord-bot"})
        with urllib.request.urlopen(req, timeout=8) as r:
            v = json.loads(r.read().decode("utf-8")).get("version", "")
        return v if v.startswith("V") else FALLBACK_VERSION
    except Exception:
        return FALLBACK_VERSION
def download_url(ext):
    v = latest_version()
    return v, f"https://qian.baqian.space/download/{v}/YiQiLaiGuanDan-{v}.{ext}"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

def ask_ai(q):
    payload = {"model": AI_MODEL, "messages": [{"role": "user", "content": q or "你好"}], "stream": False}
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(AI_URL, data=data, method="POST", headers={"Authorization": f"Bearer {AI_KEY}", "Content-Type": "application/json"})
    print(f"AI request url={AI_URL} model={AI_MODEL} payload={json.dumps(payload, ensure_ascii=False)}", flush=True)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        print(f"AI HTTPError {e.code} {e.reason} url={AI_URL} model={AI_MODEL} response_body={body}", flush=True)
        return f"AI出错 HTTP {e.code} {e.reason}：{body[:1500]}"
    except Exception as e:
        print(f"AI request failed url={AI_URL} model={AI_MODEL} error={type(e).__name__}: {e}", flush=True)
        return f"AI出错：{type(e).__name__}: {e}"
    try:
        return json.loads(raw)["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"AI bad response error={type(e).__name__}: {e} response_body={raw}", flush=True)
        return f"AI响应解析失败：{e}；响应体：{raw[:1500]}"

async def handle_moderation(msg, q):
    """自然语言管理：@bot ban/踢/禁言/改名 @用户 [时长/新名字]，仅管理员。返回 True 表示已处理。"""
    text = q.lower()
    action = None
    if any(k in text for k in ("改名", "改昵称", "rename")):
        action = "rename"
    elif re.search(r"\bban\b", text) or any(k in text for k in ("封禁", "封号", "拉黑", "封他", "封了")):
        action = "ban"
    elif re.search(r"\bkick\b", text) or any(k in text for k in ("踢", "移出服务器")):
        action = "kick"
    elif re.search(r"\b(mute|timeout)\b", text) or any(k in text for k in ("禁言", "闭嘴")):
        action = "mute"
    if not action:
        return False
    if not msg.guild:
        await msg.reply("管理操作只能在服务器里用。")
        return True
    is_owner = msg.author.id == msg.guild.owner_id
    if not (is_owner or msg.author.guild_permissions.administrator):
        await msg.reply("只有管理员能用管理操作（ban/踢/禁言/改名）。")
        return True
    targets = [m for m in msg.mentions if m.id != bot.user.id]
    if not targets:
        await msg.reply("请 @ 要处理的用户，例如：ban @某人 / 踢 @某人 / 禁言 @某人 10分钟 / 改名 @某人 新名字")
        return True
    minutes = 10
    dm = re.search(r"(\d+)\s*(天|小时|分钟|分|秒|d|h|m|s)", text)
    if dm:
        n, unit = int(dm.group(1)), dm.group(2)
        minutes = n * {"天": 1440, "d": 1440, "小时": 60, "h": 60, "分钟": 1, "分": 1, "m": 1, "秒": 1 / 60, "s": 1 / 60}[unit]
    minutes = max(1, min(int(minutes), 28 * 24 * 60))
    new_name = ""
    if action == "rename":
        new_name = re.sub(r"<@!?\d+>", "", q)
        new_name = re.sub(r"(?i)改昵称|改名|rename", "", new_name)
        new_name = new_name.strip(" \t:：,，为成叫\"'“”‘’")
        if not new_name:
            await msg.reply("请给出新名字，例如：改名 @某人 新名字（改名 @某人 清除 可恢复原名）")
            return True
        if len(new_name) > 32:
            await msg.reply("昵称最长 32 个字符，请换个短一点的。")
            return True
    reason = f"管理员 {msg.author} 自然语言指令：{q[:200]}"
    for target in targets:
        if action != "rename" and target.id == msg.author.id:
            await msg.reply("不能对自己执行该操作。")
            continue
        if target.id == msg.guild.owner_id:
            await msg.reply("不能处理服主。")
            continue
        if not is_owner and isinstance(target, discord.Member) and target.top_role >= msg.author.top_role:
            await msg.reply(f"{target.mention} 的权限不低于你，不能处理。")
            continue
        try:
            if action == "ban":
                await target.ban(reason=reason)
                await msg.reply(f"已封禁 {target}。")
            elif action == "kick":
                await target.kick(reason=reason)
                await msg.reply(f"已踢出 {target}。")
            elif action == "mute":
                await target.timeout(datetime.timedelta(minutes=minutes), reason=reason)
                await msg.reply(f"已禁言 {target.mention} {minutes} 分钟。")
            else:
                nick = None if new_name in ("清除", "重置", "恢复", "reset") else new_name
                await target.edit(nick=nick, reason=reason)
                await msg.reply(f"已把 {target.mention} 的昵称改为「{nick or target.name}」。")
        except discord.Forbidden:
            await msg.reply(f"权限不足，无法处理 {target}：请确认机器人有对应权限（封禁/踢人/超时成员/管理昵称），且机器人角色高于对方。")
        except Exception as e:
            print(f"moderation failed action={action} target={target} error={type(e).__name__}: {e}", flush=True)
            await msg.reply(f"操作失败：{type(e).__name__}: {e}")
    return True

@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"synced {len(synced)} slash command(s): {[c.name for c in synced]}", flush=True)
    except Exception as e:
        print(f"tree.sync failed: {e}", flush=True)
    print("online", bot.user, flush=True)

@bot.tree.command(name="android", description="下载安卓 APK（自动最新版）")
async def android_command(interaction: discord.Interaction):
    v, url = await asyncio.to_thread(download_url, "apk")
    await interaction.response.send_message(f"安卓 APK 下载（最新版 {v}）：{url}")

@bot.tree.command(name="ios", description="下载 iOS IPA（自动最新版）")
async def ios_command(interaction: discord.Interaction):
    v, url = await asyncio.to_thread(download_url, "ipa")
    await interaction.response.send_message(f"iOS IPA 下载（最新版 {v}）：{url}")

@bot.command()
async def guandan(ctx):
    v = await asyncio.to_thread(latest_version)
    await ctx.send(f"一起来掼蛋 {v}，安卓/苹果/网页三端互通！安卓用 /android，iOS 用 /ios 下载。")

@bot.event
async def on_message(msg):
    if msg.author.bot:
        return
    if bot.user in msg.mentions:
        q = msg.content.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "").strip()
        if await handle_moderation(msg, q):
            return
        if not AI_KEY:
            await msg.reply("AI还没接密钥，先用 !guandan 吧")
        else:
            ans = await asyncio.to_thread(ask_ai, q)
            await msg.reply(ans[:1900])
    await bot.process_commands(msg)

bot.run(TOKEN)
