# Independent Tango Recorder v3

Configured limits: 5 global queued/recording public jobs; 10 auto-record creators per Telegram user; private-chat delivery design.

Commands: /start /menu /help /status /record URL /auto PROFILE_URL /unauto NUMBER|all /list /stop JOB_ID /login /accounts /autoprivate on|off /logout.

The bot stores user jobs, creator watchlists, private-auto preference and account placeholders in SQLAlchemy-backed storage. Attach Heroku Postgres for durable production state.

## Critical API boundary
Automatic Tango public-live discovery and media recording are NOT activated. Tango's announced Open API is creator-authorized and describes creator account operations such as chat, vault media and starting the creator's own livestream; it does not document a viewer-side endpoint for recording other creators' public lives. See https://www.tango.me/blog/tango-trends/tango-new-features-august-2026. The provider adapter must only be implemented against official documentation that explicitly authorizes the required discovery and capture. Private/group/1:1 capture is disabled; /autoprivate stores a preference only.

Never send Tango passwords, OTPs, browser cookies, Tango-RT tokens or extension sync credentials to the bot. Use an official OAuth flow only if Tango issues one for the required scope.

## Deploy
Set BOT_TOKEN and ADMIN_IDS in Heroku Config Vars, attach Heroku Postgres, deploy, then scale `worker=1`. SQLite is for local testing only. Heroku dyno filesystems are ephemeral.


## Automatic screenshot collage module
Commands: `/autoss on|off`, `/sscount 9` (2–24), `/ssinterval 10` seconds (1–300), `/ssgrid 3` columns (1–6), `/sssettings`, `/ssstop`. Preferences are stored per Telegram user. `screenshot_generator.py` extracts frames and assembles a JPEG contact sheet from an HTTPS media URL returned by a verified, authorized Tango provider adapter.

The generator is a ready integration component; it is not yet triggered by Tango live events because the official provider endpoint and media URL contract have not been supplied/verified. The commands configure preferences only; they do not claim that live screenshots are running. Private/1:1 sources remain disabled unless Tango explicitly authorizes them and participants have consented.
