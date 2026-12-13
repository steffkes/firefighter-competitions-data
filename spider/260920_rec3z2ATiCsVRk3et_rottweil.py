from util import RottweilSpider, ParticipantItem, ResultItem, ResultRankItem
import itertools
import re
import scrapy


class CompetitionSpider(RottweilSpider):
    name = __name__

    race_id = "382555"
    race_key = "5b0be9067a35f8d840dcc9a45c9bbd0d"

    custom_starter = [(5, "#1_5"), (6, "#1_6")]
    listname = "07-TEILNEHMER-PUBLIC|Teilnehmer ABC"

    # the "01 - Detail|Details Team" list RottweilSpider reads is gone in 2026;
    # the team results are only published as "Ergebnisliste MW - Team"
    results_listname = "02-ERGEBNISSE|Ergebnisliste MW - Team"

    def start_requests(self):
        for request in super().start_requests():
            if request.callback is not None:  # participants
                yield request

        for contest, competition_type in [(5, "MPA"), (6, "OPA")]:
            yield scrapy.FormRequest(
                method="GET",
                url="https://my.raceresult.com/%s/results/list" % self.race_id,
                formdata={
                    "key": self.race_key,
                    "listname": self.results_listname,
                    "contest": str(contest),
                },
                cb_kwargs={"competition_type": competition_type},
            )

    def parse(self, response, competition_type):
        results = []
        for groups in response.json()["data"].values():
            for group, entries in groups.items():
                category = {"Männer": "M", "Frauen": "W", "Mixed": "X"}[
                    group.split("_", 1)[1]
                ]
                for [_id, _bib2, raw_rank, bib, names, age_group, _team, raw_duration] in entries:
                    rank = re.match(r"^(\d+)\.", raw_rank)
                    if not rank:  # DNF, DSQ, a.k. (außer Konkurrenz)
                        continue
                    results.append(
                        ResultItem(
                            date=self.race_date,
                            competition_id=self.competition_id,
                            type=competition_type,
                            duration=self.fixDuration(raw_duration),
                            names=sorted(
                                name.split("(")[0].strip() for name in names.split(" / ")
                            ),
                            category=category,
                            age_group=age_group,
                            rank=ResultRankItem(category=int(rank.group(1))),
                            bib=bib,
                        )
                    )

        # the list only has the rank per category, derive total and age group
        results.sort(key=lambda result: result["duration"])
        age_groups = {}
        for total, result in enumerate(results, start=1):
            age_group = age_groups[result["age_group"]] = (
                age_groups.get(result["age_group"], 0) + 1
            )
            result["rank"] = ResultRankItem(
                total=total, category=result["rank"]["category"], age_group=age_group
            )
            yield result

    @staticmethod
    def fixName(name):
        return " ".join(reversed(name.split(","))).strip()

    def parse_starters(self, response, data_key):
        data = response.json()["data"]

        participants = []
        for [_id1, _id2, _bib, name, _competition, _gender, team] in data[data_key]:
            participants.append((team, self.fixName(name)))

        for team, participants in itertools.groupby(
            sorted(participants), lambda p: p[0]
        ):
            yield ParticipantItem(
                competition_id=self.competition_id,
                names=sorted(map(lambda p: p[1], participants)),
            )


import pytest


@pytest.mark.parametrize(
    "input,output",
    [
        ("Delitzsch, Sven", "Sven Delitzsch"),
        ("Garcia Marin, Shelem", "Shelem Garcia Marin"),
        ("Hügle, Eliana", "Eliana Hügle"),
        ("Hügle, Thoma", "Thoma Hügle"),
        ("Schultheiß, Peter", "Peter Schultheiß"),
        ("Weh, David", "David Weh"),
    ],
)
def test_fixName(input, output):
    assert CompetitionSpider.fixName(input) == output
