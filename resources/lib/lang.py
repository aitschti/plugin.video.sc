"""UI texts from strings.po, optionally in the language chosen in the addon settings."""
import re
import xbmc
import xbmcaddon
import xbmcvfs

ADDON_NAME = "plugin.video.sc"
ADDON = xbmcaddon.Addon(id=ADDON_NAME)

# Options of the ui_language setting, 0 = Kodi default (getLocalizedString)
UI_LANGUAGES = [None, "resource.language.en_gb", "resource.language.de_de", "resource.language.es_es",
                "resource.language.fr_fr", "resource.language.it_it", "resource.language.pt_br",
                "resource.language.nl_nl", "resource.language.pl_pl"]
FALLBACK_LANGUAGE = "resource.language.en_gb"

# Loaded strings for a language set in the addon settings, {} for Kodi default
_strings = None


def _unescape(text):
    return re.sub(r'\\(.)', lambda m: {'n': '\n', 't': '\t'}.get(m.group(1), m.group(1)), text)


def _read_po(folder):
    """Return {id: text} of a strings.po, an empty msgstr falls back to msgid."""
    path = xbmcvfs.translatePath(ADDON.getAddonInfo('path') + '/resources/language/' + folder + '/strings.po')
    entries = {}
    string_id, field, values = None, None, {}

    def store():
        if string_id is not None:
            text = values.get('msgstr') or values.get('msgid')
            if text:
                entries[string_id] = _unescape(text)

    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith('msgctxt "#'):
                    store()
                    string_id, field, values = int(line[10:-1]), None, {}
                elif line.startswith('msgid "') or line.startswith('msgstr "'):
                    field, _, rest = line.partition(' ')
                    values[field] = rest[1:-1]
                elif line.startswith('"') and field:
                    values[field] += line[1:-1]
            store()
    except Exception as e:
        xbmc.log("%s: Could not read %s: %s" % (ADDON_NAME, path, str(e)), xbmc.LOGWARNING)
    return entries


def _setting_folder():
    """Language folder chosen in the addon settings, None for the Kodi default."""
    try:
        return UI_LANGUAGES[ADDON.getSettingInt('ui_language')]
    except (IndexError, TypeError):
        return None


def _load():
    folder = _setting_folder()
    if not folder:
        return {}
    # Untranslated ids of the chosen language fall back to English
    strings = _read_po(FALLBACK_LANGUAGE)
    if folder != FALLBACK_LANGUAGE:
        strings.update(_read_po(folder))
    return strings


def site_language():
    """Language code of the site's text files for the UI language, e.g. "de", "br" for Portuguese (Brazil)."""
    folder = _setting_folder()
    # "resource.language.de_de" from the setting, else Kodi's language as "de-de"
    code = (folder[18:] if folder else xbmc.getLanguage(xbmc.ISO_639_1, True)).replace("_", "-").lower()
    return "br" if code == "pt-br" else code[:2]


def L(string_id, default=""):
    """Localized text for string_id. default is the en_gb msgid, used if the id is missing."""
    global _strings
    if _strings is None:
        _strings = _load()
    if _strings:
        text = _strings.get(string_id)
    else:
        text = ADDON.getLocalizedString(string_id)
    return text or default
