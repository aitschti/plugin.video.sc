# SC (plugin.video.sc)

A Kodi add-on for watching cams from Stripchat. It needs Kodi 21 or newer and is tested with Kodi 21 and the Kodi 22 release candidate, on Android (Fire TV), Windows and macOS. Other Linux systems should work as well.

SC is the successor of SC19 (`plugin.video.sc19`). Both can be installed side by side, see [Coming from SC19](#coming-from-sc19).

The add-on is not in a Kodi repository. Download the ZIP file from the releases and install it in Kodi with Add-ons > Install from zip file.

## Features

- **New: Live tags.** Each of the four categories has a Live tags entry with the tag groups of the site (Age, Hair, Private Shows, Popular and more) and in each group the tags with the number of cams live right now. See [Live tags](#live-tags).
- **New: category names as on the site.** Live tags and the fixed category entries use the names the site itself shows, in your language (for example Teen 18+, New Models).
- Your Stripchat account in Kodi: connect your account once and see your online favourites in Kodi, add or remove them from any list. See [Online account](#online-account).
- Cam lists for all main categories, with pages (cams per page and sort order in the settings)
- Lists carry their path (for example Categories - Girls / Live tags / Hair), which the skin can show at the top
- Search by exact name or with a fuzzy search
- Local favourites, with backup and restore (set a backup folder in the settings first). Like the online favourites, they list the cams that are online first, then the others, each by name.
- Online state of your favourites before the list opens (can be turned off in the settings, it takes a moment with many favourites)
- Profile albums and videos of a performer (context menu), download of profile videos and trailers (set a download folder first)
- Cam states such as idle, private or group show in the lists
- While a cam is playing, the info button shows the topic, goal, viewers and more, if available
- **Automatic player choice:** Kodi's own player on Kodi 22, InputStream Adaptive on Kodi 21. You can still pick InputStream Adaptive, InputStream FFmpegDirect or the Kodi player in Settings > Stream options > Stream player engine. Profile videos and trailers always play with Kodi's own player.
- Built-in proxy for Stripchat's scrambled playlists (see [notes](#notes-on-stripchats-streaming-changes)), or my external standalone proxy instead (<https://github.com/aitschti/scp-standalone>)
- Variants playlist as an option if "best quality only" gives you trouble
- CDN choice: automatic by default (uses the first server that answers and skips blocked ones), or a fixed one
- Import of the keys from a text file (format `pkey:pdkey`)
- Texts in English, German, Spanish, French, Italian, Dutch, Polish and Brazilian Portuguese

## First steps

1. Install the add-on from the ZIP file.
2. **Keys (pkey and pdkey).** Both are needed to play streams. Enter them in Settings > Proxy, or import them from a text file (`pkey:pdkey`) with Settings > Proxy > Import keys from file or in the Tools menu. **Please don't ask for keys here.** The "documentation" issue explains how to get them yourself.
3. **Proxy port.** The built-in proxy uses port 8098. If another program already uses it, pick another port in Settings > Proxy.
4. **Favourites backup.** Set a backup folder in Settings > Favourites. With it you can back up and restore your favourites and share them with other Kodi devices in your network.

## Live tags

Live tags shows the categories of the site the way the site's own menu does, with live numbers.

- Open a category (for example Categories - Girls) and pick **Live tags**, right below Search.
- You get the tag groups of the site, for example Specials, Age, Ethnicity, Body Type, Hair, Private Shows and Popular. The number in brackets is the number of tags in the group.
- A group lists its tags with the number of cams live right now, for example Redhead (326), most first. Sort by name is selectable.
- A tag opens the normal cam list, with pages and the usual context menu.

The groups and numbers come fresh from the site every time you open them, so they change with who is online.

### Names from the site

SC uses the names the site shows, in the language of SC (the add-on setting or Kodi's language). This applies to the live tags and to the fixed entries of the category menus, such as Teen 18+, New Models or Latina.

- The names come from the site's own text files. When you open SC, it checks once per Kodi start whether the site has new texts.
- Only when there are new texts, or when you change the language, SC downloads them (about 2.7 MB) and shows a short message. The result is kept in the add-on's data folder as `tag_names.json` (about 100 KB), one file for the current language.
- The names of the tag groups (Age, Hair, Private Shows …) are copied from the site's files into SC, in all eight languages of SC. A group the site adds later shows its id until SC knows its name.
- If the site can't be reached, the fixed category entries keep SC's own texts.

This feature is new and may still change over the next days.

## Online account

SC can show the favourites of your Stripchat account and change them from Kodi. If you don't connect an account, nothing changes and SC works as before.

### What you get

- In the main menu: **Online favourites** and **Online account**, shown in blue. Online favourites lists the cams that are live at the top, the offline ones below.
- In the context menu of every cam: **Add online favourite**, and in the online favourites **Remove online favourite**, also in blue. The orange entries are your local favourites, they stay as they are.
- **Online account** lets you check the session, enter a new session cookie or disconnect the account.

### Connecting your account

Stripchat's login has a captcha, so SC can't log in by itself. Instead you log in once in a browser and give SC the session cookie of that login. This is easiest on a PC.

1. In Kodi, open Tools > **Connect online account**. Kodi shows an address like `http://192.168.1.20:8097` and a four-digit code.
2. On a PC in the same network, log in on stripchat.com in your browser.
3. Open the cookies of stripchat.com:
   - **Chrome, Edge:** F12 > Application > Cookies > `https://stripchat.com`
   - **Firefox:** Shift+F9 (Storage) > Cookies > `https://stripchat.com`
4. Copy the value of `stripchat_com_sessionId`.
5. Open the address from Kodi in the browser, paste the value, enter the code and press Connect.

Kodi then shows "Connected as" with your user name, and the blue entries appear in the main menu.

**Tip:** Log in for Kodi in a private browser window, copy the cookie there and close the window **without logging out**. Kodi then has a session of its own, and logging out in your normal browser doesn't affect it. Stripchat allows several sessions at the same time.

### How long it lasts

A session stays valid for 30 days after it was last used. When you open SC, it tells Stripchat that the session is still in use, the same way an open browser tab does, at most every 12 hours. This keeps the session valid for another 30 days, so as long as you use SC now and then, you shouldn't have to enter the cookie again.

If the session ends anyway, for example because you logged out in the browser that the cookie came from, SC shows a short message once and removes the session. The blue entries disappear until you connect again. Your local favourites are never touched.

### What SC does with the cookie

- It is stored only on this Kodi device, in the add-on's data folder, and never written to the Kodi log.
- It is sent only to stripchat.com, for the online favourites and for checking the session.
- The connection page runs only while its dialog is open in Kodi, for at most 10 minutes, and only accepts the code shown in Kodi.
- Online account > Disconnect online account deletes it from the device.

Treat the cookie like a password: whoever has it is logged in as you.

## Coming from SC19

SC has a new add-on id, so Kodi treats it as a separate add-on with its own settings and favourites. SC uses proxy port 8098 and SC19 port 8099, so both can run at the same time.

- **Keys:** set pkey and pdkey again in SC.
- **Favourites:** run Tools > Backup Favourites in SC19, set the same backup folder in SC and run Tools > Restore Favourites there. Both add-ons use the same file name for the backup, so a backup of one overwrites a backup of the other in the same folder.

## Tips

- Tested with the Estuary skin.
- "Info wall" is the best view for the lists, it shows a few more details per cam.
- Leave **Delete thumbnails every time you open a list** (Settings > Other) turned on. The preview images change with every visit, so without it Kodi's image cache keeps growing with pictures that are never shown again.
- Use the variants playlist if streams give you trouble. It can be a bit slower.
- The CDN (Settings > Other) is automatic. Pick a fixed one only if automatic doesn't work for you.

## Notes on Stripchat's streaming changes

Since late August 2025, Stripchat scrambles the segment addresses in its playlist files, so a normal player can't play the stream from the playlist alone.

SC solves this with a small proxy: it takes the playlist, decodes the segment addresses and hands a corrected playlist to the player. Decoding needs two keys, pkey and pdkey, which you set in the add-on settings. They may need an update when Stripchat changes its method.

## License

For educational purposes only. Don't use it for any commercial activities. Feel free to modify.
