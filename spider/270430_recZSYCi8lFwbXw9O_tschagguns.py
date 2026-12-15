import scrapy
from util import (
    Spider,
    ParticipantItem,
    SlotItem,
)
import itertools


class CompetitionSpider(Spider):
    name = __name__

    race_id = "439581"
    race_key = "daa732247675dea0e60e27bb94e75823"

    # 1 = Einzel mit PA, 2 = Einzel ohne PA, 3 = 2er-Team mit PA, 5 = 2er-Team ohne PA
    contests = [
        (1, "Teilnehmerlisten|Teilnehmerliste ABC Einzel"),
        (2, "Teilnehmerlisten|Teilnehmerliste ABC Einzel"),
        (3, "Teilnehmerlisten|Teilnehmerliste ABC Teams"),
        (5, "Teilnehmerlisten|Teilnehmerliste ABC Teams"),
    ]

    def start_requests(self):
        for contest, listname in self.contests:
            yield scrapy.FormRequest(
                method="GET",
                url="https://my.raceresult.com/%s/participants/list" % self.race_id,
                formdata={
                    "key": self.race_key,
                    "listname": listname,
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
        yield from (
            ParticipantItem(competition_id=self.competition_id, names=names)
            for names in extractParticipants(response.json())
        )

    def parse_slots(self, response):
        # slots are unlimited (SlotsLeft -1) while registration is open
        if response.status == 404:
            yield SlotItem(competition_id=self.competition_id, amount=0)
            return

        data = response.json()
        if data["Now"] >= data["Tab"]["ActiveUntil"]:
            yield SlotItem(competition_id=self.competition_id, amount=0)


def extractParticipants(payload):
    fields = payload["DataFields"]
    data = payload["data"]  # [] when empty, {group: rows} otherwise
    rows = [
        dict(zip(fields, row))
        for group in (data.values() if isinstance(data, dict) else [data])
        for row in group
    ]

    fullName = lambda row: "%s %s" % (row["FIRSTNAME"].strip(), row["LASTNAME"].strip())

    if "2erTeamName" not in fields:  # single starters
        return [[fullName(row)] for row in rows]

    teamGetter = lambda row: row["2erTeamName"].strip()
    return [
        sorted(map(fullName, team))
        for _team, team in itertools.groupby(sorted(rows, key=teamGetter), teamGetter)
    ]


import pytest


@pytest.mark.parametrize(
    "payload,output",
    [
        (
            {"DataFields": ["BIB", "ID", "LASTNAME", "FIRSTNAME"], "data": []},
            [],
        ),
        (
            {
                "DataFields": ["BIB", "ID", "LASTNAME", "FIRSTNAME", "YEAR"],
                "data": {"#1_EINZEL": [["1", "1", "Lerner", "Manuel", "1985"]]},
            },
            [["Manuel Lerner"]],
        ),
        (
            {
                "DataFields": ["BIB", "ID", "2erTeamName", "LASTNAME", "FIRSTNAME"],
                "data": {
                    "#1_TEAM": [
                        ["1", "1", "FF A", "Muster", "Max"],
                        ["3", "3", "FF B", "Beispiel", "Erika"],
                        ["2", "2", "FF A", "Albers", "Anna"],
                    ]
                },
            },
            [["Anna Albers", "Max Muster"], ["Erika Beispiel"]],
        ),
    ],
)
def test_extractParticipants(payload, output):
    assert extractParticipants(payload) == output
