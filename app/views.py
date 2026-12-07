import os
os.environ["TF_USE_LEGACY_KERAS"] = "1"

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.views.decorators.cache import cache_control
from django.contrib.auth.decorators import login_required
import joblib
import re


def index(request):
    return render(request, 'index.html')


# ==============================
# 1. Preprocess & De-obfuscate Functions
# ==============================

def deobfuscate_text(text):
    text = text.lower()

    # -----------------------------------------------
    # STEP 0: Replace asterisks used as vowel masks
    # e.g. f**k -> fuuk, s**x -> suux, k*ll -> kull
    # This must run FIRST before any pattern matching
    # -----------------------------------------------
    text = re.sub(r'(?<=[a-zA-Z])\*+(?=[a-zA-Z])',
                  lambda m: 'u' * len(m.group()), text)

    # -----------------------------------------------
    # STEP 1: Strip separator characters inside words
    # e.g. s-e-x -> sex, w-o-r-s-t -> worst
    # -----------------------------------------------
    text = re.sub(r'(?<=[a-z])[*_\-\.](?=[a-z])', '', text)

    # -----------------------------------------------
    # STEP 2: Obfuscation pattern replacements
    # -----------------------------------------------
    obfuscation_patterns = {

        # === FUCK variants ===
        r'f[\W_]*u[\W_]*c[\W_]*k':                                              'fuck',
        r'f[\W_]*\*+[\W_]*k':                                                   'fuck',
        r'f[\W_]*u[\W_]*k\b':                                                   'fuck',
        r'ph[\W_]*u[\W_]*c[\W_]*k':                                             'fuck',
        r'fvck|fook|f0ck|f00k|phuck|fuc|fuk|fuq':                              'fuck',
        r'fuuk|fuuuk':                                                           'fuck',   # from * replacement
        r'f[\W_]*u[\W_]*c[\W_]*k[\W_]*e[\W_]*r':                               'fucker',
        r'f[\W_]*u[\W_]*c[\W_]*k[\W_]*i[\W_]*n[\W_]*g':                        'fucking',
        r'fkin|fkn|effin|effing|friggin|friggen|freakin':                       'fucking',

        # === SHIT variants ===
        r's[\W_]*h[\W_]*i[\W_]*t':                                              'shit',
        r'\$[\W_]*h[\W_]*i[\W_]*t':                                             'shit',
        r's[\W_]*h[\W_]*1[\W_]*t|sh!t|sh\*t|\$hit|\$h1t|sh1t|sheit':          'shit',
        r's[\W_]*h[\W_]*i[\W_]*t[\W_]*t[\W_]*y':                               'shitty',
        r'bulls[\W_]*h[\W_]*i[\W_]*t':                                          'bullshit',

        # === BITCH variants ===
        r'b[\W_]*i[\W_]*t[\W_]*c[\W_]*h':                                      'bitch',
        r'b1tch|b!tch|bi\*ch|bytch|biatch|beatch|b\*tch|b\*\*ch':             'bitch',

        # === ASS / ASSHOLE variants ===
        r'\ba[\W_]*s[\W_]*s\b':                                                 'ass',
        r'\b@[\W_]*s[\W_]*s\b|\ba\*\*\b|\ba55\b|\ba\$\$\b':                   'ass',
        r'a[\W_]*s[\W_]*s[\W_]*h[\W_]*o[\W_]*l[\W_]*e':                       'asshole',
        r'@sshole|azzhole|a55hole|a\*\*hole|ar\$ehole|a\$\$hole':              'asshole',

        # === BASTARD variants ===
        r'b[\W_]*a[\W_]*s[\W_]*t[\W_]*a[\W_]*r[\W_]*d':                       'bastard',
        r'b\*stard|ba\$tard|bast@rd|b4stard|b@stard':                          'bastard',

        # === CUNT variants ===
        r'c[\W_]*u[\W_]*n[\W_]*t':                                              'cunt',
        r'c\*\*t|c\*nt|cu\*t|kunt|cvnt|c\.u\.n\.t':                           'cunt',

        # === DICK variants ===
        r'd[\W_]*i[\W_]*c[\W_]*k':                                              'dick',
        r'd1ck|d!ck|d\*ck|d\*\*k|dik|d1k|d\xeeck':                           'dick',
        r'd[\W_]*i[\W_]*c[\W_]*k[\W_]*h[\W_]*e[\W_]*a[\W_]*d':                'dickhead',

        # === COCK variants ===
        r'c[\W_]*o[\W_]*c[\W_]*k':                                              'cock',
        r'c0ck|c\*ck|c\*\*k|kok|kock|coq':                                    'cock',
        r'c[\W_]*o[\W_]*c[\W_]*k[\W_]*s[\W_]*u[\W_]*c[\W_]*k[\W_]*e[\W_]*r': 'cocksucker',

        # === PRICK variants ===
        r'p[\W_]*r[\W_]*i[\W_]*c[\W_]*k':                                      'prick',
        r'pr!ck|pr\*ck|p\*ick|prik':                                           'prick',

        # === WHORE variants ===
        r'w[\W_]*h[\W_]*o[\W_]*r[\W_]*e':                                      'whore',
        r'wh0re|wh\*re|whor3|wh0r3|h0re|h\*re':                              'whore',

        # === SLUT variants ===
        r's[\W_]*l[\W_]*u[\W_]*t':                                              'slut',
        r'sl\*t|\$lut|5lut|sl00t|sloot':                                       'slut',

        # === TWAT variants ===
        r't[\W_]*w[\W_]*a[\W_]*t':                                              'twat',
        r'tw@t|tw\*t|twatt':                                                    'twat',

        # === PUSSY variants ===
        r'p[\W_]*u[\W_]*s[\W_]*s[\W_]*y':                                      'pussy',
        r'pu\$\$y|pus\$y|p\*ssy|pvssy|pussi|pussey|pusi':                     'pussy',

        # === WANKER / TOSSER / BOLLOCKS (British) ===
        r'w[\W_]*a[\W_]*n[\W_]*k[\W_]*e[\W_]*r':                              'wanker',
        r'w@nker|w\*nker|wankr':                                                'wanker',
        r't[\W_]*o[\W_]*s[\W_]*s[\W_]*e[\W_]*r':                              'tosser',
        r'b[\W_]*o[\W_]*l[\W_]*l[\W_]*o[\W_]*c[\W_]*k[\W_]*s':               'bollocks',

        # === MOTHERFUCKER variants ===
        r'm[\W_]*o[\W_]*t[\W_]*h[\W_]*e[\W_]*r[\W_]*f[\W_]*u[\W_]*c[\W_]*k[\W_]*e[\W_]*r': 'motherfucker',
        r'\bmf\b|\bm\.f\.\b|mofo|mfo|mtherfcker|motherf\*cker|motherf\*\*ker': 'motherfucker',

        # === SEX variants — EXPANDED ===
        r's[\W_]*e[\W_]*x':                                                     'sex',
        r's\*x|se\*|s3x|\$ex|5ex':                                             'sex',
        r's[\W_]*u+[\W_]*x':                                                    'sex',    # suux -> sex (from s**x)
        r'\bsx\b|\bs\.x\b':                                                     'sex',    # sx, s.x

        # === RAPE variants ===
        r'r[\W_]*a[\W_]*p[\W_]*e':                                              'rape',
        r'r\*pe|r@pe|r4pe|rap3':                                                'rape',

        # === KILL variants — EXPANDED ===
        r'k[\W_]*i[\W_]*l[\W_]*l':                                              'kill',
        r'k!ll|ki11|k1ll|k\*ll|kil':                                           'kill',
        r'k[\W_]*u+[\W_]*l[\W_]*l':                                             'kill',   # kull -> kill (from k*ll)
        r'\bkll\b|\bk\.l\.l\b':                                                 'kill',   # kll, k.l.l

        # === DIE / DEAD variants ===
        r'\bd[\W_]*i[\W_]*e\b':                                                 'die',
        r'd13|d1e|dy|d\*e':                                                     'die',

        # === HATE variants ===
        r'h[\W_]*a[\W_]*t[\W_]*e':                                              'hate',
        r'h8|h\*te|h4te':                                                       'hate',

        # === DAMN variants ===
        r'd[\W_]*a[\W_]*m[\W_]*n':                                              'damn',
        r'd@mn|d4mn|dmn|d\*mn':                                                 'damn',

        # === HELL variants ===
        r'h[\W_]*e[\W_]*l[\W_]*l':                                              'hell',
        r'h3ll|h\*ll|hel1':                                                     'hell',

        # === RETARD variants ===
        r'r[\W_]*e[\W_]*t[\W_]*a[\W_]*r[\W_]*d':                              'retard',
        r'ret@rd|r3tard|ret4rd|r\*tard':                                        'retard',

        # === IDIOT variants ===
        r'i[\W_]*d[\W_]*i[\W_]*o[\W_]*t':                                      'idiot',
        r'1d10t|1di0t|idi\*t|idy0t|idioot':                                    'idiot',

        # === STUPID variants ===
        r'st[\W_]*u[\W_]*p[\W_]*i[\W_]*d':                                     'stupid',
        r'5tupid|stup1d|\$tupid|stoopid':                                       'stupid',

        # === LOSER variants ===
        r'l[\W_]*o[\W_]*s[\W_]*e[\W_]*r':                                      'loser',
        r'l0ser|lo\$er|l\*ser|looser':                                          'loser',

        # === NIGGA / NIGGER (slur) ===
        r'n[\W_]*i[\W_]*g[\W_]*g[\W_]*[ae]r?':                                'nigger',
        r'n\*gg[ae]r?|n1gg[ae]r?|n!gg[ae]r?|n\*\*\*\*r?':                   'nigger',
        r'\bnig\b|\bnigg\b':                                                   'nigger',

        # === FAGGOT variants ===
        r'f[\W_]*a[\W_]*g[\W_]*g[\W_]*o[\W_]*t':                             'faggot',
        r'f@ggot|f4ggot|f\*ggot|fagg0t|phag|phaggot':                        'faggot',
        r'\bfag\b':                                                             'fag',

        # === TRANNY variants ===
        r't[\W_]*r[\W_]*a[\W_]*n[\W_]*n[\W_]*y':                             'tranny',
        r'tr@nny|tr4nny|tran\$|trann':                                         'tranny',

        # === NAZI variants ===
        r'n[\W_]*a[\W_]*z[\W_]*i':                                             'nazi',
        r'n@zi|n4zi|naz1|\$wastika|sw@stika':                                  'nazi',

        # === TERRORIST variants ===
        r't[\W_]*e[\W_]*r[\W_]*r[\W_]*o[\W_]*r[\W_]*i[\W_]*s[\W_]*t':       'terrorist',
        r'terr0rist|t3rrorist|t\*rrorist':                                     'terrorist',

        # === SUICIDE variants ===
        r's[\W_]*u[\W_]*i[\W_]*c[\W_]*i[\W_]*d[\W_]*e':                      'suicide',
        r'su1cide|\$uicide|suic1de|su!cide':                                   'suicide',

        # === PORN variants — EXPANDED ===
        r'p[\W_]*o[\W_]*r[\W_]*n':                                             'porn',
        r'p0rn|pr0n|p\*rn|pornn|p\*\*n':                                      'porn',
        r'p[\W_]*u+[\W_]*r[\W_]*n':                                            'porn',   # purn -> porn (from p*rn)
        r'\bprn\b|\bp\.o\.r\.n\b':                                             'porn',   # prn, p.o.r.n

        # === COCAINE / DRUG variants ===
        r'c[\W_]*o[\W_]*c[\W_]*a[\W_]*i[\W_]*n[\W_]*e':                      'cocaine',
        r'c0caine|c\*caine|coke|c0ke|cr4ck|cr\*ck':                          'cocaine',

        # === PEDO / PEDOPHILE variants ===
        r'p[\W_]*e[\W_]*d[\W_]*o':                                             'pedo',
        r'p3do|p\*do|paedo|paedophile|ped0':                                 'pedo',

        # === SPAM SYMBOLS (used to bypass filters) ===
        r'[\u200b\u200c\u200d\ufeff]': '',   # Zero-width characters
        r'[\u00ad]': '',                       # Soft hyphen
    }

    for pattern, replacement in obfuscation_patterns.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # -----------------------------------------------
    # STEP 3: Repeated character normalization
    # e.g. fuuuuck -> fuuck, shiiiit -> shiit
    # -----------------------------------------------
    text = re.sub(r'(.)\1{2,}', r'\1\1', text)

    # -----------------------------------------------
    # STEP 4: Spaced-out letters detection
    # e.g. "f u c k", "s h i t", "b i t c h"
    # -----------------------------------------------
    spaced_patterns = {
        r'\bf\s+u\s+c\s+k\b':               'fuck',
        r'\bs\s+h\s+i\s+t\b':               'shit',
        r'\bb\s+i\s+t\s+c\s+h\b':          'bitch',
        r'\bd\s+i\s+c\s+k\b':               'dick',
        r'\bc\s+u\s+n\s+t\b':               'cunt',
        r'\bc\s+o\s+c\s+k\b':               'cock',
        r'\bp\s+r\s+i\s+c\s+k\b':          'prick',
        r'\bk\s+i\s+l\s+l\b':               'kill',
        r'\bs\s+e\s+x\b':                   'sex',
        r'\bh\s+a\s+t\s+e\b':              'hate',
        r'\ba\s+s\s+s\b':                   'ass',
        r'\bd\s+a\s+m\s+n\b':              'damn',
        r'\br\s+a\s+p\s+e\b':              'rape',
        r'\bd\s+i\s+e\b':                   'die',
        r'\bh\s+e\s+l\s+l\b':             'hell',
        r'\bp\s+o\s+r\s+n\b':             'porn',
        r'\bn\s+i\s+g\s+g\s+[ae]\s+r?\b': 'nigger',
        r'\bs\s+l\s+u\s+t\b':             'slut',
        r'\bw\s+h\s+o\s+r\s+e\b':        'whore',
        r'\bp\s+u\s+s\s+s\s+y\b':        'pussy',
    }
    for pattern, replacement in spaced_patterns.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # -----------------------------------------------
    # STEP 5: Emoji / Unicode symbol substitutions
    # -----------------------------------------------
    emoji_subs = {
        '🖕': 'fuck',
        '💩': 'shit',
        '🔞': 'sex',
        '🍆': 'dick',
        '🐀': 'rat',
        '🐷': 'pig',
        '🤡': 'clown',
        '☠️': 'die',
        '💀': 'die',
        '🔫': 'shoot',
        '🔪': 'stab',
        '💣': 'bomb',
        '😈': 'evil',
        '👿': 'devil',
    }
    for emoji, word in emoji_subs.items():
        text = text.replace(emoji, f' {word} ')

    # -----------------------------------------------
    # STEP 6: Expanded leetspeak mapping
    # -----------------------------------------------
    leet_map = {
        '@': 'a', '4': 'a', 'á': 'a', 'à': 'a', 'â': 'a', 'ä': 'a',
        '3': 'e', 'é': 'e', 'è': 'e', 'ê': 'e', 'ë': 'e',
        '!': 'i', '1': 'i', '|': 'i', 'í': 'i', 'ì': 'i', 'î': 'i', 'ï': 'i',
        '0': 'o', 'ó': 'o', 'ò': 'o', 'ô': 'o', 'ö': 'o',
        '$': 's', '5': 's', 'ß': 's',
        '7': 't', '+': 't',
        '(': 'c', '¢': 'c',
        'ñ': 'n',
        'µ': 'u', 'ú': 'u', 'ù': 'u', 'û': 'u', 'ü': 'u',
        'ÿ': 'y', 'ý': 'y',
        'ž': 'z', '2': 'z',
        '8': 'b', '6': 'g', '9': 'g',
        '><': 'x', '%': 'x',
    }
    for obfuscated, normal in leet_map.items():
        text = text.replace(obfuscated, normal)

    # -----------------------------------------------
    # STEP 7: Remove zero-width & invisible characters
    # -----------------------------------------------
    text = re.sub(r'[\u200b-\u200f\u202a-\u202e\ufeff\u00ad]', '', text)

    # -----------------------------------------------
    # STEP 8: Normalize whitespace
    # -----------------------------------------------
    text = re.sub(r'\s+', ' ', text).strip()

    return text


def preprocess_text(text):
    text = text.lower()
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    text = re.sub(r"#\w+", "", text)
    text = re.sub(r"[^a-zA-Z\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ==============================
# 2. Load Model + Vectorizer
# ==============================
model_path = "dataset/sentimenttext/sentiment_model.pkl"
vectorizer_path = "dataset/sentimenttext/tfidf_vectorizer.pkl"

model = joblib.load(model_path)
vectorizer = joblib.load(vectorizer_path)

NEGATIVE_WORDS = [
    # === PROFANITY - CORE ===
    'fuck', 'fucking', 'fucker', 'fucked', 'fucks', 'motherfucker', 'motherfucking',
    'shit', 'shitting', 'shitty', 'bullshit', 'horseshit', 'shithead', 'shitstorm',
    'bitch', 'bitching', 'bitchy', 'bitched', 'sonofabitch',
    'ass', 'asshole', 'jackass', 'smartass', 'dumbass', 'badass', 'asses',
    'bastard', 'bastards',
    'cunt', 'cunts',
    'dick', 'dicks', 'dickhead', 'dickface',
    'cock', 'cocks', 'cocksucker', 'cocky',
    'prick', 'pricks',
    'whore', 'whores', 'whorehouse',
    'slut', 'slutty', 'sluts',
    'twat', 'twats',
    'piss', 'pissed', 'pisses', 'pissing', 'pissoff',
    'damn', 'damned', 'dammit', 'goddamn', 'goddammit',
    'hell', 'hellhole',
    'crap', 'crappy', 'craps',
    'arse', 'arsehole',
    'bollocks', 'wanker', 'wankers', 'tosser', 'tossers',
    'bugger', 'buggers', 'buggered',
    'bloke', 'sod', 'sodding',
    'fag', 'faggot', 'faggots',

    # === SEXUAL TERMS (Abuse Context) ===
    'sex', 'sexy', 'sexting', 'sexual', 'porn', 'pornography',
    'nude', 'nudes', 'naked', 'boobs', 'tits', 'titties',
    'penis', 'vagina', 'pussy', 'pussies', 'clitoris',
    'rape', 'rapist', 'raping', 'raped', 'molest', 'molester',
    'grope', 'groping', 'fondle', 'fondling',
    'pedophile', 'pedo', 'paedophile', 'groomer', 'grooming',
    'pervert', 'perverted', 'perv', 'creep', 'creepy',
    'harass', 'harassment', 'stalker', 'stalking', 'stalk',
    'voyeur', 'exhibitionist', 'fetish',

    # === SLURS - RACIAL / ETHNIC ===
    'nigger', 'nigga', 'negro', 'chink', 'gook', 'spic', 'wetback',
    'kike', 'hymie', 'kraut', 'raghead', 'towelhead', 'sandnigger',
    'beaner', 'zipperhead', 'slant', 'jap', 'nip',
    'coon', 'sambo', 'darkie', 'pickaninny',
    'paki', 'coolie', 'brownie',
    'honky', 'cracker', 'whitey', 'redneck',
    'gypsy', 'gypo', 'pikey',

    # === SLURS - GENDER / SEXUALITY ===
    'dyke', 'dykes', 'tranny', 'trannies', 'shemale', 'he-she',
    'queer', 'homo', 'sissy', 'pansy', 'sodomite',
    'bimbo', 'skank', 'skanky', 'hoe', 'hoes',
    'femboy', 'incel',

    # === SLURS - DISABILITY / MENTAL HEALTH ===
    'retard', 'retarded', 'retards',
    'idiot', 'idiots', 'idiotic',
    'moron', 'moronic', 'morons',
    'imbecile', 'imbeciles',
    'stupid', 'stupidity',
    'dumb', 'dumber', 'dumbest',
    'lunatic', 'lunatics',
    'psycho', 'psychotic', 'schizo',
    'spaz', 'spastic',
    'mong', 'mongoloid',
    'cripple', 'crippled',

    # === INSULTS / GENERAL ABUSE ===
    'loser', 'losers', 'pathetic', 'worthless', 'useless', 'hopeless',
    'ugly', 'hideous', 'disgusting', 'revolting', 'repulsive', 'vile',
    'gross', 'nasty', 'filthy', 'dirty', 'scum', 'scumbag', 'lowlife',
    'trash', 'garbage', 'waste', 'junk', 'rubbish',
    'rat', 'snake', 'pig', 'dog', 'swine', 'vermin', 'parasite', 'leech',
    'freak', 'weirdo', 'cretin', 'fool', 'buffoon', 'clown', 'joke',
    'failure', 'disappointment', 'disaster', 'embarrassment',
    'coward', 'wimp', 'weakling', 'spineless', 'gutless',
    'liar', 'cheat', 'cheater', 'fraud', 'faker', 'phony',
    'hypocrite', 'backstabber', 'traitor', 'sellout',
    'narcissist', 'sociopath', 'psychopath', 'manipulator',
    'bully', 'bullied', 'bullying', 'abuser', 'abusive',
    'toxic', 'poisonous', 'corrupt', 'crooked', 'rotten',
    'shameless', 'immoral', 'degenerate', 'depraved', 'wicked', 'evil',
    'monster', 'demon', 'devil', 'satanic',

    # === THREATS / VIOLENT LANGUAGE ===
    'kill', 'killing', 'killed', 'killer',
    'murder', 'murdering', 'murdered', 'murderer',
    'die', 'dying', 'dead', 'death', 'deaths',
    'destroy', 'destroying', 'destroyed', 'destruction',
    'hurt', 'hurting', 'pain',
    'harm', 'harming', 'harmed',
    'attack', 'attacking', 'attacked', 'attacker',
    'stab', 'stabbing', 'stabbed',
    'shoot', 'shooting', 'shot', 'shooter',
    'bomb', 'bombing', 'bombed', 'bomber',
    'explode', 'explosion', 'explosive',
    'massacre', 'slaughter', 'slaughtering',
    'strangle', 'strangling', 'choke', 'choking',
    'beat', 'beating', 'beaten',
    'punch', 'punching', 'punched',
    'kick', 'kicking', 'kicked',
    'torture', 'torturing', 'tortured',
    'execute', 'execution', 'lynching', 'lynch',
    'eliminate', 'exterminate', 'eradicate',
    'genocide', 'ethnic cleansing',
    'suicide', 'suicidal',

    # === ONLINE / SOCIAL MEDIA SPECIFIC ===
    'troll', 'trolling', 'trolled',
    'spam', 'spamming', 'spammer',
    'bot', 'bots', 'botted',
    'fake', 'fakery',
    'doxx', 'doxxed', 'doxxing',
    'hack', 'hacked', 'hacker', 'hacking',
    'leak', 'leaked', 'leaking',
    'expose', 'exposed', 'exposing',
    'cancel', 'cancelled', 'cancelling',
    'ratio', 'ratioed',
    'roast', 'roasted', 'roasting',
    'clout', 'cloutchaser',
    'simp', 'simping', 'simped',
    'shill', 'shilling',

    # === NEGATIVE EMOTIONS / DESCRIPTORS ===
    'hate', 'hating', 'hated', 'hateful', 'hatred',
    'disgust', 'disgusted', 'disgusting',
    'horrified', 'horrific', 'horrible', 'horror',
    'terrible', 'terribly', 'terrified',
    'awful', 'awfully',
    'worst', 'worse', 'bad', 'badly',
    'angry', 'anger', 'furious', 'fury', 'rage', 'raging',
    'bitter', 'bitterly', 'bitterness',
    'jealous', 'jealousy', 'envious', 'envy',
    'depressed', 'depression', 'depressing',
    'anxious', 'anxiety',
    'miserable', 'misery',
    'suffering', 'suffer',
    'traumatic', 'trauma', 'traumatized',
    'paranoid', 'paranoia',
    'delusional', 'delusion',
    'obsessed', 'obsession',
    'addicted', 'addiction',
    'shameful', 'shame', 'ashamed',
    'guilty', 'guilt',
    'regret', 'regretful',
    'hopeless', 'helpless', 'worthless',
    'broken', 'shattered', 'crushed', 'devastated',
    'betrayed', 'betrayal',
    'rejected', 'rejection',
    'humiliated', 'humiliation',
    'embarrassed', 'embarrassment',

    # === DRUG / ILLEGAL ACTIVITY RELATED ===
    'drugs', 'drug', 'druggie',
    'cocaine', 'coke', 'crack', 'heroin', 'meth', 'methamphetamine',
    'weed', 'marijuana', 'cannabis', 'dope', 'stoner',
    'drunk', 'drunkard', 'alcoholic', 'booze',
    'overdose', 'junkie', 'addict',
    'dealer', 'smuggler', 'trafficking',
    'prostitute', 'prostitution', 'escort', 'pimp',
    'thief', 'stealing', 'steal', 'robber', 'robbery',
    'criminal', 'crime', 'illegal', 'unlawful',
    'gangster', 'gang', 'thug', 'mafia',
    'terrorist', 'terrorism', 'extremist', 'radicalize',

    # === EXTREME / HATEFUL IDEOLOGIES ===
    'nazi', 'fascist', 'racist', 'racism', 'white supremacist',
    'antisemite', 'antisemitic', 'islamophobe', 'islamophobic',
    'xenophobe', 'xenophobic', 'homophobe', 'homophobic',
    'transphobe', 'transphobic', 'bigot', 'bigotry',
    'supremacist', 'segregationist',
]

POSITIVE_WORDS = [
    'love', 'incredible', 'fantastic', 'great', 'amazing', 'stunning', 'happy', 'brilliant',
    'outstanding', 'adorable', 'perfect', 'excellent', 'exceptional', 'delicious', 'wonderful',
    'gorgeous', 'beautiful', 'elegant', 'fun', 'relaxed', 'clever', 'phenomenal', 'rockstar',
    'joy', 'peace', 'visionary', 'professional', 'gift', 'strength', 'courage', 'original',
    'achievement', 'game-changer', 'inspiration', 'masterpiece', 'genius', 'paradise', 'blessing',
    'excellence', 'so', 'absolutely', 'truly', 'highly', 'purely', 'exactly', 'incredibly',
    'recommend', 'congratulations', 'nailed', 'inspired', 'motivated', 'obsessed', 'impressed',
    'satisfied', 'thrilled', 'excited', 'much', 'pure',
]


# ==============================
# 3. Prediction Logic
# FIX: Uses substring matching (w in clean) in addition to
#      whole-word matching (w in clean_words) so that words
#      like 'sex', 'porn', 'kill' and their obfuscated forms
#      (s**x, p*rn, k@ll, ki*l) are always caught as Negative.
# ==============================
def predict_sentiment(text):
    normalized = deobfuscate_text(text)
    clean = preprocess_text(normalized)

    # ---- RULE-BASED OVERRIDE ----
    clean_words = clean.split()

    for w in NEGATIVE_WORDS:
        # Check exact whole-word match AND substring match
        if w in clean_words or w in clean:
            return "Negative", {"Negative": 1.0, "Neutral": 0.0, "Positive": 0.0}

    for w in POSITIVE_WORDS:
        if w in clean_words or w in clean:
            return "Positive", {"Positive": 1.0, "Neutral": 0.0, "Negative": 0.0}

    # ---- ML Prediction (fallback) ----
    vec = vectorizer.transform([clean])
    pred = model.predict(vec)[0]
    probs = model.predict_proba(vec)[0]

    return pred, dict(zip(model.classes_, probs))


# ==============================
# 4. Views
# ==============================

@login_required(login_url="log_in")
@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def sentiment_text_tool(request):
    result = None
    probabilities = None
    result_message = ""
    user_text = ""

    if request.method == "POST":
        user_text = request.POST.get("text_input", "").strip()

        if user_text:
            label, probability_map = predict_sentiment(user_text)

            if label == "Positive":
                result_message = "✅ This sentence is **Positive**! The tone is happy and optimistic."
            elif label == "Negative":
                result_message = "⚠️ This sentence is **Negative**! The tone expresses dissatisfaction or sadness."
            else:
                result_message = "😐 This sentence is **Neutral**. It doesn't show strong positive or negative emotion."

            result = label
            probabilities = probability_map

    return render(request, "sentiment_text_tool.html", {
        "result": result,
        "result_message": result_message,
        "probabilities": probabilities,
        "user_text": user_text,
    })


@login_required(login_url="log_in")
@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def dashboard(request):
    return render(request, 'dashboard.html')


def register(request):
    if request.method == "POST":
        fname = request.POST.get('fname')
        lname = request.POST.get('lname')
        username = request.POST.get('username')
        password = request.POST.get('password')
        cpassword = request.POST.get('cpassword')

        if password != cpassword:
            messages.error(request, "Passwords do not match!")
            return redirect("register")

        if User.objects.filter(username=username).exists():
            messages.error(request, "User already exists!")
            return redirect("register")

        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=fname,
            last_name=lname,
            email=username,
        )

        messages.success(request, "Registration Successfully.")
        return redirect("log_in")

    return render(request, "register.html")


def log_in(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, "Logged in successfully.")
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid credentials. Please try again.")
            return redirect("log_in")

    return render(request, "log_in.html")


import pandas as pd

@login_required(login_url="log_in")
@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def predict_profile(request):
    prediction = None
    form_data = {}
    error_message = None
    success_message = None

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == "load_random" and request.FILES.get('csv_file'):
            try:
                df = pd.read_csv(request.FILES['csv_file'])

                if 'fake_account' in df.columns:
                    df = df.drop(columns=['fake_account'])

                random_row = df.sample(n=1).iloc[0]

                form_data = {}
                for col, val in random_row.to_dict().items():
                    if pd.isna(val):
                        form_data[col] = 0
                    else:
                        form_data[col] = val

                success_message = "✅ Random profile loaded successfully! Now click 'Predict'."

            except Exception as e:
                error_message = f"CSV Error: {str(e)}"

        elif action == "predict":
            try:
                def safe_float(val, default=0):
                    if val is None or val == '' or str(val).strip() == '':
                        return default
                    try:
                        return float(val)
                    except Exception:
                        return default

                data = {
                    'username':                  request.POST.get('username', 'unknown'),
                    'bio_length':                safe_float(request.POST.get('bio_length')),
                    'num_followers':             safe_float(request.POST.get('num_followers')),
                    'num_following':             safe_float(request.POST.get('num_following')),
                    'num_posts':                 safe_float(request.POST.get('num_posts')),
                    'profile_picture':           safe_float(request.POST.get('profile_picture')),
                    'account_age_days':          safe_float(request.POST.get('account_age_days')),
                    'has_url':                   safe_float(request.POST.get('has_url')),
                    'avg_likes_per_post':        safe_float(request.POST.get('avg_likes_per_post')),
                    'avg_comments_per_post':     safe_float(request.POST.get('avg_comments_per_post')),
                    'suspicious_words_in_bio':   safe_float(request.POST.get('suspicious_words_in_bio')),
                    'verified_account':          safe_float(request.POST.get('verified_account')),
                    'posting_frequency':         safe_float(request.POST.get('posting_frequency')),
                    'engagement_rate':           safe_float(request.POST.get('engagement_rate')),
                }

                X_input = pd.DataFrame([data])
                model_data = joblib.load('dataset/fake_profile_model1.joblib')

                clf = model_data['model']
                features = model_data.get('feature_columns')

                X_input = X_input[features]
                prediction = clf.predict(X_input)[0]

                form_data = data
                success_message = "✅ Prediction Done!"

            except Exception as e:
                error_message = f"Error: {str(e)}"

    return render(request, 'predict_profile.html', {
        'prediction': prediction,
        'form_data': form_data,
        'error_message': error_message,
        'success_message': success_message,
    })


from tensorflow.keras.models import load_model
import numpy as np
from tensorflow.keras.preprocessing import image
import os

sentiment_model = load_model("dataset/sentiment_model.h5")


def preprocess_image(img_path):
    img = image.load_img(img_path, target_size=(224, 224))
    img_array = image.img_to_array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array


def sentiment_predict(request):
    result = None
    result_message = ""
    confidence = None

    if request.method == "POST" and request.FILES.get("image"):
        img_file = request.FILES["image"]

        img_path = "temp_img.jpg"
        with open(img_path, "wb+") as f:
            for chunk in img_file.chunks():
                f.write(chunk)

        img_array = preprocess_image(img_path)
        prediction = sentiment_model.predict(img_array)

        confidence_score = float(prediction[0][0])

        if confidence_score > 0.5:
            result = "Positive"
            result_message = "✅ This image shows <strong>Positive</strong> sentiment! It appears happy, bright, or uplifting."
        else:
            result = "Negative"
            result_message = "⚠️ This image shows <strong>Negative</strong> sentiment! It appears sad, dark, or depressing."

        confidence = round(confidence_score * 100, 2)

        if os.path.exists(img_path):
            os.remove(img_path)

    return render(request, "sentiment_form.html", {
        "result": result,
        "result_message": result_message,
        "confidence": confidence,
    })


@login_required(login_url="log_in")
@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def log_out(request):
    logout(request)
    return redirect("log_in")