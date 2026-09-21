from util import Spider, ParticipantItem, ResultItem, ResultRankItem
import scrapy
import requests


class CompetitionSpider(Spider):
    name = __name__
    race_id = "397950"
    race_key = "989ff0350180bb6534aed6afe162eeb5"

    def start_requests(self):
        contests = [
            (5, "MPA", "#1_Feuerwehr-Lauf mit PA"),
            (
                6,
                "OPA",
                "#1_Feuerwehr-Lauf ohne PA",
            ),
        ]

        for contest, _, data_key in contests:
            yield scrapy.FormRequest(
                method="GET",
                url="https://my.raceresult.com/%s/participants/list" % self.race_id,
                formdata={
                    "key": self.race_key,
                    "listname": "07-TEILNEHMER|Teilnehmerliste ABC Team",
                    "contest": str(contest),
                },
                callback=self.parse_starters,
                cb_kwargs={
                    "data_key": data_key,
                },
            )

        for contest, competition_type, data_key in contests:
            yield scrapy.FormRequest(
                method="GET",
                url="https://my.raceresult.com/%s/RRPublish/data/list" % self.race_id,
                formdata={
                    "key": self.race_key,
                    "listname": "02-ERGEBNISSE|Mannschaftswertung Ges",
                    "contest": str(contest),
                },
                cb_kwargs={
                    "competition_type": competition_type,
                    "data_key": data_key,
                },
            )

    def parse_starters(self, response, data_key):
        fixName = lambda name: " ".join(reversed(list(map(str.strip, name.split(",")))))

        for [_id, _id2, _bib, _team, names, _category] in (
            response.json()["data"] or {}
        ).get(data_key, []):
            yield ParticipantItem(
                competition_id=self.competition_id,
                names=sorted(map(fixName, names.split(" / "))),
            )

    def parse(self, response, data_key, competition_type):
        rank_category = {"M": 1, "W": 1, "X": 1}
        rank_age_group = {}

        data = response.json()["data"]
        for rank_total, entry in enumerate((data or {}).get(data_key, [])):
            [_id1, _id2, _rank, bib, _team, names, age_group, raw_duration] = entry

            [category, _] = age_group.split(" ")
            category = {"MIX": "X"}.get(category, category)

            rag = rank_age_group.get(age_group, 1)

            yield ResultItem(
                date=self.race_date,
                competition_id=self.competition_id,
                type=competition_type,
                duration=self.fixDuration(raw_duration),
                category=category,
                age_group=age_group,
                names=sorted(map(str.strip, names.split("/"))),
                rank=ResultRankItem(
                    total=rank_total + 1,
                    category=rank_category[category],
                    age_group=rag,
                ),
            )
            rank_category[category] += 1
            rank_age_group[age_group] = rag + 1
