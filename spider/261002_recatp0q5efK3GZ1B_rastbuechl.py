from util import Spider, ParticipantItem, ResultItem, ResultRankItem
import scrapy
import re


class CompetitionSpider(Spider):
    name = __name__

    """
    @staticmethod
    def fixName(name):
        return name
    """

    def start_requests(self):
        yield scrapy.FormRequest(
            method="GET",
            url="https://rastbuechl.de/events/schanzen-stuermer-2026",
            formdata={},
            callback=self.parse_starters,
        )

        # yield scrapy.FormRequest(method="GET", url="http://example.org", formdata={})

    def parse_starters(self, response):

        for row in response.css("#sortableTable tbody tr"):
            cells = row.css("td::text").getall()

            if cells[4] != "Feuerwehrlauf":
                continue

            yield ParticipantItem(
                competition_id=self.competition_id,
                names=["{} {}".format(cells[0].strip(), cells[1].strip()).strip()],
            )

    def parse(self, response):
        yield ResultItem(
            date=self.race_date,
            competition_id=self.competition_id,
            type="OPA",
            duration=None,
            names=[self.fixName(None)],
            category=None,
            age_group=None,
            bib=None,
            rank=ResultRankItem(
                total=None,
                category=None,
                age_group=None,
            ),
        )


import pytest


@pytest.mark.parametrize(
    "input,output",
    [],
)
def test_fixName(input, output):
    assert CompetitionSpider.fixName(input) == output
