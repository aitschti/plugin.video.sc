"""Live tags of the site: the category tags that currently have live models, grouped as on the site.

The site sends tag ids only (e.g. "hairColorRed"), no names. Display names are made from the id; a short table
covers the ids where that would give a wrong or unclear name. Names stay English, like the site's own tags.
"""
import json
import re
import urllib.parse
import urllib.request

try:
    from resources.lib.http_headers import FORWARD_HEADERS
except ImportError:
    from http_headers import FORWARD_HEADERS

API_LIVE_TAGS = "https://stripchat.com/api/front/models/liveTags?primaryTag={0}"

# Group ids of the site, in English; an unknown group gets a name made from its id
GROUP_NAMES = {"specials": "Specials", "orientation": "Orientation", "age": "Age", "ethnicity": "Ethnicity",
               "bodyType": "Body type", "hairColor": "Hair color", "privatePrice": "Private price",
               "allTags": "More tags"}

# Prefixes the site puts in front of tag ids; the rest of the id is the name in camel case
PREFIXES = ("autoTag", "tagLanguage", "tag", "age", "ethnicity", "bodyType", "hairColor", "specifics", "specific",
            "subculture", "orientation", "privatePrice", "do")

# Tag ids whose name made from the id would be wrong or unclear (names as on the site where it has one)
NAMES = {"ageTeen": "Teen 18+", "ageYoung": "Young 22+", "ageMilf": "MILF", "ageOld": "Granny",
         "tagMenTwinks": "Twinks", "do69Position": "69 position", "doCei": "CEI", "doSph": "SPH",
         "specificFtM": "FtM", "specificMtF": "MtF", "autoTagOldYoung": "Old & young",
         "ethnicityMiddleEastern": "Arab", "ethnicityLatino": "Latina", "ethnicityMultiracial": "Mixed",
         "privatePriceEight": "8-12 tk", "privatePriceSixteenToTwentyFour": "16-24 tk",
         "privatePriceThirtyTwoSixty": "32-60 tk", "privatePriceNinetyPlus": "90+ tk",
         "autoTagP2P": "Cam2Cam", "autoTagVr": "VR", "autoTagHd": "HD", "autoTagSpy": "Spy on shows",
         "autoTagNew": "New", "autoTagBestPrivates": "Best privates", "autoTagRecordablePrivate": "Recordable privates",
         "autoTagRecordablePublic": "Recordable public", "autoTagNonNude": "Non nude",
         "jerkOffInstruction": "JOI", "bodyTypeBBW": "BBW", "bodyTypePetite": "Skinny", "specificBBC": "BBC",
         "specificsHairy": "Hairy pussy", "subcultureBdsm": "BDSM", "asmr": "ASMR",
         "groupShow": "Group show", "tagGroupSex": "Group sex", "hairColorColorful": "Colorful",
         "hairColorRed": "Redhead", "hairColorHairless": "Bald", "doDildoOrVibrator": "Dildo or vibrator"}

# Names that depend on the gender of the list
NAMES_BY_PRIMARY = {("men", "ethnicityLatino"): "Latino"}


def _words(text):
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text).split()
    text = " ".join([words[0]] + [w if w.isupper() and len(w) > 1 else w.lower() for w in words[1:]]) if words else text
    return text[:1].upper() + text[1:]


def tag_name(tag, primary=None):
    """Display name of a tag id."""
    if (primary, tag) in NAMES_BY_PRIMARY:
        return NAMES_BY_PRIMARY[(primary, tag)]
    if tag in NAMES:
        return NAMES[tag]
    rest = tag
    for p in PREFIXES:
        if tag.startswith(p) and len(tag) > len(p) and tag[len(p)].isupper():
            rest = tag[len(p):]
            break
    text = _words(rest)
    if tag.startswith("tagLanguage"):
        text = text.replace(" speaking", "")
    return text


def group_name(alias):
    return GROUP_NAMES.get(alias) or _words(alias)


def fetch(primary, timeout=10):
    """Groups of live tags for a primary tag (girls, men, couples, trans):
    [(group alias, [(tag id, live models), ...]), ...], tags sorted by live models. None on error."""
    req = urllib.request.Request(API_LIVE_TAGS.format(urllib.parse.quote(primary)),
                                 headers=dict(FORWARD_HEADERS, Accept="application/json"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            data = json.load(res)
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
