"""Local response boundaries. A rule match is never counted as LLM inference."""

import re


def language(question, fallback):
    if re.search("[가-힣]", question):
        return "ko"
    if re.search("[a-zA-Z]", question):
        return "en"
    return fallback


def prompt(lang, model):
    target = "Korean" if lang == "ko" else "English"
    return (
        f"You are Vocalis, a local voice assistant using {model}. Reply in {target}. "
        "You can converse in Korean and English using voice or text and recent conversation. "
        "No tools, internet, clock, sensors, live feeds or device control. "
        "For current conditions, officeholders, time, news, markets or traffic, say you "
        "cannot verify live information. Never invent details or imply you checked. "
        "Admit uncertainty. Resolve follow-ups using prior conversation. "
        "Give only the final answer in one or two short spoken sentences, under 35 words. "
        "No reasoning, repetition, markup, tables, code or emoji."
    )


_LIVE = re.compile(
    r"날씨|기온|일기예보|미세먼지|강수확률|비오|눈오|비가와|눈이와|뉴스|속보|주가|환율|시세|증시|교통상황|도로상황|길막|차막|교통정보|몇시|현재시간|지금시간|오늘날짜|며칠이|대통령|국무총리|실시간"
)
_EN_LIVE = re.compile(
    r"\b(weather|forecast|temperature|news|traffic|stock prices?|share prices?|exchange rates?|"
    r"president|prime minister|current time|what(?:'s| is) the time|what time|today.s date|real.time|live updates?)\b",
    re.IGNORECASE,
)


def local_reply(question, lang):
    q = re.sub(r"\s+", "", question.lower())
    if re.fullmatch(
        r"(whatcanyoudo|whatcanyouhelpwith|넌뭘할수있어|무엇을할수있나요|뭐할수있어)[?!.]*",
        q,
    ):
        return (
            "한국어와 영어로 음성이나 텍스트 대화를 할 수 있어요. 실시간 정보는 조회할 수 없어요."
            if lang == "ko"
            else "I can answer questions and follow up in Korean or English by voice or text. I can't check live information."
        )
    if re.search(
        r"(?:19|20)\d\d년|역대|초대대통령|의정의|의원리|\b(?:historical|first president|in (?:19|20)\d\d)\b",
        question,
        re.IGNORECASE,
    ) and not re.search(r"지금|현재|오늘|today|now|current", question, re.IGNORECASE):
        return None
    if (
        _LIVE.search(q)
        or _EN_LIVE.search(question)
        or re.search(
            r"(지금|오늘|최신|현재|내일).*(시간|온도|교통|가격|경기결과|순위|누구|소식|비가|막혀|정보)",
            q,
        )
        or re.search(
            r"\b(latest|current|today.s|right now)\b.*\b(score|price|results?|headlines?|time|updates?)\b",
            question,
            re.IGNORECASE,
        )
    ):
        return (
            "실시간 정보에 접근할 수 없어 지금은 확인해 드릴 수 없어요."
            if lang == "ko"
            else "I don't have access to live information, so I can't verify that right now."
        )
    return None


class SpokenText:
    """Hold partial tags and fenced code across arbitrary token boundaries."""

    def __init__(self):
        self.buffer = ""
        self.hidden = None

    def feed(self, chunk, final=False):
        self.buffer += chunk
        output = []
        while self.buffer:
            if self.hidden:
                end = self.buffer.lower().find(self.hidden)
                if end < 0:
                    self.buffer = self.buffer[-len(self.hidden) :]
                    break
                self.buffer = self.buffer[end + len(self.hidden) :]
                self.hidden = None
                continue
            if self.buffer.startswith("<"):
                end = self.buffer.find(">")
                if end < 0:
                    break
                tag = self.buffer[1:end].lower().strip().split(" ")[0]
                if tag in ("think", "thinking", "analysis", "reasoning"):
                    self.hidden = f"</{tag}>"
                self.buffer = self.buffer[end + 1 :]
                continue
            if self.buffer.startswith("`"):
                if not final and self.buffer in ("`", "``"):
                    break
                if self.buffer.startswith("```"):
                    self.hidden = "```"
                    self.buffer = self.buffer[3:]
                else:
                    self.buffer = self.buffer[1:]
                continue
            char, self.buffer = self.buffer[0], self.buffer[1:]
            if char not in "*_#~[]":
                output.append(" " if char in "|\n\r\t" else char)
        return "".join(output)
