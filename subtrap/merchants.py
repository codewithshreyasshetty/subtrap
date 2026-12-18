"""Clean up messy statement descriptions and know where to cancel."""
import re

# name -> (match words, cancel page). Contributions very welcome!
KNOWN = {
    "Netflix": (["netflix"], "https://www.netflix.com/cancelplan"),
    "Spotify": (["spotify"], "https://www.spotify.com/account/subscription/"),
    "Disney+": (["disney plus", "disneyplus", "disney+"], "https://www.disneyplus.com/account/subscription"),
    "Hulu": (["hulu"], "https://secure.hulu.com/account"),
    "Max": (["hbo max", "max.com", "hbomax"], "https://auth.max.com/subscription"),
    "Amazon Prime": (["amazon prime", "prime video", "amzn prime"], "https://www.amazon.com/mc/cancel"),
    "YouTube Premium": (["youtube premium", "google youtube", "youtubepremium"], "https://www.youtube.com/paid_memberships"),
    "Apple": (["apple.com/bill", "apple.com bill", "itunes"], "https://support.apple.com/en-us/118428"),
    "Google One": (["google one", "google storage"], "https://one.google.com/settings"),
    "Microsoft 365": (["microsoft 365", "msft", "microsoft*"], "https://account.microsoft.com/services"),
    "Adobe": (["adobe"], "https://account.adobe.com/plans"),
    "Dropbox": (["dropbox"], "https://www.dropbox.com/account/plan"),
    "ChatGPT": (["openai", "chatgpt"], "https://chatgpt.com/#settings/Subscription"),
    "Claude": (["anthropic", "claude.ai"], "https://claude.ai/settings/billing"),
    "Audible": (["audible"], "https://www.audible.com/account/overview"),
    "Peloton": (["peloton"], "https://members.onepeloton.com/preferences/subscriptions"),
    "Planet Fitness": (["planet fitness", "pf club"], None),
    "Duolingo": (["duolingo"], "https://www.duolingo.com/settings/subscription"),
    "Paramount+": (["paramount"], "https://www.paramountplus.com/account/"),
    "Peacock": (["peacock"], "https://www.peacocktv.com/account/plans"),
    "LinkedIn Premium": (["linkedin"], "https://www.linkedin.com/premium/manage/"),
    "Uber One": (["uber one"], "https://help.uber.com/riders/article/cancel-uber-one"),
    "DashPass": (["dashpass", "doordash dashpass"], "https://www.doordash.com/dashpass/manage"),
    "Canva": (["canva"], "https://www.canva.com/settings/billing-and-teams"),
    "Grammarly": (["grammarly"], "https://account.grammarly.com/subscription"),
    "NYTimes": (["nytimes", "new york times", "nyt "], "https://myaccount.nytimes.com/seg/subscription"),
    "Patreon": (["patreon"], "https://www.patreon.com/settings/memberships"),
    "iCloud": (["icloud"], "https://support.apple.com/en-us/118428"),
    "Xbox Game Pass": (["xbox", "game pass"], "https://account.microsoft.com/services"),
    "PlayStation Plus": (["playstation", "sony interactive"], "https://www.playstation.com/en-us/support/subscriptions/cancel-playstation-subscriptions/"),
    "Nintendo Online": (["nintendo"], "https://accounts.nintendo.com/shop/subscription"),
    "JioHotstar": (["jiohotstar", "hotstar", "jiostar"], "https://www.hotstar.com"),
    "ZEE5": (["zee5"], "https://www.zee5.com"),
    "SonyLIV": (["sonyliv", "sony liv"], "https://www.sonyliv.com"),
    "Swiggy One": (["swiggy one"], "https://www.swiggy.com"),
    "Zomato Gold": (["zomato gold"], "https://www.zomato.com"),
    "Crunchyroll": (["crunchyroll"], "https://www.crunchyroll.com/account/membership"),
    "Twitch": (["twitch"], "https://www.twitch.tv/subscriptions"),
    "Notion": (["notion.so", "notion labs"], "https://www.notion.so/help/upgrade-or-downgrade-your-plan"),
    "GitHub": (["github"], "https://github.com/settings/billing"),
    "Headspace": (["headspace"], "https://www.headspace.com/subscriptions"),
    "Calm": (["calm.com"], "https://www.calm.com/account"),
    "Tinder": (["tinder"], "https://help.tinder.com"),
    "Bumble": (["bumble"], "https://bumble.com/help"),
    "Hinge": (["hinge"], "https://help.hinge.co"),
    "Strava": (["strava"], "https://www.strava.com/account"),
    "NordVPN": (["nordvpn", "nordsec"], "https://my.nordaccount.com"),
    "ExpressVPN": (["expressvpn"], "https://www.expressvpn.com/subscriptions"),
    "Walmart+": (["walmart+", "walmart plus", "wmt plus"], "https://www.walmart.com/plus/account"),
}

_NOISE = re.compile(
    r"(\b(pos|ach|debit|card|purchase|recurring|payment|online|www|com|inc|llc|ltd|us|usa)\b"
    r"|#?\d{3,}|\*|x{3,}\d*|\b[a-z]{2}\s*$|[^a-z0-9+ ])"
)


def normalize(desc):
    """'NETFLIX.COM 866-579-7172 CA' -> 'Netflix'; unknown names get a cleaned key."""
    low = desc.lower()
    for name, (words, _) in KNOWN.items():
        if any(w in low for w in words):
            return name
    key = _NOISE.sub(" ", low)
    key = " ".join(key.split()[:3])
    return key.title() or desc.strip()


def cancel_url(name):
    k = KNOWN.get(name)
    return k[1] if k else None
