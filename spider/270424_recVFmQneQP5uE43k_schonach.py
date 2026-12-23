from util import Spider, ParticipantItem, SlotItem
import scrapy
import itertools


class CompetitionSpider(Spider):
    name = __name__

    race_id = "432722"
    race_key = "27998d8201785837f5a0bfe041651680"

    def start_requests(self):
        # 1 = Schanzenlauf (mit PA & ohne PA), 3 = Shop
        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/participants/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "02_Teilnehmerlisten|Teilnehmer_Schanzenlauf",
                "contest": "1",
                # without this filter the list is flat and lacks the team names
                "f": "<Ignore><Ignore>",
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
        # grouped by team name > mit/ohne PA > age group
        for categories in response.json()["data"].values():
            for age_groups in categories.values():
                for rows in age_groups.values():
                    for names in extractTeams(rows):
                        yield ParticipantItem(
                            competition_id=self.competition_id,
                            names=names,
                        )

    def parse_slots(self, response):
        registrations = (
            [] if response.status == 404 else response.json()["Registrations"] or []
        )
        slots_left = next(
            (
                registration["SlotsLeft"]
                for registration in registrations
                if registration["Name"] == "Schanzenlauf"
            ),
            0,
        )

        # -1 = unlimited
        if slots_left < 0:
            return

        # slots are counted per person, two persons per team
        yield SlotItem(
            competition_id=self.competition_id,
            amount=slots_left // 2,
        )


def extractTeams(rows):
    # two teams may share a name; both members are registered together and
    # therefore have consecutive ids
    for team in itertools.batched(sorted(rows, key=lambda row: int(row[1])), 2):
        yield sorted(
            " ".join([firstname.strip(), lastname.strip()])
            for [_bib, _id, lastname, firstname, *_] in team
        )


import pytest


@pytest.mark.parametrize(
    "input,output",
    [
        (
            [
                ["15", "19", "Höpfl", "Tobias", "M", "Mit PA"],
                ["16", "20", "Bauer-Paa", "Milena", "W", "Mit PA"],
            ],
            [["Milena Bauer-Paa", "Tobias Höpfl"]],
        ),
        (
            [
                ["3", "3", "Knie", "Nicola Simon", "M", "Mit PA"],
                ["1", "1", "Weißhaar", "Philipp", "M", "Mit PA"],
                ["10", "10", "Müller", "Naomi", "W", "Mit PA"],
                ["2", "2", "Hartmann", "Jörg", "M", "Mit PA"],
            ],
            [
                ["Jörg Hartmann", "Philipp Weißhaar"],
                ["Naomi Müller", "Nicola Simon Knie"],
            ],
        ),
    ],
)
def test_extractTeams(input, output):
    assert list(extractTeams(input)) == output
