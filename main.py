import json
import datetime
import os
import base64
import aiohttp
import re
import unicodedata

from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register

try:
    from pykakasi import kakasi as Pykakasi
except Exception:
    Pykakasi = None


@register(
    "gal_birthday",
    "ckur39",
    "Galgame女角色生日查询",
    "v2.0.0"
)
class GalBirthday(Star):
    MAX_IMAGES_PER_CHAR = 3

    KANA_DIGRAPH = {
        "きゃ": "kya", "きゅ": "kyu", "きょ": "kyo",
        "しゃ": "sha", "しゅ": "shu", "しょ": "sho",
        "ちゃ": "cha", "ちゅ": "chu", "ちょ": "cho",
        "にゃ": "nya", "にゅ": "nyu", "にょ": "nyo",
        "ひゃ": "hya", "ひゅ": "hyu", "ひょ": "hyo",
        "みゃ": "mya", "みゅ": "myu", "みょ": "myo",
        "りゃ": "rya", "りゅ": "ryu", "りょ": "ryo",
        "ぎゃ": "gya", "ぎゅ": "gyu", "ぎょ": "gyo",
        "じゃ": "ja", "じゅ": "ju", "じょ": "jo",
        "びゃ": "bya", "びゅ": "byu", "びょ": "byo",
        "ぴゃ": "pya", "ぴゅ": "pyu", "ぴょ": "pyo",
        "ふぁ": "fa", "ふぃ": "fi", "ふぇ": "fe", "ふぉ": "fo",
        "てぃ": "ti", "でぃ": "di",
        "うぃ": "wi", "うぇ": "we", "うぉ": "wo",
        "ヴぁ": "va", "ヴぃ": "vi", "ヴ": "vu", "ヴぇ": "ve", "ヴぉ": "vo",
    }

    KANA_SINGLE = {
        "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o",
        "か": "ka", "き": "ki", "く": "ku", "け": "ke", "こ": "ko",
        "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so",
        "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to",
        "な": "na", "に": "ni", "ぬ": "nu", "ね": "ne", "の": "no",
        "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
        "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo",
        "や": "ya", "ゆ": "yu", "よ": "yo",
        "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro",
        "わ": "wa", "を": "wo", "ん": "n",
        "が": "ga", "ぎ": "gi", "ぐ": "gu", "げ": "ge", "ご": "go",
        "ざ": "za", "じ": "ji", "ず": "zu", "ぜ": "ze", "ぞ": "zo",
        "だ": "da", "ぢ": "ji", "づ": "zu", "で": "de", "ど": "do",
        "ば": "ba", "び": "bi", "ぶ": "bu", "べ": "be", "ぼ": "bo",
        "ぱ": "pa", "ぴ": "pi", "ぷ": "pu", "ぺ": "pe", "ぽ": "po",
        "ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o",
        "ゃ": "ya", "ゅ": "yu", "ょ": "yo",
    }

    def __init__(self, context: Context):
        super().__init__(context)

        path = os.path.join(os.path.dirname(__file__), "birthday.json")

        with open(path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

        self.image_cache = {}

        self.kakasi = None
        if Pykakasi is not None:
            try:
                self.kakasi = Pykakasi()
                print("罗马音搜索：pykakasi 已启用")
            except Exception as e:
                print("罗马音搜索：pykakasi 初始化失败，将使用简易假名转换：", e)
                self.kakasi = None
        else:
            print("罗马音搜索：未安装 pykakasi，将使用简易假名转换")

        self.prepare_search_index()

    def get_today(self):
        return datetime.datetime.now().strftime("%m-%d")

    def normalize_name(self, value, default_value):
        if value is None:
            return default_value

        value = str(value).strip()

        if not value:
            return default_value

        return value

    def add_unique(self, target_list, value):
        if value is None:
            return

        value = str(value).strip()

        if not value:
            return

        if value not in target_list:
            target_list.append(value)

    def kata_to_hira(self, text):
        result = []

        for ch in str(text):
            code = ord(ch)

            if 0x30A1 <= code <= 0x30F6:
                result.append(chr(code - 0x60))
            else:
                result.append(ch)

        return "".join(result)

    def geminate_romaji(self, romaji):
        if not romaji:
            return romaji

        first = romaji[0]

        if first in "aeioun":
            return romaji

        return first + romaji

    def prolong_vowel(self, romaji):
        if not romaji:
            return romaji

        for ch in reversed(romaji):
            if ch in "aeiou":
                return romaji + ch

        return romaji

    def kana_to_romaji_simple(self, text):
        text = self.kata_to_hira(text)
        result = []
        i = 0
        small_tsu = False

        while i < len(text):
            ch = text[i]

            if ch == "っ":
                small_tsu = True
                i += 1
                continue

            if ch == "ー":
                if result:
                    result[-1] = self.prolong_vowel(result[-1])
                i += 1
                continue

            pair = text[i:i + 2]

            if pair in self.KANA_DIGRAPH:
                romaji = self.KANA_DIGRAPH[pair]

                if small_tsu:
                    romaji = self.geminate_romaji(romaji)
                    small_tsu = False

                result.append(romaji)
                i += 2
                continue

            if ch in self.KANA_SINGLE:
                romaji = self.KANA_SINGLE[ch]

                if small_tsu:
                    romaji = self.geminate_romaji(romaji)
                    small_tsu = False

                result.append(romaji)
                i += 1
                continue

            if ch.isspace():
                result.append(" ")
            elif ch in ["・", "·", "＝", "=", "-", "_", "、", "。", "「", "」", "『", "』", "（", "）", "(", ")"]:
                result.append(" ")
            else:
                result.append(ch)

            small_tsu = False
            i += 1

        return self.clean_spaces(" ".join(result))

    def to_romaji(self, text):
        if text is None:
            return ""

        text = str(text).strip()

        if not text:
            return ""

        if self.kakasi is not None:
            try:
                converted = self.kakasi.convert(text)

                parts = []

                for item in converted:
                    roma = (
                        item.get("hepburn")
                        or item.get("passport")
                        or item.get("kunrei")
                        or item.get("orig")
                        or ""
                    )

                    if roma:
                        parts.append(roma)

                romaji = self.clean_spaces(" ".join(parts))

                if romaji:
                    return romaji

            except Exception as e:
                print(f"罗马音转换失败：{text}，原因：{e}")

        return self.kana_to_romaji_simple(text)

    def clean_spaces(self, text):
        text = str(text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def normalize_for_search(self, text):
        if text is None:
            return ""

        text = unicodedata.normalize("NFKC", str(text))
        text = text.lower()
        text = text.replace("・", " ")
        text = text.replace("·", " ")
        text = text.replace("＝", " ")
        text = text.replace("=", " ")
        text = text.replace("_", " ")
        text = text.replace("-", " ")
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def compact_for_search(self, text):
        text = self.normalize_for_search(text)
        return re.sub(r"[^0-9a-z\u3040-\u30ff\u3400-\u9fff]", "", text)

    def build_search_terms(self, c):
        terms = []

        name = c.get("name") or ""
        cname = c.get("chinese_name") or ""

        raw_fields = [name, cname]

        for field in raw_fields:
            field = str(field).strip()

            if not field:
                continue

            self.add_unique(terms, field)

            romaji = self.to_romaji(field)
            self.add_unique(terms, romaji)

        return terms

    def prepare_search_index(self):
        for c in self.data:
            c["_search_terms"] = self.build_search_terms(c)

    def match_keyword(self, c, keyword):
        keyword_norm = self.normalize_for_search(keyword)
        keyword_compact = self.compact_for_search(keyword)

        if not keyword_norm and not keyword_compact:
            return False

        terms = c.get("_search_terms") or self.build_search_terms(c)

        for term in terms:
            term_norm = self.normalize_for_search(term)
            term_compact = self.compact_for_search(term)

            if keyword_norm and keyword_norm in term_norm:
                return True

            if keyword_compact and keyword_compact in term_compact:
                return True

        return False

    def merge_chars(self, chars):
        merged = {}

        for c in chars:
            name = self.normalize_name(c.get("name"), "未知")
            cname = self.normalize_name(c.get("chinese_name"), "暂无")
            birthday = self.normalize_name(c.get("birthday"), "未知")
            game = self.normalize_name(c.get("game"), "未知作品")
            image = c.get("image")

            key = (name, cname, birthday)

            if key not in merged:
                merged[key] = {
                    "name": name,
                    "cname": cname,
                    "birthday": birthday,
                    "games": [],
                    "images": []
                }

            self.add_unique(merged[key]["games"], game)
            self.add_unique(merged[key]["images"], image)

        return merged

    def build_image_url(self, image):
        if not image:
            return None

        image = str(image).strip()

        if not image:
            return None

        if image.startswith("http://") or image.startswith("https://"):
            if "/archive/" in image:
                archive_part = image.split("/archive/", 1)[1]
                return "https://store.ymgal.games/archive/" + archive_part

            return image

        image = image.lstrip("/")

        return "https://store.ymgal.games/" + image

    async def fetch_image_as_base64(self, session, image):
        url = self.build_image_url(image)

        if not url:
            return None

        if url in self.image_cache:
            return self.image_cache[url]

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            ),
            "Referer": "https://www.ymgal.games/",
            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        }

        try:
            async with session.get(
                url,
                headers=headers,
                allow_redirects=True
            ) as resp:
                if resp.status != 200:
                    print(f"图片加载失败：HTTP {resp.status}，URL：{url}")
                    self.image_cache[url] = None
                    return None

                data = await resp.read()

                if not data:
                    print(f"图片加载失败：图片数据为空，URL：{url}")
                    self.image_cache[url] = None
                    return None

                b64 = base64.b64encode(data).decode("utf-8")
                image_file = f"base64://{b64}"

                print(f"图片加载成功：{url}")

                self.image_cache[url] = image_file
                return image_file

        except Exception as e:
            print(f"图片加载异常：{e}，URL：{url}")
            self.image_cache[url] = None
            return None

    def get_group_id_safe(self, event):
        try:
            group_id = event.get_group_id()
            if group_id:
                return group_id
        except Exception:
            pass

        try:
            group_id = getattr(event.message_obj, "group_id", None)
            if group_id:
                return group_id
        except Exception:
            pass

        try:
            raw_message = getattr(event.message_obj, "raw_message", None)
            if isinstance(raw_message, dict):
                group_id = raw_message.get("group_id")
                if group_id:
                    return group_id
        except Exception:
            pass

        try:
            raw = getattr(event.message_obj, "raw", None)
            if isinstance(raw, dict):
                group_id = raw.get("group_id")
                if group_id:
                    return group_id
        except Exception:
            pass

        return None

    async def send_forward(self, event, nodes):
        group_id = self.get_group_id_safe(event)

        if group_id:
            await event.bot.api.call_action(
                "send_group_forward_msg",
                group_id=int(group_id),
                messages=nodes
            )
        else:
            await event.bot.api.call_action(
                "send_private_forward_msg",
                user_id=int(event.get_sender_id()),
                messages=nodes
            )

    async def send_plain(self, event, message):
        group_id = self.get_group_id_safe(event)

        if group_id:
            await event.bot.api.call_action(
                "send_group_msg",
                group_id=int(group_id),
                message=message
            )
        else:
            await event.bot.api.call_action(
                "send_private_msg",
                user_id=int(event.get_sender_id()),
                message=message
            )

    async def build_forward(self, event, merged, title):
        content = [
            {
                "type": "text",
                "data": {
                    "text": title + "\n"
                }
            }
        ]

        timeout = aiohttp.ClientTimeout(
            total=30,
            connect=10,
            sock_read=20
        )

        async with aiohttp.ClientSession(timeout=timeout) as session:
            for char in merged.values():
                games = "\n".join(sorted(char["games"]))

                text = (
                    "\n━━━━━━━━━━━━━━\n"
                    f"name：{char['name']}\n"
                    f"chinese_name：{char['cname']}\n"
                    f"生日：{char['birthday']}\n"
                    f"出自：\n{games}\n"
                )

                content.append({
                    "type": "text",
                    "data": {
                        "text": text
                    }
                })

                images = char.get("images", [])

                for image in images[:self.MAX_IMAGES_PER_CHAR]:
                    image_file = await self.fetch_image_as_base64(
                        session,
                        image
                    )

                    if image_file:
                        content.append({
                            "type": "image",
                            "data": {
                                "file": image_file
                            }
                        })

        nodes = [
            {
                "type": "node",
                "data": {
                    "name": "GalBirthday",
                    "uin": str(event.get_self_id()),
                    "content": content
                }
            }
        ]

        await self.send_forward(event, nodes)

    @filter.event_message_type(filter.EventMessageType.ALL)
    async def handle(self, event: AstrMessageEvent):
        msg = str(event.message_str).strip()

        today = self.get_today()
        today_text = datetime.datetime.now().strftime("%Y 年 %m 月 %d 日")

        if msg in ["/今日生日", "今日生日"]:
            event.stop_event()

            chars = [
                c for c in self.data
                if c.get("birthday") == today
            ]

            merged = self.merge_chars(chars)

            title = f"今天是 {today_text}\n共有 {len(merged)} 名角色于今日诞生。"

            await self.build_forward(event, merged, title)
            return

        if msg.startswith("/生日") or msg.startswith("生日"):
            parts = msg.split()

            if len(parts) != 2:
                return

            event.stop_event()

            date_input = parts[1]

            try:
                dt = datetime.datetime.strptime(date_input, "%m-%d")
            except ValueError:
                try:
                    month, day = date_input.split("-")
                    dt = datetime.datetime(2000, int(month), int(day))
                except Exception:
                    return

            date = dt.strftime("%m-%d")

            chars = [
                c for c in self.data
                if c.get("birthday") == date
            ]

            merged = self.merge_chars(chars)

            title = f"{date} 共有 {len(merged)} 名角色过生日。"

            await self.build_forward(event, merged, title)
            return

        if msg.startswith("/查角色") or msg.startswith("查角色"):
            event.stop_event()

            keyword = msg.replace("/查角色", "").replace("查角色", "").strip()

            if not keyword:
                return

            result = []

            for c in self.data:
                if self.match_keyword(c, keyword):
                    result.append(c)

            merged = self.merge_chars(result)

            if not merged:
                await self.send_plain(event, "没有找到该角色喵~")
                return

            title = f"找到 {len(merged)} 名相关角色："

            await self.build_forward(event, merged, title)
            return
