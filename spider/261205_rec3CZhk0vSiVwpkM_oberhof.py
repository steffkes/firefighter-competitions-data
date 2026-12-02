import scrapy
import re
from util import (
    Spider,
    ParticipantItem,
    ResultItem,
    ResultRankItem,
    SlotItem,
)


class CompetitionSpider(Spider):
    name = __name__

    race_id = "394956"
    race_key = "5536f414f74accaa71b17159b889072f"

    @staticmethod
    def fixName(name):
        # raceresult lists names as "SURNAME Given Names"; the surname is every
        # leading all-caps token ("ß" has no capital form, so ignore it there)
        particles = {"von", "van", "de", "der", "den", "zu"}
        isSurname = lambda token: token.replace("ß", "").isupper()

        tokens = name.split()
        count = 0
        while count < len(tokens) - 1 and isSurname(tokens[count]):
            count += 1

        surname = [
            token.lower() if token.lower() in particles else token.title()
            for token in (re.sub(r"\d+", "", token) for token in tokens[:count])
        ]
        return " ".join(tokens[count:] + surname)

    def start_requests(self):
        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/participants/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "Online|Teilnehmer",
                "contest": "1",
            },
            callback=self.parse_starters,
        )

        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/registration/config" % self.race_id,
            callback=self.parse_slots,
            meta={"handle_httpstatus_list": [404]},
        )

    def parse_slots(self, response):
        # registration tab is removed once registration has closed
        if response.status == 404:
            yield SlotItem(competition_id=self.competition_id, amount=0)
            return

        yield SlotItem(
            competition_id=self.competition_id,
            amount=response.json()["Registrations"][0]["Contests"][0]["SlotsLeft"],
        )

    def parse_starters(self, response):
        # rows are grouped by team name, but two teams may share a name;
        # members of the same team share a start time
        for group in response.json()["data"]["#1_StairRun - Feuerwehr"].values():
            teams = {}
            for [_bib, _id, _startnr, name, _team, _class, _nat, _yob, start] in group:
                teams.setdefault(start, []).append(name)

            for names in teams.values():
                yield ParticipantItem(
                    competition_id=self.competition_id,
                    names=sorted(map(self.fixName, names)),
                )


import pytest


@pytest.mark.parametrize(
    "input,output",
    [
        ("KOHRS Karsten Kala", "Karsten Kala Kohrs"),
        ("KANNENGIEßER Jan Peter", "Jan Peter Kannengießer"),
        ("BEHRINGER-FALTIN Cynthia", "Cynthia Behringer-Faltin"),
        ("TIETGE Jan-Philipp", "Jan-Philipp Tietge"),
        ("WEIß Anne-Kathrin", "Anne-Kathrin Weiß"),
        ("HEYDER GÖRGEN Stefan", "Stefan Heyder Görgen"),
        ("VON SALZEN Jasmin", "Jasmin von Salzen"),
        ("SCHLONSAK1 Uwe", "Uwe Schlonsak"),
    ],
)
def test_fixName(input, output):
    assert CompetitionSpider.fixName(input) == output
