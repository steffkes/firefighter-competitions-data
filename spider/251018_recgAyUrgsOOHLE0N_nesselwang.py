from util import Spider, ParticipantItem, ResultItem, ResultRankItem, SlotItem
import scrapy
import re


class CompetitionSpider(Spider):
    name = __name__
    race_id = "343456"
    race_key = "5000127584775368d57fd92079d088b8"

    @staticmethod
    def fixName(name):
        # "SPEIER Tim" -> "Tim Speier"
        if not name:
            return ""

        return re.sub(
            r"(([A-ZÄÜÖß]+[-\s])?([A-ZÄÜÖß]+))\s(.+)",
            lambda match: " ".join(
                [
                    match.group(4),
                    "".join(
                        map(
                            lambda str: str[0] + str[1:].lower(),
                            filter(None, match.group(2, 3)),
                        )
                    ),
                ]
            ),
            name,
        )

    def start_requests(self):
        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/RRRegStart/data/config" % self.race_id,
            callback=self.parse_slots,
        )

        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/RRPublish/data/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "02_Teilnehmerlisten|Teilnehmer_Einzel",
                "contest": "1",
            },
            callback=self.parse_starters_single,
        )

        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/RRPublish/data/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "02_Teilnehmerlisten|Teilnehmer_Staffel",
                "contest": "2",
            },
            callback=self.parse_starters_relay,
        )

        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/results/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "00_FIRE_TRAIL_NESSELWANG|Einzelwertung Ergebnisse Online",
                "contest": "1",
            },
            callback=self.parse_results_single,
        )

        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/results/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "00_FIRE_TRAIL_NESSELWANG|Staffelwertung Ergebnisse Online",
                "contest": "2",
            },
            callback=self.parse_results_relay,
        )

    def parse_slots(self, response):
        yield SlotItem(
            competition_id=self.competition_id,
            amount=response.json()["RegistrationConfig"]["Registrations"][0][
                "SlotsLeft"
            ],
        )

    def parse_starters_single(self, response):
        for [_bib, _id, name, _team] in response.json()["data"]:
            yield ParticipantItem(
                competition_id=self.competition_id,
                names=sorted([name]),
            )

    def parse_starters_relay(self, response):
        for [[_bib, _id, name_1, name_2]] in (response.json()["data"] or {}).values():
            yield ParticipantItem(
                competition_id=self.competition_id,
                names=sorted([name_1, name_2]),
            )

    @staticmethod
    def withTotalRank(results):
        for total, result in enumerate(
            sorted(results, key=lambda result: result["duration"]), start=1
        ):
            result["rank"]["total"] = total
            yield result

    def parse_results_single(self, response):
        # {"#1_Männer": [...], "#2_Frauen": [...]}
        categories = {"Männer": "M", "Frauen": "W"}
        results = []
        for group, items in response.json()["data"].items():
            for [
                bib,
                _id,
                rank,
                name,
                _club,
                _year,
                _t1,
                _t2,
                raw_duration,
                _gap,
            ] in items:
                if not re.match(r"^\d+\.$", rank):
                    continue

                results.append(
                    ResultItem(
                        date=self.race_date,
                        competition_id=self.competition_id,
                        type="OPA",
                        duration=self.fixDuration(raw_duration),
                        names=[self.fixName(name)],
                        category=categories[group.split("_", 1)[1]],
                        bib=bib,
                        rank=ResultRankItem(category=int(rank[:-1])),
                    )
                )

        yield from self.withTotalRank(results)

    def parse_results_relay(self, response):
        # {"#1_Frauen Staffel": [...], "#2_Männer Staffel": [...], "#3_Mixed Staffel": [...]}
        categories = {
            "Frauen Staffel": "W relay",
            "Männer Staffel": "M relay",
            "Mixed Staffel": "X relay",
        }
        results = []
        for group, items in response.json()["data"].items():
            for [
                bib,
                _id,
                rank,
                station,
                _club,
                raw_duration,
                _gap,
                name_1,
                _t1,
                name_2,
                _t2,
            ] in items:
                if station != "ZIEL" or not re.match(r"^\d+\.$", rank):
                    continue

                results.append(
                    ResultItem(
                        date=self.race_date,
                        competition_id=self.competition_id,
                        type="OPA",
                        duration=self.fixDuration(raw_duration),
                        names=sorted(
                            re.sub(r"\s*\(\d+\)\s*$", "", name.strip())
                            for name in [name_1, name_2]
                        ),
                        category=categories[group.split("_", 1)[1]],
                        bib=bib,
                        rank=ResultRankItem(category=int(rank[:-1])),
                    )
                )

        yield from self.withTotalRank(results)


import pytest


@pytest.mark.parametrize(
    "input,output",
    [
        ("SPEIER Tim Martin", "Tim Martin Speier"),
        ("DIEDRIGKEIT Tobias", "Tobias Diedrigkeit"),
        (None, ""),
    ],
)
def test_fixName(input, output):
    assert CompetitionSpider.fixName(input) == output
