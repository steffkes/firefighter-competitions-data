from util import Spider, ParticipantItem, SlotItem
import scrapy
import re


class CompetitionSpider(Spider):
    name = __name__

    race_id = "434796"
    race_key = "44119fa185e632c7ca99d8b017c548e6"
    # 9 = Feuerwehrlauf ohne PA
    contest = 9

    def start_requests(self):
        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/participants/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "rr Timing|Teilnehmerliste_Feuerwehrlauf",
                "contest": str(self.contest),
            },
            callback=self.parse_starters,
        )

        # the registration tab disappears (404) once registration has closed
        yield scrapy.Request(
            "https://my.raceresult.com/%s/registration/config" % self.race_id,
            callback=self.parse_slots,
            meta={"handle_httpstatus_list": [404]},
        )

    def parse_starters(self, response):
        for names in extractTeams(response.json()):
            yield ParticipantItem(competition_id=self.competition_id, names=names)

    def parse_slots(self, response):
        registrations = (
            [] if response.status == 404 else response.json()["Registrations"] or []
        )
        # slots are counted per entry, one entry is a team of two
        slots_left = next(
            (
                contest["SlotsLeft"]
                for registration in registrations
                for contest in registration["Contests"] or []
                if contest["ID"] == self.contest
            ),
            0,
        )

        # -1 = unlimited
        if slots_left < 0:
            return

        yield SlotItem(competition_id=self.competition_id, amount=slots_left)


# registered with first name and surname of the second member swapped
swapped_names = {
    "Fuhrer Felix": "Felix Fuhrer",
    "Sautter Patrick": "Patrick Sautter",
    "Richert Marcel": "Marcel Richert",
    "Schaumann Tobias": "Tobias Schaumann",
}


def fixName(name):
    name = re.sub(r"\s+", " ", name).strip()
    return swapped_names.get(name, name)


def extractTeams(content):
    rows = [row for group in (content["data"] or {}).values() for row in group]

    # the footer states the number of entries (teams)
    expected = int(re.search(r"\d+", content["list"]["ListFooterText"]).group())
    if len(rows) != expected:
        raise ValueError("found %d of %d entries" % (len(rows), expected))

    return [
        sorted(map(fixName, [name1, name2]))
        for [_bib, _id, _team, name1, name2, *_] in rows
    ]


import pytest


def build_content(footer, rows):
    return {
        "list": {"ListFooterText": footer},
        "data": {"#1_Feuerwehrlauf ohne PA": rows} if rows else {},
    }


rows = [
    ["1", "9", "FF A 1", "Patrick Kuhn", "Fuhrer Felix", "1983", "2001", "m", "m"],
    ["5", "13", "THW B 1", "Sina Zader", "Annika Michalke", "2009", "2008", "w", "w"],
]


def test_extractTeams():
    assert extractTeams(build_content("Teilnehmeranzahl: 2", rows)) == [
        ["Felix Fuhrer", "Patrick Kuhn"],
        ["Annika Michalke", "Sina Zader"],
    ]


@pytest.mark.parametrize("input", [rows[:1], []])
def test_extractTeams_incomplete(input):
    with pytest.raises(ValueError):
        extractTeams(build_content("Teilnehmeranzahl: 2", input))
