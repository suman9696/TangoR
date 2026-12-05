import os, logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from db import *
from tango_provider import login_url, provider_status
from db import screenshot_settings, update_screenshot_settings

TOKEN=os.environ["BOT_TOKEN"]
ADMINS={int(x) for x in os.getenv("ADMIN_IDS","").split(",") if x.strip()}
PUB_LIMIT=5
AUTO_LIMIT=10

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎥 Record",callback_data="record"),InlineKeyboardButton("🔁 Auto",callback_data="auto")],
        [InlineKeyboardButton("📋 List",callback_data="list"),InlineKeyboardButton("👤 Accounts",callback_data="accounts")],
        [InlineKeyboardButton("🔒 Private",callback_data="private"),InlineKeyboardButton("ℹ️ Status",callback_data="status")]
    ])

async def start(u,c):
    await u.effective_message.reply_text("Independent Tango Recorder\nPublic concurrency: 5\nAuto-host limit: 10\nDelivery: private chat",reply_markup=menu())
async def help_cmd(u,c):
    await u.effective_message.reply_text("/record HTTPS_URL\n/auto HTTPS_PROFILE_URL\n/unauto NUMBER|all\n/list\n/stop JOB_ID\n/login\n/accounts\n/autoprivate on|off\n/logout\n/status\n/menu\n\nTango capture stays disabled until an official permitted endpoint is configured. Never send passwords, OTPs, cookies or extension tokens.")
async def status(u,c):
    s=provider_status()
    await u.effective_message.reply_text(f"Bot online\nPublic limit: 5\nAuto list: 10\nDelivery: private\nTango adapter: {s}")
async def record(u,c):
    if not c.args or not c.args[0].startswith("https://"):
        await u.effective_message.reply_text("Usage: /record https://public-profile-or-live-link"); return
    try:
        jid=create_job(u.effective_user.id,c.args[0],PUB_LIMIT)
        await u.effective_message.reply_text(f"Job #{jid} queued. No capture starts until the official Tango adapter is configured.")
    except ValueError as e: await u.effective_message.reply_text(str(e))
async def auto(u,c):
    if not c.args or not c.args[0].startswith("https://"):
        await u.effective_message.reply_text("Usage: /auto https://public-profile-url"); return
    try: await u.effective_message.reply_text(f"Added ({add_host(u.effective_user.id,c.args[0],AUTO_LIMIT)}/10).")
    except ValueError as e: await u.effective_message.reply_text(str(e))
async def unauto(u,c):
    if not c.args: await u.effective_message.reply_text("Usage: /unauto NUMBER|all"); return
    try: n=remove_host(u.effective_user.id,c.args[0]); await u.effective_message.reply_text(f"Removed {n}.")
    except ValueError as e: await u.effective_message.reply_text(str(e))
async def list_cmd(u,c):
    jobs=jobs_for(u.effective_user.id); hosts=hosts_for(u.effective_user.id)
    lines=["Jobs:"]+[f"#{x['id']} {x['status']} {x['url']}" for x in jobs]+["","Auto hosts:"]+[f"{i}. {x['url']}" for i,x in enumerate(hosts,1)]
    await u.effective_message.reply_text("\n".join(lines))
async def stop(u,c):
    if not c.args or not c.args[0].isdigit(): await u.effective_message.reply_text("Usage: /stop JOB_ID"); return
    await u.effective_message.reply_text("Stopped." if stop_job(u.effective_user.id,int(c.args[0])) else "Job not found or already finished.")
async def login(u,c):
    url=login_url()
    await u.effective_message.reply_text("Official authorization link: "+url if url else "Official Tango OAuth is not configured. Do not send credentials or OTPs here.")
async def accounts(u,c):
    rows=accounts_for(u.effective_user.id)
    await u.effective_message.reply_text("\n".join(f"{i}. {x['label']} ({x['status']})" for i,x in enumerate(rows,1)) if rows else "No connected accounts.")
async def autoprivate(u,c):
    if not c.args or c.args[0].lower() not in ("on","off"): await u.effective_message.reply_text("Usage: /autoprivate on|off"); return
    set_pref(u.effective_user.id,c.args[0].lower()=="on")
    await u.effective_message.reply_text("Preference saved. This does not grant access or enable private/1:1 recording.")
async def logout(u,c):
    await u.effective_message.reply_text(f"Removed {delete_accounts(u.effective_user.id)} account record(s). Revoke access with Tango too.")

async def autoss(u,c):
    if not c.args or c.args[0].lower() not in ("on","off"):
        await u.effective_message.reply_text("Usage: /autoss on|off"); return
    cfg=update_screenshot_settings(u.effective_user.id,auto_enabled=(c.args[0].lower()=="on"))
    await u.effective_message.reply_text(f"Automatic collage preference: {'ON' if cfg['auto_enabled'] else 'OFF'}. It runs only when an authorized media source is provided by the Tango adapter.")
async def sscount(u,c):
    if not c.args or not c.args[0].isdigit() or not 2 <= int(c.args[0]) <= 24:
        await u.effective_message.reply_text("Usage: /sscount 9 (choose 2–24 frames)"); return
    cfg=update_screenshot_settings(u.effective_user.id,frame_count=int(c.args[0]))
    await u.effective_message.reply_text(f"Collage frame count set to {cfg['frame_count']}.")
async def ssinterval(u,c):
    if not c.args or not c.args[0].isdigit() or not 1 <= int(c.args[0]) <= 300:
        await u.effective_message.reply_text("Usage: /ssinterval 10 (seconds; 1–300)"); return
    cfg=update_screenshot_settings(u.effective_user.id,interval_seconds=int(c.args[0]))
    await u.effective_message.reply_text(f"Screenshot interval set to {cfg['interval_seconds']} seconds.")
async def ssgrid(u,c):
    if not c.args or not c.args[0].isdigit() or not 1 <= int(c.args[0]) <= 6:
        await u.effective_message.reply_text("Usage: /ssgrid 3 (columns; 1–6)"); return
    cfg=update_screenshot_settings(u.effective_user.id,grid_columns=int(c.args[0]))
    await u.effective_message.reply_text(f"Collage columns set to {cfg['grid_columns']}.")
async def ssstop(u,c):
    cfg=update_screenshot_settings(u.effective_user.id,auto_enabled=False)
    await u.effective_message.reply_text("Automatic screenshot generation preference is OFF. Any active capture worker must also receive a stop signal from the provider adapter.")
async def sssettings(u,c):
    x=screenshot_settings(u.effective_user.id)
    await u.effective_message.reply_text(f"Auto collage: {'ON' if x['auto_enabled'] else 'OFF'}\nFrames: {x['frame_count']}\nInterval: {x['interval_seconds']} seconds\nGrid columns: {x['grid_columns']}\nDelivery: private chat")

async def buttons(u,c):
    q=u.callback_query; await q.answer()
    handlers={"record":"/record HTTPS_URL","auto":"/auto HTTPS_PROFILE_URL","list":None,"accounts":None,"private":None,"status":None}
    if q.data=="list": await list_cmd(u,c)
    elif q.data=="accounts": await accounts(u,c)
    elif q.data=="private": await q.message.reply_text("Use /autoprivate on|off. Preference only; no private capture without official authorization and consent.")
    elif q.data=="status": await status(u,c)
    else: await q.message.reply_text("Use "+handlers.get(q.data,"/help"))
def main():
    if not ADMINS: raise RuntimeError("Set ADMIN_IDS.")
    init_db()
    a=Application.builder().token(TOKEN).build()
    for cmd,fn in [("start",start),("help",help_cmd),("menu",start),("status",status),("record",record),("auto",auto),("unauto",unauto),("list",list_cmd),("stop",stop),("login",login),("accounts",accounts),("autoprivate",autoprivate),("autoss",autoss),("sscount",sscount),("ssinterval",ssinterval),("ssgrid",ssgrid),("ssstop",ssstop),("sssettings",sssettings),("logout",logout)]:
        a.add_handler(CommandHandler(cmd,fn))
    a.add_handler(CallbackQueryHandler(buttons))
    a.run_polling()
if __name__=="__main__": main()
