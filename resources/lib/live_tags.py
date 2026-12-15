"""Live tags of the site: the category tags that currently have live models, grouped as on the site.

The API sends tag ids only (e.g. "hairColorRed"). The names come from the site's own files, as the site
shows them, in the language of the UI:
- The API config/initial names the folder of the site's files (staticRoot).
- There, loadable-stats.json lists the current file names. A file name changes when its content changes.
- The program file bootstrap.<code>.js holds the order of the tag ids ("tagGenders": gender, then tag id),
  the text file translations-main-json.<language>.<code>.js the names in the same order.
Both are downloaded only when the name of the text file has changed, the result is kept in addon_data.
No xbmc import, so scripts can use this module too.
"""
import json
import os
import re
import urllib.parse
import urllib.request

try:
    from resources.lib.http_headers import FORWARD_HEADERS
except ImportError:
    from http_headers import FORWARD_HEADERS

API_LIVE_TAGS = "https://stripchat.com/api/front/models/liveTags?primaryTag={0}"
API_CONFIG = "https://stripchat.com/api/front/v3/config/initial"
STATIC_ROOT = "https://assets.chapturist.com/assets"

# Names of the tag groups, copied from the site's files translations_<language>.<code>.js (key "tagGroups").
# The API does not name that file. A group missing here shows its id.
GROUP_NAMES = {
    "en": {"age": "Age", "allTags": "Popular", "hairLength": "Hair Length", "bodyType": "Body Type",
           "categories": "Categories", "ethnicity": "Ethnicity", "device": "Device", "hairColor": "Hair",
           "interestedIn": "Interested in", "main": "Main", "orientation": "Orientation", "personalized": "For you",
           "privatePrice": "Private Shows", "sex": "Sex", "specials": "Specials"},
    "de": {"age": "Alter", "allTags": "Beliebt", "hairLength": "Haarlänge", "bodyType": "Figur",
           "categories": "Kategorien", "ethnicity": "Ethnizität", "device": "Gerät", "hairColor": "Haarfarbe",
           "interestedIn": "Interessiert an", "main": "Haupt", "orientation": "Orientierung",
           "personalized": "Für dich", "privatePrice": "Privat-Shows", "sex": "Geschlecht", "specials": "Specials"},
    "es": {"age": "Edad", "allTags": "Populares", "hairLength": "Longitud del pelo", "bodyType": "Tipo de cuerpo",
           "categories": "Categorías", "ethnicity": "Etnia", "device": "Dispositivo", "hairColor": "Pelo",
           "interestedIn": "Me interesan", "main": "Principal", "orientation": "Orientación",
           "personalized": "Para ti", "privatePrice": "Shows Privados", "sex": "Sexo", "specials": "Especiales"},
    "fr": {"age": "Âge", "allTags": "Populaire", "hairLength": "Longueur des cheveux", "bodyType": "Silhouette",
           "categories": "Catégories", "ethnicity": "Ethnicité", "device": "Appareil", "hairColor": "Cheveux",
           "interestedIn": "Intéressé par", "main": "Principal", "orientation": "Orientation",
           "personalized": "Pour vous", "privatePrice": "Shows privés", "sex": "Sexe", "specials": "Spécialités"},
    "it": {"age": "Età", "allTags": "Popolari", "hairLength": "Lunghezza capelli",
           "bodyType": "Tipo di corporatura", "categories": "Categorie", "ethnicity": "Etnicità",
           "device": "Dispositivo", "hairColor": "Capelli", "interestedIn": "Interessata/o a", "main": "Principale",
           "orientation": "Orientamento", "personalized": "Per te", "privatePrice": "Show privati", "sex": "Sesso",
           "specials": "Speciali"},
    "nl": {"age": "Leeftijd", "allTags": "Populair", "hairLength": "Haarlengte", "bodyType": "Lichaamstype",
           "categories": "Categorieën", "ethnicity": "Etniciteit", "device": "Apparaat", "hairColor": "Haar",
           "interestedIn": "Geïnteresseerd in", "main": "Hoofdgedeelte", "orientation": "Oriëntatie",
           "personalized": "Voor jou", "privatePrice": "Privéshows", "sex": "Seks", "specials": "Specials"},
    "pl": {"age": "Wiek", "allTags": "Popularne", "hairLength": "Długość włosów", "bodyType": "Sylwetka",
           "categories": "Kategorie", "ethnicity": "Pochodzenie etniczne", "device": "Urządzenie",
           "hairColor": "Włosy", "interestedIn": "Zainteresowania", "main": "Główne", "orientation": "Orientacja",
           "personalized": "Dla Ciebie", "privatePrice": "Pokazy prywatne", "sex": "Seks", "specials": "Specjalne"},
    "br": {"age": "Idade", "allTags": "Popular", "hairLength": "Comprimento do Cabelo", "bodyType": "Tipo de corpo",
           "categories": "Categorias", "ethnicity": "Etnia", "device": "Dispositivo", "hairColor": "Cabelo",
           "interestedIn": "Gosto de", "main": "Principais", "orientation": "Orientação",
           "personalized": "Para você", "privatePrice": "Shows particulares", "sex": "Sexo", "specials": "Especiais"},
}


def _get(url, accept="*/*", timeout=20):
    req = urllib.request.Request(url, headers=dict(FORWARD_HEADERS, Accept=accept))
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read().decode("utf-8", "replace")


def group_name(alias, lang="en"):
    """Name of a tag group as on the site, the id if the site's name is not known."""
    return (GROUP_NAMES.get(lang) or {}).get(alias) or GROUP_NAMES["en"].get(alias) or alias


def tag_name(tag, primary, names):
    """Name of a tag as on the site (names from load_names), the id if the site's name is not known."""
    return (names or {}).get(primary + "/" + tag) or tag


def load_names(path):
    """Stored names {"girls/ageTeen": "Teen 18+", ...} and the site file they came from, ({}, None) if none."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data["names"], data["source"]
    except Exception:
        return {}, None


def _key_order(script):
    """Keys of the site's "tagGenders" texts in their order, e.g. ["couples/ageMature", ...], and the id of
    the module with the texts."""
    m = re.search(r'moduleName:"tagGenders",keyShape:(\w+),payload:\w+\((\d+)\)', script)
    start = script.rindex("%s={" % m.group(1), 0, m.start()) + len(m.group(1)) + 1
    keys, path, last = [], [], None
    for tok in re.finditer(r'"([^"]*)"\s*:|([\w$]+)\s*:|(\{)|(\})|\[[^\]]*\]|[\w$]+|,', script[start:]):
        key = tok.group(1) or tok.group(2)
        if key is not None:
            last = key
        elif tok.group(3):
            path.append(last)
        elif tok.group(4):
            path.pop()
            if not path:
                break
        elif tok.group(0) != ",":
            keys.append("/".join(path[1:] + [last]))
    return keys, m.group(2)


def update_names(path, lang, on_download=None, timeout=20):
    """Check the site's files and download the names when the text file has changed or none are stored.
    on_download() is called before a download (for a message). Returns the names, None on error."""
    names, source = load_names(path)
    try:
        root = json.loads(_get(API_CONFIG, "application/json", timeout))["initial"]["common"]["staticRoot"]
    except Exception:
        root = STATIC_ROOT
    try:
        stats = _get(root + "/loadable-stats.json", "application/json", timeout)
        texts = next(v for k, v in json.loads(stats)["i18nRuntimeChunkAssets"].items()
                     if k.startswith("translations-main-json."))
        text_file = texts.get(lang) or texts["en"]
        if names and source == text_file:
            return names
        if on_download:
            on_download()
        keys, module = _key_order(_get(root + "/" + re.search(r'"(bootstrap\.[0-9a-f]+\.js)"', stats).group(1),
                                       timeout=timeout))
        m = re.search(r'[,{]%s:function\(\w*,\w*,\w*\)\{\w\.d\(\w,\{Z:\(\)=>(\w)\}\);let \1=JSON\.parse\("((?:[^"\\]|\\.)*)"\)'
                      % module, _get(root + "/" + text_file, timeout=timeout))
        values = json.loads(json.loads('"' + m.group(2) + '"'))
        if len(values) != len(keys):
            return None
        # The site marks parts for wide screens, e.g. "Spy{#desktop} on Shows{/desktop}"
        names = {k: re.sub(r"\{/?#?\w+/?\}", "", v).strip() for k, v in zip(keys, values)}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"source": text_file, "names": names}, f, ensure_ascii=False)
        return names
    except Exception:
        return None


def fetch(primary, timeout=10):
    """Groups of live tags for a primary tag (girls, men, couples, trans):
    [(group alias, [(tag id, live models), ...]), ...], tags sorted by live models. None on error."""
    try:
        data = json.loads(_get(API_LIVE_TAGS.format(urllib.parse.quote(primary)), "application/json", timeout))
    except Exception:
        return None
    details = data.get("liveTagDetails") or {}
    groups = []
    for group in data.get("liveTagGroups") or []:
        tags = [(t, (details.get(t) or {}).get("modelsLive", 0)) for t in group.get("tags") or []]
        tags = sorted((t for t in tags if t[1] > 0), key=lambda t: -t[1])
        if group.get("alias") and tags:
            groups.append((group["alias"], tags))
    return groups
