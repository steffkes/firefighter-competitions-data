from util import Spider, ParticipantItem, SlotItem
import scrapy
from datetime import datetime


class CompetitionSpider(Spider):
    name = __name__

    race_id = "407534"
    race_key = "bb6d167c6e7dbff029be27c573500bbb"
    # 2 = Stäffeleslauf mit Feuerwehrwertung
    contest = 2

    def start_requests(self):
        # the registration tab disappears (404) once registration has closed
        yield scrapy.Request(
            "https://my.raceresult.com/%s/registration/config" % self.race_id,
            callback=self.parse_registration,
            meta={"handle_httpstatus_list": [404]},
        )

    def parse_registration(self, response):
        config = None if response.status == 404 else response.json()

        # until registration opens the list holds last year's (scrambled) entries
        if config and not hasOpened(config):
            return

        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/participants/list" % self.race_id,
            formdata={
                "key": self.race_key,
                # only those taking part in the Feuerwehrwertung
                "listname": "Online|FW-Teilnehmerliste ABC",
                "contest": str(self.contest),
            },
            callback=self.parse_starters,
        )

        # slots are shared with everybody else running, so the number left says
        # nothing about the Feuerwehrwertung, unless there are none
        if not config or isFull(config, self.contest):
            yield SlotItem(competition_id=self.competition_id, amount=0)

    def parse_starters(self, response):
        for rows in (response.json()["data"] or {}).values():
            for [_bib, _id, name, *_] in rows:
                yield ParticipantItem(
                    competition_id=self.competition_id, names=[fixName(name)]
                )


def fixName(name):
    return " ".join(reversed(list(map(str.strip, name.split(",")))))


def hasOpened(config):
    now = datetime.fromisoformat(config["Now"])
    return any(
        datetime.fromisoformat(registration["EnabledFrom"]) <= now
        for registration in config["Registrations"] or []
    )


def isFull(config, contest_id):
    now = datetime.fromisoformat(config["Now"])
    # -1 = unlimited
    return not any(
        now <= datetime.fromisoformat(registration["EnabledTo"])
        and registration["SlotsLeft"] != 0
        and contest["SlotsLeft"] != 0
        for registration in config["Registrations"] or []
        for contest in registration["Contests"] or []
        if contest["ID"] == contest_id
    )


import pytest


@pytest.mark.parametrize(
    "input,output",
    [
        ("Auer, Marco", "Marco Auer"),
        ("Steurer, Anna Lena", "Anna Lena Steurer"),
    ],
)
def test_fixName(input, output):
    assert fixName(input) == output


def build_config(now, slots=64, contest_slots=76):
    return {
        "Now": now,
        "Registrations": [
            {
                "EnabledFrom": "2027-03-01T00:00:00+01:00",
                "EnabledTo": "2027-06-05T23:59:59+02:00",
                "SlotsLeft": slots,
                "Contests": [
                    {"ID": 1, "SlotsLeft": 24},
                    {"ID": 2, "SlotsLeft": contest_slots},
                ],
            }
        ],
    }


@pytest.mark.parametrize(
    "now,output",
    [
        ("2026-12-27T21:07:46.904903141+01:00", False),
        ("2027-02-28T23:59:59+01:00", False),
        ("2027-03-01T00:00:00+01:00", True),
        ("2027-06-06T00:00:00+02:00", True),
    ],
)
def test_hasOpened(now, output):
    assert hasOpened(build_config(now)) == output


@pytest.mark.parametrize(
    "config,output",
    [
        (build_config("2027-03-01T00:00:00+01:00"), False),
        (build_config("2027-03-01T00:00:00+01:00", slots=-1), False),
        (build_config("2027-03-01T00:00:00+01:00", slots=0), True),
        (build_config("2027-03-01T00:00:00+01:00", contest_slots=0), True),
        (build_config("2027-06-06T00:00:00+02:00"), True),
    ],
)
def test_isFull(config, output):
    assert isFull(config, 2) == output
