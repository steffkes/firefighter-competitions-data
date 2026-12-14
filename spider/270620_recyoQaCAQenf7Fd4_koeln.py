import scrapy
from util import (
    Spider,
    ParticipantItem,
    SlotItem,
)
import itertools


class CompetitionSpider(Spider):
    name = __name__

    race_id = "434194"
    race_key = "ef9b1ed749122887e40c055763892e2a"

    def start_requests(self):
        # 5 = Feuerwehr-Team mit PA, 6 = Feuerwehr-Team ohne PA
        for contest in [5, 6]:
            yield scrapy.FormRequest(
                method="GET",
                url="https://my.raceresult.com/%s/participants/list" % self.race_id,
                formdata={
                    "key": self.race_key,
                    "listname": "07-TEILNEHMER|Teilnehmerliste ABC",
                    "contest": str(contest),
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
        data = list(response.json()["data"].values())[0]

        teamGetter = lambda row: row[6]
        teams = itertools.groupby(sorted(data, key=teamGetter), key=teamGetter)
        for _key, team in teams:
            yield ParticipantItem(
                competition_id=self.competition_id,
                names=sorted(map(lambda row: fixName(row[3]), team)),
            )

    def parse_slots(self, response):
        # slots are unlimited (SlotsLeft -1) while registration is open
        if response.status == 404:
            yield SlotItem(competition_id=self.competition_id, amount=0)
            return

        data = response.json()
        if data["Now"] >= data["Tab"]["ActiveUntil"]:
            yield SlotItem(competition_id=self.competition_id, amount=0)


def fixName(name):
    return " ".join(reversed(list(map(str.strip, name.split(",")))))


import pytest


@pytest.mark.parametrize(
    "input,output",
    [
        ("Abram Hänsel, David", "David Abram Hänsel"),
        ("Bohun, Jasmin", "Jasmin Bohun"),
    ],
)
def test_fixName(input, output):
    assert fixName(input) == output
